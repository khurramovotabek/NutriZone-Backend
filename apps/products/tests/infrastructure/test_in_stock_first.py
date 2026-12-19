"""Sold-out products never lead a list: catalogue / search, the plain product list, best sellers -- in stock first."""
from __future__ import annotations

import uuid
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.products.infrastructure import catalog_browse
from apps.products.infrastructure import models as p_models
from apps.products.infrastructure.selectors import CatalogSelector
from apps.products.tests.stock_helpers import put_stock

pytestmark = pytest.mark.django_db


def _product(name: str, units: int, age_days: int):
    product = p_models.Product.objects.create(id=uuid.uuid4(), status="published")
    p_models.Product.objects.filter(id=product.id).update(created_at=timezone.now() - timedelta(days=age_days))
    p_models.ProductTranslation.objects.create(id=uuid.uuid4(), product=product, locale_code="uz", name=name, slug=f"p-{uuid.uuid4().hex[:8]}")
    variant = p_models.ProductVariant.objects.create(id=uuid.uuid4(), product=product, sku=f"SKU-{uuid.uuid4().hex[:8].upper()}", status="active", is_default=True)
    if units:
        put_stock(variant.id, units)
    return product, variant


@pytest.fixture
def catalogue():
    # the newest product is sold out: by date alone it would come first
    sold_out, _ = _product("Zeta Whey Sold Out", 0, age_days=1)
    fresh, _ = _product("Zeta Whey Fresh", 5, age_days=3)
    older, _ = _product("Zeta Whey Older", 2, age_days=6)
    return sold_out, fresh, older


def test_catalogue_newest_sort_puts_sold_out_last(catalogue):
    sold_out, fresh, older = catalogue
    ids = catalog_browse.browse(query=None, filters={}, sort="-created_at", page=1, page_size=50, locale="uz", with_facets=False)["ordered_ids"]
    mine = [i for i in ids if i in {sold_out.id, fresh.id, older.id}]
    assert mine == [fresh.id, older.id, sold_out.id]


def test_search_still_finds_sold_out_but_after_the_rest(catalogue):
    sold_out, fresh, older = catalogue
    ids = catalog_browse.browse(query="Zeta Whey", filters={}, sort="relevance", page=1, page_size=50, locale="uz", with_facets=False)["ordered_ids"]
    assert sold_out.id in ids
    assert ids.index(sold_out.id) > max(ids.index(fresh.id), ids.index(older.id))


def test_plain_product_list_in_stock_first_newest_first(catalogue):
    sold_out, fresh, older = catalogue
    cards, total = CatalogSelector().list(page=1, page_size=100)
    mine = [c["id"] for c in cards if c["id"] in {str(sold_out.id), str(fresh.id), str(older.id)}]
    assert mine == [str(fresh.id), str(older.id), str(sold_out.id)]
    assert total >= 3


def test_best_sellers_skip_sold_out_until_needed(catalogue):
    from apps.ordering.infrastructure.models import OrderLineItemModel, OrderModel

    sold_out, fresh, older = catalogue
    addr = {f"{k}_{f}": v for k in ("shipping", "billing") for f, v in (("recipient_name", "T"), ("line1", "K 1"), ("city", "Toshkent"), ("country_code", "UZ"))}
    for product, qty in ((sold_out, 9), (fresh, 3), (older, 1)):
        order = OrderModel.objects.create(order_number=f"ORD-{uuid.uuid4().hex[:6].upper()}", status="delivered", **addr)
        OrderLineItemModel.objects.create(order=order, product_variant_id=product.variants.first().id, quantity=qty, unit_price_amount=1000)
    top2 = [c["id"] for c in CatalogSelector().list_best_sellers(limit=2)]
    assert top2 == [str(fresh.id), str(older.id)]  # the best seller is sold out: buyable ones take the places
    top3 = [c["id"] for c in CatalogSelector().list_best_sellers(limit=3)]
    assert top3 == [str(fresh.id), str(older.id), str(sold_out.id)]
