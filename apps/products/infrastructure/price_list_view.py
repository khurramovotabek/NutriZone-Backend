"""
Price List dashboard -- a dedicated, fast operational page for editing
existing Product pricing directly, without opening each Product's own
change form one at a time. Mirrors
`apps.platform.infrastructure.pos_view`/`inventory_view`'s own
established "custom admin view + JSON API, installed via
admin.site.get_urls()" pattern -- never a second admin framework.

Reuses the exact same `PriceListEntryModel` + `SetPrice` Application
Service (via `apps.products.infrastructure.admin`'s own
`_get_or_create_default_price_list`/pricing helpers, the same ones
`ProductVariantAdminForm` uses) -- never a second, divergent price
write path. Base Price = `cost_price_amount` (internal), Old Price =
`compare_at_price_amount` (marketing strike-through), Price =
`base_price_amount` (real selling price) -- the exact same mapping
Product Edit's own Pricing fields already use.

Real, product-required simplification: each row is a real, distinct
Product (never a fabricated grouping across separate Product records --
that stays explicitly banned, per this page's own prior "no family
grouping" decision). `PriceListEntryModel` itself is still keyed by
product_variant_id, not product_id, so a row's editable price is its
Product's own real *default* variant (`is_default=True`, else the
earliest-created one -- the identical, already-established convention
`ProductAdmin.price_display`/`selectors.py::_bulk_default_variant_ids`
already use). A Product with more than one variant shows a real "×N"
count next to its SKU so an editor knows other variants exist and may
need their own pricing from the Product's own change form -- never
hidden, never silently only-the-default.
"""

from __future__ import annotations

import math
from decimal import Decimal, InvalidOperation

from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count, OuterRef, Subquery
from django.db.models.functions import Coalesce
from django.http import JsonResponse
from django.shortcuts import render
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST

from apps.products.infrastructure import models as orm

_PAGE_SIZE = 25
# "Sahifada: 25 · 50 · 100 · 200" -- the same choices as every Dashboard list (admin_page_size.py), remembered per staff session
_PAGE_SIZES = (25, 50, 100, 200)
_SORTABLE = {
    "name",
    "-name",
    "base_price",
    "-base_price",
    "old_price",
    "-old_price",
    "price",
    "-price",
    "recent",
    "-recent",
}
_DEFAULT_SORT = "-recent"  # newest-added product first -- Product.created_at is a real, existing field, not a fabricated one


def _bulk_default_variants(product_ids: list) -> dict:
    """
    Same is_default-else-earliest convention as `ProductAdmin.
    get_queryset()`/`selectors.py::_bulk_default_variant_ids` -- one
    bulk query, never per-row. Returns {product_id: ProductVariant}
    for products that have at least one real variant; a product with
    none is simply absent from the result (never a fabricated
    placeholder row -- see `_build_rows`, which skips it).
    """
    if not product_ids:
        return {}
    rows = orm.ProductVariant.objects.filter(product_id__in=product_ids).order_by(
        "product_id", "-is_default", "created_at"
    )
    result: dict = {}
    for v in rows:
        result.setdefault(v.product_id, v)
    return result


def _bulk_stock_by_variant(variant_ids: list) -> dict:
    """
    Sellable stock per variant from the WMS (on hand − reserved at active locations, see
    apps/stores/infrastructure/availability.py) -- the same numbers the warehouse, the POS and the storefront use.
    A variant with no stock row anywhere is genuinely not stock-tracked (absent → "Not tracked", never a fabricated 0).
    The "Low stock" state uses the WMS low-stock line (LOW_STOCK units).
    """
    from apps.stores.infrastructure.availability import sellable
    from apps.stores.infrastructure.warehouse_admin import LOW_STOCK

    return {vid: {"quantity": units, "low_stock_at": LOW_STOCK} for vid, units in sellable(variant_ids).items()}


def _stock_state(stock: int | None, low_stock_at: int | None) -> str:
    if stock is None:
        return "not_tracked"
    if stock == 0:
        return "out"
    if low_stock_at is not None and stock <= low_stock_at:
        return "low"
    return "in"


_STOCK_FILTERS = {"in", "low", "out", "not_tracked"}
_DISCOUNT_FILTERS = {"discounted", "none"}


def _parse_decimal_or_none(raw) -> Decimal | None:
    if not raw:
        return None
    try:
        value = Decimal(str(raw))
    except InvalidOperation:
        return None
    return value if value >= 0 else None


def _apply_advanced_filters(
    qs,
    *,
    stock_status: str | None,
    discount_filter: str | None,
    price_min: Decimal | None,
    price_max: Decimal | None,
):
    """
    Stock/discount/price-range filtering the existing GET-param query
    string mechanism (brand/category) didn't cover -- resolved the same
    way `_rows_sorted_by_price` already resolves price across the
    pricing bounded context (no real cross-schema FK to filter on in
    SQL), never a new backend endpoint, never a fabricated filter.
    Every check is against each Product's own real *default* variant
    (see `_bulk_default_variants`), matching every other resolution on
    this page.
    """
    if not (stock_status or discount_filter or price_min is not None or price_max is not None):
        return qs

    from apps.pricing.infrastructure.models import PriceListEntryModel

    all_product_ids = list(qs.values_list("id", flat=True))
    default_variant_by_product = _bulk_default_variants(all_product_ids)
    variant_ids = [v.id for v in default_variant_by_product.values()]
    entries = {e.product_variant_id: e for e in PriceListEntryModel.objects.filter(product_variant_id__in=variant_ids)}
    stock_by_variant = _bulk_stock_by_variant(variant_ids) if stock_status else {}

    keep_ids = []
    for product_id, variant in default_variant_by_product.items():
        entry = entries.get(variant.id)
        price = entry.base_price_amount if entry else None
        old_price = entry.compare_at_price_amount if entry else None

        if price_min is not None and (price is None or price < price_min):
            continue
        if price_max is not None and (price is None or price > price_max):
            continue

        if discount_filter:
            has_discount = old_price is not None and price is not None and old_price > price
            if discount_filter == "discounted" and not has_discount:
                continue
            if discount_filter == "none" and has_discount:
                continue

        if stock_status:
            info = stock_by_variant.get(variant.id)
            stock = info["quantity"] if info else None
            state = _stock_state(stock, info["low_stock_at"] if info else None)
            if stock_status != state:
                continue

        keep_ids.append(product_id)

    return qs.filter(id__in=keep_ids)


