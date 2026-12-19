"""
Mahsulot rasmlari -- one row per product VARIANT (size x flavour): the photo the storefront shows for it, the product
name with the variant label, the selling price and the sellable WMS stock, with search, filters, sorting and the shared
Dashboard pager. A row opens the variant's photo page, where its own photos (up to MAX_VARIANT_IMAGES) and the
product's shared photos (up to MAX_IMAGES, used by every variant without photos of its own) are uploaded, replaced,
reordered, made the main photo or deleted.

Every upload / delete goes through the products Application Services (UploadImage / DeleteImage: media pipeline ->
WebP + thumbnails -> domain caps -> audit -> product cache bump). Making a photo the main one and reordering only change
`media_role` / `sort_order` of existing rows -- the same fields the product form's media inline saves directly -- and are
audited and bump the product cache the same way.

Photo resolution follows the storefront (stores.stock_service.variant_image_urls): the variant's own photo first, else
the family's shared photo.
"""
from __future__ import annotations

import math
import uuid
from decimal import Decimal

from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.db.models import Q
from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST

from apps.platform.infrastructure.list_pager import list_pager, page_size
from apps.products.infrastructure import models as orm

PHOTO_ROLES = ("primary", "gallery")
PHOTO_FILTERS = {"own": "O'z rasmi bor", "family": "Faqat umumiy rasm", "none": "Rasmsiz"}
STOCK_FILTERS = {"in": "Sotuvda bor", "low": "Kam qolgan", "out": "Tugagan", "not_tracked": "Hisobga olinmagan"}
STATUS_FILTERS = {"published": "Saytda", "hidden": "Saytda emas"}
SORTS = {
    "-recent": "Yangi qo'shilgan",
    "name": "Nomi A–Z",
    "-name": "Nomi Z–A",
    "price": "Arzonroq",
    "-price": "Qimmatroq",
    "-stock": "Qoldiq ko'p",
    "stock": "Qoldiq kam",
    "photos": "Rasmi kam",
}
DEFAULT_SORT = "-recent"
LIST_URL = "/django-admin/products/product-images/"
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}


def _can_change(request) -> bool:
    return request.user.is_active and request.user.is_staff and request.user.has_perm("products.change_product")


def _can_view(request) -> bool:
    return _can_change(request) or request.user.has_perm("products.view_product")


def _err(message: str, status: int = 422) -> JsonResponse:
    return JsonResponse({"success": False, "error": {"message": message}}, status=status)


def _uuid(raw) -> uuid.UUID | None:
    try:
        return uuid.UUID(str(raw))
    except (TypeError, ValueError):
        return None


def _media_url(path: str) -> str:
    from django.conf import settings

    if not path:
        return ""
    return path if path.startswith(("http://", "https://")) else f"{settings.MEDIA_URL}{path}"


def _thumb(row: dict | orm.ProductMedia, size: str = "medium") -> str:
    paths = (row["thumbnail_paths"] if isinstance(row, dict) else row.thumbnail_paths) or {}
    storage = row["storage_path"] if isinstance(row, dict) else row.storage_path
    return _media_url(paths.get(size) or paths.get("medium") or paths.get("small") or storage)


def _product_names(product_ids) -> dict:
    """{product id: name} -- uz first, then en, then whatever exists (the admin's own _display_name order)."""
    names: dict = {}
    rank = {"uz": 0, "en": 1}
    best: dict = {}
    for tr in orm.ProductTranslation.objects.filter(product_id__in=list(product_ids)).values("product_id", "locale_code", "name"):
        r = rank.get(tr["locale_code"], 2)
        if tr["product_id"] not in best or r < best[tr["product_id"]]:
            best[tr["product_id"]] = r
            names[tr["product_id"]] = tr["name"]
    return names


