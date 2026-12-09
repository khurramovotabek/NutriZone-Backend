"""
Automatic posts to the shop's Telegram channel (@nutrizonepit): new products, discounts, back in stock.

Runs every 15 minutes (task telegram_bot.channel_autopost). Each event becomes a regular TelegramPost
(source new / sale / restock, unique dedupe_key) and is sent by posts.send -- so auto posts show up in
Dashboard → Telegram → Postlar with their delivery result, exactly like hand-made ones.
Guards: off until enabled; products published before it was enabled are never "new"; quiet hours;
at most `max_per_run` posts per run; one post per event (dedupe_key).
Calm channel (2026-12-02): at most `events_per_day` event posts a day, none within `event_gap_minutes` of another
channel post or of the next daily slot, silent by default -- and when `digest_min`+ events wait (a stock sync or a big
Kirim makes dozens of products "new" at once) they go out as ONE «🆕 Yangi kelganlar» post that covers them all
(TelegramPost.bundle holds the event keys, so they are never posted one by one later).
"""
from __future__ import annotations

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from django.db import IntegrityError
from django.utils import timezone
from django.utils.html import escape

logger = logging.getLogger("nutrizone.telegram_bot.channel_autopost")
TZ = ZoneInfo("Asia/Tashkent")


def money(value) -> str:
    try:
        return f"{int(float(value)):,}".replace(",", " ")
    except (TypeError, ValueError):
        return ""


def _brand_names(cards: list[dict]) -> dict:
    from apps.products.infrastructure.models import BrandTranslation

    ids = {c.get("brand_id") for c in cards if c.get("brand_id")}
    rows = BrandTranslation.objects.filter(brand_id__in=ids).values_list("brand_id", "locale_code", "name")
    out: dict = {}
    for bid, loc, name in rows:
        if loc == "uz" or str(bid) not in out:
            out[str(bid)] = name
    return out


def caption(kind: str, card: dict, brand: str = "") -> str:
    """Telegram-HTML caption (≤ 1024 visible chars) for one product event, in Uzbek -- the channel's language."""
    name = f"<b>{escape(card.get('name') or '')}</b>"
    brand_line = f"🏷 {escape(brand)}\n" if brand else ""
    price = money(card.get("price"))
    old = money(card.get("compare_at_price"))
    pct = card.get("discount_percent") or 0
    price_line = (f"💰 <s>{old}</s> → <b>{price} so'm</b>  (−{pct}%)" if old and pct else f"💰 Narxi: <b>{price} so'm</b>") if price else ""
    stock = "✅ Omborda bor" if card.get("stock_status") == "in_stock" else ""
    rating = f"⭐ {card['rating_average']:.1f} ({card['rating_count']} ta baho)" if card.get("rating_count") else ""
    head = {
        "new": "🆕 <b>Yangi mahsulot!</b>",
        "sale": f"🔥 <b>Chegirma −{pct}%</b> — cheklangan muddat!",
        "restock": "📦 <b>Yana sotuvda!</b> Kutganlar uchun yaxshi xabar.",
    }[kind]
    lines = [head, "", name, brand_line.rstrip("\n"), "", price_line, stock, rating, "", "🚚 Tez yetkazib berish · 🏪 Do'kondan olib ketish", "🪙 Har xariddan NutriZone coin"]
    return "\n".join(x for i, x in enumerate(lines) if x or (i and lines[i - 1])).strip()


def _quiet(settings_row, now: datetime) -> bool:
    hour = now.astimezone(TZ).hour
    a, b = settings_row.quiet_from, settings_row.quiet_to
    return (a <= hour or hour < b) if a > b else (a <= hour < b)


def _channel(settings_row) -> str:
    if settings_row.channel.strip():
        return settings_row.channel.strip()
    from apps.telegram_bot.infrastructure.admin import _default_channel

    return _default_channel()


