"""
Dashboard → Analitika → Sotuvlar tarixi: sales over any period, stepped by day / week / month, filtered by channel,
branch, category (with everything below it) and brand, against the previous equal period.

Numbers are the Analitika page's own (business_analytics._base): store receipts net of refunds + delivered/completed
online orders, by the time of sale (receipt close / order placement). With a category or brand filter only the
matching product lines count, so a receipt adds the part of it that is that category / brand.
"""
from __future__ import annotations

import uuid
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from django.db.models import F, Sum
from django.utils import timezone

from apps.platform.infrastructure import business_analytics as ba

ZERO = Decimal("0")
CHANNELS = {"all": "Barcha kanallar", "pos": "Do'konlar (kassa)", "online": "Onlayn"}


@dataclass(frozen=True)
class Filters:
    channel: str = "all"
    store_id: uuid.UUID | None = None
    category_id: uuid.UUID | None = None
    brand_id: uuid.UUID | None = None

    @property
    def by_product(self) -> bool:
        return bool(self.category_id or self.brand_id)

    @property
    def active(self) -> bool:
        return self.channel != "all" or bool(self.store_id) or self.by_product


def _uuid(v) -> uuid.UUID | None:
    try:
        return uuid.UUID(str(v)) if v else None
    except ValueError:
        return None


def filters_from(request) -> Filters:
    q = request.GET
    return Filters(channel=q.get("channel") if q.get("channel") in CHANNELS else "all", store_id=_uuid(q.get("store")),
                   category_id=_uuid(q.get("category")), brand_id=_uuid(q.get("brand")))


# ---------------------------------------------------------------- catalogue lookups


def _translated(model, field, ids=None) -> dict:
    out: dict = {}
    qs = model.objects.all() if ids is None else model.objects.filter(**{f"{field}__in": ids})
    for row in qs.values(field, "locale_code", "name"):
        if row["name"] and (row[field] not in out or row["locale_code"] == "uz"):
            out[row[field]] = row["name"]
    return out


def category_choices() -> list[dict]:
    """Every category as a tree-ordered option ("— " per level), for the filter."""
    from apps.products.infrastructure.models import Category, CategoryTranslation

    rows = list(Category.objects.values("id", "parent_id", "sort_order"))
    names = _translated(CategoryTranslation, "category_id")
    kids: dict = defaultdict(list)
    for r in rows:
        kids[r["parent_id"]].append(r)
    out: list[dict] = []

    def walk(parent, depth):
        for r in sorted(kids.get(parent, []), key=lambda x: (x["sort_order"], names.get(x["id"], ""))):
            out.append({"id": r["id"], "name": names.get(r["id"], "—"), "label": f"{'— ' * depth}{names.get(r['id'], '—')}"})
            if depth < 6:
                walk(r["id"], depth + 1)

    walk(None, 0)
    return out


def brand_choices() -> list[dict]:
    from apps.products.infrastructure.models import Brand, BrandTranslation

    names = _translated(BrandTranslation, "brand_id")
    return sorted(({"id": b, "name": names.get(b, "—")} for b in Brand.objects.values_list("id", flat=True)), key=lambda x: x["name"].lower())


def store_choices() -> list:
    from apps.stores.infrastructure.models import Store

    return list(Store.objects.filter(kind="store").exclude(status="inactive").order_by("name"))


def _subtree(category_id) -> set:
    from apps.products.infrastructure.models import Category

    rows = list(Category.all_objects.values_list("id", "parent_id")) if hasattr(Category, "all_objects") else list(Category.objects.values_list("id", "parent_id"))
    kids: dict = defaultdict(list)
    for cid, parent in rows:
        kids[parent].append(cid)
    out, todo = set(), [category_id]
    while todo:
        c = todo.pop()
        if c not in out:
            out.add(c)
            todo.extend(kids.get(c, []))
    return out


def _product_meta(variant_ids, product_ids) -> tuple[dict, dict]:
    """(variant -> product, product -> {category_id, brand_id}) including soft-deleted rows (old sales keep them)."""
    from apps.products.infrastructure.models import Product, ProductVariant

    vm = getattr(ProductVariant, "all_objects", ProductVariant.objects)
    variant_product = dict(vm.filter(id__in=[v for v in variant_ids if v]).values_list("id", "product_id"))
    pids = set(variant_product.values()) | {p for p in product_ids if p}
    meta = {p["id"]: p for p in getattr(Product, "all_objects", Product.objects).filter(id__in=pids).values("id", "category_id", "brand_id")}
    return variant_product, meta


# ---------------------------------------------------------------- events