def _bulk_row_images(variants: list) -> dict:
    """
    Real, existing media pipeline (`ProductMedia`, the same table
    `ProductAdmin.thumbnail_display`/`_direct_thumbnail_html` already
    render) -- one bulk query for the whole page, never one per row.
    Each row's image is resolved from its Product's own default
    variant: a variant-level primary photo (`ProductMedia.variant_id`
    set) if that specific variant has one, otherwise the product-level
    primary photo (`variant_id IS NULL`) shared by the whole Product. A
    record with neither renders `_direct_thumbnail_html`'s own real
    empty-state icon, never a fabricated placeholder image.
    """
    from django.db.models import Q

    variant_ids = {v.id for v in variants}
    product_ids = {v.product_id for v in variants}
    rows = orm.ProductMedia.objects.filter(
        Q(variant_id__in=variant_ids) | Q(product_id__in=product_ids, variant__isnull=True),
        media_role="primary",
    ).order_by("sort_order")

    by_variant: dict = {}
    by_product: dict = {}
    for row in rows:
        if row.variant_id is not None:
            by_variant.setdefault(row.variant_id, (row.storage_path, row.thumbnail_paths))
        else:
            by_product.setdefault(row.product_id, (row.storage_path, row.thumbnail_paths))

    return {v.id: by_variant.get(v.id) or by_product.get(v.product_id, ("", {})) for v in variants}


def _bulk_flavor_names(variants: list) -> dict:
    """Product-level flavour tags for variants that have no flavour of their own (legacy data), joined with ", "."""
    from apps.products.infrastructure.admin import _display_name as _dn

    product_ids = {v.product_id for v in variants}
    links = orm.ProductFlavour.objects.filter(product_id__in=product_ids).select_related("flavour").prefetch_related("flavour__translations")

    names_by_product: dict = {}
    for link in links:
        names_by_product.setdefault(link.product_id, []).append(_dn(link.flavour.translations.all(), link.flavour_id))

    # A variant's own flavour is already in _variant_size(); the product-level tags only describe legacy variants without one.
    return {v.id: ", ".join(names_by_product[v.product_id]) for v in variants if v.product_id in names_by_product and not getattr(v, "flavour_id", None)}


def _bulk_variant_counts(product_ids: list) -> dict:
    """How many real, sellable ProductVariant rows each Product actually has -- rendered as a real "×N" note next to a row's SKU when > 1, never hidden. A Product with exactly one variant (the ordinary case in this catalog) shows no note at all."""
    if not product_ids:
        return {}
    rows = orm.Product.objects.filter(id__in=product_ids).annotate(_vc=Count("variants", distinct=True)).values("id", "_vc")
    return {row["id"]: row["_vc"] for row in rows}


def _rows_sorted_by_name(qs, sort: str, page: int, size: int = _PAGE_SIZE):
    """
    Real, closed gap (found live, verified by hand): the previous
    `order_by("translations__name")` was a plain SQL JOIN against
    `translations` (one product has up to 3 rows there -- uz/ru/en),
    never de-duplicated -- every product silently rendered once per
    translation row (a product with all 3 locales showed up 3 times).
    A `Subquery`/`Coalesce` annotation resolves to exactly one name per
    product (no join multiplication), matching `_display_name`'s own
    "uz" -> "en" -> whatever exists locale fallback order, never a
    second, divergent name-resolution rule.
    """
    from apps.pricing.infrastructure.models import PriceListEntryModel

    def _translation_name(locale: str | None):
        translations = orm.ProductTranslation.objects.filter(product_id=OuterRef("id"))
        if locale is not None:
            translations = translations.filter(locale_code=locale)
        return Subquery(translations.order_by("locale_code").values("name")[:1])

    qs = qs.annotate(
        _sort_name=Coalesce(_translation_name("uz"), _translation_name("en"), _translation_name(None))
    )
    qs = qs.order_by("-_sort_name" if sort.startswith("-") else "_sort_name")
    total = qs.count()
    start = (page - 1) * size
    page_products = list(qs[start : start + size].prefetch_related("translations"))
    default_variant_by_product = _bulk_default_variants([p.id for p in page_products])
    variant_ids = [v.id for v in default_variant_by_product.values()]
    prices_by_variant = {
        e.product_variant_id: e
        for e in PriceListEntryModel.objects.filter(product_variant_id__in=variant_ids).select_related("price_list")
    }
    return page_products, default_variant_by_product, prices_by_variant, total


def _rows_sorted_by_recent(qs, sort: str, page: int, size: int = _PAGE_SIZE):
    """
    Default view order: newest-added product first. `created_at` lives
    directly on `Product`, so this is a plain, real field order --
    never a fabricated "recently added" signal.
    """
    from apps.pricing.infrastructure.models import PriceListEntryModel

    qs = qs.order_by("created_at" if sort == "recent" else "-created_at")
    total = qs.count()
    start = (page - 1) * size
    page_products = list(qs[start : start + size].prefetch_related("translations"))
    default_variant_by_product = _bulk_default_variants([p.id for p in page_products])
    variant_ids = [v.id for v in default_variant_by_product.values()]
    prices_by_variant = {
        e.product_variant_id: e
        for e in PriceListEntryModel.objects.filter(product_variant_id__in=variant_ids).select_related("price_list")
    }
    return page_products, default_variant_by_product, prices_by_variant, total


def _rows_sorted_by_price(qs, sort: str, page: int, size: int = _PAGE_SIZE):
    """
    No cross-schema ORDER BY is possible, so this resolves every
    matching Product's own default variant + that variant's real price
    once (a single, bounded bulk query -- never per-row), sorts that
    small id list in Python, then only fetches full Product/translation
    data for the one page actually being displayed. Reasonable at this
    admin tool's real scale (a boutique catalog, not a marketplace); it
    does not load full product rows for the whole catalog.
    """
    from apps.pricing.infrastructure.models import PriceListEntryModel

    all_product_ids = list(qs.values_list("id", flat=True))
    default_variant_by_product = _bulk_default_variants(all_product_ids)
    # NOTE: UI "Price" reads the same base_price_amount column UI "Base
    # Price (cost)" writes to a *different* column (cost_price_amount).
    ui_field_to_column = {
        "base_price": "cost_price_amount",
        "old_price": "compare_at_price_amount",
        "price": "base_price_amount",
    }
    column = ui_field_to_column[sort.lstrip("-")]
    reverse = sort.startswith("-")

    variant_ids = [v.id for v in default_variant_by_product.values()]
    entries = {e.product_variant_id: e for e in PriceListEntryModel.objects.filter(product_variant_id__in=variant_ids)}

    def _sort_key(product_id):
        variant = default_variant_by_product.get(product_id)
        entry = entries.get(variant.id) if variant else None
        value = getattr(entry, column, None) if entry else None
        return (value is None, value if value is not None else Decimal(0))

    all_product_ids.sort(key=_sort_key, reverse=reverse)
    total = len(all_product_ids)
    start = (page - 1) * size
    page_ids = all_product_ids[start : start + size]
    rows_by_id = {p.id: p for p in qs.filter(id__in=page_ids).prefetch_related("translations")}
    page_products = [rows_by_id[pid] for pid in page_ids if pid in rows_by_id]
    return page_products, default_variant_by_product, entries, total


