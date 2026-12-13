"""Sotuvlar tarixi + the shared period bar: buckets, filters, previous period, page, export, legacy period params."""
from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from django.contrib.auth import get_user_model
from django.test import Client, RequestFactory
from django.utils import timezone

from apps.platform.infrastructure import business_analytics as ba
from apps.platform.infrastructure import period_filter
from apps.platform.infrastructure import sales_history as sh

pytestmark = [pytest.mark.django_db]
TZ = ZoneInfo("Asia/Tashkent")


def _catalog():
    from apps.products.infrastructure.models import Brand, BrandTranslation, Category, CategoryTranslation, Product, ProductVariant

    sport = Category.objects.create()
    whey = Category.objects.create(parent=sport)
    vit = Category.objects.create()
    for c, n in ((sport, "Sport"), (whey, "Whey"), (vit, "Vitaminlar")):
        CategoryTranslation.objects.create(category=c, locale_code="uz", name=n, slug=f"{n.lower()}-{uuid.uuid4().hex[:5]}")
    on = Brand.objects.create()
    BrandTranslation.objects.create(brand=on, locale_code="uz", name="Optimum", slug=f"on-{uuid.uuid4().hex[:5]}")
    p_whey = Product.objects.create(category=whey, brand=on)
    p_vit = Product.objects.create(category=vit)
    v_whey = ProductVariant.objects.create(product=p_whey, sku=f"GW-{uuid.uuid4().hex[:5]}")
    v_vit = ProductVariant.objects.create(product=p_vit, sku=f"D3-{uuid.uuid4().hex[:5]}")
    return {"sport": sport, "whey": whey, "vit": vit, "on": on, "v_whey": v_whey, "v_vit": v_vit}


def _sale(when, lines, branch=None):
    from apps.pos.infrastructure.models import SaleLineItemModel, SaleModel

    total = sum(price * qty for _v, price, qty in lines)
    sale = SaleModel.objects.create(branch_id=branch or uuid.uuid4(), cashier_id=uuid.uuid4(), status="completed", channel="store", completed_at=when,
                                    payment_method="cash", payments=[{"method": "cash", "amount": str(total)}])
    for v, price, qty in lines:
        SaleLineItemModel.objects.create(sale=sale, product_id=v.product_id, product_variant_id=v.id, quantity=qty, unit_price_amount=price, unit_price_currency="UZS")
    return sale


def _order(when, v, price, status="delivered"):
    from apps.ordering.infrastructure.models import OrderLineItemModel, OrderModel

    addr = {f"{k}_{f}": val for k in ("shipping", "billing") for f, val in (("recipient_name", "T"), ("line1", "x"), ("city", "Toshkent"), ("country_code", "UZ"))}
    o = OrderModel.objects.create(order_number=f"ORD-{uuid.uuid4().hex[:6].upper()}", status=status, placed_at=when, **addr)
    OrderLineItemModel.objects.create(order=o, product_variant_id=v.id, quantity=1, unit_price_amount=price)
    return o


def _at(d: date, h=12):
    return datetime(d.year, d.month, d.day, h, tzinfo=TZ)