def _events(start, end, f: Filters) -> dict:
    """Every sale in [start, end) as an event {when, channel, store, amount, units, purchase, customer} plus product
    lines {variant, product, units, revenue} for the product tables -- after the channel / branch / product filters."""
    from apps.ordering.infrastructure.models import OrderLineItemModel
    from apps.pos.infrastructure.models import SaleLineItemModel

    base = ba._base(start, end, [f.store_id] if f.store_id else None)
    pos = base["kept"] if f.channel in ("all", "pos") else []
    online = base["earned"] if f.channel in ("all", "online") else []

    sale_lines = list(SaleLineItemModel.objects.filter(sale_id__in=[r["id"] for r in pos])
                      .values("sale_id", "product_id", "product_variant_id")
                      .annotate(q=Sum(F("quantity") - F("refunded_quantity")), rev=Sum(F("unit_price_amount") * (F("quantity") - F("refunded_quantity"))))) if pos else []
    order_lines = list(OrderLineItemModel.objects.filter(order_id__in=[o["id"] for o in online], status="active")
                       .values("order_id", "product_variant_id")
                       .annotate(q=Sum("quantity"), rev=Sum(F("unit_price_amount") * F("quantity") - F("discount_amount") + F("tax_amount")))) if online else []
    variant_product, meta = _product_meta([x["product_variant_id"] for x in sale_lines + order_lines], [x.get("product_id") for x in sale_lines])

    allowed_cats = _subtree(f.category_id) if f.category_id else None

    def product_of(line) -> uuid.UUID | None:
        return variant_product.get(line["product_variant_id"]) or line.get("product_id")

    def keep(line) -> bool:
        if not f.by_product:
            return True
        m = meta.get(product_of(line)) or {}
        if allowed_cats is not None and m.get("category_id") not in allowed_cats:
            return False
        return not (f.brand_id and m.get("brand_id") != f.brand_id)

    lines: list[dict] = []
    per_sale: dict = defaultdict(lambda: [ZERO, 0])
    for x in sale_lines:
        units = x["q"] or 0
        if units <= 0 or not keep(x):
            continue
        lines.append({"variant": x["product_variant_id"], "product": product_of(x), "units": units, "revenue": x["rev"] or ZERO})
        per_sale[x["sale_id"]][0] += x["rev"] or ZERO
        per_sale[x["sale_id"]][1] += units
    per_order: dict = defaultdict(lambda: [ZERO, 0])
    for x in order_lines:
        if not keep(x):
            continue
        lines.append({"variant": x["product_variant_id"], "product": product_of(x), "units": x["q"] or 0, "revenue": x["rev"] or ZERO})
        per_order[x["order_id"]][0] += x["rev"] or ZERO
        per_order[x["order_id"]][1] += x["q"] or 0

    events = []
    for r in pos:
        if f.by_product:
            if r["id"] not in per_sale:
                continue
            amount, units = per_sale[r["id"]]
        else:
            amount, units = r["revenue"], r["units"]
        events.append({"when": r["when"], "channel": "pos", "store": r["branch_id"], "amount": amount, "units": units,
                       "purchase": 1 if r["status"] == "completed" else 0, "customer": r["customer_id"]})
    for o in online:
        if f.by_product:
            if o["id"] not in per_order:
                continue
            amount, units = per_order[o["id"]]
        else:
            amount, units = o["amount"] or ZERO, o["units"] or 0
        events.append({"when": o["at"], "channel": "online", "store": o["fulfilment_store_id"], "amount": amount, "units": units,
                       "purchase": 1, "customer": o["customer_id"]})
    placed = [o for o in base["online"] if o["status"] not in ("draft",)] if f.channel in ("all", "online") and not f.by_product else []
    return {"events": events, "lines": lines, "meta": meta, "variant_product": variant_product, "placed": placed}


def _totals(events: list[dict]) -> dict:
    revenue = sum((e["amount"] for e in events), ZERO)
    purchases = sum(e["purchase"] for e in events)
    return {
        "revenue": revenue, "purchases": purchases, "units": sum(e["units"] for e in events),
        "average": (revenue / purchases).quantize(Decimal("1")) if purchases else ZERO,
        "pos": sum((e["amount"] for e in events if e["channel"] == "pos"), ZERO),
        "online": sum((e["amount"] for e in events if e["channel"] == "online"), ZERO),
        "customers": len({e["customer"] for e in events if e["customer"]}),
    }


def _rank(d: dict, names: dict, fallback: str, total: Decimal, limit: int = 10) -> list[dict]:
    rows = sorted(d.items(), key=lambda kv: -kv[1]["revenue"])[:limit]
    return [{"name": names.get(k, fallback), "revenue": v["revenue"], "units": v["units"],
             "share": round(float(v["revenue"] / total * 100), 1) if total else 0} for k, v in rows if v["revenue"]]


