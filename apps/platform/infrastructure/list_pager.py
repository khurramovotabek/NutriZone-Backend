"""
Pager for hand-built Dashboard lists (Narxlar ro'yxati, Mahsulot rasmlari, ...) -- the dict templates/admin/_list_pager.html
draws, the same shape as the changelist pager (apps/platform/templatetags/nzi.py::nz_pager), plus the per-session page size
choice shared with every Dashboard list (admin_page_size.py's session store, keyed by the page path).
"""
from __future__ import annotations

PAGE_SIZES = (25, 50, 100, 200)


def page_size(request, sizes: tuple = PAGE_SIZES, default: int | None = None) -> int:
    """`?nz_per=<n>` picks the page size and is remembered per page path in the staff session."""
    from apps.platform.infrastructure.admin_page_size import SESSION_KEY

    default = default or sizes[0]
    has_session = hasattr(request, "session")
    store = dict(request.session.get(SESSION_KEY) or {}) if has_session else {}
    raw = request.GET.get("nz_per")
    if raw is not None and has_session:
        try:
            n = int(raw)
        except ValueError:
            n = 0
        if n in sizes:
            store[request.path] = n
        else:
            store.pop(request.path, None)
        request.session[SESSION_KEY] = store
    try:
        n = int(store.get(request.path) or 0)
    except (TypeError, ValueError):
        n = 0
    return n if n in sizes else default


def list_pager(page: int, total_pages: int, total: int, size: int, base: str, sizes: tuple = PAGE_SIZES) -> dict:
    """Everything templates/admin/_list_pager.html draws -- the same shape as the changelist pager (nzi.nz_pager):
    page numbers with gaps on wide screens, first / current ±1 / last on phones, previous / next, jump-to-page,
    page size links and the "shown so far" bar. `base` is the querystring that keeps filters and sort."""
    from django.core.paginator import Paginator

    link = lambda n: f"{base}&page={n}"  # noqa: E731

    def entry(i):
        return {"n": i, "url": link(i), "current": i == page}

    paginator = Paginator(range(max(total, 1)), size)
    items = [{"gap": True} if i == paginator.ELLIPSIS else entry(i)
             for i in paginator.get_elided_page_range(page, on_each_side=2, on_ends=1)]
    near = sorted({n for n in (1, page - 1, page, page + 1, total_pages) if 1 <= n <= total_pages})
    compact = []
    for idx, n in enumerate(near):
        if idx and n - near[idx - 1] > 1:
            compact.append(entry(n - 1) if n - near[idx - 1] == 2 else {"gap": True})
        compact.append(entry(n))
    end = min(page * size, total)
    return {
        "items": items,
        "compact": compact,
        "prev": link(page - 1) if page > 1 else None,
        "next": link(page + 1) if page < total_pages else None,
        "start": (page - 1) * size + 1 if total else 0,
        "end": end,
        "count": total,
        "more": min(size, max(total - page * size, 0)),
        "current": page,
        "total": total_pages,
        "required": total_pages > 1,
        "last": page >= total_pages,
        "pct": round(end * 100 / total) if total else 100,
        "sizes": [{"n": n, "url": f"{base}&nz_per={n}", "current": n == size} for n in sizes] if total > sizes[0] else [],
        "jump": link("__P__") if total_pages > 5 else "",
    }
