"""
Catalog browse (infrastructure/catalog_browse.py): every storefront filter
is really applied, facets count correctly (each dimension ignores its own
filter), and every sort order works -- end to end through the API.
"""
from __future__ import annotations

import uuid
from decimal import Decimal
from unittest.mock import patch

import pytest

from apps.products.infrastructure import models as p_models
from apps.products.infrastructure.catalog_browse import size_band, size_key
from apps.products.tests.stock_helpers import put_stock

pytestmark = pytest.mark.django_db

URL = "/api/v1/products/search"


@pytest.fixture
def catalog():
    """Four real products in one fresh category, with prices, sizes, flavours and stock."""
    from apps.pricing.infrastructure import models as pricing_orm

    category = p_models.Category.objects.create(id=uuid.uuid4(), is_active=True)
    brand_a, brand_b = (p_models.Brand.objects.create(id=uuid.uuid4()) for _ in range(2))
    for brand, name in ((brand_a, "Alpha Labs"), (brand_b, "Beta Sport")):
        p_models.BrandTranslation.objects.create(id=uuid.uuid4(), brand=brand, locale_code="en", name=name, slug=f"b-{uuid.uuid4().hex[:8]}")
    vanilla, choco = (p_models.Flavour.objects.create(id=uuid.uuid4(), is_active=True, slug=f"f-{uuid.uuid4().hex[:8]}", color_hex="#ffffff") for _ in range(2))
    price_list, _ = pricing_orm.PriceListModel.objects.get_or_create(code="DEFAULT-UZS", defaults={"name": "Default", "currency": "UZS", "status": "active"})

    def product(name, brand, price, weight, stock, flavours=()):
        p = p_models.Product.objects.create(id=uuid.uuid4(), status="published", category=category, brand=brand)
        p_models.ProductTranslation.objects.create(id=uuid.uuid4(), product=p, locale_code="en", name=name, slug=f"p-{uuid.uuid4().hex[:8]}")
        v = p_models.ProductVariant.objects.create(id=uuid.uuid4(), product=p, sku=f"SKU-{uuid.uuid4().hex[:8]}", is_default=True, status="active", weight_value=weight[0], weight_unit=weight[1])
        pricing_orm.PriceListEntryModel.objects.create(price_list=price_list, product_variant_id=v.id, base_price_amount=Decimal(price))
        put_stock(v.id, stock)
        for f in flavours:
            p_models.ProductFlavour.objects.create(product=p, flavour=f)
        return p

    items = {
        "a_whey": product("Alpha Whey", brand_a, "500000", (2270, "g"), 12, [vanilla, choco]),
        "a_crea": product("Alpha Creatine", brand_a, "180000", (250, "g"), 0),
        "b_whey": product("Beta Whey", brand_b, "650000", (2270, "g"), 5, [choco]),
        "b_bcaa": product("Beta BCAA", brand_b, "220000", (400, "g"), 30, [vanilla]),
    }
    ratings = {str(items["a_whey"].id): 4.6, str(items["b_whey"].id): 3.4, str(items["b_bcaa"].id): 4.1}
    return {"category": category, "brand_a": brand_a, "brand_b": brand_b, "vanilla": vanilla, "choco": choco, "ratings": ratings, **items}


def _get(client, catalog, **params):
    query = {"filter[category_id]": str(catalog["category"].id), "page_size": 50, **params}
    summaries = {pid: {"average": avg, "count": 3} for pid, avg in catalog["ratings"].items()}
    with patch("apps.products.infrastructure.selectors._bulk_rating_summary", side_effect=lambda ids: {str(i): summaries[str(i)] for i in ids if str(i) in summaries}):
        response = client.get(URL, query)
    assert response.status_code == 200, response.content
    return response.json()


def _ids(body):
    return [row["id"] for row in body["data"]]


def _id(product):
    return str(product.id)


