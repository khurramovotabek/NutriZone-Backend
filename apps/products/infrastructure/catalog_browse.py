"""
Catalog browse: smart search + filters + facets + sorting, in one place.

Backs `GET /products/search` for the storefront catalog, with or without
a query. Every filter the API accepts is actually applied here (before
this, the parser validated price/flavour/availability but the selector
silently ignored everything except brand and category):

    category_id          one category (and its direct sub-categories)
    brand_ids            any of several brands
    price {gte, lte}     some variant priced in the range
    rating_gte           minimum average rating (1..5)
    flavour_ids          any of several flavours
    sizes                any of several variant sizes ("250g", "2.27kg")

Size, flavour and price are judged on the product's variants together (a family is one variant per size x
flavour): "350 g + Chocolate + up to 300 000" matches only when ONE variant is all three. Their facet counts follow
the same rule, so picking a flavour narrows the sizes and the price range to what exists in that flavour.
    goals                any of several training goals (goals.py)
    in_stock             only products with units in any store

Facets follow the usual faceted-search rule: each dimension's counts are
computed with every *other* active filter applied but not its own, so
picking one brand still shows how many products the other brands have.

Candidate attributes are resolved in bulk for the whole candidate set
(a fixed number of queries), then filtered/counted in Python -- right
for a catalog of thousands of products, and it keeps every rule
explicit. Only the requested page is turned into full product cards.
"""
from __future__ import annotations

import copy
import threading
import time
import uuid
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from apps.products.domain.enums import ProductStatus
from apps.products.infrastructure import models as orm

SORTS = {"relevance", "-created_at", "created_at", "price", "-price", "-rating", "-popularity", "name", "-name", "-discount", "-sale_since"}


@dataclass(frozen=True)
class Offer:
    """One purchasable variant as the filters see it."""
    size: str | None
    flavours: frozenset
    price: Decimal | None


class OfferTest:
    """A filter judged per variant (size / flavour / price) -- see _passes."""

    def __init__(self, test):
        self.test = test


@dataclass
class Candidate:
    id: uuid.UUID
    category_id: uuid.UUID | None
    brand_id: uuid.UUID | None
    created_at: object
    name: str = ""
    price: Decimal | None = None
    discount: int = 0  # whole-number % off the old price (0 = not marked down)
    rating: float | None = None
    rating_count: int = 0
    flavour_ids: set = field(default_factory=set)
    sizes: set = field(default_factory=set)
    goals: set = field(default_factory=set)
    stock: int = 0
    popularity: int = 0
    rank: int = 0  # position in the smart-search ranking (query only)
    offers: list = field(default_factory=list)
    price_from: Decimal | None = None  # lowest variant price -- the "from" price the card shows, used for sorting
    sale_since: object = None  # when the current markdown was set (latest change of a discounted price entry) -- "newest deals"


def size_key(value, unit) -> str | None:
    """Canonical size id, e.g. (250, "g") -> "250g", (2.27, "kg") -> "2.27kg"."""
    if value in (None, "") or not unit:
        return None
    return f"{format(Decimal(str(value)).normalize(), 'f')}{unit}"


# Size bands -- what a shopper picks instead of 200 exact pack sizes (2.27 kg, 2270 g, 2268 g...): (id, kind, from, to)
# in grams / millilitres / pieces, from inclusive, to exclusive. filter[size] accepts these ids next to exact keys.
SIZE_BANDS = (
    ("upto-300g", "mass", 0, 300), ("300g-1kg", "mass", 300, 1000), ("1-2kg", "mass", 1000, 2000), ("2-3kg", "mass", 2000, 3000), ("3kg-plus", "mass", 3000, float("inf")),
    ("upto-60pcs", "count", 0, 61), ("61-120pcs", "count", 61, 121), ("121-200pcs", "count", 121, 201), ("200pcs-plus", "count", 201, float("inf")),
    ("upto-250ml", "volume", 0, 251), ("250ml-1l", "volume", 251, 1000), ("1l-plus", "volume", 1000, float("inf")),
)
_BAND_IDS = {b[0] for b in SIZE_BANDS}
_KIND_UNITS = {"mass": {"mg": 0.001, "g": 1, "kg": 1000, "lb": 453.592, "oz": 28.3495}, "volume": {"ml": 1, "l": 1000},
               "count": {"tablet": 1, "capsule": 1, "gummy": 1, "chewable": 1, "softgel": 1}}