def _photo_index(product_ids) -> tuple[dict, dict]:
    """(own photos per variant, shared photos per product): lists of media dicts in storefront order
    (main photo first, then sort order)."""
    own: dict = {}
    family: dict = {}
    rows = (orm.ProductMedia.objects.filter(product_id__in=list(product_ids), media_role__in=PHOTO_ROLES)
            .values("id", "product_id", "variant_id", "media_role", "sort_order", "storage_path", "thumbnail_paths", "created_at"))
    for m in sorted(rows, key=lambda m: (m["media_role"] != "primary", m["sort_order"], m["created_at"])):
        if m["variant_id"] is None:
            family.setdefault(m["product_id"], []).append(m)
        else:
            own.setdefault(m["variant_id"], []).append(m)
    return own, family


def _photo_counts(product_ids) -> tuple[dict, dict]:
    """(own photo count per variant, shared photo count per product) for the whole filtered set -- one grouped COUNT,
    no photo rows (the list only needs the photo rows of the page on screen, see _photo_index)."""
    from django.db.models import Count

    own: dict = {}
    family: dict = {}
    rows = (orm.ProductMedia.objects.filter(product_id__in=list(product_ids), media_role__in=PHOTO_ROLES)
            .values("product_id", "variant_id").annotate(n=Count("id")).order_by())
    for r in rows:
        if r["variant_id"] is None:
            family[r["product_id"]] = r["n"]
        else:
            own[r["variant_id"]] = r["n"]
    return own, family


def _effective_prices(variant_ids) -> dict:
    """{variant id: (price the shopper pays, crossed-out old price or None)} -- checkout's rule (sale price when set, else base)."""
    from apps.pricing.infrastructure.models import PriceListEntryModel

    out: dict = {}
    rows = (PriceListEntryModel.objects.filter(product_variant_id__in=list(variant_ids))
            .order_by("product_variant_id")
            .values("product_variant_id", "base_price_amount", "sale_price_amount", "compare_at_price_amount"))
    for e in rows:
        if e["product_variant_id"] in out:
            continue
        price = e["sale_price_amount"] if e["sale_price_amount"] is not None else e["base_price_amount"]
        old = e["compare_at_price_amount"]
        if (old is None or (price is not None and old <= price)) and e["sale_price_amount"] is not None:
            old = e["base_price_amount"]
        if old is not None and price is not None and old <= price:
            old = None
        out[e["product_variant_id"]] = (price, old)
    return out


def _stock_state(units: int | None) -> str:
    from apps.stores.infrastructure.warehouse_admin import LOW_STOCK

    if units is None:
        return "not_tracked"
    if units <= 0:
        return "out"
    return "low" if units <= LOW_STOCK else "in"


def _money(value) -> str:
    if value is None:
        return ""
    return f"{int(Decimal(value)):,}".replace(",", " ")


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------


def _filter_options():
    from apps.products.infrastructure.admin import _display_name

    brands = sorted(({"id": str(b.id), "name": _display_name(b.translations.all(), b.id)}
                     for b in orm.Brand.objects.filter(is_active=True).prefetch_related("translations")), key=lambda b: b["name"].lower())
    categories = sorted(({"id": str(c.id), "name": _display_name(c.translations.all(), c.id)}
                         for c in orm.Category.objects.filter(is_active=True).prefetch_related("translations")), key=lambda c: c["name"].lower())
    return brands, categories


def _querystring(params, drop=()) -> str:
    from urllib.parse import urlencode

    keys = ("q", "brand", "category", "photo", "stock", "status")
    return urlencode({k: params.get(k) for k in keys if params.get(k) and k not in drop})


