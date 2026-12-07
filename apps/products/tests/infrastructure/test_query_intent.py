"""Order / filter words inside a search query (infrastructure/query_intent.py)."""
from __future__ import annotations

import pytest

from apps.products.infrastructure.query_intent import parse


@pytest.mark.parametrize("raw, query, sort, filters", [
    ("arzon kreatin", "kreatin", "price", {}),
    ("eng arzon protein", "protein", "price", {}),
    ("qimmat protein", "protein", "-price", {}),
    ("chegirmadagi protein", "protein", None, {"on_sale": True}),
    ("скидки", "", None, {"on_sale": True}),
    ("дешевый протеин до 400 тысяч", "protein", "price", {"price": {"lte": "400000"}}),
    ("500 minggacha gainer", "gainer", None, {"price": {"lte": "500000"}}),
    ("500 000 so'mgacha protein", "protein", None, {"price": {"lte": "500000"}}),
    ("300 mingdan arzon kreatin", "kreatin", None, {"price": {"lte": "300000"}}),
    ("1 mln dan qimmat", "", None, {"price": {"gte": "1000000"}}),
    ("yangi vitaminlar", "vitaminlar", "-created_at", {}),
    ("mavjud kreatin", "kreatin", None, {"in_stock": True}),
])
def test_intent_words_leave_the_query(raw, query, sort, filters):
    intent = parse(raw)
    assert (intent.query, intent.sort, intent.filters) == (query, sort, filters)


@pytest.mark.parametrize("raw", ["vitamin d3 5000 iu", "omega 3 1000 mg", "kreatin 5 g", "hitech creatine", "on whey", "Optimum Nutrition Gold Standard"])
def test_product_words_and_sizes_are_left_alone(raw):
    intent = parse(raw)
    assert intent.query == raw and intent.sort is None and intent.filters == {} and intent.understood == []


@pytest.mark.parametrize("raw, query, size", [
    ("whey 2270 g", "whey", "mass:2270"),
    ("5 lbs protein", "protein", "mass:2268"),
    ("2kg protein", "protein", "mass:2000"),
    ("Gold Standard 2.27 kg", "gold standard", "mass:2270"),
    ("протеин 908 г", "protein", "mass:908"),
    ("omega 120 kapsula", "omega", "count:120"),
])
def test_pack_size_becomes_a_filter(raw, query, size):
    intent = parse(raw)
    assert (intent.query, intent.filters.get("size_near")) == (query, size)
    assert f"size:{size}" in intent.understood


def test_size_and_price_together():
    intent = parse("arzon 2 kg protein")
    assert intent.query == "protein" and intent.sort == "price" and intent.filters["size_near"] == "mass:2000"