class TestPeriods:
    def test_new_presets(self):
        now = datetime(2026, 12, 10, 15, 0, tzinfo=TZ)  # Thursday
        w = ba.period("this_week", now=now)
        assert w.first_day == date(2026, 12, 7) and w.prev_start == datetime(2026, 11, 30, tzinfo=TZ)
        y = ba.period("this_year", now=now)
        assert y.first_day == date(2026, 1, 1) and y.prev_start == datetime(2025, 1, 1, tzinfo=TZ)
        assert ba.period("90d", now=now).days == 90

    def test_buckets_cut_by_the_period(self):
        p = ba.period("custom", date_from="2026-12-01", date_to="2026-12-12")
        keys, labels = ba.buckets(p, "week")
        assert keys == [date(2026, 11, 30), date(2026, 12, 7)] and labels == ["01.12–06.12", "07.12–12.12"]
        keys, labels = ba.buckets(ba.period("custom", date_from="2026-10-15", date_to="2026-12-02"), "month")
        assert labels == ["okt 2026", "noy 2026", "dek 2026"]
        assert ba.auto_grain(ba.period("90d")) == "week"

    def test_legacy_params_and_links_keep_other_filters(self):
        rf = RequestFactory()
        assert period_filter.from_request(rf.get("/x", {"days": "7"})).key == "7d"
        assert period_filter.from_request(rf.get("/x", {"range": "this_month"})).key == "this_month"
        p = period_filter.from_request(rf.get("/x", {"from": "2026-12-01", "to": "2026-12-12"}))
        assert (p.key, p.first_day, p.last_day) == ("custom", date(2026, 12, 1), date(2026, 12, 12))
        req = rf.get("/x", {"p": "7d", "store": "abc", "page": "3"})
        bar = period_filter.bar(req, period_filter.from_request(req), grains=True)
        month = next(x for x in bar["presets"] if x["key"] == "this_month")
        assert "store=abc" in month["url"] and "page=" not in month["url"] and "p=this_month" in month["url"]
        assert ("store", "abc") in bar["hidden"] and ("page", "3") not in bar["hidden"]
        assert "from=" in bar["prev_url"] and [g["key"] for g in bar["grains"]] == ["day", "week", "month"]


class TestBuild:
    def test_days_weeks_filters_and_previous_period(self):
        c = _catalog()
        _sale(_at(date(2026, 12, 2)), [(c["v_whey"], Decimal("500000"), 1), (c["v_vit"], Decimal("100000"), 2)])
        _sale(_at(date(2026, 12, 9)), [(c["v_vit"], Decimal("150000"), 1)])
        _order(_at(date(2026, 12, 9)), c["v_whey"], Decimal("450000"))
        _order(_at(date(2026, 12, 10)), c["v_whey"], Decimal("999000"), status="processing")  # placed, not revenue
        _sale(_at(date(2026, 11, 20)), [(c["v_whey"], Decimal("300000"), 1)])  # previous period (19.11–30.11)
        p = ba.period("custom", date_from="2026-12-01", date_to="2026-12-12")

        d = sh.build(p, sh.Filters(), "day")
        assert d["totals"]["revenue"] == Decimal("1300000") and d["totals"]["purchases"] == 3
        assert d["totals"]["pos"] == Decimal("850000") and d["totals"]["online"] == Decimal("450000")
        assert d["prev_totals"]["revenue"] == Decimal("300000") and d["changes"]["revenue"]["dir"] == "up"
        by_label = {r["label"]: r for r in d["rows"]}
        assert by_label["09.12"]["revenue"] == Decimal("600000") and by_label["09.12"]["online"] == Decimal("450000")
        assert by_label["10.12"]["placed"] == 1 and by_label["10.12"]["revenue"] == 0

        w = sh.build(p, sh.Filters(), "week")
        assert [r["revenue"] for r in w["rows"]] == [Decimal("700000"), Decimal("600000")]

        whey = sh.build(p, sh.Filters(category_id=c["sport"].id), "day")  # parent category includes whey below it
        assert whey["totals"]["revenue"] == Decimal("950000") and whey["totals"]["purchases"] == 2
        assert sh.build(p, sh.Filters(brand_id=c["on"].id, channel="pos"), "day")["totals"]["revenue"] == Decimal("500000")
        assert sh.build(p, sh.Filters(channel="online"), "day")["totals"]["revenue"] == Decimal("450000")
        assert [x["name"] for x in d["categories"]][:2] == ["Whey", "Vitaminlar"]


