import uuid
from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest
from django.utils import timezone

from apps.telegram_bot.infrastructure import channel_autopost
from apps.telegram_bot.infrastructure.models import ChannelAutoPostSettings, ProductStockFlag, TelegramPost

pytestmark = pytest.mark.django_db
NOON = datetime(2026, 10, 16, 12, 0, tzinfo=ZoneInfo("Asia/Tashkent"))


def _product(name="Gold Whey", price=Decimal("500000"), old=None):
    from apps.pricing.infrastructure import models as pricing
    from apps.products.infrastructure import models as p

    product = p.Product.objects.create(id=uuid.uuid4(), status="published")
    p.ProductTranslation.objects.create(id=uuid.uuid4(), product=product, locale_code="uz", name=name, slug=f"s-{uuid.uuid4().hex[:8]}")
    variant = p.ProductVariant.objects.create(id=uuid.uuid4(), product=product, sku=f"SKU-{uuid.uuid4().hex[:8]}", status="active", is_default=True)
    pl, _ = pricing.PriceListModel.objects.get_or_create(code="DEFAULT-UZS", defaults={"name": "Default", "currency": "UZS", "status": "active"})
    pricing.PriceListEntryModel.objects.create(price_list=pl, product_variant_id=variant.id, base_price_amount=price, compare_at_price_amount=old)
    return product, variant


def _settings(**kw):
    s = ChannelAutoPostSettings.get()
    calm_off = {"events_per_day": 0, "event_gap_minutes": 0, "digest_min": 0}  # the calm-channel guards have their own tests below
    for k, v in {"enabled": True, "channel": "@nutrizonepit", "enabled_at": timezone.now() - timedelta(days=1), **calm_off, **kw}.items():
        setattr(s, k, v)
    s.save()
    return s


def test_caption_shows_discount_and_price():
    text = channel_autopost.caption("sale", {"name": "Gold <Whey>", "price": "400000", "compare_at_price": "500000", "discount_percent": 20, "stock_status": "in_stock"}, "ON")
    assert "−20%" in text and "<s>500 000</s>" in text and "400 000 so'm" in text and "Gold &lt;Whey&gt;" in text and "ON" in text


def test_quiet_hours_wrap_midnight():
    s = ChannelAutoPostSettings(quiet_from=22, quiet_to=9)
    assert channel_autopost._quiet(s, NOON.replace(hour=23)) and channel_autopost._quiet(s, NOON.replace(hour=3))
    assert not channel_autopost._quiet(s, NOON)


def test_disabled_does_nothing():
    assert channel_autopost.run(NOON) == {"skipped": "disabled"}


def test_events_are_posted_once_and_restock_detected():
    _settings(max_per_run=10)
    product, _v = _product("Sale Whey", Decimal("400000"), Decimal("500000"))
    cards = lambda products, locale: [{"id": str(x.id), "name": "Sale Whey", "slug": "s", "brand_id": None, "price": "400000", "compare_at_price": "500000",  # noqa: E731
                                       "discount_percent": 20, "stock_status": state["stock"], "rating_count": 0} for x in products]
    state = {"stock": "out_of_stock"}
    with patch("apps.products.infrastructure.selectors._cards_with_price_and_rating", side_effect=cards), patch("apps.telegram_bot.infrastructure.posts.queue") as queue:
        assert channel_autopost.run(NOON)["queued"] == 0  # first sight while sold out: only the flag is stored
        assert ProductStockFlag.objects.get(pk=product.id).in_stock is False
        state["stock"] = "in_stock"
        r = channel_autopost.run(NOON)
        assert r["queued"] == 1 and queue.call_count == 1  # back in stock (one post per product per run)
        assert TelegramPost.objects.get(source="restock").to_channel is True
        assert "400 000 so'm" in TelegramPost.objects.get(source="restock").body  # the sale price rides along
        for _ in range(3):
            channel_autopost.run(NOON)
        # "new" (published after enabling) is still announced once; the sale is not repeated -- it was in the restock post
        assert sorted(TelegramPost.objects.values_list("source", flat=True)) == ["new", "restock"]


def test_settings_page_renders(admin_client):
    r = admin_client.get("/django-admin/telegram_bot/channelautopostsettings/", follow=True)
    assert r.status_code == 200 and "Kanal jadvali" in r.content.decode() and "Hodisa avtopostlari" in r.content.decode()


