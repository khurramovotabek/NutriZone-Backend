"""
The product change page renders every variant twice (identity + pricing tables). Its price entries, extra-code
counts, stock and flavour/package dropdowns are read once per page, so the query count must not grow per variant.
"""
from __future__ import annotations

import uuid

import pytest
from django.contrib.auth.models import User
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext

from apps.products.infrastructure import models as p_models

pytestmark = pytest.mark.django_db


def _product_with(n_variants: int, price_list):
    from apps.pricing.infrastructure.models import PriceListEntryModel

    product = p_models.Product.objects.create(id=uuid.uuid4(), status="published")
    p_models.ProductTranslation.objects.create(id=uuid.uuid4(), product=product, locale_code="uz", name=f"Whey {n_variants}", slug=f"w-{uuid.uuid4().hex[:8]}")
    for i in range(n_variants):
        v = p_models.ProductVariant.objects.create(id=uuid.uuid4(), product=product, sku=f"SKU-{uuid.uuid4().hex[:8]}", is_default=i == 0)
        PriceListEntryModel.objects.create(id=uuid.uuid4(), price_list=price_list, product_variant_id=v.id, base_price_amount="100000", compare_at_price_amount="120000")
    return product


def test_product_change_page_queries_do_not_grow_with_variants():
    from apps.pricing.infrastructure.models import PriceListModel

    price_list = PriceListModel.objects.create(id=uuid.uuid4(), code="DEFAULT-UZS", name="Default", currency="UZS", status="active")
    for i in range(3):
        flav = p_models.Flavour.objects.create(id=uuid.uuid4(), slug=f"f-{uuid.uuid4().hex[:6]}")
        p_models.FlavourTranslation.objects.create(id=uuid.uuid4(), flavour=flav, locale_code="uz", name=f"Ta'm {i}")
    small, big = _product_with(2, price_list), _product_with(7, price_list)

    client = Client()
    client.force_login(User.objects.create_superuser(username=f"a_{uuid.uuid4().hex[:6]}", password="x-pass-12345"))
    client.get(f"/django-admin/products/product/{small.id}/change/")  # warm per-process caches

    counts = []
    for product in (small, big):
        with CaptureQueriesContext(connection) as ctx:
            response = client.get(f"/django-admin/products/product/{product.id}/change/")
        assert response.status_code == 200
        counts.append(len(ctx.captured_queries))
    # a little slack for per-variant-free extras (e.g. a translation of a selected value), never ~5 per variant
    assert counts[1] - counts[0] <= 3, counts
