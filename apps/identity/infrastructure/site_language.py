"""
The language the customer reads the storefront in -> `User.language`.

Every customer-facing message that leaves the site (Telegram notifications, login codes, payment
reminders, loyalty news) is written in `User.language`. That field used to be set only by the Telegram
bot's language picker, so a shopper browsing nutrizone.uz/ru got Uzbek messages. The storefront now tells
the backend which language the shopper is using with the `X-Client-Locale` header (the `nz_locale` cookie /
the /ru, /en address), and the last language the customer actually used wins.

Only the explicit header counts -- never Accept-Language (browser default, often English).
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

LANGS = ("uz", "ru", "en")
HEADER = "X-Client-Locale"


def from_request(request) -> str | None:
    raw = (request.headers.get(HEADER) or "").strip().lower()[:5]
    return raw if raw in LANGS else None


def _value(lang) -> str:
    return getattr(lang, "value", lang) or ""


def remember(user_id, lang: str | None, current=None) -> bool:
    """Store `lang` as the customer's language when it differs from `current`. Never raises."""
    if lang not in LANGS or _value(current) == lang:
        return False
    try:
        from apps.identity.infrastructure.models import User

        return bool(User.objects.filter(id=user_id).exclude(language=lang).update(language=lang))
    except Exception:  # a language preference must never break the request that carried it
        logger.exception("site_language: could not store %s for %s", lang, user_id)
        return False


def remember_for_phone(phone_number: str, lang: str | None) -> bool:
    """Before a login code is sent: the code message should already be in the language the login page is in."""
    if lang not in LANGS or not phone_number:
        return False
    try:
        from apps.identity.infrastructure.models import User

        phone = "".join(ch for ch in str(phone_number) if ch.isdigit() or ch == "+")
        return bool(User.objects.filter(phone_number=phone).exclude(language=lang).update(language=lang))
    except Exception:
        logger.exception("site_language: could not store %s for a phone", lang)
        return False