_SORT_HANDLERS = {"name": _rows_sorted_by_name, "recent": _rows_sorted_by_recent}


def _build_rows(page_products, default_variant_by_product, prices_by_variant, variant_count_by_product, query: str = "") -> list:
    """
    Real, product-required simplification: this page's own unit is now
    a Product, not a ProductVariant -- a Product with several variants
    (different Weight/Package) is edited here via its own real default
    variant's price, with a real "×N" note (see `_bulk_variant_counts`)
    disclosing that other variants exist rather than silently only
    showing/editing one of several. This draws no distinction between
    two separately-created Product rows that happen to share a name
    (e.g. two genuinely independent "Gold Standard Whey" records) --
    each still renders as its own, fully independent row, exactly as
    this page's own prior explicit "no family grouping" decision
    requires; only the variant-vs-product row *granularity* changed.
    """
    from apps.products.infrastructure.admin import _direct_thumbnail_html, _display_name

    default_variants = [default_variant_by_product[p.id] for p in page_products if p.id in default_variant_by_product]
    stock_by_variant = _bulk_stock_by_variant([v.id for v in default_variants])
    image_by_variant = _bulk_row_images(default_variants)
    flavor_by_variant = _bulk_flavor_names(default_variants)

    rows = []
    for p in page_products:
        variant = default_variant_by_product.get(p.id)
        if variant is None:
            # A Product with genuinely zero variants can't be priced --
            # never fabricate a row with nothing real to edit or save.
            continue
        entry = prices_by_variant.get(variant.id)
        stock_info = stock_by_variant.get(variant.id)
        stock = stock_info["quantity"] if stock_info else None
        stock_state = _stock_state(stock, stock_info["low_stock_at"] if stock_info else None)
        storage_path, thumbnail_paths = image_by_variant.get(variant.id, ("", {}))
        flavour_name = flavor_by_variant.get(variant.id)
        product_name = _display_name(p.translations.all(), p.id)
        price = entry.base_price_amount if entry else None
        cost = entry.cost_price_amount if entry else None
        rows.append(
            {
                "id": str(variant.id),
                "id_short": str(p.id)[:8],
                "sku": variant.sku,
                "name": f"{product_name}\n{flavour_name}" if flavour_name else product_name,
                "product_name": product_name,
                "variant_count": variant_count_by_product.get(p.id, 1),
                "image_html": _direct_thumbnail_html(storage_path, thumbnail_paths),
                "product_id": str(p.id),
                "base_price": entry.cost_price_amount if entry else None,
                "old_price": entry.compare_at_price_amount if entry else None,
                "price": entry.base_price_amount if entry else None,
                "currency": entry.price_list.currency if entry else "UZS",
                "stock": stock,
                "stock_state": stock_state,
                "margin": round((price - cost) * 100 / price) if price and cost is not None else None,
                "discount": round((1 - price / entry.compare_at_price_amount) * 100) if entry and price and entry.compare_at_price_amount and entry.compare_at_price_amount > price else None,
                "size": _variant_size(variant),
            }
        )
    _attach_other_variants(rows, page_products, default_variant_by_product, query)
    return rows


def _variant_size(v) -> str:
    """Size, then flavour: "2.27 kg · Chocolate" (each variant of a family is one size x one flavour)."""
    from apps.products.infrastructure.variant_labels import size_text, translated_name

    size = size_text(getattr(v, "weight_value", None), getattr(v, "weight_unit", "") or "") or ""
    flavour = translated_name(v.flavour) if getattr(v, "flavour_id", None) else ""
    return " · ".join(x for x in (size, flavour) if x)


