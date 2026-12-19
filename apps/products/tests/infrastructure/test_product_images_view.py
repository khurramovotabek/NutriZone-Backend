"""
Mahsulot rasmlari: the variant photo list (photo the storefront shows, price, stock, photo state, filters, pager) and the
per-variant photo page (upload / make main / move / replace / delete, through the products media services).
"""
from __future__ import annotations

import io
import uuid
from decimal import Decimal

import pytest
from django.contrib.auth.models import Permission, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from PIL import Image

from apps.products.infrastructure import models as p_models

pytestmark = pytest.mark.django_db
LIST = "/django-admin/products/product-images/"


def _jpeg(color="green", size=(400, 400)) -> SimpleUploadedFile:
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format="JPEG")
    return SimpleUploadedFile(f"{color}-{uuid.uuid4().hex[:4]}.jpg", buf.getvalue(), content_type="image/jpeg")


def _staff() -> Client:
    user = User.objects.create_superuser(username=f"admin_{uuid.uuid4().hex[:6]}", password="test-pass-12345")
    client = Client()
    client.force_login(user)
    return client


def _product(name: str, variants: int = 1):
    product = p_models.Product.objects.create(id=uuid.uuid4(), status="published")
    p_models.ProductTranslation.objects.create(id=uuid.uuid4(), product=product, locale_code="uz", name=name, slug=f"p-{uuid.uuid4().hex[:8]}")
    vs = [p_models.ProductVariant.objects.create(id=uuid.uuid4(), product=product, sku=f"SKU-{uuid.uuid4().hex[:8].upper()}", is_default=i == 0) for i in range(variants)]
    return product, vs


def _media(product, variant=None, role="gallery", sort=0):
    return p_models.ProductMedia.objects.create(id=uuid.uuid4(), product=product, variant=variant, storage_path=f"products/{uuid.uuid4().hex}.webp",
                                                thumbnail_paths={"small": "s.webp", "medium": "m.webp"}, media_role=role, sort_order=sort)


def _scope(product, variant=None):
    rows = p_models.ProductMedia.objects.filter(product=product, variant=variant, media_role__in=("primary", "gallery"))
    return sorted(rows, key=lambda m: (m.media_role != "primary", m.sort_order))


class TestList:
    def test_rows_show_the_photo_state_price_stock_and_filter_by_photo(self):
        from apps.pricing.infrastructure.models import PriceListEntryModel, PriceListModel
        from apps.products.tests.stock_helpers import put_stock

        own_p, (own_v,) = _product("Own Photo Whey")
        _media(own_p, own_v, "primary")
        fam_p, (fam_v,) = _product("Family Photo Creatine")
        _media(fam_p, None, "primary")
        _, (bare_v,) = _product("Bare Bcaa")
        price_list = PriceListModel.objects.create(id=uuid.uuid4(), code=f"pl-{uuid.uuid4().hex[:6]}", name="Default", currency="UZS", status="active")
        PriceListEntryModel.objects.create(id=uuid.uuid4(), price_list=price_list, product_variant_id=own_v.id, base_price_amount=Decimal("250000"))
        put_stock(own_v.id, 9)
        client = _staff()

        body = client.get(LIST, {"q": "Own Photo Whey"}).content.decode()
        assert "Own Photo Whey" in body and "250 000" in body and ">9<" in body
        assert f"{LIST}{own_v.id}/" in body

        response = client.get(LIST, {"photo": "none", "q": "Bare Bcaa"})
        assert [it["id"] for it in response.context["items"]] == [str(bare_v.id)]
        response = client.get(LIST, {"photo": "family", "q": "Family Photo"})
        assert [it["photo_state"] for it in response.context["items"]] == ["family"]
        assert response.context["items"][0]["image"].endswith("s.webp")

    def test_search_by_barcode_pager_and_page_past_the_end(self):
        product, variants = _product("Paged Product", variants=3)
        variants[1].barcode = "4600000000017"
        variants[1].save()
        client = _staff()
        found = client.get(LIST, {"q": "4600000000017"})
        assert [it["id"] for it in found.context["items"]] == [str(variants[1].id)]
        late = client.get(LIST, {"q": "Paged Product", "page": "40"})
        assert late.status_code == 200 and len(late.context["items"]) == 3
        assert 'class="nz-pager"' in late.content.decode()

    def test_view_permission_needed(self):
        user = User.objects.create_user(username=f"s_{uuid.uuid4().hex[:6]}", password="x-pass-12345", is_staff=True)
        client = Client()
        client.force_login(user)
        assert client.get(LIST).status_code == 404
        user.user_permissions.add(Permission.objects.get(codename="view_product"))
        assert client.get(LIST).status_code == 200


