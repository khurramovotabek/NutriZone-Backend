"""A placed order holds its units at once: the last unit can't be ordered twice, and a part the main warehouse lacks
must still be free at a branch (ORD-2AC4A52945: a pending order held nothing until the operator's call)."""
from __future__ import annotations

import uuid

import pytest
from django.test import override_settings

from apps.cart.infrastructure.stock_guard import OutOfStock, hold_for_order
from apps.products.infrastructure import models as p_models
from apps.products.tests.stock_helpers import location, put_stock
from apps.stores.infrastructure import online_fulfilment
from apps.stores.infrastructure.availability import sellable
from apps.stores.infrastructure.models import StoreProductStock

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _variant():
    product = p_models.Product.objects.create(id=uuid.uuid4(), status="published")
    return p_models.ProductVariant.objects.create(id=uuid.uuid4(), product=product, sku=f"SKU-{uuid.uuid4().hex[:6]}", weight_value=1, weight_unit="kg")


@override_settings(CART_STOCK_GUARD=True)
def test_the_order_reserves_its_units_at_the_warehouse():
    warehouse = location("Sklad", kind="warehouse")
    variant = _variant()
    put_stock(variant.id, 3, store=warehouse)

    hold_for_order("ORD-HOLD-1", [(variant.id, 2)])

    row = StoreProductStock.objects.get(store=warehouse, product_variant=variant)
    assert (row.quantity, row.reserved_quantity) == (3, 2)
    assert sellable([variant.id])[variant.id] == 1
    assert online_fulfilment.reserved_for("ORD-HOLD-1") == {(warehouse.id, variant.id): 2}


@override_settings(CART_STOCK_GUARD=True)
def test_the_last_unit_cannot_be_ordered_twice():
    warehouse = location("Sklad", kind="warehouse")
    variant = _variant()
    put_stock(variant.id, 1, store=warehouse)

    hold_for_order("ORD-FIRST", [(variant.id, 1)])
    with pytest.raises(OutOfStock) as exc:
        hold_for_order("ORD-SECOND", [(variant.id, 1)])
    assert exc.value.shortages[0]["available"] == 0
    assert online_fulfilment.reserved_for("ORD-SECOND") == {}


@override_settings(CART_STOCK_GUARD=True)
def test_a_unit_only_a_branch_has_is_still_orderable():
    location("Sklad", kind="warehouse")
    branch = location("Filial")
    variant = _variant()
    put_stock(variant.id, 1, store=branch)

    hold_for_order("ORD-BRANCH", [(variant.id, 1)])  # staff ship it from the branch; nothing to reserve at the warehouse


@override_settings(CART_STOCK_GUARD=True)
def test_part_at_the_warehouse_and_the_rest_nowhere_is_refused():
    warehouse = location("Sklad", kind="warehouse")
    variant = _variant()
    put_stock(variant.id, 1, store=warehouse)

    with pytest.raises(OutOfStock):
        hold_for_order("ORD-TOO-MANY", [(variant.id, 2)])


@override_settings(CART_STOCK_GUARD=True)
def test_holding_twice_is_harmless_and_confirming_does_not_double_reserve():
    warehouse = location("Sklad", kind="warehouse")
    variant = _variant()
    put_stock(variant.id, 2, store=warehouse)

    hold_for_order("ORD-AGAIN", [(variant.id, 1)])
    hold_for_order("ORD-AGAIN", [(variant.id, 1)])
    online_fulfilment.StoresStockBridge().reserve("ORD-AGAIN", [(variant.id, 1)])  # what ConfirmOrder does later

    assert StoreProductStock.objects.get(store=warehouse, product_variant=variant).reserved_quantity == 1


@override_settings(CART_STOCK_GUARD=True)
def test_cancelling_gives_the_units_back():
    warehouse = location("Sklad", kind="warehouse")
    variant = _variant()
    put_stock(variant.id, 1, store=warehouse)

    hold_for_order("ORD-CANCEL", [(variant.id, 1)])
    online_fulfilment.release("ORD-CANCEL")

    assert sellable([variant.id])[variant.id] == 1


@override_settings(CART_STOCK_GUARD=False)
def test_switched_off_with_the_stock_guard():
    warehouse = location("Sklad", kind="warehouse")
    variant = _variant()
    put_stock(variant.id, 0, store=warehouse)

    hold_for_order("ORD-OFF", [(variant.id, 5)])