def _attach_other_variants(rows: list, page_products, default_variant_by_product, query: str = "") -> None:
    """
    Each row also carries the product's other variants with their own prices, stock and barcode, sorted by size then
    flavour and grouped by size (`size_groups`) -- every flavour of one size usually sells at one price, so the panel
    can price a whole size group at once. A variant whose SKU/barcode matches the search opens the panel by itself.
    """
    from apps.pricing.infrastructure.models import PriceListEntryModel
    from apps.products.infrastructure.variant_labels import size_text, translated_name
    from apps.stores.infrastructure.warehouse_admin import _last_costs

    by_product = {r["product_id"]: r for r in rows}
    others = list(
        orm.ProductVariant.objects.filter(product_id__in=[p.id for p in page_products])
        .select_related("flavour").prefetch_related("flavour__translations", "extra_barcodes")
    )
    flavour_of = {v.id: (translated_name(v.flavour) if v.flavour_id else "") for v in others}
    scale = {"kg": 1000, "l": 1000}

    def _size_key(v):
        return float(v.weight_value or 0) * scale.get(v.weight_unit or "", 1)

    others.sort(key=lambda v: (str(v.product_id), _size_key(v), (flavour_of[v.id] or "").lower(), v.sku or ""))
    defaults = {v.id for v in default_variant_by_product.values()}
    ids = [v.id for v in others]
    entries = {e.product_variant_id: e for e in PriceListEntryModel.objects.filter(product_variant_id__in=ids)}
    last = _last_costs(ids)
    stock = _bulk_stock_by_variant(ids)
    needle = (query or "").strip().lower()
    for r in rows:
        r["variants"], r["last_cost"], r["unpriced_variants"], r["size_groups"], r["open"] = [], last.get(_uuid(r["id"])), 0, [], False
        r["all_ids"] = []
    groups: dict = {}
    for v in others:
        row = by_product.get(str(v.product_id))
        if row is None:
            continue
        e = entries.get(v.id)
        if e is None:
            row["unpriced_variants"] += 1
        row["all_ids"].append(str(v.id))
        size = size_text(v.weight_value, v.weight_unit or "") or ""
        group = groups.get((row["product_id"], size))
        if group is None:
            group = groups[(row["product_id"], size)] = {"size": size, "ids": [], "prices": set(), "variants": []}
            row["size_groups"].append(group)
        group["ids"].append(str(v.id))
        group["prices"].add(e.base_price_amount if e else None)
        barcodes = [b for b in [v.barcode, *[x.barcode for x in v.extra_barcodes.all()]] if b]
        matched = bool(needle) and (needle in (v.sku or "").lower() or any(needle == b.lower() for b in barcodes))
        if v.id in defaults:
            row["barcode"], row["matched"] = (barcodes[0] if barcodes else ""), matched
        # every variant -- the default one too -- gets its own editable row; single-variant products drop it below
        info = stock.get(v.id)
        sub = {"id": str(v.id), "sku": v.sku, "size": size, "flavour": flavour_of[v.id], "status": v.status, "barcode": barcodes[0] if barcodes else "",
               "price": e.base_price_amount if e else None, "base_price": e.cost_price_amount if e else None, "old_price": e.compare_at_price_amount if e else None,
               "last_cost": last.get(v.id), "stock": info["quantity"] if info else None, "is_default": v.id in defaults,
               "stock_state": _stock_state(info["quantity"] if info else None, info["low_stock_at"] if info else None), "matched": matched}
        row["variants"].append(sub)
        group["variants"].append(sub)
    for group in groups.values():
        prices = group.pop("prices")
        group["count"] = len(group["ids"])
        group["same_price"] = next(iter(prices)) if len(prices) == 1 else None
        group["same_price_text"] = f"{int(group['same_price']):,}".replace(",", " ") if group["same_price"] is not None else ""
        group["mixed"] = len(prices) > 1
    for r in rows:
        # Size headers only help when at least one size has several flavours; otherwise a flat list reads better.
        r["grouped"] = any(g["count"] > 1 for g in r["size_groups"])
        r["multi"] = len(r["variants"]) > 1
        if not r["multi"]:
            # one variant: the product row itself is the editable row
            r["variants"], r["size_groups"], r["open"] = [], [], False
            continue
        r["open"] = any(v["matched"] for v in r["variants"])  # a variant found by SKU / barcode opens its product
        for v in r["variants"]:
            # inside a size header the flavour names the row; without headers the row needs size and flavour
            v["label"] = (v["flavour"] or v["size"] or v["sku"]) if r["grouped"] else (" · ".join(x for x in (v["size"], v["flavour"]) if x) or v["sku"])
        _summarize_variants(r)


def _money_text(value) -> str:
    return f"{int(value):,}".replace(",", " ")


def _summarize_variants(row: dict) -> None:
    """Header numbers of a multi-variant product: price range, how many are discounted / unpriced, total stock."""
    prices = [v["price"] for v in row["variants"] if v["price"] is not None]
    low, high = (min(prices), max(prices)) if prices else (None, None)
    row["price_min"], row["price_max"] = low, high
    row["price_range_text"] = "" if low is None else (_money_text(low) if low == high else f"{_money_text(low)} – {_money_text(high)}")
    row["discounted_variants"] = sum(1 for v in row["variants"] if v["price"] is not None and v["old_price"] and v["old_price"] > v["price"])
    stocks = [v["stock"] for v in row["variants"] if v["stock"] is not None]
    row["stock_total"] = sum(stocks) if stocks else None
    row["size_count"] = len(row["size_groups"])


def _uuid(v):
    import uuid

    try:
        return uuid.UUID(str(v))
    except (TypeError, ValueError):
        return None


def price_list_kpis() -> dict:
    """Whole-catalogue pricing health: products, variants without a price, discounted, average margin."""
    from apps.pricing.infrastructure.models import PriceListEntryModel

    variants = list(orm.ProductVariant.objects.filter(product__in=orm.Product.objects.all()).values_list("id", "product_id"))
    entries = {e.product_variant_id: e for e in PriceListEntryModel.objects.filter(product_variant_id__in=[v for v, _p in variants])}
    unpriced = [v for v, _p in variants if v not in entries]
    margins = [float((e.base_price_amount - e.cost_price_amount) * 100 / e.base_price_amount) for e in entries.values() if e.base_price_amount and e.cost_price_amount is not None]
    product_of = dict(variants)
    loss = {product_of[v] for v, e in entries.items() if margin_kind(e) == "loss"}
    low = {product_of[v] for v, e in entries.items() if margin_kind(e) == "low"} - loss
    return {
        "loss": len(loss), "low": len(low),
        "products": len({p for _v, p in variants}), "variants": len(variants), "unpriced": len(unpriced), "unpriced_products": len({p for v, p in variants if v in set(unpriced)}),
        "discounted": sum(1 for e in entries.values() if e.compare_at_price_amount and e.compare_at_price_amount > e.base_price_amount),
        "margin": round(sum(margins) / len(margins)) if margins else None, "no_cost": sum(1 for e in entries.values() if e.cost_price_amount is None),
    }


LOW_MARGIN_PCT = Decimal("10")


def margin_kind(entry) -> str:
    """'loss' when the selling price is below cost, 'low' when the margin is under LOW_MARGIN_PCT, '' otherwise / unknown."""
    price, cost = entry.base_price_amount, entry.cost_price_amount
    if not price or cost is None or cost <= 0:
        return ""
    if price < cost:
        return "loss"
    return "low" if (price - cost) * 100 / price < LOW_MARGIN_PCT else ""


def margin_product_ids(kind: str) -> set:
    """Products with at least one variant priced at a loss ('loss') or with a thin margin ('low')."""
    from apps.pricing.infrastructure.models import PriceListEntryModel

    product_of = dict(orm.ProductVariant.objects.values_list("id", "product_id"))
    out = set()
    for e in PriceListEntryModel.objects.filter(product_variant_id__in=list(product_of)).only("product_variant_id", "base_price_amount", "cost_price_amount"):
        k = margin_kind(e)
        if k == kind or (kind == "low" and k == "loss"):
            out.add(product_of[e.product_variant_id])
    return out


def missing_price_product_ids() -> set:
    from apps.pricing.infrastructure.models import PriceListEntryModel

    priced = set(PriceListEntryModel.objects.values_list("product_variant_id", flat=True))
    return {p for v, p in orm.ProductVariant.objects.values_list("id", "product_id") if v not in priced}