@staff_member_required
def product_images_view(request):
    if not _can_view(request):
        raise Http404
    g = request.GET
    query = (g.get("q") or "").strip()
    brand_id = _uuid(g.get("brand"))
    category_id = _uuid(g.get("category"))
    photo = g.get("photo") if g.get("photo") in PHOTO_FILTERS else ""
    stock = g.get("stock") if g.get("stock") in STOCK_FILTERS else ""
    status = g.get("status") if g.get("status") in STATUS_FILTERS else ""
    sort = g.get("sort") if g.get("sort") in SORTS else DEFAULT_SORT
    try:
        page = max(int(g.get("page", 1)), 1)
    except ValueError:
        page = 1

    qs = orm.ProductVariant.objects.filter(is_deleted=False, product__is_deleted=False)
    if brand_id:
        qs = qs.filter(product__brand_id=brand_id)
    if category_id:
        qs = qs.filter(product__category_id=category_id)
    if status == "published":
        qs = qs.filter(product__status="published")
    elif status == "hidden":
        qs = qs.exclude(product__status="published")
    if query:
        qs = qs.filter(
            Q(sku__icontains=query) | Q(barcode=query) | Q(extra_barcodes__barcode=query)
            | Q(product__translations__name__icontains=query) | Q(product__brand__translations__name__icontains=query)
            | Q(flavour__translations__name__icontains=query)
        ).distinct()

    # The whole matching set is small (a boutique catalogue: ~2-3 thousand variants), so photo state, price and stock are
    # resolved for all of it in a handful of bulk queries; full rows are only built for the page on screen.
    base = list(qs.values_list("id", "product_id", "created_at"))
    all_vids = [v for v, _, _ in base]
    all_pids = {p for _, p, _ in base}
    own_n, family_n = _photo_counts(all_pids)
    from apps.stores.infrastructure.availability import sellable

    stock_by = sellable(all_vids)
    prices = _effective_prices(all_vids)

    def photo_state(vid, pid) -> str:
        return "own" if own_n.get(vid) else "family" if family_n.get(pid) else "none"

    counts = {"all": len(base), "own": 0, "family": 0, "none": 0}
    for vid, pid, _ in base:
        counts[photo_state(vid, pid)] += 1

    rows = base
    if photo:
        rows = [r for r in rows if photo_state(r[0], r[1]) == photo]
    if stock:
        rows = [r for r in rows if _stock_state(stock_by.get(r[0])) == stock]

    names = _product_names({p for _, p, _ in rows}) if sort in ("name", "-name") else {}
    keyers = {
        "recent": lambda r: r[2],
        "name": lambda r: (names.get(r[1]) or "").lower(),
        "price": lambda r: (prices.get(r[0], (None, None))[0] is None, prices.get(r[0], (None, None))[0] or Decimal(0)),
        "stock": lambda r: (r[0] not in stock_by, stock_by.get(r[0], 0)),
        "photos": lambda r: (own_n.get(r[0], 0), family_n.get(r[1], 0)),
    }
    key = keyers[sort.lstrip("-")]
    if sort in ("price", "-price", "stock", "-stock"):
        # missing values (no price / not tracked) always last, whichever way the list is sorted
        known = [r for r in rows if not key(r)[0]]
        unknown = [r for r in rows if key(r)[0]]
        known.sort(key=lambda r: key(r)[1], reverse=sort.startswith("-"))
        rows = known + unknown
    else:
        rows = sorted(rows, key=key, reverse=sort.startswith("-"))

    size = page_size(request)
    total = len(rows)
    total_pages = max(math.ceil(total / size), 1)
    page = min(page, total_pages)
    page_rows = rows[(page - 1) * size: page * size]

    variants = {v.id: v for v in orm.ProductVariant.objects.filter(id__in=[r[0] for r in page_rows])
                .select_related("product", "product__brand", "flavour", "package")
                .prefetch_related("flavour__translations", "package__translations", "product__brand__translations")}
    page_names = _product_names({r[1] for r in page_rows})
    own, family = _photo_index({r[1] for r in page_rows})
    from apps.products.infrastructure.admin import _display_name
    from apps.products.infrastructure.variant_labels import variant_label

    items = []
    filters_qs = _querystring(g)
    for vid, pid, _ in page_rows:
        v = variants.get(vid)
        if v is None:
            continue
        mine, shared = own.get(vid, []), family.get(pid, [])
        shown = (mine or shared or [None])[0]
        price, old = prices.get(vid, (None, None))
        units = stock_by.get(vid)
        items.append({
            "id": str(vid),
            "name": page_names.get(pid) or v.sku,
            "label": variant_label(v) or "",
            "brand": _display_name(v.product.brand.translations.all(), v.product.brand_id) if v.product.brand_id else "",
            "sku": v.sku,
            "barcode": v.barcode or "",
            "image": _thumb(shown, "small") if shown else "",
            "photo_state": photo_state(vid, pid),
            "own_count": len(mine),
            "family_count": len(shared),
            "price": _money(price),
            "old_price": _money(old),
            "stock": units,
            "stock_state": _stock_state(units),
            "published": v.product.status == "published",
            "active": v.status == "active",
            "url": f"{LIST_URL}{vid}/" + (f"?back={_back(filters_qs, sort, page)}" if filters_qs or sort != DEFAULT_SORT or page > 1 else ""),
        })

    brands, categories = _filter_options()
    chips = []
    labels = {"photo": PHOTO_FILTERS, "stock": STOCK_FILTERS, "status": STATUS_FILTERS}
    for key_, value in (("photo", photo), ("stock", stock), ("status", status)):
        if value:
            chips.append({"label": labels[key_][value], "url": "?" + _querystring(g, drop=(key_,)) + f"&sort={sort}"})
    if brand_id:
        chips.append({"label": next((b["name"] for b in brands if b["id"] == str(brand_id)), "Brend"), "url": "?" + _querystring(g, drop=("brand",)) + f"&sort={sort}"})
    if category_id:
        chips.append({"label": next((c["name"] for c in categories if c["id"] == str(category_id)), "Kategoriya"), "url": "?" + _querystring(g, drop=("category",)) + f"&sort={sort}"})
    if query:
        chips.append({"label": f"“{query}”", "url": "?" + _querystring(g, drop=("q",)) + f"&sort={sort}"})

    context = {
        **admin.site.each_context(request),
        "title": "Mahsulot rasmlari",
        "items": items,
        "counts": counts,
        "query": query,
        "brands": brands,
        "categories": categories,
        "selected": {"brand": str(brand_id or ""), "category": str(category_id or ""), "photo": photo, "stock": stock, "status": status},
        "photo_filters": PHOTO_FILTERS,
        "stock_filters": STOCK_FILTERS,
        "status_filters": STATUS_FILTERS,
        "sorts": SORTS,
        "sort": sort,
        "chips": chips,
        "tab_qs": _querystring(g, drop=("photo",)),
        "pg": list_pager(page, total_pages, total, size, f"?{filters_qs}&sort={sort}"),
        "can_change": _can_change(request),
    }
    return render(request, "admin/product_images.html", context)


