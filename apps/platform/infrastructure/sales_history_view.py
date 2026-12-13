"""Dashboard → Analitika → Sotuvlar tarixi (/django-admin/analytics/sales/): the page and its Excel export (sales_history.build)."""
from __future__ import annotations

import io

from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import render
from django.urls import reverse

from apps.platform.infrastructure import period_filter
from apps.platform.infrastructure import sales_history as sh
from apps.platform.infrastructure.analytics_view import can_view


def _context(request):
    p = period_filter.from_request(request, default="30d")
    grain = period_filter.grain_from_request(request, p)
    f = sh.filters_from(request)
    data = sh.build(p, f, grain)
    return p, grain, f, data


@staff_member_required
def sales_history_view(request):
    if not can_view(request.user):
        raise PermissionDenied
    p, grain, f, data = _context(request)
    categories, brands, stores = sh.category_choices(), sh.brand_choices(), sh.store_choices()
    picked = {
        "store": next((s.name for s in stores if s.id == f.store_id), None),
        "category": next((c["name"] for c in categories if c["id"] == f.category_id), None),
        "brand": next((b["name"] for b in brands if b["id"] == f.brand_id), None),
    }
    ctx = {
        **admin.site.each_context(request),
        "title": "Sotuvlar tarixi",
        "p": p, "grain": grain, "grain_label": {"day": "Kun", "week": "Hafta", "month": "Oy"}[grain], "f": f, "d": data,
        "period_bar": period_filter.bar(request, p, grains=True, grain=grain),
        "channels": sh.CHANNELS, "categories": categories, "brands": brands, "stores": stores, "picked": picked,
        "rows_desc": list(reversed(data["rows"])),
        "chart_json": {"series": {**data["chart"], "hourly": False}, "payments": []},
        "export_url": f"{reverse('admin:nz_sales_history_export')}?{request.GET.urlencode()}",
        "reset_url": f"{reverse('admin:nz_sales_history')}?{period_filter.period_params(p)}&g={grain}",
        "analytics_url": f"{reverse('admin:nz_analytics')}?{period_filter.period_params(p)}" + (f"&store={f.store_id}" if f.store_id else ""),
    }
    return render(request, "admin/sales_history.html", ctx)


@staff_member_required
def sales_history_export_view(request):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    if not can_view(request.user):
        raise PermissionDenied
    p, grain, f, d = _context(request)
    wb = Workbook()
    head_fill, head_font = PatternFill("solid", fgColor="4F46E5"), Font(bold=True, color="FFFFFF")
    filters = ", ".join(x for x in (sh.CHANNELS[f.channel] if f.channel != "all" else "",
                                     f"filial {f.store_id}" if f.store_id else "", f"kategoriya {f.category_id}" if f.category_id else "",
                                     f"brend {f.brand_id}" if f.brand_id else "") if x) or "filtrsiz"

    def sheet(title, header, rows, widths=None, first=False):
        ws = wb.active if first else wb.create_sheet()
        ws.title = title[:31]
        ws.append([f"NutriZone · {title}"])
        ws["A1"].font = Font(bold=True, size=14)
        ws.append([f"{p.title} · {p.range_text()} · {filters}"])
        ws.append([])
        ws.append(header)
        for cell in ws[ws.max_row]:
            cell.fill, cell.font, cell.alignment = head_fill, head_font, Alignment(horizontal="center")
        for row in rows:
            ws.append([float(v) if hasattr(v, "quantize") else v for v in row])
        for i, w in enumerate(widths or [], 1):
            ws.column_dimensions[chr(64 + i)].width = w
        ws.freeze_panes = "A5"
        return ws

    t, pt = d["totals"], d["prev_totals"]
    sheet("Jami", ["Ko'rsatkich", "Shu davr", "Oldingi davr"], [
        ("Tushum (so'm)", t["revenue"], pt["revenue"]), ("Do'konlar", t["pos"], pt["pos"]), ("Onlayn", t["online"], pt["online"]),
        ("Xaridlar", t["purchases"], pt["purchases"]), ("Dona", t["units"], pt["units"]), ("O'rtacha chek", t["average"], pt["average"]),
        ("Mijozlar", t["customers"], pt["customers"]),
    ], [28, 18, 18], first=True)
    sheet({"day": "Kunlar", "week": "Haftalar", "month": "Oylar"}[grain],
          ["Davr", "Tushum", "Do'konlar", "Onlayn", "Xaridlar", "Dona", "O'rtacha chek", "Mijozlar", "Onlayn buyurtma (berilgan)", "Oldingi davr"],
          [(r["label"], r["revenue"], r["pos"], r["online"], r["purchases"], r["units"], r["average"], r["customers"], r["placed"], r["prev"]) for r in d["rows"]],
          [16, 16, 16, 16, 11, 9, 15, 11, 14, 16])
    sheet("Mahsulotlar", ["Mahsulot", "Hajm", "SKU", "Dona", "Tushum"], [(x["name"], x["size"], x["sku"], x["units"], x["revenue"]) for x in d["top"]], [52, 14, 18, 9, 16])
    sheet("Kategoriyalar", ["Kategoriya", "Dona", "Tushum", "Ulush %"], [(x["name"], x["units"], x["revenue"], x["share"]) for x in d["categories"]], [34, 9, 16, 10])
    sheet("Brendlar", ["Brend", "Dona", "Tushum", "Ulush %"], [(x["name"], x["units"], x["revenue"], x["share"]) for x in d["brands"]], [34, 9, 16, 10])
    sheet("Filiallar", ["Filial", "Dona", "Tushum", "Ulush %"], [(x["name"], x["units"], x["revenue"], x["share"]) for x in d["stores"]], [34, 9, 16, 10])
    buf = io.BytesIO()
    wb.save(buf)
    response = HttpResponse(buf.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="nutrizone-sotuvlar-{p.first_day:%Y%m%d}-{p.last_day:%Y%m%d}.xlsx"'
    return response