class TestPage:
    def _client(self, **flags):
        user = get_user_model().objects.create_user(username=f"u{uuid.uuid4().hex[:6]}", password="x", is_staff=True, **flags)
        c = Client()
        c.force_login(user)
        return c

    def test_page_export_and_permissions(self):
        c = _catalog()
        _sale(timezone.now() - timedelta(days=2), [(c["v_whey"], Decimal("123000"), 1)])
        client = self._client(is_superuser=True)
        for q in ("", "?p=7d&g=day", "?p=90d&g=week", "?p=this_year&g=month", "?p=custom&from=2026-12-01&to=2026-12-12",
                  f"?p=30d&category={c['sport'].id}&brand={c['on'].id}&channel=pos", "?p=nonsense&store=bad&category=bad"):
            r = client.get(f"/django-admin/analytics/sales/{q}")
            assert r.status_code == 200, q
        body = client.get("/django-admin/analytics/sales/?p=30d").content.decode()
        assert "Sotuvlar tarixi" in body and "nzpb" in body and "123 000" in body
        x = client.get("/django-admin/analytics/sales/export.xlsx?p=30d")
        assert x.status_code == 200 and x["Content-Type"].startswith("application/vnd.openxmlformats")
        assert self._client().get("/django-admin/analytics/sales/").status_code == 403


class TestPeriodBarEverywhere:
    """Every Analitika page takes the same ?p= presets and a free ?from=&to= range (e.g. 1-12 December) and shows the bar."""

    def test_pages_take_presets_and_free_ranges(self):
        from django.urls import reverse

        user = get_user_model().objects.create_user(username=f"s{uuid.uuid4().hex[:6]}", password="x", is_staff=True, is_superuser=True)
        client = Client()
        client.force_login(user)
        names = ("nz_analytics", "nz_sales_history", "nz_reports", "nz_branch_report", "nz_chat_report", "nz_wms_reports")
        for name in names:
            url = reverse(f"admin:{name}")
            for q in ("?p=this_week", "?p=90d", "?p=custom&from=2026-12-01&to=2026-12-12", "?from=2026-12-01&to=2026-12-12", "?days=7"):
                r = client.get(url + q)
                assert r.status_code == 200, (name, q)
                assert "nzpb" in r.content.decode(), (name, q)
            body = client.get(url + "?p=custom&from=2026-12-01&to=2026-12-12").content.decode()
            assert "01.12–12.12.2026" in body and "2026-12-01" in body, name
        assert client.get(reverse("admin:nz_branch_report_xlsx") + "?p=custom&from=2026-12-01&to=2026-12-12").status_code == 200
        assert client.get(reverse("admin:nz_wms_reports") + "?p=this_month&export=xlsx").status_code == 200
        assert client.get(reverse("admin:nz_reports_sales_export") + "?p=custom&from=2026-12-01&to=2026-12-12").status_code == 200