def candidates(settings_row, cat: tuple[list, list[dict]] | None = None, *, touch_flags: bool = True) -> list[tuple[str, dict, str]]:
    """(kind, card, dedupe_key) for every event not posted yet. Also refreshes the stock flags.
    `cat`: a daily_posts.catalogue() already read in this request.
    touch_flags=False (the Dashboard preview): read-only -- the panel used to flip the flags itself, so a product back
    in stock was "seen" by whoever opened the page and the runner never posted its "Yana sotuvda"."""
    from apps.telegram_bot.infrastructure.daily_posts import catalogue
    from apps.telegram_bot.infrastructure.models import ProductStockFlag, TelegramPost

    products, card_list = cat or catalogue()
    cards = {c["id"]: c for c in card_list}
    posted = set(TelegramPost.objects.filter(dedupe_key__isnull=False).values_list("dedupe_key", flat=True))
    for keys in TelegramPost.objects.filter(source="digest").values_list("bundle", flat=True):
        posted.update(keys or [])
    flags = {str(f.product_id): f for f in ProductStockFlag.objects.filter(product_id__in=[p.id for p in products])}
    out = []
    for p in products:
        card = cards.get(str(p.id))
        if not card or not card.get("price"):
            continue
        in_stock = card.get("stock_status") == "in_stock"
        flag = flags.get(str(p.id))
        if flag is None:
            if touch_flags:
                ProductStockFlag.objects.create(product_id=p.id, in_stock=in_stock)  # first sight: remember, don't post
        elif flag.in_stock != in_stock:
            if in_stock and settings_row.restock:
                out.append(("restock", card, f"restock:{p.id}:{timezone.now():%Y%m%d}"))
            if touch_flags:
                ProductStockFlag.objects.filter(pk=p.id).update(in_stock=in_stock, changed_at=timezone.now())
        if not in_stock:
            continue
        if settings_row.new_products and settings_row.enabled_at and p.created_at >= settings_row.enabled_at:
            out.append(("new", card, f"new:{p.id}"))
        pct = card.get("discount_percent") or 0
        if settings_row.discounts and pct >= settings_row.min_discount:
            out.append(("sale", card, f"sale:{p.id}:{pct}:{int(float(card['price']))}"))
    # one event per product (restock > new > sale); a sale already shown in a recent new/restock post (same price) is not reposted
    from datetime import timedelta

    recent = {}
    for pid, body in TelegramPost.objects.filter(source__in=("new", "restock"), created_at__gte=timezone.now() - timedelta(days=7)).values_list("product_id", "body"):
        recent.setdefault(str(pid), []).append(body)
    order = {"restock": 0, "new": 1, "sale": 2}
    seen, unique = set(), []
    for kind, card, key in sorted(out, key=lambda e: order[e[0]]):
        if key in posted or card["id"] in seen:
            continue
        if kind == "sale" and any(f"{money(card['price'])} so'm" in b for b in recent.get(card["id"], [])):
            continue
        seen.add(card["id"])
        unique.append((kind, card, key))
    return unique


def run(now: datetime | None = None) -> dict:
    from apps.products.infrastructure.models import Product
    from apps.telegram_bot.infrastructure import posts
    from apps.telegram_bot.infrastructure.models import ChannelAutoPostSettings, TelegramPost, TelegramPostStatus

    now = now or timezone.now()
    s = ChannelAutoPostSettings.get()
    if not s.enabled:
        return {"skipped": "disabled"}
    channel = _channel(s)
    if not channel:
        return {"skipped": "no channel"}
    events = candidates(s)  # refresh stock flags even during quiet hours
    if _quiet(s, now):
        return {"skipped": "quiet hours", "pending": len(events)}
    if not events:
        return {"queued": 0, "pending": 0}
    busy = _busy(s, channel, now)
    if busy:
        return {"skipped": busy, "pending": len(events)}
    brands = _brand_names([c for _k, c, _d in events])
    if s.digest_min and len(events) >= s.digest_min:
        return _post_digest(s, channel, events, brands, now)
    room = s.max_per_run if not s.events_per_day else min(s.max_per_run, 1)
    queued = 0
    for kind, card, key in events[:room]:
        product = Product.objects.filter(pk=card["id"]).first()
        try:
            post = TelegramPost.objects.create(
                title=f"Avto: {dict(new='Yangi', sale='Chegirma', restock='Yana sotuvda')[kind]} — {card['name'][:80]}",
                body=caption(kind, card, brands.get(str(card.get("brand_id")), "")), product=product,
                to_channel=True, channel=channel, source=kind, dedupe_key=key, created_by="Avtopost", status=TelegramPostStatus.DRAFT,
                silent=s.events_silent,
            )
        except IntegrityError:
            continue
        posts.queue(post)
        queued += 1
    return {"queued": queued, "pending": max(len(events) - queued, 0)}


