"""
Search analytics: one row per normalized search term (what shoppers asked the catalog for).

Feeds the storefront's "popular searches" and the dashboard's Qidiruv tahlili page -- above all the terms that
found nothing, which are demand the store does not yet meet. Rows are upserted with F() increments (one cheap
write per submitted search; typing-ahead previews are not recorded).
"""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _


class SearchTerm(models.Model):
    term = models.CharField(max_length=120, unique=True, verbose_name=_("Qidiruv"))  # smart_search.normalize()d
    display = models.CharField(max_length=120, verbose_name=_("Ko'rinishi"))  # the latest spelling a shopper typed
    searches = models.PositiveIntegerField(default=0, verbose_name=_("Qidirilgan"))
    zero_results = models.PositiveIntegerField(default=0, verbose_name=_("Natijasiz"))
    last_results = models.PositiveIntegerField(default=0, verbose_name=_("Oxirgi natija"))
    last_locale = models.CharField(max_length=8, blank=True, default="")
    first_seen = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(db_index=True)

    class Meta:
        app_label = "search"
        db_table = "search_terms"
        verbose_name = _("Qidiruv so'rovi")
        verbose_name_plural = _("Qidiruv tahlili")
        indexes = [models.Index(fields=["-searches"], name="search_terms_searches_idx")]

    def __str__(self) -> str:  # pragma: no cover
        return self.display


class SearchTermDay(models.Model):
    """One term on one Tashkent day: lets Qidiruv tahlili answer "what did people search between 1 and 12 December".
    Written by repositories.record() next to the all-time SearchTerm counters (history starts 2026-12-13)."""

    term = models.ForeignKey(SearchTerm, on_delete=models.CASCADE, related_name="days")
    day = models.DateField(db_index=True)
    searches = models.PositiveIntegerField(default=0)
    zero_results = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = "search"
        db_table = "search_term_days"
        verbose_name = _("Qidiruv kuni")
        verbose_name_plural = _("Qidiruv kunlari")
        constraints = [models.UniqueConstraint(fields=["term", "day"], name="uq_search_term_day")]

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.term_id} {self.day}"