class TestPeriodBarOnOtherPages:
    """Home, carts, payments, visitors, devices, customer map and POS reports take the same presets and free ranges."""

    def test_pages_render_with_any_period(self):
        from django.urls import reverse

        from apps.identity.infrastructure.models import VisitorDay, VisitorDevice

        dev = VisitorDevice.objects.create(key=uuid.uuid4().hex, device_class="mobile", os="Android", browser="Chrome", first_seen=datetime(2026, 12, 3, 10, tzinfo=TZ),
                                           last_seen=timezone.now())
        VisitorDay.objects.create(device=dev, day=date(2026, 12, 3))
        user = get_user_model().objects.create_user(username=f"s{uuid.uuid4().hex[:6]}", password="x", is_staff=True, is_superuser=True)
        client = Client()
        client.force_login(user)
        pages = [reverse("admin:index"), reverse("admin:cart_cartmodel_changelist") + "?view=insights&", reverse("admin:payment_paymentmodel_changelist"),
                 reverse("admin:identity_visitordevice_changelist"), reverse("admin:identity_device_changelist"), reverse("admin:nz_geo_customers"),
                 reverse("admin:pos_salemodel_reports")]
        for url in pages:
            sep = "&" if url.endswith("&") else "?"
            base = url.rstrip("&")
            for q in ("p=this_week", "p=custom&from=2026-12-01&to=2026-12-12", "from=2026-12-01&to=2026-12-12"):
                r = client.get(f"{base}{sep if sep == '?' else '&'}{q}")
                assert r.status_code == 200, (url, q, r.status_code, r.get("Location"))
                assert "nzpb" in r.content.decode(), (url, q)
        # legacy links still work
        for url in (reverse("admin:cart_cartmodel_changelist") + "?view=insights&days=7", reverse("admin:payment_paymentmodel_changelist") + "?days=90",
                    reverse("admin:identity_visitordevice_changelist") + "?period=all", reverse("admin:nz_geo_customers") + "?p=365d",
                    reverse("admin:pos_salemodel_reports") + "?period=month", reverse("admin:index") + "?p=month"):
            assert client.get(url).status_code == 200, url
        j = client.get(reverse("admin:nz_geo_customers_json") + "?p=custom&from=2026-12-01&to=2026-12-12").json()
        assert j["period_label"].startswith("01.12")
        assert client.get(reverse("admin:payment_paymentmodel_analytics_xlsx") + "?p=custom&from=2026-12-01&to=2026-12-12").status_code == 200

    def test_visitors_count_the_days_in_the_window(self):
        from apps.identity.infrastructure import visitors as v
        from apps.identity.infrastructure.models import VisitorDay, VisitorDevice

        now = timezone.now()
        a = VisitorDevice.objects.create(key=uuid.uuid4().hex, device_class="mobile", os="iOS", first_seen=datetime(2026, 11, 20, tzinfo=TZ), last_seen=now)
        b = VisitorDevice.objects.create(key=uuid.uuid4().hex, device_class="desktop", os="Windows", first_seen=datetime(2026, 12, 5, tzinfo=TZ), last_seen=now)
        VisitorDay.objects.create(device=a, day=date(2026, 11, 20))
        VisitorDay.objects.create(device=a, day=date(2026, 12, 20))  # seen again later: not in 1-12 December
        VisitorDay.objects.create(device=b, day=date(2026, 12, 5), hits=3)
        s = v.stats(start=date(2026, 12, 1), end=date(2026, 12, 12))
        assert (s["total"], s["new"], s["visits"]) == (1, 1, 3)
        assert v.stats(start=date(2026, 11, 1), end=date(2026, 12, 31))["total"] == 2


class TestSearchByPeriod:
    def test_daily_rows_and_period_page(self):
        from django.urls import reverse

        from apps.search.infrastructure import repositories
        from apps.search.infrastructure.models import SearchTerm, SearchTermDay

        repositories.record("kreatin", 5)
        repositories.record("kreatin", 0)
        repositories.record("omega 3", 2)
        t = SearchTerm.objects.get(term__startswith="kreatin")
        day = SearchTermDay.objects.get(term=t)
        assert (day.day, day.searches, day.zero_results) == (timezone.localdate(), 2, 1)
        SearchTermDay.objects.create(term=t, day=date(2026, 12, 2), searches=7, zero_results=0)

        user = get_user_model().objects.create_user(username=f"s{uuid.uuid4().hex[:6]}", password="x", is_staff=True, is_superuser=True)
        client = Client()
        client.force_login(user)
        url = reverse("admin:search_searchterm_changelist")
        body = client.get(url + "?p=custom&from=2026-12-01&to=2026-12-12").content.decode()
        assert "nzpb" in body and "kreatin" in body and "omega" not in body.split("nzpb-all")[1]
        for q in ("", "?p=7d", "?p=this_month&nz=missing", "?p=30d&o=-3", "?from=2026-12-01&to=2026-12-12&q=kre"):
            r = client.get(url + q)
            assert r.status_code == 200, (q, r.get("Location"))