_STOCK_LABELS = {
    "in": _("In stock"),
    "low": _("Low stock"),
    "out": _("Out of stock"),
    "not_tracked": _("Not tracked"),
}
_DISCOUNT_LABELS = {"discounted": _("Discounted"), "none": _("No discount")}


def _build_active_filter_chips(
    *,
    query,
    sort,
    brand_id,
    category_id,
    stock_status,
    discount_filter,
    price_min,
    price_max,
    brands,
    categories,
) -> list:
    """Each chip's remove_url is the full querystring with only that one filter dropped, computed server-side (not a template tag) so it works identically regardless of Django version."""
    from urllib.parse import urlencode

    base_params = {
        "q": query,
        "sort": sort if sort != _DEFAULT_SORT else "",
        "brand": brand_id or "",
        "category": category_id or "",
        "stock": stock_status or "",
        "discount": discount_filter or "",
        "price_min": price_min,
        "price_max": price_max,
    }

    def _remove(*drop_keys):
        params = {k: v for k, v in base_params.items() if v and k not in drop_keys}
        return "?" + urlencode(params)

    chips = []
    if brand_id:
        name = next((b["name"] for b in brands if b["id"] == brand_id), brand_id)
        chips.append({"label": f"{_('Brand')}: {name}", "remove_url": _remove("brand")})
    if category_id:
        name = next((c["name"] for c in categories if c["id"] == category_id), category_id)
        chips.append({"label": f"{_('Category')}: {name}", "remove_url": _remove("category")})
    if stock_status:
        chips.append(
            {"label": f"{_('Stock')}: {_STOCK_LABELS[stock_status]}", "remove_url": _remove("stock")}
        )
    if discount_filter:
        chips.append(
            {
                "label": f"{_('Discount')}: {_DISCOUNT_LABELS[discount_filter]}",
                "remove_url": _remove("discount"),
            }
        )
    if price_min or price_max:
        chips.append(
            {
                "label": f"{_('Price')}: {price_min or '0'}–{price_max or '∞'}",
                "remove_url": _remove("price_min", "price_max"),
            }
        )
    return chips


def _filter_querystring(params) -> str:
    from urllib.parse import urlencode

    keys = ("q", "brand", "category", "stock", "discount", "price_min", "price_max", "missing", "margin")
    return urlencode({k: params.get(k) for k in keys if params.get(k)})


def _page_size(request) -> int:
    """`?nz_per=<n>` picks the page size; the choice is kept in the staff member's session (same key and per-path
    store as every Dashboard list -- admin_page_size.py), so paging, sorting and filtering keep it."""
    from apps.platform.infrastructure.admin_page_size import SESSION_KEY

    store = dict(request.session.get(SESSION_KEY) or {}) if hasattr(request, "session") else {}
    raw = request.GET.get("nz_per")
    if raw is not None and hasattr(request, "session"):
        try:
            n = int(raw)
        except ValueError:
            n = 0
        if n in _PAGE_SIZES:
            store[request.path] = n
        else:
            store.pop(request.path, None)
        request.session[SESSION_KEY] = store
    try:
        n = int(store.get(request.path) or 0)
    except (TypeError, ValueError):
        n = 0
    return n if n in _PAGE_SIZES else _PAGE_SIZE


def list_pager(page: int, total_pages: int, total: int, size: int, base: str) -> dict:
    """Everything templates/admin/_list_pager.html draws -- the same shape as the changelist pager (nzi.nz_pager):
    page numbers with gaps on wide screens, first / current ±1 / last on phones, previous / next, jump-to-page,
    page size links and the "shown so far" bar. `base` is the querystring that keeps filters and sort."""
    from django.core.paginator import Paginator

    link = lambda n: f"{base}&page={n}"  # noqa: E731

    def entry(i):
        return {"n": i, "url": link(i), "current": i == page}

    paginator = Paginator(range(max(total, 1)), size)
    items = [{"gap": True} if i == paginator.ELLIPSIS else entry(i)
             for i in paginator.get_elided_page_range(page, on_each_side=2, on_ends=1)]
    near = sorted({n for n in (1, page - 1, page, page + 1, total_pages) if 1 <= n <= total_pages})
    compact = []
    for idx, n in enumerate(near):
        if idx and n - near[idx - 1] > 1:
            compact.append(entry(n - 1) if n - near[idx - 1] == 2 else {"gap": True})
        compact.append(entry(n))
    end = min(page * size, total)
    return {
        "items": items,
        "compact": compact,
        "prev": link(page - 1) if page > 1 else None,
        "next": link(page + 1) if page < total_pages else None,
        "start": (page - 1) * size + 1 if total else 0,
        "end": end,
        "count": total,
        "more": min(size, max(total - page * size, 0)),
        "current": page,
        "total": total_pages,
        "required": total_pages > 1,
        "last": page >= total_pages,
        "pct": round(end * 100 / total) if total else 100,
        "sizes": [{"n": n, "url": f"{base}&nz_per={n}", "current": n == size} for n in _PAGE_SIZES] if total > _PAGE_SIZES[0] else [],
        "jump": link("__P__") if total_pages > 5 else "",
    }