def _back(filters_qs: str, sort: str, page: int) -> str:
    from urllib.parse import quote

    return quote(f"{filters_qs}&sort={sort}&page={page}", safe="")


# ---------------------------------------------------------------------------
# Variant photo page
# ---------------------------------------------------------------------------


def _scope_rows(product_id, variant_id) -> list:
    """Photos of one scope (a variant's own, or the product's shared ones when variant_id is None), storefront order."""
    rows = orm.ProductMedia.objects.filter(product_id=product_id, variant_id=variant_id, media_role__in=PHOTO_ROLES)
    return sorted(rows, key=lambda m: (m.media_role != "primary", m.sort_order, m.created_at))


def _renumber(rows: list) -> None:
    for i, m in enumerate(rows):
        if m.sort_order != i:
            orm.ProductMedia.objects.filter(pk=m.pk).update(sort_order=i)
            m.sort_order = i


def _media_cards(rows: list) -> list:
    lo = 1 if rows and rows[0].media_role == "primary" else 0  # the main photo stays first; the others move among themselves
    return [{
        "id": str(m.id),
        "url": _thumb(m, "medium"),
        "full": _media_url(m.storage_path),
        "primary": m.media_role == "primary",
        "size": f"{m.width_px}×{m.height_px}" if m.width_px and m.height_px else "",
        "can_left": m.media_role != "primary" and i > lo,
        "can_right": m.media_role != "primary" and i < len(rows) - 1,
    } for i, m in enumerate(rows)]


