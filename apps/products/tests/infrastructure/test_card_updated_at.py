"""
Product cards carry `updated_at`: the last change to anything a shopper sees on the page (texts, sizes, photos,
price). The storefront sitemap sends it as lastmod, so a page whose photos or price changed gets re-read by search
engines -- the creation date never moved.
"""
from __future__ import annotations

import datetime as dt
import uuid

import pytest
from django.utils import timezone

from apps.products.infrastructure import models as p_models
from apps.products.infrastructure.selectors import CatalogSelector

pytestmark = pytest.mark.django_db
OLD = timezone.now() - dt.timedelta(days=60)


def _card(product):
    cards, _total = CatalogSelector().list(category_id=product.category_id)
    return next(c for c in cards if c["id"] == str(product.id))


def _old_product():
    category = p_models.Category.objects.create(id=uuid.uuid4(), is_active=True)
    product = p_models.Product.objects.create(id=uuid.uuid4(), status="published", category=category)
    variant = p_models.ProductVariant.objects.create(id=uuid.uuid4(), product=product, sku=f"SKU-{uuid.uuid4().hex[:8]}", is_default=True)
    p_models.Product.objects.filter(pk=product.pk).update(updated_at=OLD, created_at=OLD)
    p_models.ProductVariant.objects.filter(pk=variant.pk).update(updated_at=OLD)
    return product, variant


def test_untouched_product_reports_its_own_last_save():
    product, _ = _old_product()
    assert dt.datetime.fromisoformat(_card(product)["updated_at"]) == OLD


def test_a_changed_variant_moves_updated_at():
    product, variant = _old_product()
    variant.save()
    assert dt.datetime.fromisoformat(_card(product)["updated_at"]) > OLD + dt.timedelta(days=59)
