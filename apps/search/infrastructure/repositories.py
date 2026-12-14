"""Recording and reading search terms (apps/search/infrastructure/models.py::SearchTerm)."""
from __future__ import annotations

import logging
from datetime import timedelta

from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

logger = logging.getLogger("nutrizone.app")

MIN_LEN, MAX_LEN = 2, 120
POPULAR_CACHE_KEY = "search:popular:v1"
POPULAR_TTL = 600
POPULAR_WINDOW_DAYS = 30


def record(raw_query: str, results: int, locale: str = "") -> None:
    """Count one submitted search. Never raises -- analytics must not break search."""
    from apps.products.infrastructure.smart_search import normalize
    from apps.search.infrastructure.models import SearchTerm

    display = " ".join((raw_query or "").split())[:MAX_LEN]
    term = normalize(display)[:MAX_LEN]
    if len(term) < MIN_LEN:
        return
    if results == 0:
        results = _catalogue_matches(display)
    now = timezone.now()
    zero = 1 if results == 0 else 0
    try:
        updated = SearchTerm.objects.filter(term=term).update(
            searches=F("searches") + 1, zero_results=F("zero_results") + zero, last_results=results, display=display, last_locale=locale, last_seen=now,
        )
        if not updated:
            try:
                with transaction.atomic():
                    SearchTerm.objects.create(term=term, display=display, searches=1, zero_results=zero, last_results=results, last_locale=locale, last_seen=now)
            except IntegrityError:  # a concurrent first search of the same term won the insert
                SearchTerm.objects.filter(term=term).update(searches=F("searches") + 1, zero_results=F("zero_results") + zero, last_results=results, last_seen=now)
    except Exception:  # noqa: BLE001
        logger.exception("Could not record search term")
        return
    _record_day(term, zero, now)


def _catalogue_matches(query: str) -> int:
    """How many products the term finds in the whole catalogue, without the shopper's filters. A search inside a
    category, brand or price range can come back empty although the shop sells the thing ("omega" inside Proteinlar):
    counted as "Topilmadi" that filled the Dashboard's missing-demand list with omega, bcaa and whey (2026-12-14).
    Uses the in-memory smart-search index -- no database query. Never raises."""
    try:
        from apps.products.infrastructure.smart_search import search

        return len(search(query).product_ids)
    except Exception:  # noqa: BLE001
        logger.exception("Could not re-check a zero-result search")
        return 0


MISSING_RECHECK_KEY = "search:missing-recheck:v1"


def refresh_missing(limit: int = 400) -> int:
    """Terms listed as "Topilmadi" that the catalogue finds today (the product was added, a synonym learned, or the
    empty result came from the shopper's filters) get their current result count -- so the Dashboard's
    missing-demand list shows only what the shop really lacks. At most once per 10 minutes; never raises."""
    from apps.search.infrastructure.models import SearchTerm

    if not cache.add(MISSING_RECHECK_KEY, 1, 600):
        return 0
    fixed = 0
    try:
        for pk, display in SearchTerm.objects.filter(last_results=0).order_by("-last_seen").values_list("pk", "display")[:limit]:
            found = _catalogue_matches(display)
            if found:
                fixed += SearchTerm.objects.filter(pk=pk, last_results=0).update(last_results=found)
    except Exception:  # noqa: BLE001
        logger.exception("Could not re-check missing search terms")
    return fixed


def _record_day(term: str, zero: int, now) -> None:
    """The same search on its Tashkent day (SearchTermDay) -- for date-filtered search analytics."""
    from apps.search.infrastructure.models import SearchTerm, SearchTermDay

    try:
        term_id = SearchTerm.objects.filter(term=term).values_list("id", flat=True).first()
        if term_id is None:
            return
        day = timezone.localdate(now)
        if not SearchTermDay.objects.filter(term_id=term_id, day=day).update(searches=F("searches") + 1, zero_results=F("zero_results") + zero):
            try:
                with transaction.atomic():
                    SearchTermDay.objects.create(term_id=term_id, day=day, searches=1, zero_results=zero)
            except IntegrityError:
                SearchTermDay.objects.filter(term_id=term_id, day=day).update(searches=F("searches") + 1, zero_results=F("zero_results") + zero)
    except Exception:  # noqa: BLE001
        logger.exception("Could not record search day")


def _chip_worthy(display: str) -> bool:
    """A short search word makes a suggestion chip; a pasted product title ("EthicSport Citrulline — limon ta'mi,
    210 g"), a phone number or a barcode does not."""
    text = display.strip()
    return (2 <= len(text) <= 28 and len(text.split()) <= 3 and not any(ch in text for ch in "—–,()|/®™")
            and not text.replace(" ", "").isdigit())


def popular(limit: int = 8) -> list[str]:
    """Most searched terms of the last 30 days that currently find products -- the storefront's suggestion chips."""
    from apps.search.infrastructure.models import SearchTerm

    terms = cache.get(POPULAR_CACHE_KEY)
    if terms is None:
        since = timezone.now() - timedelta(days=POPULAR_WINDOW_DAYS)
        rows = SearchTerm.objects.filter(last_seen__gte=since, last_results__gt=0).order_by("-searches", "-last_seen").values_list("display", flat=True)[:80]
        terms, seen = [], set()
        for display in rows:
            key = display.strip().lower()
            if _chip_worthy(display) and key not in seen:
                seen.add(key)
                terms.append(display.strip())
            if len(terms) == 20:
                break
        cache.set(POPULAR_CACHE_KEY, terms, POPULAR_TTL)
    return terms[:limit]