def size_band(key: str | None) -> str | None:
    """The band id a size key falls in ("2270g" -> "2-3kg", "120capsule" -> "61-120pcs"); None for an unknown unit."""
    if not key:
        return None
    for kind, units in _KIND_UNITS.items():
        for unit in sorted(units, key=len, reverse=True):
            if key.endswith(unit):
                try:
                    amount = float(key[: -len(unit)]) * units[unit]
                except ValueError:
                    return None
                return next((band for band, k, lo, hi in SIZE_BANDS if k == kind and lo <= amount < hi), None)
    return None


def _grams(key: str) -> float:
    """Sort key for sizes: mass units in grams, anything else after them."""
    units = {"mg": 0.001, "g": 1, "kg": 1000, "lb": 453.592, "oz": 28.3495}
    for unit in sorted(units, key=len, reverse=True):
        if key.endswith(unit):
            try:
                return float(key[: -len(unit)]) * units[unit]
            except ValueError:
                break
    return float("inf")


def _parse_decimal(raw) -> Decimal | None:
    if raw in (None, ""):
        return None
    try:
        return Decimal(str(raw))
    except (InvalidOperation, ValueError):
        return None


_CANDIDATES: dict = {}  # locale -> (expires_at, {product_id: Candidate}) -- this process's copy of the whole catalogue
_CANDIDATES_LOCK = threading.Lock()
_REFRESHING: set = set()  # locales whose copy a background thread is rebuilding right now
_STALE_FACTOR = 20  # an expired copy is still served (while refreshing) for up to 20 x TTL (10 min at the 30 s default)


_SHARED_KEY = "catalog:candidates:v1:{locale}"  # (built_at wall clock, {product_id: Candidate}) -- shared by every process
_SHARED_LOCK = "catalog:candidates:v1:{locale}:building"


def _shared_get(locale: str, ttl: int):
    """The copy another process built (pickled in Redis, ~0.5 MB / 0.1 s to load) -- None when missing or too old."""
    from django.core.cache import cache

    try:
        hit = cache.get(_SHARED_KEY.format(locale=locale))
    except Exception:  # Redis down: every process just builds its own copy, as before
        return None
    if not hit or time.time() - hit[0] > ttl * _STALE_FACTOR:
        return None
    return hit


def _shared_set(locale: str, ttl: int, built: dict) -> None:
    from django.core.cache import cache

    try:
        cache.set(_SHARED_KEY.format(locale=locale), (time.time(), built), timeout=ttl * _STALE_FACTOR)
    except Exception:  # noqa: BLE001 - sharing is an optimisation only
        pass


def _adopt(locale: str, ttl: int, hit) -> tuple:
    """A shared copy becomes this process's copy; it expires when it would have for the process that built it."""
    entry = (time.monotonic() + ttl - (time.time() - hit[0]), hit[1])
    _CANDIDATES[locale] = entry
    return entry


def _build_and_share(locale: str, ttl: int) -> tuple:
    built = _build_candidates(None, locale)
    _shared_set(locale, ttl, built)
    entry = (time.monotonic() + ttl, built)
    _CANDIDATES[locale] = entry
    return entry