class TestFilters:
    def test_several_brands_at_once(self, client, catalog):
        body = _get(client, catalog, **{"filter[brand_id]": f"{catalog['brand_a'].id},{catalog['brand_b'].id}"})
        assert len(_ids(body)) == 4
        body = _get(client, catalog, **{"filter[brand_id]": str(catalog["brand_b"].id)})
        assert set(_ids(body)) == {_id(catalog["b_whey"]), _id(catalog["b_bcaa"])}

    def test_price_range(self, client, catalog):
        body = _get(client, catalog, **{"filter[price][gte]": "200000", "filter[price][lte]": "600000"})
        assert set(_ids(body)) == {_id(catalog["a_whey"]), _id(catalog["b_bcaa"])}

    def test_minimum_rating(self, client, catalog):
        body = _get(client, catalog, **{"filter[rating][gte]": "4"})
        assert set(_ids(body)) == {_id(catalog["a_whey"]), _id(catalog["b_bcaa"])}

    def test_flavour_any_of(self, client, catalog):
        body = _get(client, catalog, **{"filter[flavor_id]": str(catalog["choco"].id)})
        assert set(_ids(body)) == {_id(catalog["a_whey"]), _id(catalog["b_whey"])}

    def test_size_any_of(self, client, catalog):
        body = _get(client, catalog, **{"filter[size]": "250g,400g"})
        assert set(_ids(body)) == {_id(catalog["a_crea"]), _id(catalog["b_bcaa"])}

    def test_size_band_takes_every_pack_size_in_its_range(self, client, catalog):
        body = _get(client, catalog, **{"filter[size]": "2-3kg"})
        assert set(_ids(body)) == {_id(catalog["a_whey"]), _id(catalog["b_whey"])}

    def test_size_bands_and_exact_sizes_combine_as_any_of(self, client, catalog):
        body = _get(client, catalog, **{"filter[size]": "2-3kg,400g"})
        assert len(_ids(body)) == 3

    def test_in_stock_only(self, client, catalog):
        body = _get(client, catalog, **{"filter[availability]": "in_stock"})
        assert _id(catalog["a_crea"]) not in _ids(body)
        assert len(_ids(body)) == 3

    def test_filters_combine_with_the_smart_query(self, client, catalog):
        body = _get(client, catalog, q="whey", **{"filter[price][lte]": "600000"})
        assert _ids(body) == [_id(catalog["a_whey"])]

    @pytest.mark.parametrize("param, value", [("filter[rating][gte]", "9"), ("filter[price][gte]", "abc"), ("filter[brand_id]", "not-a-uuid"), ("sort", "bogus")])
    def test_invalid_filter_values_are_rejected(self, client, catalog, param, value):
        response = client.get(URL, {param: value})
        assert response.status_code == 422


class TestFamilyDiscount:
    def test_a_marked_down_non_default_variant_puts_the_family_on_sale(self, client, catalog):
        """Alpha Whey's default 2,27 kg is full price, its 1 kg is marked down: the family is on sale, the card says "-X% gacha"."""
        from apps.pricing.infrastructure import models as pricing_orm

        product = catalog["a_whey"]
        variant = p_models.ProductVariant.objects.create(id=uuid.uuid4(), product=product, sku=f"SKU-{uuid.uuid4().hex[:8]}", is_default=False, status="active", weight_value=1000, weight_unit="g")
        price_list = pricing_orm.PriceListModel.objects.get(code="DEFAULT-UZS")
        pricing_orm.PriceListEntryModel.objects.create(price_list=price_list, product_variant_id=variant.id, base_price_amount=Decimal("270000"), compare_at_price_amount=Decimal("300000"))
        put_stock(variant.id, 4)

        body = _get(client, catalog, **{"filter[on_sale]": "1"})
        assert _ids(body) == [_id(product)]
        card = body["data"][0]
        assert card["discount_percent"] is None  # the default variant itself is full price
        assert card["max_discount_percent"] == 10
        assert card["price_from"] == "270000.00"


    def test_deepest_discount_first_but_out_of_stock_deals_last(self, client, catalog):
        """-discount: the -40% creatine has no stock, so the buyable -10% whey comes first."""
        from apps.pricing.infrastructure import models as pricing_orm

        for key, old in (("a_whey", "555556"), ("a_crea", "300000")):  # -10% (stock 12) / -40% (stock 0)
            entry = pricing_orm.PriceListEntryModel.objects.get(product_variant_id=catalog[key].variants.get().id)
            entry.compare_at_price_amount = Decimal(old)
            entry.save()

        body = _get(client, catalog, **{"filter[on_sale]": "1", "sort": "-discount"})
        assert _ids(body) == [_id(catalog["a_whey"]), _id(catalog["a_crea"])]


