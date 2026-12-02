"""
"Rate us on the map" -- a day after an online order reaches the customer, one short Telegram/inbox message with
⭐ Google and ⭐ Yandex buttons (the shop's map cards). Local search ranks shops by their map reviews, and NutriZone
had almost none.

Rules (Google / Yandex review policies):
  * no reward of any kind -- coins are only for reviews on our own site (rewards.py);
  * every delivered customer is asked, never only the happy ones (no "review gating"); an unhappy one is also told
    to write to the chat so the problem gets fixed;
  * one ask per customer per `place_repeat_days` (default 180), delivered `place_after_hours`..`place_until_hours`
    ago (default 24..72 h); the hourly task runs 10:00-19:59 Tashkent only.
Settings: ReviewRequestSettings (Dashboard → Sharhlar → Sharh so'rovi).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from django.utils import timezone

KIND = "place_review"


@dataclass
class PlaceAsk:
    customer_id: object
    order_id: object
    order_number: str


def due(now: datetime | None = None) -> list[PlaceAsk]:
    from apps.notifications.infrastructure.models import NotificationModel
    from apps.ordering.infrastructure.models import OrderModel, OrderStatusHistoryEntryModel
    from apps.ordering.infrastructure.replenishment import EARNED_ORDER_STATUSES
    from apps.reviews.infrastructure.models import ReviewRequestSettings

    cfg = ReviewRequestSettings.load()
    if not cfg.place_enabled or not (cfg.google_review_url or cfg.yandex_review_url):
        return []
    now = now or timezone.now()
    after = timedelta(hours=cfg.place_after_hours)
    until = max(timedelta(hours=cfg.place_until_hours), after + timedelta(hours=1))
    received: dict = {}
    rows = (OrderStatusHistoryEntryModel.objects.filter(to_status__in=EARNED_ORDER_STATUSES, changed_at__gte=now - until - timedelta(days=30))
            .order_by("changed_at").values_list("order_id", "changed_at"))
    for order_id, at in rows:
        received.setdefault(order_id, at)  # the first delivered/completed moment
    window = {oid for oid, at in received.items() if now - until <= at <= now - after}
    if not window:
        return []
    orders = list(OrderModel.objects.filter(id__in=window, status__in=EARNED_ORDER_STATUSES, customer_id__isnull=False)
                  .values_list("id", "customer_id", "order_number"))
    asked = set(NotificationModel.objects.filter(kind=KIND, recipient_id__in={c for _o, c, _n in orders},
                                                 created_at__gte=now - timedelta(days=cfg.place_repeat_days)).values_list("recipient_id", flat=True))
    asks: dict = {}
    for order_id, customer_id, number in sorted(orders, key=lambda o: received[o[0]], reverse=True):  # the latest order per customer
        if customer_id in asked or customer_id in asks:
            continue
        asks[customer_id] = PlaceAsk(customer_id, order_id, number)
    return list(asks.values())


def send(now: datetime | None = None) -> int:
    from apps.notifications.infrastructure.notify import notify
    from apps.reviews.infrastructure.models import ReviewRequestSettings

    cfg = ReviewRequestSettings.load()
    link = cfg.google_review_url or cfg.yandex_review_url
    sent = 0
    for ask in due(now):
        # one row per (customer, order); the repeat window above keeps it to one ask per customer
        notify(ask.customer_id, KIND, {"order": ask.order_number}, link=link, dedupe_key=f"{KIND}:{ask.customer_id}:{ask.order_id}")
        sent += 1
    return sent