@staff_member_required
def price_list_view(request):
    query = (request.GET.get("q") or "").strip()
    sort = request.GET.get("sort") or _DEFAULT_SORT
    if sort not in _SORTABLE:
        sort = _DEFAULT_SORT
    try:
        page = max(int(request.GET.get("page", 1)), 1)
    except ValueError:
        page = 1
    brand_id = request.GET.get("brand") or None
    category_id = request.GET.get("category") or None
    stock_status = request.GET.get("stock") or None
    if stock_status not in _STOCK_FILTERS:
        stock_status = None
    discount_filter = request.GET.get("discount") or None
    if discount_filter not in _DISCOUNT_FILTERS:
        discount_filter = None
    price_min = _parse_decimal_or_none(request.GET.get("price_min"))
    price_max = _parse_decimal_or_none(request.GET.get("price_max"))

    qs = orm.Product.objects.annotate(_variant_count=Count("variants", distinct=True)).filter(_variant_count__gt=0)
    if brand_id:
        qs = qs.filter(brand_id=brand_id)
    if category_id:
        qs = qs.filter(category_id=category_id)
    if query:
        from django.db.models import Q

        qs = qs.filter(
            Q(variants__sku__icontains=query) | Q(variants__barcode=query) | Q(variants__extra_barcodes__barcode=query)
            | Q(id__icontains=query) | Q(translations__name__icontains=query)
        ).distinct()
    if request.GET.get("missing") == "1":
        qs = qs.filter(id__in=missing_price_product_ids())
    margin_filter = request.GET.get("margin") if request.GET.get("margin") in ("loss", "low") else ""
    if margin_filter:
        qs = qs.filter(id__in=margin_product_ids(margin_filter))
    qs = _apply_advanced_filters(
        qs,
        stock_status=stock_status,
        discount_filter=discount_filter,
        price_min=price_min,
        price_max=price_max,
    )

    size = _page_size(request)
    sort_fn = _SORT_HANDLERS.get(sort.lstrip("-"), _rows_sorted_by_price)
    page_products, default_variant_by_product, prices_by_variant, total = sort_fn(qs, sort, page, size)
    total_pages = max(math.ceil(total / size), 1)
    if page > total_pages:  # an old link past the end (a filter shrank the list): show the last page, never an empty table
        page = total_pages
        page_products, default_variant_by_product, prices_by_variant, total = sort_fn(qs, sort, page, size)

    variant_count_by_product = _bulk_variant_counts([p.id for p in page_products])
    rows = _build_rows(page_products, default_variant_by_product, prices_by_variant, variant_count_by_product, query)

    from apps.products.infrastructure import models as products_orm
    from apps.products.infrastructure.admin import _display_name

    brands = [
        {"id": str(b.id), "name": _display_name(b.translations.all(), b.id)}
        for b in products_orm.Brand.objects.filter(is_active=True).prefetch_related("translations")
    ]
    categories = [
        {"id": str(c.id), "name": _display_name(c.translations.all(), c.id)}
        for c in products_orm.Category.objects.filter(is_active=True).prefetch_related("translations")
    ]

    sort_columns = {}
    for base_field in ("name", "base_price", "old_price", "price"):
        active = sort.lstrip("-") == base_field
        current_desc = sort == f"-{base_field}"
        sort_columns[base_field] = {
            "active": active,
            "arrow": ("▲" if not current_desc else "▼") if active else "",
            "next_sort": f"-{base_field}" if (active and not current_desc) else base_field,
        }

    active_filter_count = sum(
        [
            bool(brand_id),
            bool(category_id),
            bool(stock_status),
            bool(discount_filter),
            price_min is not None,
            price_max is not None,
        ]
    )
    active_filters = _build_active_filter_chips(
        query=query,
        sort=sort,
        brand_id=brand_id,
        category_id=category_id,
        stock_status=stock_status,
        discount_filter=discount_filter,
        price_min=request.GET.get("price_min") or "",
        price_max=request.GET.get("price_max") or "",
        brands=brands,
        categories=categories,
    )

    context = {
        **admin.site.each_context(request),
        "title": _("Pricing List"),
        "rows": rows,
        "query": query,
        "sort": sort,
        "sort_columns": sort_columns,
        "page": page,
        "total_pages": total_pages,
        "total_count": total,
        "page_start": 0 if total == 0 else (page - 1) * size + 1,
        "page_end": min(page * size, total),
        "pg": list_pager(page, total_pages, total, size, f"?{_filter_querystring(request.GET)}&sort={sort}"),
        "brands": brands,
        "categories": categories,
        "selected_brand": brand_id or "",
        "selected_category": category_id or "",
        "selected_stock": stock_status or "",
        "selected_discount": discount_filter or "",
        "price_min": request.GET.get("price_min") or "",
        "price_max": request.GET.get("price_max") or "",
        "active_filter_count": active_filter_count,
        "active_filters": active_filters,
        "kpi": price_list_kpis(),
        "missing": request.GET.get("missing") == "1",
        "margin_filter": margin_filter,
        # Every active filter as a querystring (without page/sort) -- paging and column sorting keep the filters.
        "filter_qs": _filter_querystring(request.GET),
        "bulk_url": "/django-admin/products/price-list/api/bulk",
    }
    return render(request, "admin/price_list.html", context)


def _err(message: str, status: int = 422) -> JsonResponse:
    """Matches `apps.platform.infrastructure.pos_view._json_error`'s exact envelope shape -- `{"error": {"message": ...}}`, not a bare string -- so this page's own JS error handling (identical to pos_terminal.html's `apiPost`) works unchanged."""
    return JsonResponse({"success": False, "error": {"message": message}}, status=status)


def _parse_decimal(raw) -> Decimal | None:
    if raw is None or raw == "":
        return None
    try:
        value = Decimal(str(raw))
    except InvalidOperation as exc:
        raise ValueError("Not a valid number.") from exc
    if value < 0:
        raise ValueError("Value cannot be negative.")
    return value


@staff_member_required
def price_list_api_history(request, variant_id: str):
    """The last price changes of one variant (PriceHistoryEntry, written by SetPrice)."""
    import uuid

    from django.utils import timezone

    from apps.pricing.infrastructure.models import PriceHistoryEntryModel

    try:
        vid = uuid.UUID(variant_id)
    except ValueError:
        return _err("Invalid variant id.", status=400)
    labels = {"base": str(_("Price")), "cost": str(_("Cost")), "compare_at": str(_("Old price")), "sale": str(_("Sale price"))}
    rows = [{"type": labels.get(h.price_type, h.price_type), "old": str(h.old_amount) if h.old_amount is not None else None, "new": str(h.new_amount),
             "when": timezone.localtime(h.changed_at).strftime("%d.%m.%Y %H:%M")} for h in PriceHistoryEntryModel.objects.filter(product_variant_id=vid).order_by("-changed_at")[:200] if h.old_amount != h.new_amount][:25]
    return JsonResponse({"success": True, "data": rows})