def _detail_context(variant: orm.ProductVariant, back: str = "") -> dict:
    from django.conf import settings

    from apps.products.domain.aggregates import MAX_IMAGES, MAX_VARIANT_IMAGES
    from apps.products.infrastructure.variant_labels import variant_label
    from apps.stores.infrastructure.availability import sellable

    product = variant.product
    own_rows = _scope_rows(product.id, variant.id)
    family_rows = _scope_rows(product.id, None)
    shown = (own_rows or family_rows or [None])[0]
    siblings = list(orm.ProductVariant.objects.filter(product=product, is_deleted=False).select_related("flavour", "package")
                    .prefetch_related("flavour__translations", "package__translations").order_by("-is_default", "sku"))
    own_idx, family_idx = _photo_index([product.id])
    sib_ids = [s.id for s in siblings]
    stock_by = sellable(sib_ids)
    prices = _effective_prices(sib_ids)
    price, old = prices.get(variant.id, (None, None))
    units = stock_by.get(variant.id)
    name = _product_names([product.id]).get(product.id) or variant.sku
    slug = product.translations.filter(locale_code="uz").values_list("slug", flat=True).first()
    frontend = (getattr(settings, "FRONTEND_URL", "") or "https://nutrizone.uz").rstrip("/")
    other_media = orm.ProductMedia.objects.filter(product_id=product.id).exclude(media_role__in=PHOTO_ROLES).count()
    from urllib.parse import quote

    back = back if back and len(back) < 600 else ""  # the list's own querystring (filters, sort, page), decoded
    back_param = f"?back={quote(back, safe='')}" if back else ""
    return {
        "variant": {
            "id": str(variant.id), "sku": variant.sku, "barcode": variant.barcode or "", "label": variant_label(variant) or "",
            "active": variant.status == "active", "is_default": variant.is_default,
            "price": _money(price), "old_price": _money(old), "stock": units, "stock_state": _stock_state(units),
            "image": _thumb(shown, "large") if shown else "", "image_is_family": bool(shown) and not own_rows,
        },
        "product": {
            "id": str(product.id), "name": name, "published": product.status == "published",
            "change_url": f"/django-admin/products/product/{product.id}/change/",
            "site_url": f"{frontend}/products/{slug}" if slug else "",
        },
        "own": _media_cards(own_rows),
        "family": _media_cards(family_rows),
        "own_cap": MAX_VARIANT_IMAGES,
        "family_cap": MAX_IMAGES,
        "other_media": other_media,
        "siblings": [{
            "id": str(s.id), "label": variant_label(s) or s.sku, "sku": s.sku, "current": s.id == variant.id,
            "image": _thumb((own_idx.get(s.id) or family_idx.get(product.id) or [None])[0], "small") if (own_idx.get(s.id) or family_idx.get(product.id)) else "",
            "own_count": len(own_idx.get(s.id, [])),
            "stock": stock_by.get(s.id),
            "url": f"{LIST_URL}{s.id}/{back_param}",
        } for s in siblings],
        "back_url": f"{LIST_URL}?{back}" if back else LIST_URL,
        "api": f"{LIST_URL}{variant.id}/",
    }


def _get_variant(variant_id: str) -> orm.ProductVariant:
    vid = _uuid(variant_id)
    variant = orm.ProductVariant.objects.select_related("product", "flavour", "package").prefetch_related(
        "flavour__translations", "package__translations").filter(id=vid, is_deleted=False, product__is_deleted=False).first() if vid else None
    if variant is None:
        raise Http404
    return variant


@staff_member_required
def product_image_detail_view(request, variant_id: str):
    if not _can_view(request):
        raise Http404
    variant = _get_variant(variant_id)
    ctx = _detail_context(variant, request.GET.get("back", ""))
    context = {**admin.site.each_context(request), "title": f"{ctx['product']['name']} — rasmlar", **ctx, "can_change": _can_change(request)}
    return render(request, "admin/product_image_detail.html", context)


def _body(request, variant: orm.ProductVariant) -> str:
    ctx = _detail_context(orm.ProductVariant.objects.select_related("product", "flavour", "package").get(pk=variant.pk), request.POST.get("back", ""))
    return render_to_string("admin/_product_image_body.html", {**ctx, "can_change": True}, request=request)


def _context_service(request):
    from apps.products.infrastructure.composition import build_context

    return build_context(actor_id=getattr(request.user, "id", None))  # same actor the products API passes


def _ok(request, variant, message: str) -> JsonResponse:
    return JsonResponse({"success": True, "message": message, "html": _body(request, variant)})