def _refresh_in_background(locale: str, ttl: int) -> None:
    with _CANDIDATES_LOCK:
        if locale in _REFRESHING:
            return
        _REFRESHING.add(locale)

    def run():
        from django.core.cache import cache
        from django.db import close_old_connections, connection

        try:
            close_old_connections()
            hit = _shared_get(locale, ttl)
            if hit and time.time() - hit[0] < ttl:  # another process already rebuilt it
                _adopt(locale, ttl, hit)
                return
            try:
                mine = cache.add(_SHARED_LOCK.format(locale=locale), 1, timeout=60)
            except Exception:  # noqa: BLE001
                mine = True
            if not mine:  # another process is rebuilding right now -- keep serving the old copy, adopt theirs next time
                return
            try:
                _build_and_share(locale, ttl)
            finally:
                try:
                    cache.delete(_SHARED_LOCK.format(locale=locale))
                except Exception:  # noqa: BLE001
                    pass
        except Exception:  # a failed refresh keeps serving the old copy; the next expired request tries again
            import logging

            logging.getLogger(__name__).exception("catalogue candidates refresh failed (%s)", locale)
        finally:
            _REFRESHING.discard(locale)
            connection.close()  # this thread's own DB connection

    threading.Thread(target=run, name=f"candidates-refresh-{locale}", daemon=True).start()


def _load_candidates(product_ids: list | None, locale: str) -> dict:
    """
    The candidates for one browse: every published product (or `product_ids`), as copies -- browse() writes `rank`.
    Loading the whole catalogue took ~0.5 s and every catalogue page, search and advisor answer did it, several
    times per advisor answer; it is now built at most once per CATALOG_CANDIDATES_TTL seconds (0 = never cached, as
    in tests) and shared through Redis: 2 replicas x 4 workers x 3 languages used to rebuild 24 copies (~3 s each)
    after every deploy and every expiry. Prices, stock and popularity may lag by that long -- pages are cached too.
    """
    from django.conf import settings

    ttl = getattr(settings, "CATALOG_CANDIDATES_TTL", 30)
    if not ttl:
        return _build_candidates(product_ids, locale)
    now = time.monotonic()
    cached = _CANDIDATES.get(locale)
    # Stale-while-revalidate: with a few workers and modest traffic the 30 s copy had nearly always expired, so almost
    # every uncached search/catalogue request paid the full rebuild (measured 3-5 s on prod, 2026-11-11). An expired
    # copy is now served at once while one background thread rebuilds it; only a missing or very old copy blocks --
    # and then another process's copy from Redis is taken first.
    if cached is None or cached[0] + ttl * _STALE_FACTOR < now:
        with _CANDIDATES_LOCK:
            cached = _CANDIDATES.get(locale)
            if cached is None or cached[0] + ttl * _STALE_FACTOR < now:
                hit = _shared_get(locale, ttl)
                cached = _adopt(locale, ttl, hit) if hit else _build_and_share(locale, ttl)
    if cached[0] < now:
        _refresh_in_background(locale, ttl)
    base = cached[1]
    keys = base.keys() if product_ids is None else (pid for pid in product_ids if pid in base)
    return {pid: copy.copy(base[pid]) for pid in keys}


def warm_candidates(locales=("uz", "ru", "en")) -> None:
    """Load this process's copies in a background thread at start-up (from Redis when another process has one), so
    the first visitors after a deploy don't wait for the build; a request arriving meanwhile waits on the same lock
    instead of building a second copy."""
    from django.conf import settings

    if not getattr(settings, "CATALOG_CANDIDATES_TTL", 30):
        return

    def run():
        from django.db import close_old_connections, connection

        try:
            close_old_connections()
            for locale in locales:
                _load_candidates([], locale)
        except Exception:  # noqa: BLE001 - warming is best-effort; a request builds what is missing
            import logging

            logging.getLogger(__name__).exception("catalogue candidates warm-up failed")
        finally:
            connection.close()

    threading.Thread(target=run, name="candidates-warm", daemon=True).start()