@staff_member_required
@require_POST
def price_list_api_save(request, variant_id: str):
    import json
    import uuid

    from apps.pricing.infrastructure.models import PriceListEntryModel
    from apps.products.infrastructure.admin import _get_or_create_default_price_list

    try:
        variant_uuid = uuid.UUID(variant_id)
    except ValueError:
        return _err("Invalid variant id.", status=400)

    if not orm.ProductVariant.objects.filter(id=variant_uuid).exists():
        return _err("Variant not found.", status=404)

    try:
        body = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return _err("Malformed request body.", status=400)

    try:
        base_cost = _parse_decimal(body.get("base_price")) if "base_price" in body else "unset"
        price = _parse_decimal(body.get("price")) if "price" in body else "unset"
        old_price = _parse_decimal(body.get("old_price")) if "old_price" in body else "unset"
    except ValueError as exc:
        return _err(str(exc))

    from apps.pricing.infrastructure.models import PriceListModel

    existing_list = (
        PriceListModel.objects.filter(status="active", region__isnull=True).order_by("created_at").first()
    )
    existing_entry = None
    if existing_list is not None:
        existing_entry = PriceListEntryModel.objects.filter(
            price_list=existing_list, product_variant_id=variant_uuid
        ).first()

    # a variant priced for the first time has no entry yet: a field left out of the body is then simply empty
    effective_base_cost = getattr(existing_entry, "cost_price_amount", None) if base_cost == "unset" else base_cost
    effective_price = getattr(existing_entry, "base_price_amount", None) if price == "unset" else price
    effective_old_price = getattr(existing_entry, "compare_at_price_amount", None) if old_price == "unset" else old_price

    if effective_price is None:
        return _err("Price (selling price) is required.")
    if effective_old_price is not None and effective_old_price <= effective_price:
        return _err("Old price must be greater than Price.")

    from apps.pricing.domain.exceptions import PriceListArchived
    from apps.pricing.infrastructure import composition as pricing_composition
    from common.exceptions import ConflictError

    price_list = _get_or_create_default_price_list()
    try:
        pricing_composition.build_set_price().execute(
            price_list_id=price_list.id,
            product_variant_id=variant_uuid,
            base_amount=effective_price,
            currency=price_list.currency,
            cost_amount=effective_base_cost,
            sale_amount=existing_entry.sale_price_amount if existing_entry else None,
            compare_at_amount=effective_old_price,
        )
    except (PriceListArchived, ConflictError) as exc:
        return _err(str(exc), status=409)
    except Exception:  # noqa: BLE001
        return _err("Could not save this price. Please try again.", status=500)

    return JsonResponse(
        {
            "success": True,
            "data": {
                "base_price": str(effective_base_cost) if effective_base_cost is not None else None,
                "old_price": str(effective_old_price) if effective_old_price is not None else None,
                "price": str(effective_price),
                "currency": price_list.currency,
            },
        }
    )


@staff_member_required
def price_list_api_product(request, product_id: str):
    """
    Every variant of one product -- size, flavour, prices, last purchase cost, sellable stock across all locations and
    the online warehouse's own count -- for the price list's variant editor (and the product list's quick editor).
    """
    from apps.pricing.infrastructure.models import PriceListEntryModel
    from apps.products.infrastructure.admin import _display_name
    from apps.products.infrastructure.variant_labels import size_text, translated_name
    from apps.stores.infrastructure.models import StoreProductStock
    from apps.stores.infrastructure.online_fulfilment import fulfilment_store
    from apps.stores.infrastructure.warehouse_admin import _last_costs

    pid = _uuid(product_id)
    product = orm.Product.objects.filter(id=pid).prefetch_related("translations").first() if pid else None
    if product is None:
        return _err("Product not found.", status=404)
    variants = list(orm.ProductVariant.objects.filter(product_id=pid).select_related("package", "flavour").prefetch_related("flavour__translations"))
    scale = {"kg": 1000, "l": 1000}
    legacy = _bulk_flavor_names(variants)
    # the flavour catalogue (Flavour FK) first, the older attribute-based flavour name second
    flavours = {v.id: (translated_name(v.flavour) if v.flavour_id else "") or legacy.get(v.id, "") for v in variants}
    variants.sort(key=lambda v: (float(v.weight_value or 0) * scale.get(v.weight_unit or "", 1), (flavours.get(v.id) or "").lower(), v.created_at))
    ids = [v.id for v in variants]
    entries = {e.product_variant_id: e for e in PriceListEntryModel.objects.filter(product_variant_id__in=ids, price_list__status="active")}
    sellable = _bulk_stock_by_variant(ids)
    store = fulfilment_store()
    online = {}
    if store is not None:
        online = {r[0]: (r[1], r[2]) for r in StoreProductStock.objects.filter(store=store, product_variant_id__in=ids).values_list("product_variant_id", "quantity", "reserved_quantity")}
    last = _last_costs(ids)

    def s(x):
        return str(x) if x is not None else None

    out = []
    for v in variants:
        size = size_text(v.weight_value, v.weight_unit or "") or ""
        e = entries.get(v.id)
        on_hand, reserved = online.get(v.id, (0, 0))
        info = sellable.get(v.id)
        out.append({
            "id": str(v.id), "sku": v.sku, "status": v.status, "barcode": getattr(v, "barcode", None) or "",
            "size": size, "flavour": flavours.get(v.id, "") or "", "is_default": bool(getattr(v, "is_default", False)),
            "label": " · ".join(x for x in (size, str(v.package) if v.package_id else "", flavours.get(v.id, "")) if x) or v.sku,
            "cost": s(e.cost_price_amount) if e else None,
            "price": s(e.base_price_amount) if e else None,
            "old_price": s(e.compare_at_price_amount) if e else None,
            "last_cost": s(last.get(v.id)),
            "stock": info["quantity"] if info else 0,
            "online_stock": on_hand, "online_reserved": reserved,
        })
    return JsonResponse({"success": True, "data": {
        "id": str(product.id), "name": _display_name(product.translations.all(), product.id),
        "online_store": store.name if store else None,
        "variants": out,
    }})


@staff_member_required
@require_POST
def price_list_api_stock(request, variant_id: str):
    """
    Sets the online warehouse's (fulfilment_store) on-hand count of one variant to `quantity`: the difference is one
    ADJUSTMENT movement in the stock ledger (stock_service.move), never a direct write. It cannot go below the units
    reserved for open orders. Returns the new count and the variant's sellable stock across all locations.
    """
    import json

    from django.db import transaction

    from apps.stores.infrastructure import stock_service
    from apps.stores.infrastructure.models import StockMovementType, StoreProductStock
    from apps.stores.infrastructure.online_fulfilment import fulfilment_store

    vid = _uuid(variant_id)
    if vid is None or not orm.ProductVariant.objects.filter(id=vid).exists():
        return _err("Variant not found.", status=404)
    try:
        body = json.loads(request.body or "{}")
        target = int(str(body.get("quantity", "")).strip())
    except (json.JSONDecodeError, ValueError, TypeError):
        return _err(str(_("Enter a whole number of units.")))
    if target < 0 or target > 1_000_000:
        return _err(str(_("Enter a whole number of units.")))
    store = fulfilment_store()
    if store is None:
        return _err(str(_("There is no active online warehouse.")), status=409)
    actor = request.user.get_full_name() or request.user.get_username()
    try:
        with transaction.atomic():
            row = StoreProductStock.objects.select_for_update().filter(store=store, product_variant_id=vid).first()
            current, reserved = (row.quantity, row.reserved_quantity) if row else (0, 0)
            if target < reserved:
                return _err(str(_("{n} units are reserved for open orders -- the count cannot be lower.")).replace("{n}", str(reserved)), status=409)
            if target != current:
                stock_service.move(store, vid, target - current, StockMovementType.ADJUSTMENT, reference="PRICE-LIST", actor=actor,
                                   note=f"Narxlar ro'yxati: {current} -> {target}"[:255])
    except Exception as exc:  # noqa: BLE001 -- the ledger refuses impossible counts (conflict); never a 500 page
        return _err(str(exc) or "Could not save the stock.", status=409)
    _bump_product_cache()
    info = _bulk_stock_by_variant([vid]).get(vid)
    return JsonResponse({"success": True, "data": {"online_stock": target, "online_reserved": reserved, "stock": info["quantity"] if info else 0}})