class TestVariantPhotoPage:
    def test_page_lists_own_and_shared_photos_and_siblings(self):
        product, (v1, v2) = _product("Two Flavours", variants=2)
        _media(product, v1, "primary")
        _media(product, None, "primary")
        _media(product, None, "gallery", 1)
        response = _staff().get(f"{LIST}{v1.id}/", {"back": "q=Two&sort=name"})
        assert response.status_code == 200
        assert len(response.context["own"]) == 1 and len(response.context["family"]) == 2
        assert [s["current"] for s in response.context["siblings"]].count(True) == 1
        assert response.context["back_url"] == f"{LIST}?q=Two&sort=name"
        assert f"{LIST}{v2.id}/?back=q%3DTwo%26sort%3Dname" in response.content.decode()

    def test_upload_first_photo_becomes_main_then_gallery(self):
        product, (v,) = _product("Upload Me")
        client = _staff()
        r = client.post(f"{LIST}{v.id}/upload", {"scope": "variant", "files": [_jpeg("red"), _jpeg("blue")]})
        assert r.status_code == 200 and r.json()["success"], r.content
        rows = _scope(product, v)
        assert [m.media_role for m in rows] == ["primary", "gallery"]
        assert [m.sort_order for m in rows] == [0, 1]
        assert "small" in rows[0].thumbnail_paths
        r = client.post(f"{LIST}{v.id}/upload", {"scope": "product", "files": [_jpeg("teal")]})
        assert r.json()["success"]
        assert [m.media_role for m in _scope(product, None)] == ["primary"]

    def test_upload_respects_the_variant_cap_and_rejects_non_images(self):
        product, (v,) = _product("Full Variant")
        for i in range(6):
            _media(product, v, "primary" if i == 0 else "gallery", i)
        client = _staff()
        r = client.post(f"{LIST}{v.id}/upload", {"scope": "variant", "files": [_jpeg()]})
        assert r.status_code == 422 and "6/6" in r.json()["error"]["message"]
        bad = SimpleUploadedFile("notes.txt", b"hello", content_type="text/plain")
        r = client.post(f"{LIST}{v.id}/upload", {"scope": "product", "files": [bad]})
        assert r.status_code == 422

    def test_make_main_move_and_delete(self):
        product, (v,) = _product("Reorder")
        a = _media(product, v, "primary", 0)
        b = _media(product, v, "gallery", 1)
        c = _media(product, v, "gallery", 2)
        client = _staff()
        r = client.post(f"{LIST}{v.id}/media/{c.id}/primary")
        assert r.json()["success"]
        assert [m.id for m in _scope(product, v)] == [c.id, a.id, b.id]
        assert [m.media_role for m in _scope(product, v)] == ["primary", "gallery", "gallery"]
        client.post(f"{LIST}{v.id}/media/{b.id}/left")
        assert [m.id for m in _scope(product, v)] == [c.id, b.id, a.id]
        client.post(f"{LIST}{v.id}/media/{b.id}/left")  # never in front of the main photo
        assert [m.id for m in _scope(product, v)] == [c.id, b.id, a.id]
        r = client.post(f"{LIST}{v.id}/media/{c.id}/delete")
        assert r.json()["success"]
        rows = _scope(product, v)
        assert [m.id for m in rows] == [b.id, a.id] and rows[0].media_role == "primary"

    def test_replace_keeps_role_and_position(self):
        product, (v,) = _product("Replace")
        a = _media(product, v, "primary", 0)
        b = _media(product, v, "gallery", 1)
        c = _media(product, v, "gallery", 2)
        client = _staff()
        r = client.post(f"{LIST}{v.id}/media/{b.id}/replace", {"file": _jpeg("purple")})
        assert r.json()["success"], r.content
        rows = _scope(product, v)
        assert len(rows) == 3 and rows[0].id == a.id and rows[2].id == c.id
        assert rows[1].id != b.id and rows[1].media_role == "gallery"
        r = client.post(f"{LIST}{v.id}/media/{a.id}/replace", {"file": _jpeg("orange")})
        rows = _scope(product, v)
        assert r.json()["success"] and rows[0].id != a.id and rows[0].media_role == "primary"
        assert not p_models.ProductMedia.objects.filter(id=a.id).exists()

    def test_another_variants_photo_and_view_only_staff_are_refused(self):
        product, (v1, v2) = _product("Guarded", variants=2)
        foreign = _media(product, v2, "primary")
        client = _staff()
        assert client.post(f"{LIST}{v1.id}/media/{foreign.id}/delete").status_code == 404
        viewer = User.objects.create_user(username=f"v_{uuid.uuid4().hex[:6]}", password="x-pass-12345", is_staff=True)
        viewer.user_permissions.add(Permission.objects.get(codename="view_product"))
        vc = Client()
        vc.force_login(viewer)
        assert vc.get(f"{LIST}{v2.id}/").status_code == 200
        assert vc.post(f"{LIST}{v2.id}/media/{foreign.id}/delete").status_code == 403
        assert p_models.ProductMedia.objects.filter(id=foreign.id).exists()