def _build_candidates(product_ids: list | None, locale: str) -> dict:
    """All attributes needed to filter, count and sort -- bulk, for every candidate."""
    from apps.products.infrastructure.selectors import _bulk_default_variant_prices, _bulk_rating_summary
    from apps.products.infrastructure.smart_search import _units_sold_by_product

    qs = orm.Product.objects.filter(status=ProductStatus.PUBLISHED.value)
    if product_ids is not None:
        qs = qs.filter(id__in=product_ids)
    # Only the columns a candidate needs: the product row carries nine big text fields and each translation its
    # description + search_vector -- loading them made this query ~1.9 s of the ~3 s build on prod (1 210 products).
    from django.db.models import Prefetch

    qs = qs.only("id", "category_id", "brand_id", "created_at", "goals", "status")
    products = list(qs.prefetch_related(
        Prefetch("variants", queryset=orm.ProductVariant.objects.only("id", "product_id", "status", "weight_value", "weight_unit", "flavour_id", "is_default")),
        Prefetch("translations", queryset=orm.ProductTranslation.objects.only("id", "product_id", "locale_code", "name")),
    ))
    by_id = {p.id: _candidate(p, locale) for p in products}

    from apps.products.infrastructure.selectors import _discount_fields

    for product_id, price in _bulk_default_variant_prices(products).items():
        by_id[product_id].price = Decimal(price["amount"])
        by_id[product_id].discount = _discount_fields(price)["discount_percent"] or 0
    for product_id, summary in _bulk_rating_summary(list(by_id)).items():
        candidate = by_id.get(uuid.UUID(str(product_id)))
        if candidate is not None:
            candidate.rating, candidate.rating_count = summary.get("average"), summary.get("count") or 0
    for product_id, flavour_id in orm.ProductFlavour.objects.filter(product_id__in=by_id).values_list("product_id", "flavour_id"):
        by_id[product_id].flavour_ids.add(flavour_id)
    _attach_offers(by_id, products)
    _attach_sale_since(by_id, products)
    for product_id, units in _units_sold_by_product().items():
        candidate = by_id.get(uuid.UUID(product_id))
        if candidate is not None:
            candidate.popularity = units
    _attach_stock(by_id)
    return by_id


def _attach_sale_since(by_id: dict, products: list) -> None:
    """For marked-down products: the last time one of their discounted price entries changed (≈ when the deal started)."""
    from django.db.models import F, Max

    from apps.pricing.infrastructure.models import PriceListEntryModel

    variant_product = {v.id: p.id for p in products if by_id[p.id].discount > 0 for v in p.variants.all()}
    if not variant_product:
        return
    rows = (PriceListEntryModel.objects.filter(product_variant_id__in=list(variant_product), compare_at_price_amount__gt=F("base_price_amount"))
            .values("product_variant_id").annotate(at=Max("updated_at")))
    for row in rows:
        candidate = by_id[variant_product[row["product_variant_id"]]]
        if candidate.sale_since is None or row["at"] > candidate.sale_since:
            candidate.sale_since = row["at"]


def _attach_offers(by_id: dict, products: list) -> None:
    """Every active variant as (size, flavour, price); one price query for the whole catalog."""
    from apps.products.infrastructure.selectors import bulk_variant_prices

    active = [v for p in products for v in p.variants.all() if v.status == "active"]
    prices = bulk_variant_prices([v.id for v in active])
    from apps.products.infrastructure.selectors import _discount_fields

    for v in active:
        c = by_id[v.product_id]
        price = prices.get(v.id)
        # a family counts as "on sale" when ANY of its sizes/flavours is marked down, not only the default variant --
        # otherwise a discounted 2 kg or a discounted flavour never reached the Aksiyalar page or the -discount sort
        variant_discount = (_discount_fields(price)["discount_percent"] or 0) if price else 0
        if variant_discount > c.discount:
            c.discount = variant_discount
        # a variant without its own flavour carries the product's flavour tags (one-flavour-per-product data)
        flavours = frozenset({v.flavour_id}) if v.flavour_id else frozenset(c.flavour_ids)
        c.offers.append(Offer(size=size_key(v.weight_value, v.weight_unit), flavours=flavours, price=Decimal(price["amount"]) if price else None))
    for c in by_id.values():
        if not c.offers:  # no active variant: the product-level facts still count
            c.offers.append(Offer(size=None, flavours=frozenset(c.flavour_ids), price=c.price))
        priced = [o.price for o in c.offers if o.price is not None]
        c.price_from = min(priced) if priced else c.price