def build(p: ba.Period, f: Filters, grain: str) -> dict:
    from apps.products.infrastructure.models import BrandTranslation, CategoryTranslation

    cur = _events(p.start, p.end, f)
    prev = _events(p.prev_start, p.prev_end, f)
    keys, labels = ba.buckets(p, grain)
    index = {k: i for i, k in enumerate(keys)}

    def slot(dt):
        return index.get(ba.bucket_of(timezone.localtime(dt, ba.TZ).date(), grain))

    rows = [{"key": k, "label": labels[i], "revenue": ZERO, "pos": ZERO, "online": ZERO, "purchases": 0, "units": 0, "placed": 0,
             "customers": set(), "prev": ZERO} for i, k in enumerate(keys)]
    for e in cur["events"]:
        i = slot(e["when"])
        if i is None:
            continue
        row = rows[i]
        row["revenue"] += e["amount"]
        row[e["channel"]] += e["amount"]
        row["purchases"] += e["purchase"]
        row["units"] += e["units"]
        if e["customer"]:
            row["customers"].add(e["customer"])
    for o in cur["placed"]:
        i = slot(o["at"])
        if i is not None:
            rows[i]["placed"] += 1
    shift = p.start - p.prev_start
    for e in prev["events"]:
        i = slot(e["when"] + shift)
        if i is not None:
            rows[i]["prev"] += e["amount"]
    peak = max((r["revenue"] for r in rows), default=ZERO) or Decimal(1)
    for r in rows:
        r["customers"] = len(r["customers"])
        r["average"] = (r["revenue"] / r["purchases"]).quantize(Decimal("1")) if r["purchases"] else ZERO
        r["change"] = ba.change(r["revenue"], r["prev"])
        r["bar"] = int(r["revenue"] * 100 / peak)

    totals, prev_totals = _totals(cur["events"]), _totals(prev["events"])
    changes = {k: ba.change(totals[k], prev_totals[k]) for k in ("revenue", "purchases", "units", "average", "customers")}

    # product tables over the filtered lines
    agg: dict = {}
    for ln in cur["lines"]:
        key = ln["variant"] or ("p", ln["product"])
        a = agg.setdefault(key, {"variant": ln["variant"], "product": ln["product"], "units": 0, "revenue": ZERO})
        a["units"] += ln["units"]
        a["revenue"] += ln["revenue"]
    top = ba.top_products(agg, limit=15) if agg else []
    by_cat: dict = defaultdict(lambda: {"revenue": ZERO, "units": 0})
    by_brand: dict = defaultdict(lambda: {"revenue": ZERO, "units": 0})
    for ln in cur["lines"]:
        m = cur["meta"].get(ln["product"]) or {}
        for d, k in ((by_cat, m.get("category_id")), (by_brand, m.get("brand_id"))):
            d[k]["revenue"] += ln["revenue"]
            d[k]["units"] += ln["units"]
    line_total = sum((ln["revenue"] for ln in cur["lines"]), ZERO)
    categories = _rank(by_cat, _translated(CategoryTranslation, "category_id", [k for k in by_cat if k]), "Kategoriyasiz", line_total)
    brands = _rank(by_brand, _translated(BrandTranslation, "brand_id", [k for k in by_brand if k]), "Brendsiz", line_total)

    by_store: dict = defaultdict(lambda: {"revenue": ZERO, "units": 0})
    for e in cur["events"]:
        k = e["store"] if e["channel"] == "pos" or e["store"] else ("online",)
        by_store[k]["revenue"] += e["amount"]
        by_store[k]["units"] += e["units"]
    store_names = {s.id: s.name for s in store_choices()}
    store_names[("online",)] = "Onlayn (markaziy ombor)"
    stores = _rank(by_store, store_names, "Dashboard kassasi", totals["revenue"], limit=20)

    best = max(rows, key=lambda r: r["revenue"]) if rows and any(r["revenue"] for r in rows) else None
    active = [r for r in rows if r["revenue"]]
    return {
        "rows": rows, "totals": totals, "prev_totals": prev_totals, "changes": changes,
        "chart": {"labels": labels, "pos": [float(r["pos"]) for r in rows], "online": [float(r["online"]) for r in rows],
                  "previous": [float(r["prev"]) for r in rows], "purchases": [r["purchases"] for r in rows]},
        "top": top, "categories": categories, "brands": brands, "stores": stores,
        "best": best, "active_buckets": len(active), "buckets": len(rows),
        "per_bucket": (totals["revenue"] / len(rows)).quantize(Decimal("1")) if rows else ZERO,
    }
