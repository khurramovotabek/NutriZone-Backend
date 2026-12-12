"""
One stock rule for every way of buying (website, Mini App, Telegram bot): a cart line may not ask for more than the
WMS can sell (on hand minus reserved at active locations -- the same numbers the storefront shows). A variant with no
stock row anywhere counts as 0. Switched by settings.CART_STOCK_GUARD (off in tests unless a test turns it on).
"""
from __future__ import annotations


class OutOfStock(Exception):
    def __init__(self, available: int, shortages: list[dict] | None = None):
        super().__init__(f"Only {available} in stock.")
        self.available = available
        self.shortages = shortages or []


def shortages(lines) -> list[dict]:
    """[(variant_id, qty)] -> [{product_variant_id, requested, available}] for the lines the warehouse can't cover."""
    from django.conf import settings

    from apps.stores.infrastructure.availability import sellable

    if not getattr(settings, "CART_STOCK_GUARD", True):
        return []
    wanted: dict = {}
    for variant_id, qty in lines:
        wanted[variant_id] = wanted.get(variant_id, 0) + int(qty)
    if not wanted:
        return []
    have = sellable(list(wanted))
    return [{"product_variant_id": str(v), "requested": q, "available": have.get(v, 0)} for v, q in wanted.items() if q > have.get(v, 0)]


def assert_in_stock(variant_id, quantity: int) -> None:
    short = shortages([(variant_id, quantity)])
    if short:
        raise OutOfStock(short[0]["available"], short)


def hold_for_order(order_number: str, lines) -> None:
    """Holds the units for a just-placed order, in the order's own transaction. A pending order used to hold nothing
    until staff confirmed it, so the last unit could be ordered twice, or counted away under an order waiting for its
    call (ORD-2AC4A52945, 2026-12-12). Reserves what the fulfilment location has (the pickup branch, else the main
    warehouse); a part it lacks must still be free elsewhere (staff ship it from a branch), otherwise OutOfStock rolls
    the order back -- that is the second of two customers racing for the last unit."""
    from django.conf import settings
    from django.db import transaction

    from common.exceptions import ConflictError
    from apps.stores.infrastructure import online_fulfilment
    from apps.stores.infrastructure.availability import sellable

    if not getattr(settings, "CART_STOCK_GUARD", True):
        return
    wanted: dict = {}
    for variant_id, qty in lines:
        wanted[variant_id] = wanted.get(variant_id, 0) + int(qty)
    if not wanted or online_fulfilment.fulfilment_store() is None:
        return
    try:
        with transaction.atomic():
            missing = online_fulfilment.reserve(order_number, list(wanted.items()), actor="checkout")
    except ConflictError:  # another checkout took the units between our read and our lock
        missing = [{"variant_id": vid, "short": qty} for vid, qty in wanted.items()]
    if not missing:
        return
    have = sellable([m["variant_id"] for m in missing])  # this order's own reservation is already subtracted
    short = [
        {"product_variant_id": str(m["variant_id"]), "requested": wanted[m["variant_id"]], "available": max(0, wanted[m["variant_id"]] - m["short"] + have.get(m["variant_id"], 0))}
        for m in missing
        if have.get(m["variant_id"], 0) < m["short"]
    ]
    if short:
        raise OutOfStock(min(s["available"] for s in short), short)