def _validate_image(uploaded) -> str | None:
    from core.media.enums import MediaType
    from core.media.pipeline import max_size_for

    mime = (getattr(uploaded, "content_type", "") or "").lower()
    name = (uploaded.name or "").lower()
    if mime not in ALLOWED_IMAGE_TYPES:
        if name.endswith((".jpg", ".jpeg")):
            uploaded.content_type = "image/jpeg"
        elif name.endswith(".png"):
            uploaded.content_type = "image/png"
        elif name.endswith(".webp"):
            uploaded.content_type = "image/webp"
        else:
            return f"\"{uploaded.name}\": faqat JPG, PNG yoki WebP rasm yuklanadi."
    limit = max_size_for(MediaType.IMAGE)
    if uploaded.size > limit:
        return f"\"{uploaded.name}\": {uploaded.size / 1048576:.1f} MB -- ruxsat {limit // 1048576} MB gacha."
    return None


@staff_member_required
@require_POST
def product_image_upload_api(request, variant_id: str):
    """Upload one or more photos to the variant's own scope (`scope=variant`) or the product's shared one (`scope=product`).
    `primary=1` makes the first uploaded photo the main one; a scope without a main photo gets one automatically."""
    if not _can_change(request):
        return _err("Rasmlarni o'zgartirishga ruxsat yo'q.", 403)
    from apps.products.domain.aggregates import MAX_IMAGES, MAX_VARIANT_IMAGES
    from apps.products.domain.exceptions import MediaLimitExceeded
    from apps.products.infrastructure.composition import build_upload_image
    from common.exceptions import ValidationFailed

    variant = _get_variant(variant_id)
    scope_variant = None if request.POST.get("scope") == "product" else variant.id
    files = request.FILES.getlist("files")
    if not files:
        return _err("Rasm tanlanmagan.")
    cap = MAX_VARIANT_IMAGES if scope_variant else MAX_IMAGES
    existing = len(_scope_rows(variant.product_id, scope_variant))
    if existing + len(files) > cap:
        return _err(f"Joy yetmaydi: bu yerda {existing}/{cap} ta rasm bor, {len(files)} ta qo'shib bo'lmaydi. Avval keraksizini o'chiring yoki almashtiring.")
    for f in files:
        problem = _validate_image(f)
        if problem:
            return _err(problem)
    want_primary = request.POST.get("primary") == "1" or not any(m.media_role == "primary" for m in _scope_rows(variant.product_id, scope_variant))
    uploader = build_upload_image(actor_id=_context_service(request).actor_id)
    done = 0
    try:
        with transaction.atomic():
            for i, f in enumerate(files):
                role = "primary" if (want_primary and i == 0) else "gallery"
                uploader.execute(product_id=variant.product_id, filename=f.name, content=f.read(), mime_type=f.content_type, media_role=role, variant_id=scope_variant)
                done += 1
            _renumber(_scope_rows(variant.product_id, scope_variant))
    except MediaLimitExceeded:
        return _err(f"Rasm limiti to'lgan ({cap} ta). Avval eskisini o'chiring.")
    except ValidationFailed as exc:
        return _err(f"Yuklanmadi: {exc}")
    return _ok(request, variant, f"{done} ta rasm yuklandi.")


def _scope_media(variant: orm.ProductVariant, media_id: str) -> orm.ProductMedia:
    """A photo of this variant's product that belongs to this variant's own scope or the shared one -- never another
    variant's photos (those are edited from that variant's page)."""
    mid = _uuid(media_id)
    media = orm.ProductMedia.objects.filter(id=mid, product_id=variant.product_id, media_role__in=PHOTO_ROLES).filter(
        Q(variant_id=variant.id) | Q(variant_id__isnull=True)).first() if mid else None
    if media is None:
        raise Http404
    return media