EVENT_SOURCES = ("new", "sale", "restock", "digest")
DIGEST_LINES = 8


def _busy(s, channel: str, now: datetime) -> str:
    """Why an event post must wait now ('' = it may go): today's cap reached, or too close to another channel post."""
    from datetime import timedelta

    from apps.telegram_bot.infrastructure.models import ChannelPostSlot, TelegramPost

    local = now.astimezone(TZ)
    if s.events_per_day:
        day_start = local.replace(hour=0, minute=0, second=0, microsecond=0)
        done = TelegramPost.objects.filter(to_channel=True, source__in=EVENT_SOURCES, created_at__gte=day_start).exclude(status="failed").count()
        if done >= s.events_per_day:
            return "daily limit"
    if s.event_gap_minutes:
        gap = timedelta(minutes=s.event_gap_minutes)
        recent = TelegramPost.objects.filter(to_channel=True, channel=channel).exclude(status__in=("draft", "failed"))
        if recent.filter(created_at__gte=now - gap).exists() or recent.filter(sent_at__gte=now - gap).exists():
            return "too close to the last post"
        if recent.filter(scheduled_at__range=(now, now + gap)).exists():
            return "a scheduled post is coming"
        if s.daily_enabled:
            for slot in ChannelPostSlot.objects.filter(is_active=True):
                at = datetime.combine(local.date(), slot.time, tzinfo=TZ)
                if now <= at < now + gap:
                    return "a daily slot is coming"
    return ""


def digest_body(events: list, brands: dict) -> str:
    from django.conf import settings

    base = (getattr(settings, "FRONTEND_URL", "") or "").rstrip("/")
    lines = ["🆕 <b>Yangi kelganlar</b>", "", f"Do'konimizga {len(events)} ta mahsulot keldi:", ""]
    for _kind, card, _key in events[:DIGEST_LINES]:
        name = escape(card.get("name") or "")
        label = f'<a href="{base}/products/{card["slug"]}">{name}</a>' if base.startswith("https://") and card.get("slug") else name
        price = money(card.get("price"))
        lines.append(f"• {label}" + (f" — {price} so'm" if price else ""))
    if len(events) > DIGEST_LINES:
        lines.append(f"…va yana {len(events) - DIGEST_LINES} ta")
    lines += ["", "🚚 Tez yetkazib berish · 🏪 Do'kondan olib ketish"]
    return "\n".join(lines)


def _post_digest(s, channel: str, events: list, brands: dict, now: datetime) -> dict:
    from django.conf import settings

    from apps.telegram_bot.infrastructure import posts
    from apps.telegram_bot.infrastructure.models import TelegramPost, TelegramPostStatus

    base = (getattr(settings, "FRONTEND_URL", "") or "").rstrip("/")
    buttons = [{"text": "🆕 Barcha yangi mahsulotlar", "url": f"{base}/products?sort=-created_at"}] if base.startswith("https://") else []
    try:
        post = TelegramPost.objects.create(
            title=f"Avto: Yangi kelganlar — {len(events)} ta", body=digest_body(events, brands), buttons=buttons,
            to_channel=True, channel=channel, source="digest", dedupe_key=f"digest:{now.astimezone(TZ):%Y%m%d%H%M}",
            bundle=[key for _k, _c, key in events], created_by="Avtopost", status=TelegramPostStatus.DRAFT, silent=s.events_silent,
        )
    except IntegrityError:
        return {"queued": 0, "pending": len(events)}
    posts.queue(post)
    return {"queued": 1, "digest": len(events), "pending": 0}
