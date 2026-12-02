"""Map review ask (place_reviews.py): Google + Yandex buttons a day after delivery, once per customer, never rewarded."""
from __future__ import annotations

import uuid
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.ordering.infrastructure import place_reviews as pr

pytestmark = pytest.mark.django_db
NOW = timezone.now()
ADDR = dict(currency="UZS", shipping_recipient_name="X", shipping_line1="X", shipping_city="X", shipping_country_code="UZ",
            billing_recipient_name="X", billing_line1="X", billing_city="X", billing_country_code="UZ")


def _order(customer, hours_ago, status="delivered"):
    from apps.ordering.infrastructure.models import OrderModel, OrderStatusHistoryEntryModel

    order = OrderModel.objects.create(order_number=f"ORD-{uuid.uuid4().hex[:8].upper()}", status=status, customer_id=customer, **ADDR)
    OrderStatusHistoryEntryModel.objects.create(order=order, from_status="shipped", to_status="delivered", changed_at=NOW - timedelta(hours=hours_ago))
    return order


def test_asks_a_day_after_delivery_once_per_customer():
    a, b, c, d = (uuid.uuid4() for _ in range(4))
    older, latest = _order(a, 50), _order(a, 30)  # two orders: one ask, about the latest
    _order(b, 5)  # too soon
    _order(c, 100)  # too late
    _order(d, 30, status="returned")  # not kept
    asks = pr.due(NOW)
    assert [(x.customer_id, x.order_id) for x in asks] == [(a, latest.id)]
    assert older.id != latest.id


def test_task_sends_google_and_yandex_buttons_without_any_reward(django_capture_on_commit_callbacks):
    from apps.identity.infrastructure.models import User
    from apps.notifications.infrastructure.models import NotificationModel
    from apps.notifications.infrastructure.notify import telegram_keyboard
    from apps.ordering.infrastructure.tasks import place_review_requests

    user = User.objects.create(id=uuid.uuid4(), phone_number=f"+99893{uuid.uuid4().int % 10**7:07d}", status="active", full_name="Map Test")
    order = _order(user.id, 26)
    with django_capture_on_commit_callbacks(execute=True):
        assert place_review_requests() == 1
    with django_capture_on_commit_callbacks(execute=True):
        assert place_review_requests() == 0  # asked already: the repeat window keeps it to one
    _order(user.id, 25)  # a second order the next day: still not asked again
    with django_capture_on_commit_callbacks(execute=True):
        assert place_review_requests() == 0
    row = NotificationModel.objects.get(recipient_id=user.id, kind="place_review")
    assert order.order_number in row.i18n["uz"]["title"] and "Google" in row.i18n["ru"]["body"]
    assert "coin" not in row.body.lower() and "chegirma" not in row.body.lower()
    buttons = telegram_keyboard(row, "uz")[0]
    assert [b["text"] for b in buttons] == ["⭐ Google", "⭐ Yandex"]
    assert "placeid=ChIJk3KlsR9frjgRpScJnyLjlR4" in buttons[0]["url"] and "131858117404" in buttons[1]["url"]


def test_switched_off_asks_nobody():
    from apps.reviews.infrastructure.models import ReviewRequestSettings

    cfg = ReviewRequestSettings.load()
    cfg.place_enabled = False
    cfg.save()
    _order(uuid.uuid4(), 30)
    assert pr.due(NOW) == []


def test_schedule_is_seeded():
    from django_celery_beat.models import PeriodicTask

    task = PeriodicTask.objects.get(task="ordering.place_review_requests")
    assert task.enabled and task.crontab.hour == "10-19"