def _candidate(product, locale: str) -> Candidate:
    translations = list(product.translations.all())
    name = next((t.name for t in translations if t.locale_code == locale and t.name), None) or next((t.name for t in translations if t.name), "")
    sizes = {key for v in product.variants.all() if v.status == "active" and (key := size_key(v.weight_value, v.weight_unit))}
    return Candidate(id=product.id, category_id=product.category_id, brand_id=product.brand_id, created_at=product.created_at, name=name, sizes=sizes,
                     goals=set(product.goals or []))


def _attach_stock(by_id: dict) -> None:
    from apps.stores.infrastructure.availability import sellable

    product_by_variant = dict(orm.ProductVariant.objects.filter(product_id__in=by_id).values_list("id", "product_id"))
    for variant_id, units in sellable(list(product_by_variant)).items():
        by_id[product_by_variant[variant_id]].stock += units


def category_scope(category_id) -> set:
    """The category and every category below it (section → product type) -- a parent shows all its products."""
    if not category_id:
        return set()
    ids = {uuid.UUID(str(category_id))}
    frontier = set(ids)
    while frontier:  # the tree is 3 levels deep; one query per level
        frontier = set(orm.Category.objects.filter(parent_id__in=frontier, is_deleted=False).values_list("id", flat=True)) - ids
        ids |= frontier
    return ids


_category_scope = category_scope


def _predicates(filters: dict) -> dict:
    """{dimension: predicate(candidate) -> bool} for every active filter."""
    preds = {}
    scope = category_scope(filters.get("category_id"))
    if scope:
        preds["category"] = lambda c: c.category_id in scope
    brand_ids = {uuid.UUID(str(b)) for b in filters.get("brand_ids") or []}
    if brand_ids:
        preds["brand"] = lambda c: c.brand_id in brand_ids
    price = filters.get("price") or {}
    lo, hi = _parse_decimal(price.get("gte")), _parse_decimal(price.get("lte"))
    if lo is not None or hi is not None:
        preds["price"] = OfferTest(lambda o: o.price is not None and (lo is None or o.price >= lo) and (hi is None or o.price <= hi))
    rating = _parse_decimal(filters.get("rating_gte"))
    if rating is not None:
        preds["rating"] = lambda c: c.rating is not None and Decimal(str(c.rating)) >= rating
    flavour_ids = {uuid.UUID(str(f)) for f in filters.get("flavour_ids") or []}
    if flavour_ids:
        preds["flavour"] = OfferTest(lambda o: bool(o.flavours & flavour_ids))
    sizes = set(filters.get("sizes") or [])
    if sizes:
        bands = sizes & _BAND_IDS
        preds["size"] = OfferTest(lambda o: o.size in sizes or (bool(bands) and size_band(o.size) in bands))
    near = filters.get("size_near")
    if near:
        preds["size"] = OfferTest(_size_near_test(near))
    goals = set(filters.get("goals") or [])
    if goals:
        preds["goal"] = lambda c: bool(c.goals & goals)
    if filters.get("in_stock"):
        preds["availability"] = lambda c: c.stock > 0
    if filters.get("on_sale"):
        preds["sale"] = lambda c: c.discount > 0
    return preds


def _size_near_test(code: str):
    """"mass:2268" -> a pack within 6 % of 2268 g (5 lb = 2.27 kg = 2268 g = 2270 g); "count:120" -> exactly 120 pieces."""
    kind, _, raw = str(code).partition(":")
    try:
        target = float(raw)
    except ValueError:
        return lambda o: True
    if kind == "mass":
        return lambda o: bool(o.size) and _grams(o.size) != float("inf") and abs(_grams(o.size) - target) <= target * 0.06
    count_units = _KIND_UNITS["count"]

    def test(o):
        for unit in count_units:
            if o.size and o.size.endswith(unit):
                try:
                    return float(o.size[: -len(unit)]) == target
                except ValueError:
                    return False
        return False

    return test