class TestFacets:
    def test_each_dimension_counts_without_its_own_filter(self, client, catalog):
        body = _get(client, catalog, **{"filter[brand_id]": str(catalog["brand_a"].id)})
        facets = body["meta"]["facets"]
        # brand counts ignore the brand filter itself...
        assert {b["name"]: b["count"] for b in facets["brand"]} == {"Alpha Labs": 2, "Beta Sport": 2}
        # ...while every other dimension respects it (only Alpha's two products)
        assert {s["id"]: s["count"] for s in facets["size"]} == {"250g": 1, "2270g": 1}
        assert facets["price_range"] == {"min": "180000.00", "max": "500000.00"}
        assert facets["in_stock_count"] == 1

    def test_flavour_rating_and_size_facets(self, client, catalog):
        facets = _get(client, catalog)["meta"]["facets"]
        assert {f["id"]: f["count"] for f in facets["flavour"]} == {str(catalog["vanilla"].id): 2, str(catalog["choco"].id): 2}
        assert {r["min"]: r["count"] for r in facets["rating"]} == {4: 2, 3: 3, 2: 3, 1: 3}
        assert [s["id"] for s in facets["size"]] == ["250g", "400g", "2270g"]  # sorted by real weight
        # the bands a shopper sees, in their fixed order, counting products
        assert [(b["id"], b["kind"], b["count"]) for b in facets["size_band"]] == [("upto-300g", "mass", 1), ("300g-1kg", "mass", 1), ("2-3kg", "mass", 2)]


class TestSorting:
    # a_crea (the cheapest, first by name) is sold out: whatever the sort, in-stock products come first
    @pytest.mark.parametrize("sort, order", [
        ("price", ["b_bcaa", "a_whey", "b_whey", "a_crea"]), ("-price", ["b_whey", "a_whey", "b_bcaa", "a_crea"]),
        ("-rating", ["a_whey", "b_bcaa", "b_whey", "a_crea"]), ("name", ["a_whey", "b_bcaa", "b_whey", "a_crea"]),
    ])
    def test_sort_orders(self, client, catalog, sort, order):
        assert _ids(_get(client, catalog, sort=sort)) == [_id(catalog[k]) for k in order]


@pytest.mark.parametrize("value, unit, expected", [(250, "g", "250g"), (Decimal("2.270"), "kg", "2.27kg"), (Decimal("1.0"), "kg", "1kg"), (None, "g", None)])
def test_size_key(value, unit, expected):
    assert size_key(value, unit) == expected


@pytest.mark.parametrize("key, band", [("250g", "upto-300g"), ("2270g", "2-3kg"), ("2.27kg", "2-3kg"), ("5lb", "2-3kg"), ("60capsule", "upto-60pcs"), ("120tablet", "61-120pcs"), ("500ml", "250ml-1l"), ("1l", "1l-plus"), ("12x", None), (None, None)])
def test_size_band(key, band):
    assert size_band(key) == band


class TestCandidatesStaleWhileRevalidate:
    """An expired catalogue copy is served at once and rebuilt in the background -- no visitor waits for the rebuild."""

    def test_expired_copy_is_served_and_refreshed_in_background(self, settings, monkeypatch):
        import threading
        import time

        from apps.products.infrastructure import catalog_browse

        settings.CATALOG_CANDIDATES_TTL = 30
        built = threading.Event()
        calls = []

        def fake_build(product_ids, locale):
            calls.append(locale)
            built.set()
            return {"new": "fresh"}

        monkeypatch.setattr(catalog_browse, "_build_candidates", fake_build)
        monkeypatch.setitem(catalog_browse._CANDIDATES, "xx", (time.monotonic() - 1, {"old": "stale"}))
        from django.core.cache import cache

        cache.delete(catalog_browse._SHARED_KEY.format(locale="xx"))
        try:
            served = catalog_browse._load_candidates(None, "xx")
            assert served == {"old": "stale"}  # no waiting for the rebuild
            assert built.wait(5)
            for _ in range(50):  # the thread stores the copy right after building it
                if catalog_browse._CANDIDATES["xx"][1] == {"new": "fresh"}:
                    break
                time.sleep(0.02)
            assert catalog_browse._load_candidates(None, "xx") == {"new": "fresh"}
            assert calls == ["xx"]
        finally:
            catalog_browse._CANDIDATES.pop("xx", None)

    def test_missing_or_very_old_copy_is_built_synchronously(self, settings, monkeypatch):
        import time

        from apps.products.infrastructure import catalog_browse

        settings.CATALOG_CANDIDATES_TTL = 30
        monkeypatch.setattr(catalog_browse, "_build_candidates", lambda ids, locale: {"p": "built"})
        monkeypatch.setitem(catalog_browse._CANDIDATES, "yy", (time.monotonic() - 30 * catalog_browse._STALE_FACTOR - 5, {"p": "ancient"}))
        from django.core.cache import cache

        cache.delete(catalog_browse._SHARED_KEY.format(locale="yy"))
        try:
            assert catalog_browse._load_candidates(None, "yy") == {"p": "built"}
        finally:
            catalog_browse._CANDIDATES.pop("yy", None)