def test_opening_the_settings_page_does_not_swallow_a_restock(admin_client):
    """The page's "Navbatdagi avtopostlar" preview used to flip the stock flags itself: a product back in stock was
    marked as seen by whoever opened the Dashboard, and the runner then never posted its "Yana sotuvda"."""
    from django.core.cache import cache

    from apps.telegram_bot.infrastructure.admin import _PANEL_CATALOGUE_KEY

    _settings(max_per_run=10, new_products=False, discounts=False)
    product, _v = _product("Back Whey")
    ProductStockFlag.objects.create(product_id=product.id, in_stock=False)
    cache.delete(_PANEL_CATALOGUE_KEY)
    with patch("apps.products.infrastructure.selectors._cards_with_price_and_rating", side_effect=_in_stock_cards), \
            patch("apps.telegram_bot.infrastructure.posts.queue"):
        page = admin_client.get("/django-admin/telegram_bot/channelautopostsettings/", follow=True)
        assert page.status_code == 200 and "Yana sotuvda" in page.content.decode()  # previewed ...
        assert ProductStockFlag.objects.get(pk=product.id).in_stock is False  # ... but not consumed
        assert channel_autopost.run(NOON)["queued"] == 1
    assert TelegramPost.objects.filter(source="restock", product_id=product.id).exists()
    cache.delete(_PANEL_CATALOGUE_KEY)


# --- calm channel (2026-12-02): daily cap, spacing, digest, silence ---------------------------------------------------

def _in_stock_cards(products, locale):
    return [{"id": str(x.id), "name": f"Mahsulot {i}", "slug": f"m{i}", "brand_id": None, "price": "300000", "compare_at_price": None,
             "discount_percent": 0, "stock_status": "in_stock", "rating_count": 0} for i, x in enumerate(products)]


def _run_calm(now, **kw):
    with patch("apps.products.infrastructure.selectors._cards_with_price_and_rating", side_effect=_in_stock_cards), \
            patch("apps.telegram_bot.infrastructure.posts.queue") as queue:
        return channel_autopost.run(now), queue


def test_one_event_post_a_day_and_silent():
    _settings(events_per_day=1, event_gap_minutes=0, digest_min=0, max_per_run=10, daily_enabled=False)
    _product("A")
    _product("B")
    r, queue = _run_calm(timezone.now())
    assert r["queued"] == 1 and queue.call_count == 1
    assert TelegramPost.objects.get(source="new").silent is True
    r, queue = _run_calm(timezone.now())
    assert r == {"skipped": "daily limit", "pending": 1} and queue.call_count == 0


def test_event_waits_for_a_gap_after_another_channel_post():
    _settings(events_per_day=0, event_gap_minutes=120, digest_min=0, daily_enabled=False)
    _product("A")
    TelegramPost.objects.create(title="Jadval", body="x", to_channel=True, channel="@nutrizonepit", status="sent", source="daily",
                                sent_at=timezone.now() - timedelta(minutes=30))
    r, _q = _run_calm(timezone.now())
    assert r["skipped"] == "too close to the last post" and r["pending"] == 1


def test_event_does_not_land_right_before_a_daily_slot():
    s = _settings(events_per_day=0, event_gap_minutes=120, digest_min=0, daily_enabled=True)
    _product("A")
    from apps.telegram_bot.infrastructure.models import ChannelPostSlot

    ChannelPostSlot.objects.all().delete()
    ChannelPostSlot.objects.create(settings=s, time=(NOON + timedelta(minutes=60)).time(), kind="pick", heading="x")
    TelegramPost.objects.all().delete()
    r, _q = _run_calm(NOON)
    assert r["skipped"] == "a daily slot is coming"


def test_many_waiting_events_become_one_digest_and_are_never_reposted(settings):
    settings.FRONTEND_URL = "https://nutrizone.uz"
    _settings(events_per_day=1, event_gap_minutes=0, digest_min=3, daily_enabled=False)
    for name in "ABCD":
        _product(name)
    r, queue = _run_calm(timezone.now())
    assert r == {"queued": 1, "digest": 4, "pending": 0} and queue.call_count == 1
    post = TelegramPost.objects.get(source="digest")
    assert len(post.bundle) == 4 and post.silent and "4 ta mahsulot" in post.body and 'href="https://nutrizone.uz/products/m' in post.body
    assert post.buttons[0]["url"] == "https://nutrizone.uz/products?sort=-created_at"
    _settings(events_per_day=0, event_gap_minutes=0, digest_min=3, daily_enabled=False)  # lift the cap: nothing is left to post
    r, queue = _run_calm(timezone.now())
    assert r == {"queued": 0, "pending": 0} and not TelegramPost.objects.filter(source="new").exists()