def _offer_tests(preds: dict, skip: str | None = None) -> list:
    return [pred.test for dim, pred in preds.items() if dim != skip and isinstance(pred, OfferTest)]


def _matching_offers(candidate, preds: dict, skip: str | None = None) -> list:
    tests = _offer_tests(preds, skip)
    return [o for o in candidate.offers if all(t(o) for t in tests)]


def _passes(candidate, preds: dict, skip: str | None = None) -> bool:
    """Product-level filters on the product; size / flavour / price on one and the same variant."""
    for dim, pred in preds.items():
        if dim != skip and not isinstance(pred, OfferTest) and not pred(candidate):
            return False
    return not _offer_tests(preds, skip) or bool(_matching_offers(candidate, preds, skip))


def _sort(rows: list, sort: str) -> list:
    if sort == "relevance":
        return sorted(rows, key=lambda c: c.rank)
    if sort in ("price", "-price"):
        priced = sorted((c for c in rows if c.price_from is not None), key=lambda c: c.price_from, reverse=sort == "-price")
        return priced + [c for c in rows if c.price_from is None]  # unpriced always last
    if sort == "-rating":
        return sorted(rows, key=lambda c: (c.rating or 0, c.rating_count), reverse=True)
    if sort == "-discount":  # deepest deals first; a deal nobody can buy right now (no stock) goes after the buyable ones
        return sorted(rows, key=lambda c: (c.stock > 0, c.discount, c.created_at), reverse=True)
    if sort == "-sale_since":  # newest deals first; products without a markdown last
        return sorted(rows, key=lambda c: (c.discount > 0, c.sale_since or c.created_at, c.discount), reverse=True)
    if sort == "-popularity":
        return sorted(rows, key=lambda c: (c.popularity, c.stock > 0), reverse=True)
    if sort in ("name", "-name"):
        return sorted(rows, key=lambda c: c.name.lower(), reverse=sort == "-name")
    return sorted(rows, key=lambda c: c.created_at, reverse=sort != "created_at")


def _facets(candidates: list, preds: dict, locale: str) -> dict:
    from apps.products.infrastructure.goals import GOALS
    from apps.products.infrastructure.goals import label as goal_label
    from apps.products.infrastructure.selectors import _flavour_summary

    def pool(dim):
        return [c for c in candidates if _passes(c, preds, skip=dim)]

    brand_counts: dict = {}
    for c in pool("brand"):
        if c.brand_id:
            brand_counts[c.brand_id] = brand_counts.get(c.brand_id, 0) + 1
    category_counts: dict = {}
    for c in pool("category"):
        if c.category_id:
            category_counts[c.category_id] = category_counts.get(c.category_id, 0) + 1
    # variant dimensions: an option counts when a variant has it AND fits the other variant filters
    flavour_counts: dict = {}
    for c in pool("flavour"):
        for f in {f for o in _matching_offers(c, preds, skip="flavour") for f in o.flavours}:
            flavour_counts[f] = flavour_counts.get(f, 0) + 1
    size_counts: dict = {}
    band_counts: dict = {}
    for c in pool("size"):
        offered = {o.size for o in _matching_offers(c, preds, skip="size") if o.size}
        for s in offered:
            size_counts[s] = size_counts.get(s, 0) + 1
        for band in {size_band(s) for s in offered} - {None}:
            band_counts[band] = band_counts.get(band, 0) + 1
    goal_counts: dict = {}
    for c in pool("goal"):
        for g in c.goals:
            goal_counts[g] = goal_counts.get(g, 0) + 1
    rating_pool = pool("rating")
    price_pool = [o.price for c in pool("price") for o in _matching_offers(c, preds, skip="price") if o.price is not None]

    brands = orm.Brand.objects.filter(id__in=brand_counts).prefetch_related("translations")
    categories = orm.Category.objects.filter(id__in=category_counts).prefetch_related("translations")
    flavours = orm.Flavour.objects.filter(id__in=flavour_counts, is_active=True).prefetch_related("translations").order_by("sort_order")
    return {
        "brand": sorted(({"id": str(b.id), "name": _brand_name(b), "count": brand_counts[b.id]} for b in brands), key=lambda x: (-x["count"], x["name"])),
        "category": sorted(({"id": str(c.id), "name": _category_name(c, locale), "count": category_counts[c.id]} for c in categories), key=lambda x: (-x["count"], x["name"])),
        "flavour": [{**_flavour_summary(f, locale), "count": flavour_counts[f.id]} for f in flavours],
        "size": [{"id": s, "count": n} for s, n in sorted(size_counts.items(), key=lambda kv: (_grams(kv[0]), kv[0]))],
        "size_band": [{"id": band, "kind": kind, "count": band_counts[band]} for band, kind, _lo, _hi in SIZE_BANDS if band_counts.get(band)],
        "goal": [{"id": code, "name": goal_label(code, locale), "count": goal_counts[code]} for code in GOALS if goal_counts.get(code)],
        "rating": [{"min": stars, "count": sum(1 for c in rating_pool if (c.rating or 0) >= stars)} for stars in (4, 3, 2, 1)],
        "price_range": {"min": str(min(price_pool)) if price_pool else None, "max": str(max(price_pool)) if price_pool else None},
        "in_stock_count": sum(1 for c in pool("availability") if c.stock > 0),
        "on_sale_count": sum(1 for c in pool("sale") if c.discount > 0),
    }