@staff_member_required
@require_POST
def product_image_action_api(request, variant_id: str, media_id: str, action: str):
    """`primary` -- make it the main photo of its scope; `left` / `right` -- move it among the other photos;
    `delete` -- remove it (the next photo becomes the main one when the main photo goes);
    `replace` -- a new file takes its place, role and position (`file`)."""
    if not _can_change(request):
        return _err("Rasmlarni o'zgartirishga ruxsat yo'q.", 403)
    if action not in ("primary", "left", "right", "delete", "replace"):
        raise Http404
    variant = _get_variant(variant_id)
    media = _scope_media(variant, media_id)
    scope = media.variant_id
    ctx = _context_service(request)

    if action == "replace":
        return _replace(request, variant, media)

    if action == "delete":
        from apps.products.infrastructure.composition import build_delete_image

        was_primary = media.media_role == "primary"
        with transaction.atomic():
            build_delete_image(actor_id=ctx.actor_id).execute(product_id=variant.product_id, media_id=media.id)
            rest = _scope_rows(variant.product_id, scope)
            if was_primary and rest:
                orm.ProductMedia.objects.filter(pk=rest[0].pk).update(media_role="primary")
                rest[0].media_role = "primary"
            _renumber(rest)
        return _ok(request, variant, "Rasm o'chirildi.")

    with transaction.atomic():
        rows = _scope_rows(variant.product_id, scope)
        if action == "primary":
            orm.ProductMedia.objects.filter(product_id=variant.product_id, variant_id=scope, media_role="primary").exclude(pk=media.pk).update(media_role="gallery")
            orm.ProductMedia.objects.filter(pk=media.pk).update(media_role="primary")
            rows = [media] + [m for m in rows if m.pk != media.pk]
            message = "Asosiy rasm o'zgartirildi."
        else:
            idx = next(i for i, m in enumerate(rows) if m.pk == media.pk)
            # the main photo always stays first (the storefront shows it first); the others swap places
            lo = 1 if rows and rows[0].media_role == "primary" else 0
            j = idx - 1 if action == "left" else idx + 1
            if media.media_role == "primary" or not (lo <= j < len(rows)):
                return _ok(request, variant, "Rasm o'rni o'zgarmadi.")
            rows[idx], rows[j] = rows[j], rows[idx]
            message = "Rasm o'rni o'zgartirildi."
        _renumber(rows)
    ctx.audit().updated(entity_type="Product", entity_id=str(variant.product_id), before={}, after={"media": str(media.id), "action": action})
    ctx.invalidate_product_cache()
    return _ok(request, variant, message)


def _replace(request, variant: orm.ProductVariant, media: orm.ProductMedia) -> JsonResponse:
    from apps.products.domain.exceptions import MediaLimitExceeded
    from apps.products.infrastructure.composition import build_delete_image, build_upload_image
    from common.exceptions import ValidationFailed

    uploaded = request.FILES.get("file")
    if not uploaded:
        return _err("Yangi rasm tanlanmagan.")
    problem = _validate_image(uploaded)
    if problem:
        return _err(problem)
    actor = _context_service(request).actor_id
    position, role, scope = media.sort_order, media.media_role, media.variant_id
    old_ids = set(orm.ProductMedia.objects.filter(product_id=variant.product_id).values_list("id", flat=True))
    try:
        # One transaction: the old photo is removed first (so a full scope still has room) and comes back if the new
        # file is rejected by the media pipeline.
        with transaction.atomic():
            build_delete_image(actor_id=actor).execute(product_id=variant.product_id, media_id=media.id)
            build_upload_image(actor_id=actor).execute(product_id=variant.product_id, filename=uploaded.name, content=uploaded.read(),
                                                       mime_type=uploaded.content_type, media_role=role, variant_id=scope)
            new = orm.ProductMedia.objects.filter(product_id=variant.product_id).exclude(id__in=old_ids).first()
            rows = _scope_rows(variant.product_id, scope)
            if new is not None:
                rows = [m for m in rows if m.pk != new.pk]
                rows.insert(min(position, len(rows)) if role != "primary" else 0, new)
            _renumber(rows)
    except MediaLimitExceeded:
        return _err("Rasm limiti to'lgan.")
    except ValidationFailed as exc:
        return _err(f"Almashtirilmadi: {exc}")
    return _ok(request, variant, "Rasm almashtirildi.")
