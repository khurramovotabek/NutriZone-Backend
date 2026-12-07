"""Dashboard product / variant search: the plain icontains search OR the storefront's smart search matches."""
from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.test import Client

from apps.products.infrastructure import admin as products_admin
from apps.products.infrastructure import models as orm

pytestmark = pytest.mark.django_db


def _product(name):
    p = orm.Product.objects.create(status="published")
    orm.ProductTranslation.objects.create(product=p, locale_code="uz", name=name, slug=name.lower().replace(" ", "-"))
    return p


def _client():
    user = get_user_model().objects.create(username="ss-admin", is_staff=True, is_superuser=True)
    client = Client()
    client.force_login(user)
    return client


def test_a_typo_still_finds_the_product(monkeypatch):
    creatine = _product("Zorvex Creatine Monohydrate")
    _product("Zorvex Whey Gold")
    # the smart index is mocked: this test is about the admin wiring, smart_search has its own tests
    monkeypatch.setattr(products_admin, "smart_admin_ids", lambda term, limit=300: [str(creatine.id)] if term == "kreatin" else [])
    html = _client().get("/django-admin/products/product/", {"q": "kreatin"}).content.decode()
    assert "Zorvex Creatine Monohydrate" in html and "Zorvex Whey Gold" not in html


def test_plain_search_still_works_when_the_index_finds_nothing(monkeypatch):
    _product("Zorvex Whey Gold")
    monkeypatch.setattr(products_admin, "smart_admin_ids", lambda term, limit=300: [])
    html = _client().get("/django-admin/products/product/", {"q": "Whey Gold"}).content.decode()
    assert "Zorvex Whey Gold" in html


def test_an_index_failure_never_breaks_the_page(monkeypatch):
    from apps.products.infrastructure import smart_search

    def boom(*_a, **_k):
        raise RuntimeError("index rebuilding")

    monkeypatch.setattr(smart_search, "search", boom)
    assert products_admin.smart_admin_ids("kreatin") == []