def _brand_name(brand) -> str:
    """The default-locale brand name from the prefetched translations (selectors._translated_name queries per brand)."""
    from apps.products.infrastructure.selectors import _DEFAULT_LOCALE

    return next((t.name for t in brand.translations.all() if t.locale_code == _DEFAULT_LOCALE), "")


def _category_name(category, locale: str) -> str:
    translations = list(category.translations.all())
    t = next((x for x in translations if x.locale_code == locale), None) or next((x for x in translations if x.locale_code == "uz"), None) or (translations[0] if translations else None)
    return t.name if t else str(category.id)[:8]


def browse(query: str | None, filters: dict, sort: str, page: int, page_size: int, locale: str, with_facets: bool = True) -> dict:
    """{"ordered_ids": page ids in order, "total_count", "facets", "suggestion"} -- the caller renders the page's cards.
    `with_facets=False` (assistant, Telegram bot: no filter panel) skips the facet counts, 0.2-0.5 s per call on prod."""
    suggestion = None
    ranked_ids = None
    outcome = None
    understood: list[str] = []
    if query:
        # "arzon kreatin", "chegirmadagi protein", "500 minggacha gainer": the order / filter words leave the query
        from apps.products.infrastructure import query_intent

        intent = query_intent.parse(query)
        if intent.understood:
            understood = intent.understood
            query = intent.query or None
            filters = dict(filters)
            for key, value in intent.filters.items():
                if key == "price":
                    filters["price"] = {**value, **(filters.get("price") or {})}  # a price the shopper set in the filter wins
                else:
                    filters.setdefault(key, value)
            if intent.sort and sort in ("-created_at", "relevance", "", None):
                sort = intent.sort
    if query:
        from apps.products.infrastructure import smart_search

        outcome = smart_search.search(query)
        suggestion = outcome.suggestion
        ranked_ids = [uuid.UUID(pid) for pid in outcome.product_ids]
        if len(ranked_ids) < DESCRIPTION_FALLBACK_BELOW and not (ranked_ids and outcome.kind_ids):
            # few name matches: products whose description mentions the words help; with plenty they only add noise
            # (a shaker and a multivitamin "for protein" between the proteins). A query that names a shelf ("shaker"
            # -> Shakerlar) already has its answer: descriptions only bring creatine chews that "shake" nothing.
            ranked_ids += _description_matches(query, locale, exclude=set(ranked_ids))

    by_id = _load_candidates(ranked_ids, locale)
    if ranked_ids is not None:
        for position, pid in enumerate(ranked_ids):
            if pid in by_id:
                by_id[pid].rank = position
    candidates = list(by_id.values())

    preds = _predicates(filters)
    matching = [c for c in candidates if _passes(c, preds)]
    effective_sort = sort if sort in SORTS else "-created_at"
    if query and effective_sort == "-created_at" and "sort:-created_at" not in understood:
        effective_sort = "relevance"  # a query's default order is relevance, not date
    if understood and not query and effective_sort == "-created_at" and "sort:-created_at" not in understood:
        effective_sort = "-discount" if "on_sale" in understood else "-popularity"  # "chegirmalar" alone: the deepest deals first
    if not query and effective_sort == "relevance":
        effective_sort = "-created_at"
    if outcome is not None and effective_sort != "relevance":
        ordered, kind_name = _tiered_sort(matching, effective_sort, outcome, locale)
        if kind_name:
            understood = [*understood, f"category:{kind_name}"]
    else:
        ordered = _sort(matching, effective_sort)
    # what can be bought comes first, whatever the sort: sold-out products keep their order but go to the end of the
    # list (a search still finds them -- just after everything in stock)
    ordered = [c for c in ordered if c.stock > 0] + [c for c in ordered if c.stock <= 0]
    start = (page - 1) * page_size
    return {
        "ordered_ids": [c.id for c in ordered[start : start + page_size]],
        "total_count": len(ordered),
        "facets": _facets(candidates, preds, locale) if with_facets else {},
        "suggestion": suggestion,
        "understood": understood,
    }


