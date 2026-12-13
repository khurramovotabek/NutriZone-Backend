"""
One period picker for every Dashboard report: preset chips (Bugun … Shu yil), a free "from – to" range, and
previous / next arrows that move the same span. The page reads its period with `from_request()` and renders the bar
with `{% include "admin/includes/period_bar.html" with bar=period_bar %}` (context from `bar()`); other query parameters (branch,
channel, search …) ride along on every link, the page number does not.

URL contract: ?p=<preset> or ?p=custom&from=YYYY-MM-DD&to=YYYY-MM-DD. Older report links keep working: ?days=7|30|90,
?range=<preset>, ?period=<preset> are read as the matching preset.
"""
from __future__ import annotations

from datetime import date, timedelta
from urllib.parse import urlencode

from apps.platform.infrastructure import business_analytics as ba

DEFAULT_PRESETS = ("today", "yesterday", "7d", "30d", "90d", "this_week", "week", "this_month", "month", "this_year")
SHORT = {"today": "Bugun", "yesterday": "Kecha", "7d": "7 kun", "30d": "30 kun", "90d": "90 kun", "this_week": "Shu hafta",
         "week": "O'tgan hafta", "this_month": "Shu oy", "month": "O'tgan oy", "this_year": "Shu yil"}
# parameters the bar owns (and drops from the links it builds); "page" too -- a new period starts at page 1
OWN = ("p", "from", "to", "days", "range", "period", "page", "pg")
LEGACY_DAYS = {"1": "today", "7": "7d", "30": "30d", "90": "90d"}


def _preset_from(request) -> str | None:
    q = request.GET
    for name in ("p", "range", "period"):
        v = q.get(name)
        if v in ba.PERIODS:
            return v
    return LEGACY_DAYS.get(q.get("days") or "")


def from_request(request, default: str = "30d") -> ba.Period:
    """The period a report shows: the preset or custom range in the URL, else `default`."""
    key = _preset_from(request) or default
    if key == "custom" or (request.GET.get("from") and request.GET.get("to") and not request.GET.get("p")):
        return ba.period("custom", date_from=request.GET.get("from"), date_to=request.GET.get("to"))
    return ba.period(key)


def _query(request, **params) -> str:
    """This page's URL with the period swapped: every other parameter kept, the ones being set replaced."""
    drop = set(OWN) | set(params)
    keep = [(k, v) for k, vals in request.GET.lists() for v in vals if k not in drop]
    return "?" + urlencode(keep + [(k, v) for k, v in params.items() if v not in (None, "")])


def _custom_url(request, a: date, b: date) -> str:
    return _query(request, p="custom", **{"from": a.isoformat(), "to": b.isoformat()})


def bar(request, p: ba.Period, presets=DEFAULT_PRESETS, grains: bool = False, grain: str | None = None) -> dict:
    """Everything the period bar template needs; `grains` adds the day / week / month switch (?g=)."""
    today = ba.period("today").first_day
    span = p.days
    prev_a, prev_b = p.first_day - timedelta(days=span), p.first_day - timedelta(days=1)
    next_a, next_b = p.last_day + timedelta(days=1), min(p.last_day + timedelta(days=span), today)
    hidden = [(k, v) for k, vals in request.GET.lists() for v in vals if k not in OWN]
    out = {
        "p": p,
        "presets": [{"key": k, "label": SHORT.get(k, ba.PERIOD_TITLES.get(k, k)), "url": _query(request, p=k), "on": p.key == k} for k in presets],
        "custom_on": p.key == "custom",
        "from": p.first_day.isoformat(),
        "to": p.last_day.isoformat(),
        "max": today.isoformat(),
        "hidden": hidden,
        "prev_url": _custom_url(request, prev_a, prev_b),
        "next_url": _custom_url(request, next_a, next_b) if next_a <= today else "",
        "title": p.title,
        "range": p.range_text(),
        "compare": p.compare_label,
        "running": p.running,
    }
    if grains:
        current = grain or ba.auto_grain(p)
        allowed = [g for g in ("day", "week", "month") if not (g == "day" and p.days > 400)]
        out["grains"] = [{"key": g, "label": ba.GRAINS[g], "on": current == g,
                          "url": _query(request, **_period_params(p), g=g)} for g in allowed]
    return out


def _period_params(p: ba.Period) -> dict:
    if p.key == "custom":
        return {"p": "custom", "from": p.first_day.isoformat(), "to": p.last_day.isoformat()}
    return {"p": p.key}


def period_params(p: ba.Period) -> str:
    """The period as a query string fragment (for links and exports that must keep it)."""
    return urlencode(_period_params(p))


def grain_from_request(request, p: ba.Period) -> str:
    g = request.GET.get("g")
    if g in ("day", "week", "month"):
        return g
    return "day" if ba.auto_grain(p) == "hour" else ba.auto_grain(p)
