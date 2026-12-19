"""A new sign-in on a device closes that device's sessions idle for over a week (without a token-reuse record)."""
from __future__ import annotations

import uuid
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.identity.domain.entities import UserSession
from apps.identity.domain.enums import DeviceType
from apps.identity.infrastructure import models as orm
from apps.identity.infrastructure.repositories import DjangoUserSessionRepository

pytestmark = pytest.mark.django_db
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile Safari/604.1"
DESKTOP = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"


def _user():
    return orm.User.objects.create(id=uuid.uuid4(), phone_number=f"+99890{uuid.uuid4().int % 10000000:07d}", status="active")


def _sign_in(user, ua=UA, idle_days=0):
    now = timezone.now()
    s = DjangoUserSessionRepository().create(UserSession(
        id=uuid.uuid4(), user_id=user.id, device_id=None, device_name=None, device_type=DeviceType.WEB,
        refresh_token_hash=uuid.uuid4().hex, ip_address="203.0.113.5", user_agent=ua,
        last_activity=now, expires_at=now + timedelta(days=30),
    ))
    if idle_days:
        orm.UserSession.objects.filter(id=s.id).update(last_activity=now - timedelta(days=idle_days))
    return s.id


def test_new_sign_in_closes_week_idle_sessions_on_the_same_device_only():
    user = _user()
    stale = _sign_in(user, idle_days=10)
    recent = _sign_in(user, idle_days=2)
    other_device = _sign_in(user, ua=DESKTOP, idle_days=10)
    fresh = _sign_in(user)
    open_ids = set(orm.UserSession.objects.filter(user=user, revoked_at__isnull=True).values_list("id", flat=True))
    assert open_ids == {recent, other_device, fresh}
    assert orm.UserSession.objects.get(id=stale).revoked_at is not None
    assert not orm.RevokedTokenRecord.objects.filter(session_id=stale).exists()  # no "token reuse" alarm later