DESCRIPTION_FALLBACK_BELOW = 8


def _tiered_sort(matching: list, sort: str, outcome, locale: str) -> tuple[list, str | None]:
    """A query sorted by price / date / rating: the products the query is really about first, in that order, then the
    rest in the same order. "arzon protein" sorted by price alone put a shaker and a multivitamin (their descriptions
    say "protein") above every protein powder.

    Core = the shelf the query names (outcome.kind_ids: "protein" -> everything under Proteinlar) when there is one,
    otherwise the close matches (relevance within 15 % of the best); description-only matches are never core."""
    rel = {uuid.UUID(pid): r for pid, r in outcome.relevance.items()}
    kind_ids = {uuid.UUID(pid) for pid in outcome.kind_ids}
    if kind_ids and any(c.id in kind_ids for c in matching):
        core_ids = kind_ids
    else:
        best = max((rel.get(c.id, 0.0) for c in matching), default=0.0)
        core_ids = {c.id for c in matching if best and rel.get(c.id, 0.0) >= best * 0.85}
    core = [c for c in matching if c.id in core_ids]
    rest = [c for c in matching if c.id not in core_ids]
    kind_name = None
    if outcome.kind_category and core and kind_ids:
        category = orm.Category.objects.filter(id=outcome.kind_category).prefetch_related("translations").first()
        kind_name = _category_name(category, locale) if category else None
    return _sort(core, sort) + _sort(rest, sort), kind_name


def _description_matches(query: str, locale: str, exclude: set) -> list:
    """Secondary signal: Postgres FTS over the requester's own-locale name/description (the smart index covers names, not descriptions)."""
    from django.contrib.postgres.search import SearchQuery, SearchRank

    from apps.products.infrastructure.selectors import _fts_config_for_locale

    search_query = SearchQuery(query, config=_fts_config_for_locale(locale), search_type="websearch")
    ids = (
        orm.ProductTranslation.objects.filter(locale_code=locale, product__status=ProductStatus.PUBLISHED.value, search_vector=search_query)
        .annotate(rank=SearchRank("search_vector", search_query))
        .order_by("-rank")
        .values_list("product_id", flat=True)
    )
    out = []
    for pid in ids:
        if pid not in exclude:
            out.append(pid)
            exclude.add(pid)
    return out
