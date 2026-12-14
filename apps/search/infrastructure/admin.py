"""
Qidiruv tahlili -- what shoppers search the catalog for (SearchTerm), on the shared premium list.

The "Topilmadi" tab is the point of the page: terms people keep searching that currently find nothing are demand
the store doesn't meet yet (a product to stock, or a missing name/synonym). Read-only: rows are written by search.
"""
from __future__ import annotations

from datetime import timedelta
from urllib.parse import quote

from django.contrib import admin
from django.db.models import Count, Q, Sum
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from apps.platform.infrastructure import premium_admin as ui
from apps.platform.infrastructure.premium_admin import PremiumListMixin
from apps.products.infrastructure.catalog_form_ui import storefront_url
from apps.search.infrastructure.models import SearchTerm
from apps.platform.infrastructure.excel_export import Col, ExcelExportMixin

TABS = {"missing": Q(last_results=0), "recent": None}


@admin.register(SearchTerm)
class SearchTermAdmin(ExcelExportMixin, PremiumListMixin, admin.ModelAdmin):
    excel_title = "Qidiruv so'zlari"
    excel_columns = [Col("So'z", "display", 30), Col("Qidirilgan", "searches", 11, number=True), Col("Topilmagan marta", "zero_results", 14, number=True),
                     Col("Oxirgi natija", "last_results", 12), Col("Til", "last_locale", 6), Col("Birinchi", "first_seen", 17), Col("Oxirgi", "last_seen", 17)]

    list_display = ("display", "last_results", "zero_results", "last_seen", "searches")
    search_fields = ("display", "term")
    ordering = ("-searches", "-last_seen")
    list_per_page = 50
    actions = None

    nz_icon, nz_tone, nz_title = "fa-magnifying-glass-chart", "#0891b2", "Qidiruv tahlili"
    nz_subtitle = "Mijozlar katalogdan nimani qidirmoqda. «Topilmadi» — qidirilgan, lekin do'konda yo'q narsalar: yangi mahsulot yoki yetishmayotgan nom/sinonim uchun signal."
    nz_columns = (("So'rov", ""), ("Holat", ""), ("Natijalar", "r"), ("Natijasiz", "r"), ("Oxirgi marta", ""), ("Qidirilgan", "r"))
    nz_grid = "minmax(240px,3fr) 140px 100px 110px 150px 110px"
    nz_search = "So'rov…"
    nz_empty = ("Hali qidiruv yo'q", "Mijozlar katalogda qidirganda bu yerda paydo bo'ladi.")
    nz_sorts = (("Ko'p qidirilgan", ""), ("Yaqinda", "-4"), ("Ko'p natijasiz", "-3"))

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    # ---------------------------------------------------------------- period (SearchTermDay rows, since 2026-12-13)
    PERIOD_PARAMS = ("p", "from", "to", "days", "range", "period")

    @staticmethod
    def _window(request):
        """The picked period, or None for all time (the default: daily rows only exist since 2026-12-13)."""
        return getattr(request, "nz_search_window", None)

    def changelist_view(self, request, extra_context=None):
        from apps.platform.infrastructure import business_analytics as ba
        from apps.search.infrastructure.repositories import refresh_missing

        refresh_missing()
        from apps.platform.infrastructure import period_filter

        picked = any(request.GET.get(k) for k in ("p", "from"))
        bp = period_filter.from_request(request, default="30d") if picked else None
        bar = period_filter.bar(request, bp or ba.period("30d"))
        if bp is None:  # all time: no chip is lit
            bar["presets"] = [{**x, "on": False} for x in bar["presets"]]
            bar["custom_on"] = False
            bar["title"], bar["range"], bar["compare"], bar["running"] = "Butun davr", "barcha qidiruvlar", "", False
        request.nz_search_window = bp
        request.nz_search_bar = bar
        if any(k in request.GET for k in self.PERIOD_PARAMS):  # ours, not ChangeList lookups
            request.GET = request.GET.copy()
            for k in self.PERIOD_PARAMS:
                request.GET.pop(k, None)
        return super().changelist_view(request, extra_context)

    def nz_panel(self, request):
        from django.template.loader import render_to_string

        bar = getattr(request, "nz_search_bar", None)
        if not bar:
            return ""
        w = self._window(request)
        all_link = format_html('<a class="nzpb-all{}" href="{}"><i class="fas fa-infinity" aria-hidden="true"></i> Butun davr</a>', "" if w else " is-on", reverse("admin:search_searchterm_changelist"))
        note = "" if w is None else mark_safe('<p class="nzi-muted" style="margin:6px 2px 0">Kunlik hisob 13.12.2026 dan boshlab yuritiladi.</p>')
        return format_html('<div class="nzsr-period">{}{}{}</div>', mark_safe(render_to_string("admin/includes/period_bar.html", {"bar": bar})), all_link, note)

    def get_ordering(self, request):
        if self._window(request) is not None and "o" not in request.GET:
            return ("-p_searches", "-last_seen")
        return super().get_ordering(request)

    def get_queryset(self, request):
        w = self._window(request)
        # with a period, ModelAdmin's own get_queryset would order by the -p_searches annotation before it exists
        qs = super().get_queryset(request) if w is None else self.model._default_manager.get_queryset()
        if w is not None:
            day_q = Q(days__day__gte=w.first_day, days__day__lte=w.last_day)
            qs = (qs.annotate(p_searches=Sum("days__searches", filter=day_q), p_zero=Sum("days__zero_results", filter=day_q))
                  .filter(p_searches__gt=0).order_by("-p_searches", "-last_seen"))
        tab = request.GET.get("nz")
        if tab == "missing":
            qs = qs.filter(last_results=0)
        elif tab == "recent":
            qs = qs.filter(last_seen__gte=timezone.now() - timedelta(days=7))
        return qs

    def get_changelist(self, request, **kwargs):
        from django.contrib.admin.views.main import ChangeList

        class _CL(ChangeList):
            def get_filters_params(self, params=None):  # `nz` is the tab shortcut, applied in get_queryset
                out = super().get_filters_params(params)
                out.pop("nz", None)
                return out

        return _CL

    def nz_href(self, obj):
        return storefront_url(f"/products?q={quote(obj.display)}") or "#"

    def nz_stats(self, request):
        w = self._window(request)
        if w is not None:
            return self._period_stats(request, w)
        week = timezone.now() - timedelta(days=7)
        agg = SearchTerm.objects.aggregate(total=Sum("searches"), terms=Count("id"), missing=Count("id", filter=Q(last_results=0)),
                                           missing_searches=Sum("searches", filter=Q(last_results=0)), week=Count("id", filter=Q(last_seen__gte=week)))
        base = reverse("admin:search_searchterm_changelist")
        top_missing = SearchTerm.objects.filter(last_results=0).order_by("-searches").first()
        return [ui.stat_card("Qidiruvlar", agg["total"] or 0, "#0891b2", "fa-magnifying-glass", f"{agg['terms']} xil so'rov", href=base),
                ui.stat_card("Topilmadi", agg["missing"], "#e11d48" if agg["missing"] else "#64748b", "fa-circle-question",
                             f"eng ko'p: «{top_missing.display[:24]}»" if top_missing else "hammasi topilyapti", href=f"{base}?nz=missing"),
                ui.stat_card("Yo'qotilgan talab", agg["missing_searches"] or 0, "#f59e0b", "fa-hand-holding-dollar", "marta natijasiz qidirildi", href=f"{base}?nz=missing"),
                ui.stat_card("7 kunda", agg["week"], "#16a34a", "fa-clock-rotate-left", "xil so'rov qidirildi", href=f"{base}?nz=recent")]

    def _period_stats(self, request, w):
        from apps.search.infrastructure.models import SearchTermDay

        def agg(a, b):
            rows = SearchTermDay.objects.filter(day__gte=a, day__lte=b)
            return rows.aggregate(total=Sum("searches"), zero=Sum("zero_results"), terms=Count("term", distinct=True))

        cur = agg(w.first_day, w.last_day)
        span = (w.last_day - w.first_day).days + 1
        prev = agg(w.first_day - timedelta(days=span), w.first_day - timedelta(days=1))
        missing = (SearchTermDay.objects.filter(day__gte=w.first_day, day__lte=w.last_day).values("term").annotate(s=Sum("searches"), z=Sum("zero_results"))
                   .filter(z__gt=0).order_by("-z"))
        top = missing.first()
        top_name = SearchTerm.objects.filter(id=top["term"]).values_list("display", flat=True).first() if top else None
        total, before = cur["total"] or 0, prev["total"] or 0
        trend = f"oldingi davr: {before}" + (f" · {round((total - before) * 100 / before):+d}%" if before else "")
        zero_share = round((cur["zero"] or 0) * 100 / total) if total else 0
        return [ui.stat_card("Qidiruvlar", total, "#0891b2", "fa-magnifying-glass", trend),
                ui.stat_card("Xil so'rovlar", cur["terms"] or 0, "#6366f1", "fa-list", w.range_text()),
                ui.stat_card("Natijasiz qidiruv", cur["zero"] or 0, "#e11d48" if cur["zero"] else "#64748b", "fa-circle-question",
                             f"{zero_share}% · eng ko'p: «{top_name[:22]}»" if top_name else f"{zero_share}% qidiruvlar"),
                ui.stat_card("Topilmagan so'zlar", missing.count(), "#f59e0b", "fa-hand-holding-dollar", "shu davrda natijasiz qidirilgan")]

    def nz_tabs(self, request):
        week = timezone.now() - timedelta(days=7)
        return ui.tabs_for(request, "nz", [("", "Barchasi", SearchTerm.objects.count()),
                                           ("missing", "Topilmadi", SearchTerm.objects.filter(last_results=0).count()),
                                           ("recent", "7 kun", SearchTerm.objects.filter(last_seen__gte=week).count())],
                           {"missing": "#e11d48", "recent": "#16a34a"})

    def nz_row(self, t):
        found = t.last_results > 0
        period = getattr(t, "p_searches", None) is not None
        searches, zero = (t.p_searches, t.p_zero or 0) if period else (t.searches, t.zero_results)
        share = round(zero * 100 / searches) if searches else 0
        return [format_html('<span class="nzi-user"><span class="nzi-av" style="--c:{}"><i class="fas {}" aria-hidden="true"></i></span><span><b>{}</b><small>{}</small></span></span>',
                            "#0891b2" if found else "#e11d48", "fa-magnifying-glass" if found else "fa-circle-question", t.display, t.term),
                ui.chip("Natija bor", "#16a34a", "fa-check") if found else ui.chip("Topilmadi", "#e11d48", "fa-xmark"),
                format_html("<b>{}</b>", t.last_results),
                format_html("{}<small class=\"nzi-muted\"> · {}%</small>", zero, share) if zero else ui.muted("0"),
                format_html("<small>{}</small>", ui.ago(t.last_seen)),
                format_html("<b>{}</b>{}", searches, format_html('<small class="nzi-muted"> / {} jami</small>', t.searches) if period else "")]