def _bump_product_cache() -> None:
    """Storefront product payloads (availability) are cached per version -- a stock change must show up at once."""
    try:
        from core.caching import CacheDomain, CacheKeyBuilder

        CacheKeyBuilder(domain=CacheDomain.PRODUCT).bump_version()
    except Exception:  # noqa: BLE001 -- cache trouble never fails the save
        pass


_BULK_OPS = {"set", "pct", "discount", "clear_discount"}
_BULK_LIMIT = 500


def _round_som(value: Decimal, step: int = 1000) -> Decimal:
    """Round a computed price to the nearest `step` so'm (prices are quoted in whole thousands)."""
    from decimal import ROUND_HALF_UP

    return (value / step).quantize(Decimal(1), rounding=ROUND_HALF_UP) * step


def bulk_new_prices(op: str, value: Decimal | None, price: Decimal | None, old_price: Decimal | None):
    """
    The new (price, old price) of one variant under a bulk operation, or a reason string when it must be skipped.
    set            -- price = value; an old price that is no longer above it is dropped.
    pct            -- price ± value % (rounded to 1 000); an old price no longer above it is dropped.
    discount       -- start a value % discount: the old price becomes the regular price (or the existing old price
                      when a discount already runs), the price becomes that minus value % (rounded to 1 000).
    clear_discount -- drop the old price, the price stays.
    """
    if op == "set":
        new_price = value
    elif op == "clear_discount":
        if price is None:
            return "no_price"
        return price, None
    elif price is None:
        return "no_price"
    elif op == "pct":
        new_price = _round_som(price * (1 + value / 100))
    else:  # discount
        regular = old_price if old_price is not None and old_price > price else price
        new_price = _round_som(regular * (1 - value / 100))
        if new_price <= 0 or new_price >= regular:
            return "bad_value"
        return new_price, regular
    if new_price is None or new_price <= 0:
        return "bad_value"
    return new_price, (old_price if old_price is not None and old_price > new_price else None)


@staff_member_required
@require_POST
def price_list_api_bulk(request):
    """
    One price change for many variants at once (a size group, a selection, a whole product). Every variant goes
    through the same SetPrice service as the single save (history, events, cache), all in one transaction.
    Body: {"variant_ids": [...], "op": "set|pct|discount|clear_discount", "value": number}.
    """
    import json

    from django.db import transaction

    from apps.pricing.domain.exceptions import PriceListArchived
    from apps.pricing.infrastructure import composition as pricing_composition
    from apps.pricing.infrastructure.models import PriceListEntryModel
    from apps.products.infrastructure.admin import _get_or_create_default_price_list
    from common.exceptions import ConflictError

    try:
        body = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return _err("Malformed request body.", status=400)
    op = body.get("op")
    if op not in _BULK_OPS:
        return _err("Unknown operation.", status=400)
    ids = [u for u in (_uuid(x) for x in (body.get("variant_ids") or [])) if u]
    ids = list(dict.fromkeys(ids))
    if not ids:
        return _err(str(_("Select at least one variant.")))
    if len(ids) > _BULK_LIMIT:
        return _err(str(_("Too many variants at once (max 500).")))
    value = None
    if op != "clear_discount":
        try:
            value = _parse_decimal(body.get("value")) if op != "pct" else Decimal(str(body.get("value")))
        except (ValueError, InvalidOperation):
            return _err(str(_("Enter a valid number.")))
        valid = value is not None and {
            "set": lambda x: x > 0,
            "pct": lambda x: x != 0 and -90 <= x <= 500,
            "discount": lambda x: 0 < x < 100,
        }[op](value)
        if not valid:
            return _err(str(_("Enter a valid number.")))

    price_list = _get_or_create_default_price_list()
    existing_ids = set(orm.ProductVariant.objects.filter(id__in=ids).values_list("id", flat=True))
    entries = {e.product_variant_id: e for e in PriceListEntryModel.objects.filter(price_list=price_list, product_variant_id__in=ids)}
    service = pricing_composition.build_set_price()
    updated, skipped = [], []
    try:
        with transaction.atomic():
            for vid in ids:
                if vid not in existing_ids:
                    skipped.append({"id": str(vid), "reason": "not_found"})
                    continue
                e = entries.get(vid)
                result = bulk_new_prices(op, value, e.base_price_amount if e else None, e.compare_at_price_amount if e else None)
                if isinstance(result, str):
                    skipped.append({"id": str(vid), "reason": result})
                    continue
                new_price, new_old = result
                if e is not None and e.base_price_amount == new_price and e.compare_at_price_amount == new_old:
                    updated.append({"id": str(vid), "price": str(new_price), "old_price": str(new_old) if new_old is not None else None,
                                    "base_price": str(e.cost_price_amount) if e.cost_price_amount is not None else None})
                    continue
                service.execute(
                    price_list_id=price_list.id, product_variant_id=vid, base_amount=new_price, currency=price_list.currency,
                    cost_amount=e.cost_price_amount if e else None, sale_amount=e.sale_price_amount if e else None, compare_at_amount=new_old,
                )
                updated.append({"id": str(vid), "price": str(new_price), "old_price": str(new_old) if new_old is not None else None,
                                "base_price": str(e.cost_price_amount) if e and e.cost_price_amount is not None else None})
    except (PriceListArchived, ConflictError) as exc:
        return _err(str(exc), status=409)
    return JsonResponse({"success": True, "data": {"updated": updated, "skipped": skipped}})