class TestCandidatesSharedAcrossProcesses:
    """A process without its own copy takes the one another process put in Redis instead of rebuilding (~3 s on prod)."""

    def test_copy_from_redis_is_adopted_without_building(self, settings, monkeypatch):
        import time

        from django.core.cache import cache

        from apps.products.infrastructure import catalog_browse

        settings.CATALOG_CANDIDATES_TTL = 30
        monkeypatch.setattr(catalog_browse, "_build_candidates", lambda ids, locale: (_ for _ in ()).throw(AssertionError("must not build")))
        key = catalog_browse._SHARED_KEY.format(locale="zz")
        cache.set(key, (time.time() - 5, {"p": "shared"}), 600)
        catalog_browse._CANDIDATES.pop("zz", None)
        try:
            assert catalog_browse._load_candidates(None, "zz") == {"p": "shared"}
            expires = catalog_browse._CANDIDATES["zz"][0]
            assert 20 < expires - time.monotonic() <= 25  # keeps the builder's expiry, not a fresh 30 s
        finally:
            catalog_browse._CANDIDATES.pop("zz", None)
            cache.delete(key)

    def test_a_built_copy_is_published_for_the_other_processes(self, settings, monkeypatch):
        from django.core.cache import cache

        from apps.products.infrastructure import catalog_browse

        settings.CATALOG_CANDIDATES_TTL = 30
        monkeypatch.setattr(catalog_browse, "_build_candidates", lambda ids, locale: {"p": "built"})
        key = catalog_browse._SHARED_KEY.format(locale="ww")
        cache.delete(key)
        catalog_browse._CANDIDATES.pop("ww", None)
        try:
            assert catalog_browse._load_candidates(None, "ww") == {"p": "built"}
            assert cache.get(key)[1] == {"p": "built"}
        finally:
            catalog_browse._CANDIDATES.pop("ww", None)
            cache.delete(key)

    def test_real_build_with_trimmed_columns_matches_products(self, settings):
        """The .only() column list still carries everything a candidate needs (names, sizes, goals, offers)."""
        from apps.products.infrastructure import catalog_browse

        built = catalog_browse._build_candidates(None, "uz")
        for c in built.values():
            assert c.offers  # every candidate has at least one offer
            assert isinstance(c.name, str)


class TestDescriptionFallback:
    def _run(self, client, catalog, outcome):
        with patch("apps.products.infrastructure.smart_search.search", return_value=outcome), \
             patch("apps.products.infrastructure.catalog_browse._description_matches", return_value=[catalog["b_bcaa"].id]) as desc:
            body = _get(client, catalog, q="whey")
        return _ids(body), desc

    def test_few_name_matches_borrow_description_matches(self, client, catalog):
        from apps.products.infrastructure.smart_search import SearchOutcome

        ids, desc = self._run(client, catalog, SearchOutcome([str(catalog["a_whey"].id)], None))
        assert desc.called and _id(catalog["b_bcaa"]) in ids

    def test_query_naming_a_shelf_keeps_only_that_shelf(self, client, catalog):
        """"shaker" -> the shaker shelf; creatine chews whose description says "shake" stay out."""
        from apps.products.infrastructure.smart_search import SearchOutcome

        pid = str(catalog["a_whey"].id)
        ids, desc = self._run(client, catalog, SearchOutcome([pid], None, {pid: 1.0}, "Shakerlar", frozenset({pid})))
        assert not desc.called and ids == [pid]
