"""The /stores hero stats agree: "open now" counts only the stores the current search covers (city / near me)."""
from __future__ import annotations

import uuid
from unittest import mock

import pytest
from rest_framework.test import APIClient

from apps.identity.infrastructure import models as identity_orm
from apps.stores.infrastructure.models import Store

pytestmark = pytest.mark.django_db


def _store(name, city, lat, lng):
    owner = identity_orm.User.objects.create(id=uuid.uuid4(), phone_number=f"+99890{uuid.uuid4().int % 10000000:07d}", full_name="Owner", status="active")
    return Store.objects.create(id=uuid.uuid4(), owner=owner, name=name, slug=f"s-{uuid.uuid4().hex[:6]}", city=city, latitude=lat, longitude=lng, status="active")


def test_open_now_count_follows_the_near_me_and_city_filters():
    _store("Yunusobod", "Toshkent", 41.36, 69.28)
    _store("Chilonzor", "Toshkent", 41.28, 69.20)
    _store("Samarqand", "Samarqand", 39.65, 66.96)
    with mock.patch.object(Store, "is_open_now", return_value=True):
        everything = APIClient().get("/api/v1/stores").json()
        near = APIClient().get("/api/v1/stores", {"lat": 41.31, "lng": 69.28}).json()
        city = APIClient().get("/api/v1/stores", {"city": "Samarqand"}).json()

    def stats(body):
        data = body.get("data", body)
        return data["count"], data["open_now_count"]

    assert stats(everything) == (3, 3)
    assert stats(near) == (2, 2)  # Samarqand is ~270 km away: neither listed nor counted as "open"
    assert stats(city) == (1, 1)
