"""
Dashboard → Sharhlar: the moderation desk for customer reviews and their photos / videos.

Every status change goes through the reviews Application Services (Approve + Publish, Reject with a reason, Hide
with a reason) -- loaded through the repository, checked by the aggregate's lifecycle, staged as an event and
audited. Review text is the customer's own words: staff never edit it here and never create reviews by hand.

`product_id` / `customer_id` are plain cross-module UUIDs (no FK, see models.py), so names / images are batch-loaded
once per page. Lists use the shared premium layout; the media page is a gallery.
"""
from __future__ import annotations

from django.conf import settings
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db.models import Avg, Count, Exists, OuterRef, Q
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html, format_html_join
from django.utils.safestring import mark_safe

from apps.platform.infrastructure import premium_admin as ui
from apps.platform.infrastructure.premium_admin import PremiumFormMixin, PremiumListMixin, hero_stat
from apps.reviews.infrastructure import models as orm
from apps.platform.infrastructure import excel_export as xl
from apps.platform.infrastructure.excel_export import Col, ExcelExportMixin
from common.exceptions import DomainException
from common.utils import DEFAULT_LOCALE

STATUS = {  # status -> (label, colour, icon)
    "draft": ("Qoralama", "#94a3b8", "fa-pen"), "pending_moderation": ("Moderatsiya kutmoqda", "#d97706", "fa-hourglass-half"),
    "approved": ("Tasdiqlangan, saytda emas", "#0ea5e9", "fa-circle-check"), "published": ("Saytda", "#16a34a", "fa-globe"),
    "rejected": ("Rad etilgan", "#dc2626", "fa-ban"), "hidden": ("Yashirilgan", "#64748b", "fa-eye-slash"), "withdrawn": ("Mijoz qaytarib olgan", "#94a3b8", "fa-rotate-left"),
}
REJECT = {"spam": "Spam / reklama", "offensive_content": "Haqoratli so'zlar", "off_topic": "Mahsulotga aloqasiz", "policy_violation": "Qoidaga zid", "other": "Boshqa sabab"}
HIDE = {"customer_complaint": "Shikoyat tushdi", "policy_violation": "Qoidaga zid", "legal_request": "Huquqiy talab", "other": "Boshqa sabab"}


def _media_url(path: str) -> str:
    return path if not path or path.startswith(("http://", "https://")) else f"{settings.MEDIA_URL}{path}"


def _products(ids) -> dict:
    """product_id -> {"name", "image", "url"} (one query for names, one for images)."""
    from apps.products.infrastructure.models import Product, ProductMedia, ProductTranslation

    ids = list({i for i in ids if i})
    out: dict = {pid: {"name": "", "image": "", "url": reverse("admin:products_product_change", args=[pid])} for pid in Product._base_manager.filter(id__in=ids).values_list("id", flat=True)}
    for row in ProductTranslation.objects.filter(product_id__in=out).values("product_id", "locale_code", "name"):
        if row["locale_code"] == DEFAULT_LOCALE or not out[row["product_id"]]["name"]:
            out[row["product_id"]]["name"] = row["name"]
    for m in ProductMedia.objects.filter(product_id__in=out).order_by("product_id", "sort_order").values("product_id", "storage_path", "thumbnail_paths"):
        if not out[m["product_id"]]["image"]:
            out[m["product_id"]]["image"] = _media_url((m["thumbnail_paths"] or {}).get("small") or m["storage_path"])
    return out


def _customers(ids) -> dict:
    from django.db.models import Prefetch

    from apps.identity.infrastructure.models import User, UserAvatarAsset

    return {u.id: u for u in User._base_manager.filter(id__in=list({i for i in ids if i})).prefetch_related(Prefetch("avatar_assets", queryset=UserAvatarAsset.objects.order_by("-created_at")))}


def stars(rating: int) -> str:
    return format_html('<span class="nzr-stars" aria-label="{} / 5">{}<span class="off">{}</span></span>', rating, "★" * rating, "★" * (5 - rating))


def status_pill(status: str) -> str:
    label, color, icon = STATUS.get(status, (status, "#64748b", "fa-circle"))
    return format_html('<span class="nzi-pill" style="--t:{}">{}</span>', color, label)


def product_cell(p: dict | None) -> str:
    if not p:
        return format_html('<span class="nzr-prod"><span class="ph"><i class="fas fa-box" aria-hidden="true"></i></span><span><b>{}</b></span></span>', "O'chirilgan mahsulot")
    img = format_html('<img src="{}" alt="">', p["image"]) if p["image"] else mark_safe('<span class="ph"><i class="fas fa-box" aria-hidden="true"></i></span>')
    return format_html('<span class="nzr-prod">{}<span><b>{}</b></span></span>', img, p["name"] or "Nomsiz mahsulot")


def media_thumb(m) -> str:
    if m.media_type == "video":
        return format_html('<video src="{}#t=0.5" preload="metadata" muted playsinline></video><span class="nzr-play"><i class="fas fa-play" aria-hidden="true"></i></span>', _media_url(m.url))
    return format_html('<img src="{}" alt="Sharh rasmi">', _media_url(m.url))


def _btn(url: str, label: str, icon: str, kind: str = "", confirm: str = "") -> str:
    return format_html('<button type="submit" class="nzi-act {}" formaction="{}" formnovalidate data-nzi-confirm="{}"><i class="fas {}" aria-hidden="true"></i> {}</button>', kind, url, confirm, icon, label)


def _titled(base, title):
    return type(f"{base.__name__}_{title}", (base,), {"__init__": lambda self, *a, **k: (base.__init__(self, *a, **k), setattr(self, "title", title))[0]})


# ---------------------------------------------------------------- moderation (services only)


def moderate(review_id, action: str, reason: str = "", actor=None) -> None:
    """approve (approve + publish), publish, reject <reason>, hide <reason> -- each through its Application Service."""
    from apps.reviews.infrastructure import composition as c

    now = timezone.now()
    review = orm.ReviewModel.objects.get(pk=review_id)
    if action == "approve":
        if review.status == "pending_moderation":
            c.build_approve_review(actor).execute(review.pk, now)
        c.build_publish_review(actor).execute(review.pk, now)
    elif action == "publish":
        c.build_publish_review(actor).execute(review.pk, now)
    elif action == "reject":
        c.build_reject_review(actor).execute(review.pk, reason if reason in REJECT else "other", now)
    elif action == "hide":
        c.build_hide_review(actor).execute(review.pk, reason if reason in HIDE else "other")
    else:
        raise ValueError(action)


REPLY_MAX = 2000


def set_store_reply(review_id, text: str, actor: str = "") -> str:
    """Writes / edits / clears the store's public answer under a review. Returns "added" | "edited" | "removed" | "same".
    The customer is told once, on the first answer to a review that is live on the site (never on edits)."""
    from django.db import transaction

    text = "\n".join(line.rstrip() for line in (text or "").strip().splitlines()).strip()
    if len(text) > REPLY_MAX:
        raise ValueError(f"Javob {REPLY_MAX} belgidan oshmasin (hozir {len(text)}).")
    with transaction.atomic():
        review = orm.ReviewModel.objects.select_for_update().get(pk=review_id)
        before = review.store_reply
        if text == before:
            return "same"
        review.store_reply = text
        review.store_reply_at = timezone.now() if text else None
        review.store_reply_by = (actor or "")[:150] if text else ""
        review.save(update_fields=["store_reply", "store_reply_at", "store_reply_by", "updated_at"] if hasattr(review, "updated_at") else ["store_reply", "store_reply_at", "store_reply_by"])
        if not text:
            return "removed"
        if not before and review.status == "published":
            _notify_reply(review, text)
        return "edited" if before else "added"


def _notify_reply(review, text: str) -> None:
    from apps.notifications.infrastructure.notify import notify
    from apps.products.infrastructure.models import ProductTranslation

    names, slug = {}, ""
    for locale, name, sl in ProductTranslation.objects.filter(product_id=review.product_id).values_list("locale_code", "name", "slug"):
        names[locale] = name
        if sl and (locale == "uz" or not slug):
            slug = sl
    fallback = names.get("uz") or next(iter(names.values()), "mahsulot")
    short = text if len(text) <= 160 else text[:157].rstrip() + "…"
    i18n = {lang: {"product": names.get(lang) or fallback, "reply": short} for lang in ("uz", "ru", "en")}
    notify(review.customer_id, "review_reply", {"product": fallback, "reply": short, "i18n": i18n},
           link=f"/products/{slug}#reviews" if slug else "/account/reviews", dedupe_key=f"review_reply:{review.pk}")


class MediaFilter(admin.SimpleListFilter):
    title = "Rasm / video"
    parameter_name = "media"

    def lookups(self, request, model_admin):
        return [("1", "Rasmli / videoli"), ("0", "Faqat matn")]

    def queryset(self, request, queryset):
        has = Exists(orm.ReviewMediaModel.objects.filter(review=OuterRef("pk")))
        return queryset.filter(has) if self.value() == "1" else queryset.filter(~has) if self.value() == "0" else queryset


class RatingFilter(admin.SimpleListFilter):
    title = "Baho"
    parameter_name = "stars"

    def lookups(self, request, model_admin):
        return [("5", "★★★★★"), ("4", "★★★★"), ("3", "★★★"), ("low", "1–2 ★ (salbiy)")]

    def queryset(self, request, queryset):
        if self.value() == "low":
            return queryset.filter(rating__lte=2)
        return queryset.filter(rating=int(self.value())) if self.value() in ("3", "4", "5") else queryset


@admin.register(orm.ReviewModel)
class ReviewAdmin(ExcelExportMixin, PremiumListMixin, PremiumFormMixin, admin.ModelAdmin):
    excel_title = "Sharhlar"
    excel_columns = [
        Col("Sana", "created_at", 17), Col("Mahsulot", lambda r: r.x_product, 34), Col("Mijoz", lambda r: r.x_customer[0], 22),
        Col("Telefon", lambda r: r.x_customer[1], 16), Col("Baho", "rating", 7, number=True), Col("Sarlavha", "title", 26), Col("Matn", "body", 60),
        Col("Holat", "status", 12), Col("Tasdiqlangan xarid", "verified_purchase", 10), Col("Nashr", "published_at", 17),
    ]

    def excel_prepare(self, objs):
        from apps.products.infrastructure.models import ProductTranslation

        names: dict = {}
        for t in ProductTranslation.objects.filter(product_id__in={r.product_id for r in objs}).values("product_id", "locale_code", "name"):
            if t["locale_code"] == "uz" or t["product_id"] not in names:
                names[t["product_id"]] = t["name"]
        who = xl.people(r.customer_id for r in objs)
        for r in objs:
            r.x_product, r.x_customer = names.get(r.product_id, ""), who.get(r.customer_id, ("", ""))

    """Sharhlar: the moderation queue -- approve & publish, reject or hide with a reason; the card shows the full text, media and timeline."""

    list_display = ("rating", "created_at")
    list_filter = (RatingFilter, MediaFilter, ("verified_purchase", _titled(admin.BooleanFieldListFilter, "Tasdiqlangan xarid")))
    search_fields = ("title", "body")
    ordering = ("-created_at",)
    list_per_page = 30
    actions = ["approve_selected", "reject_spam", "reject_offensive", "reject_off_topic", "hide_complaint"]
    readonly_fields = ("review_panel", "reply_panel", "media_panel", "moderation_panel")
    fieldsets = (
        ("Sharh", {"classes": ("nzi-panel",), "fields": ("review_panel",)}),
        ("Do'kon javobi", {"classes": ("nzi-panel",), "fields": ("reply_panel",)}),
        ("Rasm va videolar", {"classes": ("nzi-panel",), "fields": ("media_panel",)}),
        ("Moderatsiya", {"classes": ("nzi-panel",), "fields": ("moderation_panel",)}),
    )

    nz_icon, nz_tone, nz_title = "fa-star", "#eab308", "Sharhlar"
    nz_subtitle = "Mijozlar sharhlari: tekshiring, saytga chiqaring yoki sabab ko'rsatib rad eting. Faqat «Saytda» holatidagi sharhlar mahsulot sahifasida va bosh sahifada ko'rinadi."
    nz_columns = (("Mahsulot", ""), ("Mijoz", ""), ("Baho", ""), ("Sharh", ""), ("Media", ""), ("Sana", ""), ("Holat", "r"))
    nz_grid = "minmax(170px,1.3fr) minmax(150px,1.1fr) 88px minmax(200px,2.2fr) 96px 92px 160px"  # fits the 1100px content column (was clipping Holat)
    nz_search = "Sharh matni yoki sarlavha…"
    nz_empty = ("Hali sharh yo'q", "Mijoz xarid qilgan mahsulotiga sharh qoldirganda shu yerda paydo bo'ladi.")
    nz_sorts = (("Yangilari", ""), ("Eskilari", "2"), ("Past baho", "1"), ("Yuqori baho", "-1"))
    nz_css = ("admin/css/nutrizone-reviews.css",)
    hero_icon, hero_tone = "fa-star", "#eab308"

    def has_add_permission(self, request) -> bool:
        return False  # reviews are written by customers who bought the product

    def has_delete_permission(self, request, obj=None) -> bool:
        return False  # hide instead -- the history stays

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("media_items")

    # ---------------------------------------------------------------- list

    def nz_stats(self, request):
        k = orm.ReviewModel.objects.aggregate(
            pending=Count("id", filter=Q(status="pending_moderation")), approved=Count("id", filter=Q(status="approved")),
            published=Count("id", filter=Q(status="published")), avg=Avg("rating", filter=Q(status="published")), low=Count("id", filter=Q(rating__lte=2)),
        )
        with_media = orm.ReviewModel.objects.filter(Exists(orm.ReviewMediaModel.objects.filter(review=OuterRef("pk")))).count()
        return [
            ui.stat_card("Moderatsiya kutmoqda", k["pending"], "#d97706" if k["pending"] else "#16a34a", "fa-hourglass-half", "tekshirish kerak" if k["pending"] else "navbat bo'sh", "?status__exact=pending_moderation"),
            ui.stat_card("Tasdiqlangan, saytda emas", k["approved"], "#0ea5e9" if k["approved"] else "#64748b", "fa-circle-exclamation", "«Saytga chiqarish»ni bosing" if k["approved"] else "hammasi chiqarilgan", "?status__exact=approved"),
            ui.stat_card("Saytda", k["published"], "#16a34a", "fa-globe", f"o'rtacha {k['avg']:.1f} ★" if k["avg"] else "hali yo'q", "?status__exact=published"),
            ui.stat_card("Rasm / videoli", with_media, "#9333ea", "fa-images", "eng ishonchli sharhlar", "?media=1"),
            ui.stat_card("Salbiy (1–2 ★)", k["low"], "#dc2626" if k["low"] else "#64748b", "fa-face-frown", "mijoz bilan bog'laning", "?stars=low"),
        ]

    def nz_tabs(self, request):
        counts = dict(orm.ReviewModel.objects.values_list("status").annotate(n=Count("id")))
        order = ["pending_moderation", "approved", "published", "rejected", "hidden", "draft", "withdrawn"]
        return ui.tabs_for(request, "status__exact", [("", "Hammasi", sum(counts.values()))] + [(s, STATUS[s][0].split(",")[0], counts[s]) for s in order if counts.get(s)],
                           {s: v[1] for s, v in STATUS.items()})

    def nz_hero_actions(self, request):
        return [{"label": "Rasm va videolar", "url": reverse("admin:reviews_reviewmediamodel_changelist"), "icon": "fa-images"},
                {"label": "Sharh so'rovi", "url": reverse("admin:reviews_reviewrequestsettings_changelist"), "icon": "fa-comment-dots"}]

    def nz_prepare(self, request, objs):
        self._p, self._c = _products([r.product_id for r in objs]), _customers([r.customer_id for r in objs])

    def nz_row(self, r):
        media = list(r.media_items.all())
        thumbs = format_html_join("", '<span class="nzr-mini">{}</span>', ((media_thumb(m),) for m in media[:3]))
        title = format_html("<b>{}</b>", r.title) if r.title else ""
        body = r.body if len(r.body) <= 140 else r.body[:137].rstrip() + "…"
        verified = format_html('<small class="nzr-verified"><i class="fas fa-circle-check" aria-hidden="true"></i> {}</small>', "tasdiqlangan xarid") if r.verified_purchase else ""
        return [
            product_cell(self._p.get(r.product_id)), ui.user_cell(self._c.get(r.customer_id)), stars(r.rating),
            format_html('<span class="nzr-text">{}<span>{}</span>{}</span>', title, body,
                        format_html('<small class="nzr-answered"><i class="fas fa-reply" aria-hidden="true"></i> {}</small>', "javob berilgan") if r.store_reply else ""),
            format_html('<span class="nzr-thumbs">{}{}</span>', thumbs, format_html("<small>+{}</small>", len(media) - 3) if len(media) > 3 else "") if media else ui.muted(),
            format_html('<span title="{}">{}</span><small>{}</small>', ui.local(r.created_at), ui.local(r.created_at, "%d.%m.%Y"), ui.ago(r.submitted_at or r.created_at)),
            format_html("{}{}", status_pill(r.status), verified),
        ]

    # ---------------------------------------------------------------- bulk actions

    def _bulk(self, request, queryset, action, reason=""):
        done, skipped = 0, 0
        for r in queryset:
            try:
                moderate(r.pk, action, reason)
                done += 1
            except DomainException:
                skipped += 1
        msg = f"{done} ta sharh yangilandi."
        if skipped:
            msg += f" {skipped} tasi bu holatda o'zgartirib bo'lmaydi (masalan, qoralama yoki allaqachon yashirilgan)."
        self.message_user(request, msg, messages.SUCCESS if done else messages.WARNING)

    @admin.action(description="Tasdiqlash va saytga chiqarish", permissions=["change"])
    def approve_selected(self, request, queryset):
        self._bulk(request, queryset, "approve")

    @admin.action(description="Rad etish: spam", permissions=["change"])
    def reject_spam(self, request, queryset):
        self._bulk(request, queryset, "reject", "spam")

    @admin.action(description="Rad etish: haqoratli", permissions=["change"])
    def reject_offensive(self, request, queryset):
        self._bulk(request, queryset, "reject", "offensive_content")

    @admin.action(description="Rad etish: aloqasiz", permissions=["change"])
    def reject_off_topic(self, request, queryset):
        self._bulk(request, queryset, "reject", "off_topic")

    @admin.action(description="Saytdan yashirish (shikoyat)", permissions=["change"])
    def hide_complaint(self, request, queryset):
        self._bulk(request, queryset, "hide", "customer_complaint")

    # ---------------------------------------------------------------- the review card

    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        extra = {"show_save": False, "show_save_and_continue": False, "show_save_and_add_another": False, "show_delete": False}
        return super().changeform_view(request, object_id, form_url, {**(extra_context or {}), **extra})

    def form_hero(self, request, obj):
        p = _products([obj.product_id]).get(obj.product_id)
        c = _customers([obj.customer_id]).get(obj.customer_id)
        label, color, icon = STATUS.get(obj.status, (obj.status, "#64748b", "fa-circle"))
        agg = orm.ReviewModel.objects.filter(product_id=obj.product_id, status="published").aggregate(n=Count("id"), avg=Avg("rating"))
        mine = orm.ReviewModel.objects.filter(customer_id=obj.customer_id).count()
        chips = [status_pill(obj.status), stars(obj.rating)]
        if obj.verified_purchase:
            chips.append(ui.chip("Tasdiqlangan xarid", "#16a34a", "fa-circle-check"))
        return {
            "title": obj.title or (p["name"] if p else "Sharh"), "subtitle": f"{p['name'] if p else 'O‘chirilgan mahsulot'} · {(c.full_name or c.phone_number) if c else 'o‘chirilgan mijoz'}",
            "image": p["image"] if p else "", "icon": "fa-star", "tone": color, "chips": chips,
            "stats": [
                hero_stat("Baho", f"{obj.rating} / 5", "#eab308", "mijoz bahosi", "fa-star"),
                hero_stat("Mahsulot reytingi", f"{agg['avg']:.1f} ★" if agg["avg"] else "—", "#16a34a", f"{agg['n']} ta saytdagi sharh", "fa-chart-simple"),
                hero_stat("Media", len(obj.media_items.all()), "#9333ea", "rasm / video", "fa-images"),
                hero_stat("Mijoz sharhlari", mine, "#2563eb", "jami yozgan", "fa-comments"),
            ],
            "links": [l for l in (
                {"label": "Mahsulot", "url": p["url"], "icon": "fa-box"} if p else None,
                {"label": "Mijoz", "url": reverse("admin:identity_user_change", args=[c.pk]), "icon": "fa-user"} if c else None,
            ) if l],
        }

    @admin.display(description="")
    def review_panel(self, obj):
        c = _customers([obj.customer_id]).get(obj.customer_id)
        return format_html(
            '<div class="nzr-review"><header>{}{}</header>{}<blockquote>{}</blockquote></div>',
            ui.user_cell(c), stars(obj.rating), format_html("<h4>{}</h4>", obj.title) if obj.title else "", obj.body,
        )

    @admin.display(description="")
    def reply_panel(self, obj):
        url = reverse("admin:reviews_review_reply", args=[obj.pk])
        live = obj.status == "published"
        if obj.store_reply:
            state = format_html('<p class="nzr-reply-meta"><i class="fas fa-store" aria-hidden="true"></i> {} · {}{}</p>', obj.store_reply_by or "Do'kon",
                                ui.local(obj.store_reply_at, "%d.%m.%Y %H:%M"), " · saytda ko'rinmoqda" if live else " · sharh saytga chiqqanda ko'rinadi")
        else:
            state = format_html('<p class="nzr-reply-meta">{}</p>', "Javob saytda sharh ostida «Do'kon javobi» bo'lib chiqadi. Birinchi javobda mijozga bildirishnoma boradi."
                                if live else "Javobni hozir yozib qo'yish mumkin — sharh saytga chiqqanda u bilan birga ko'rinadi.")
        templates = (("Rahmat", "Fikringiz uchun katta rahmat! Sizga yoqqanidan xursandmiz — NutriZone'ni tanlaganingiz uchun minnatdormiz."),
                     ("Uzr so'rash", "Noqulaylik uchun uzr so'raymiz. Iltimos, biz bilan bog'laning — muammoni albatta hal qilamiz."),
                     ("Maslahat", "Rahmat! Eng yaxshi natija uchun mahsulotni yo'riqnomadagi miqdorda, muntazam qabul qilishni tavsiya qilamiz."))
        chips = format_html_join("", '<button type="button" class="nzr-tpl" data-nzr-tpl="{}">{}</button>', ((t, label) for label, t in templates))
        remove = _btn(url + "?clear=1", "Javobni o'chirish", "fa-trash", "danger", "Do'kon javobi saytdan olib tashlanadi. Davom etilsinmi?") if obj.store_reply else ""
        return format_html(
            '<div class="nzi-panel-body nzr-reply">{}'
            '<textarea name="store_reply" rows="4" maxlength="{}" placeholder="Masalan: Rahmat! Sizga yoqqanidan xursandmiz…" aria-label="Do\'kon javobi" data-nzr-reply>{}</textarea>'
            '<div class="nzr-reply-bar"><span class="nzr-tpls">{}</span><small data-nzr-count>{}/{}</small></div>'
            '<div class="nzi-actions">{}{}</div></div>'
            '<script>(function(){{var b=document.currentScript.previousElementSibling,t=b.querySelector("[data-nzr-reply]"),c=b.querySelector("[data-nzr-count]");'
            'function n(){{c.textContent=t.value.length+"/{}";}}t.addEventListener("input",n);'
            'b.querySelectorAll("[data-nzr-tpl]").forEach(function(x){{x.addEventListener("click",function(){{t.value=x.dataset.nzrTpl;n();t.focus();}});}});}})();</script>',
            state, REPLY_MAX, obj.store_reply, chips, len(obj.store_reply), REPLY_MAX,
            _btn(url, "Javobni saqlash" if obj.store_reply else "Javob berish", "fa-reply", "primary"), remove, REPLY_MAX)

    @admin.display(description="")
    def media_panel(self, obj):
        media = list(obj.media_items.all())
        if not media:
            return format_html('<p class="nzi-none">{}</p>', "Mijoz rasm yoki video qo'shmagan.")
        return format_html('<div class="nzr-gallery">{}</div>', format_html_join("", '<a href="{}" target="_blank" rel="noopener" class="nzr-shot">{}<small>{}</small></a>', (
            (_media_url(m.url), media_thumb(m), ui.local(m.uploaded_at)) for m in media)))

    @admin.display(description="")
    def moderation_panel(self, obj):
        def url(action):
            return reverse("admin:reviews_review_moderate", args=[obj.pk, action])

        reasons = {"reject": REJECT, "hide": HIDE}
        buttons = []
        if obj.status in ("pending_moderation", "approved"):
            buttons.append(_btn(url("approve"), "Tasdiqlash va saytga chiqarish", "fa-globe", "primary"))
        if obj.status == "pending_moderation":
            buttons.append(format_html('<span class="nzr-reason"><select name="nz_reason_reject" aria-label="Rad etish sababi">{}</select>{}</span>',
                                       format_html_join("", '<option value="{}">{}</option>', reasons["reject"].items()), _btn(url("reject"), "Rad etish", "fa-ban", "danger")))
        if obj.status == "published":
            buttons.append(format_html('<span class="nzr-reason"><select name="nz_reason_hide" aria-label="Yashirish sababi">{}</select>{}</span>',
                                       format_html_join("", '<option value="{}">{}</option>', reasons["hide"].items()), _btn(url("hide"), "Saytdan yashirish", "fa-eye-slash", "danger", "Sharh saytdan olib tashlanadi. Davom etilsinmi?")))
        timeline = [(ui.local(obj.created_at), "Yozildi", "#94a3b8"), (ui.local(obj.submitted_at), "Moderatsiyaga yuborildi", "#d97706") if obj.submitted_at else None,
                    (ui.local(obj.moderated_at), "Tekshirildi", "#0ea5e9") if obj.moderated_at else None, (ui.local(obj.published_at), "Saytga chiqdi" if obj.status == "published" else "Oldin saytda bo'lgan (o'zgartirilgach qayta tekshiruvga tushdi)", "#16a34a" if obj.status == "published" else "#94a3b8") if obj.published_at else None]
        steps = format_html_join("", '<li style="--t:{}"><b>{}</b><small>{}</small></li>', ((t[2], t[1], t[0]) for t in timeline if t))
        hint = {"draft": "Mijoz sharhni hali yubormagan — moderatsiya qilib bo'lmaydi.", "rejected": "Rad etilgan sharh saytda ko'rinmaydi.", "hidden": "Yashirilgan sharh saytda ko'rinmaydi.",
                "withdrawn": "Mijoz sharhini o'zi qaytarib olgan."}.get(obj.status, "")
        return format_html('<div class="nzi-panel-body"><ol class="nzr-timeline">{}</ol>{}{}</div>', steps,
                           format_html('<div class="nzi-actions">{}</div>', format_html_join("", "{}", ((b,) for b in buttons))) if buttons else "",
                           format_html('<p class="nzi-help">{}</p>', hint) if hint else "")

    def get_urls(self):
        return [path("<uuid:pk>/nz/reply/", self.admin_site.admin_view(self.reply_view), name="reviews_review_reply"),
                path("<uuid:pk>/nz/<str:action>/", self.admin_site.admin_view(self.moderate_view), name="reviews_review_moderate"), *super().get_urls()]

    def reply_view(self, request, pk):
        if request.method != "POST" or not self.has_change_permission(request):
            raise PermissionDenied
        review = get_object_or_404(orm.ReviewModel, pk=pk)
        actor = getattr(request.user, "get_full_name", lambda: "")() or request.user.get_username()
        try:
            result = set_store_reply(review.pk, "" if request.GET.get("clear") else request.POST.get("store_reply", ""), actor)
        except ValueError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, {"added": "Javob saqlandi" + (" — mijozga bildirishnoma yuborildi." if review.status == "published" else ". Sharh saytga chiqqanda ko'rinadi."),
                                       "edited": "Javob yangilandi.", "removed": "Javob olib tashlandi.", "same": "O'zgarish yo'q."}[result])
        return HttpResponseRedirect(reverse("admin:reviews_reviewmodel_change", args=[review.pk]) + "#nz-reply")

    def moderate_view(self, request, pk, action):
        if request.method != "POST" or not self.has_change_permission(request) or action not in ("approve", "publish", "reject", "hide"):
            raise PermissionDenied
        review = get_object_or_404(orm.ReviewModel, pk=pk)
        reason = request.POST.get(f"nz_reason_{action}", "")
        try:
            moderate(review.pk, action, reason)
        except DomainException as exc:
            messages.error(request, f"Bajarib bo'lmadi: {exc}")
        else:
            messages.success(request, {"approve": "Sharh saytga chiqarildi.", "publish": "Sharh saytga chiqarildi.", "reject": "Sharh rad etildi.", "hide": "Sharh saytdan yashirildi."}[action])
        return HttpResponseRedirect(reverse("admin:reviews_reviewmodel_change", args=[review.pk]))


@admin.register(orm.ReviewMediaModel)
class ReviewMediaAdmin(PremiumListMixin, admin.ModelAdmin):
    """Rasm va videolar: every photo / video customers attached, as a gallery; a card opens its review for moderation."""

    list_display = ("uploaded_at",)
    list_filter = (("media_type", _titled(admin.ChoicesFieldListFilter, "Turi")),)
    list_select_related = ("review",)
    ordering = ("-uploaded_at",)
    list_per_page = 48
    search_fields = ("review__title", "review__body")

    nz_icon, nz_tone, nz_title = "fa-images", "#9333ea", "Sharh rasmlari va videolari"
    nz_subtitle = "Mijozlar sharhga biriktirgan rasm va videolar. Rasmni bosing — sharhni ochib, saytga chiqarish yoki yashirish mumkin."
    nz_layout = "gallery"
    nz_search = "Sharh matni bo'yicha…"
    nz_empty = ("Hali rasm yoki video yo'q", "Mijoz sharhga rasm qo'shganda shu yerda paydo bo'ladi.")
    nz_columns = (("Media", ""),)
    nz_css = ("admin/css/nutrizone-reviews.css",)

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False

    def nz_stats(self, request):
        k = orm.ReviewMediaModel.objects.aggregate(n=Count("id"), img=Count("id", filter=Q(media_type="image")), vid=Count("id", filter=Q(media_type="video")),
                                                   live=Count("id", filter=Q(review__status="published")))
        return [
            ui.stat_card("Jami", k["n"], "#9333ea", "fa-images", f"{orm.ReviewMediaModel.objects.values('review_id').distinct().count()} ta sharhda"),
            ui.stat_card("Rasmlar", k["img"], "#2563eb", "fa-image", "", "?media_type__exact=image"),
            ui.stat_card("Videolar", k["vid"], "#db2777", "fa-film", "", "?media_type__exact=video"),
            ui.stat_card("Saytda ko'rinadi", k["live"], "#16a34a", "fa-globe", "sharhi chop etilgan", "?review__status__exact=published"),
        ]

    def nz_tabs(self, request):
        counts = dict(orm.ReviewMediaModel.objects.values_list("review__status").annotate(n=Count("id")))
        return ui.tabs_for(request, "review__status__exact", [("", "Hammasi", sum(counts.values()))] + [(s, STATUS[s][0].split(",")[0], n) for s, n in counts.items()],
                           {s: v[1] for s, v in STATUS.items()})

    def lookup_allowed(self, lookup, value, request=None):
        return lookup == "review__status__exact" or super().lookup_allowed(lookup, value, request)

    def nz_hero_actions(self, request):
        return [{"label": "Sharhlar", "url": reverse("admin:reviews_reviewmodel_changelist"), "icon": "fa-star"}]

    def nz_prepare(self, request, objs):
        self._p = _products([m.review.product_id for m in objs])

    def nz_href(self, obj):
        return reverse("admin:reviews_reviewmodel_change", args=[obj.review_id])

    def nz_row(self, m):
        p = self._p.get(m.review.product_id)
        return [
            format_html("{}{}", media_thumb(m), format_html('<span class="nzr-badge">{}</span>', "VIDEO") if m.media_type == "video" else ""),
            format_html("<b>{}</b>", p["name"] if p else "O'chirilgan mahsulot"),
            format_html("{} {}", stars(m.review.rating), status_pill(m.review.status)),
            format_html("<small>{}</small>", ui.local(m.uploaded_at)),
        ]



# ---------------------------------------------------------------- "how was it?" settings

from datetime import timedelta  # noqa: E402

from django import forms  # noqa: E402
from django.shortcuts import redirect  # noqa: E402


class ReviewRequestSettingsForm(forms.ModelForm):
    class Meta:
        model = orm.ReviewRequestSettings
        fields = ("enabled", "ask_after_days", "ask_until_days", "reward_enabled", "reward_coins", "reward_min_rating", "reward_min_chars",
                  "place_enabled", "place_after_hours", "place_until_hours", "place_repeat_days", "google_review_url", "yandex_review_url")
        help_texts = {
            "place_enabled": "Onlayn buyurtma yetkazilgandan keyin mijozga bitta xabar: «Xizmatimiz yoqqan bo'lsa, Google yoki Yandex xaritasida yozib qoldiring» — "
                             "⭐ Google va ⭐ Yandex tugmalari bilan (Telegram + saytdagi bildirishnomalar). Har soat 10:00–19:00 oralig'ida tekshiriladi. "
                             "Coin yoki chegirma VA'DA QILINMAYDI, hamma mijozga birday yuboriladi — Google/Yandex qoidalari shuni talab qiladi.",
            "place_repeat_days": "Bir mijoz shuncha kun ichida faqat bir marta so'raladi, nechta buyurtma bermasin — bezovta qilmaslik uchun.",
            "google_review_url": "Odatiy: NUTRIZONE (Qo'yliq) Google kartasining «sharh yozish» oynasi. Bo'sh qoldirsangiz, Google tugmasi chiqmaydi.",
            "yandex_review_url": "Odatiy: Nutrizone Yandex kartasining sharhlar bo'limi.",
            "reward_enabled": "Har bir yetkazilgan onlayn buyurtma uchun mijozning BITTA sharhiga coin avtomatik tushadi (sharh saytda chiqqanda). "
                              "Sharh buyurtma yetkazilgandan keyin yozilgan bo'lishi kerak; ro'yxatdan o'tmagan (mehmon) mijozlar hisobga olinmaydi.",
            "reward_coins": "1 coin = 1 so'm. Odatiy: 1 000.",
            "reward_min_rating": "1 — har qanday baho (tavsiya etiladi: halol sharhlar reytingga ishonchni oshiradi va Google qoidalariga mos).",
            "reward_min_chars": "Bir so'zli («zo'r») sharhlarga coin berilmasin — odatiy 30 belgi (1–2 gap).",
            "enabled": "Har kuni 12:00 da (Toshkent) mahsulotini olgan mijozga bir marta «… sizga yoqdimi?» xabari boradi — saytdagi bildirishnomalarga va Telegram'ga, "
                       "sharh yozish tugmasi bilan. Bir xarid uchun bitta xabar; mijoz allaqachon sharh yozgan mahsulotlar so'ralmaydi. Mukofot yoqilgan bo'lsa, xabarda coin miqdori ham yoziladi.",
            "ask_after_days": "Buyurtma yetkazilgandan (yoki do'kondagi xariddan) shuncha kun o'tgach — mahsulotni sinab ko'rishga vaqt bo'lsin.",
            "ask_until_days": "Shundan eski xaridlar uchun so'ralmaydi — mijoz eslay olmaydi.",
        }

    def clean(self):
        data = super().clean()
        after, until = data.get("ask_after_days"), data.get("ask_until_days")
        if after and until and until <= after:
            self.add_error("ask_until_days", "«Necha kundan keyin» dan katta bo'lsin.")
        p_after, p_until = data.get("place_after_hours"), data.get("place_until_hours")
        if p_after and p_until and p_until <= p_after:
            self.add_error("place_until_hours", "«Necha soat keyin» dan katta bo'lsin.")
        return data


@admin.register(orm.ReviewRequestSettings)
class ReviewRequestSettingsAdmin(PremiumFormMixin, admin.ModelAdmin):
    """Sharh so'rovi: the singleton -- on/off and the days window of the "how was it?" message."""

    form = ReviewRequestSettingsForm
    fieldsets = (("Sharh so'rovi", {"fields": ("enabled", "ask_after_days", "ask_until_days")}),
                 ("Sharh uchun coin", {"fields": ("reward_enabled", "reward_coins", "reward_min_rating", "reward_min_chars")}),
                 ("Xaritada baholash (Google / Yandex)", {"fields": ("place_enabled", "place_after_hours", "place_until_hours", "place_repeat_days",
                                                                     "google_review_url", "yandex_review_url")}))
    hero_icon, hero_tone = "fa-comment-dots", "#eab308"

    def changelist_view(self, request, extra_context=None):
        return redirect(reverse("admin:reviews_reviewrequestsettings_change", args=[orm.ReviewRequestSettings.load().pk]))

    def get_object(self, request, object_id, from_field=None):
        return orm.ReviewRequestSettings.load()  # a bookmarked /1/change/ works on a fresh database too

    def has_add_permission(self, request) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False

    def response_change(self, request, obj):
        messages.success(request, "Sharh so'rovi sozlamalari saqlandi — keyingi yuborishda (har kuni 12:00) kuchga kiradi.")
        return redirect(request.path)

    def form_hero(self, request, obj):
        from apps.notifications.infrastructure.models import NotificationModel

        since = timezone.now() - timedelta(days=30)
        asks = NotificationModel.objects.filter(kind="review_request", created_at__gte=since)
        asked = list(asks.values_list("recipient_id", "created_at"))
        first_ask = {}
        for customer, at in asked:
            first_ask[customer] = min(at, first_ask.get(customer, at))
        answered = {c for c, at in orm.ReviewModel.objects.filter(customer_id__in=first_ask, created_at__gte=since).values_list("customer_id", "created_at") if at >= first_ask[c]}
        opened = asks.exclude(seen_at=None, read_at=None).count()
        paid = orm.ReviewRewardModel.objects.filter(created_at__gte=since)
        rewards_n, rewards_sum = paid.count(), sum(paid.values_list("coins", flat=True))
        rate = f"{len(answered) * 100 // len(first_ask)}%" if first_ask else ""
        return {
            "title": "Sharh so'rovi", "subtitle": f"xariddan {obj.ask_after_days}–{obj.ask_until_days} kun o'tib, har kuni 12:00 da",
            "chips": [ui.chip("Yoqilgan" if obj.enabled else "O'chirilgan", "#16a34a" if obj.enabled else "#64748b", "fa-power-off"),
                      ui.chip(f"Har buyurtmaga 1 sharh · {obj.reward_coins:,} coin".replace(",", " ") if obj.reward_enabled and obj.reward_coins else "Bonussiz",
                              "#eab308" if obj.reward_enabled and obj.reward_coins else "#64748b", "fa-coins")],
            "stats": [
                hero_stat("Yuborilgan", len(asked), "#eab308", "oxirgi 30 kun", "fa-paper-plane"),
                hero_stat("Ko'rilgan", opened, "#0891b2", "bildirishnoma ochilgan", "fa-eye"),
                hero_stat("Sharh yozganlar", len(answered), "#16a34a", f"so'ralganlarning {rate}" if first_ask else "hali so'rov yo'q", "fa-star"),
                hero_stat("Coin berilgan sharhlar", rewards_n, "#eab308", f"{rewards_sum:,} coin · 30 kun".replace(",", " "), "fa-coins"),
            ],
            "links": [{"label": "Sharhlar", "url": reverse("admin:reviews_reviewmodel_changelist"), "icon": "fa-star", "primary": True}],
        }


# ---------------------------------------------------------------- product questions ("Savol-javob")

from apps.reviews.infrastructure import questions as q_service  # noqa: E402

Q_STATUS = {"pending": ("Javob kutilmoqda", "#d97706"), "answered": ("Saytda", "#16a34a"), "hidden": ("Yashirilgan", "#64748b")}


class ProductQuestionForm(forms.ModelForm):
    class Meta:
        model = orm.ProductQuestionModel
        fields = ("answer", "status")
        labels = {"answer": "Do'kon javobi", "status": "Holat"}
        help_texts = {
            "answer": "Javob saqlanganda savol mahsulot sahifasidagi «Savol-javob» bo'limida chiqadi va mijozga bir marta bildirishnoma boradi. "
                      "Aniq, qisqa va to'g'ri yozing — tibbiy tashxis qo'ymang, kerak bo'lsa shifokor bilan maslahatlashishni tavsiya qiling.",
            "status": "«Yashirilgan» — savol saytda ko'rinmaydi (spam, reklama, mahsulotga aloqasiz).",
        }
        widgets = {"answer": forms.Textarea(attrs={"rows": 5, "maxlength": q_service.ANSWER_MAX, "placeholder": "Masalan: Ha, bu protein laktozasiz — tarkibida sut qandi yo'q."})}

    def clean(self):
        data = super().clean()
        if data.get("status") == "answered" and not (data.get("answer") or "").strip():
            self.add_error("answer", "«Saytda» holati uchun javob yozing.")
        return data


@admin.register(orm.ProductQuestionModel)
class ProductQuestionAdmin(PremiumListMixin, PremiumFormMixin, admin.ModelAdmin):
    """Savollar: customers' questions from the product page; answering publishes them and tells the asker."""

    form = ProductQuestionForm
    list_display = ("created_at",)
    search_fields = ("question", "answer", "author_name")
    ordering = ("-created_at",)
    list_per_page = 30
    readonly_fields = ("question_panel",)
    fieldsets = (("Savol", {"classes": ("nzi-panel",), "fields": ("question_panel",)}), ("Javob", {"fields": ("answer", "status")}))
    actions = ["hide_selected"]

    nz_icon, nz_tone, nz_title = "fa-circle-question", "#0ea5e9", "Mahsulot savollari"
    nz_subtitle = "Mijozlar mahsulot sahifasida bergan savollar. Javob yozilgach savol saytdagi «Savol-javob» bo'limida chiqadi va mijozga xabar boradi."
    nz_columns = (("Mahsulot", ""), ("Savol", ""), ("Mijoz", ""), ("Sana", ""), ("Holat", "r"))
    nz_grid = "minmax(180px,1.3fr) minmax(240px,2.4fr) minmax(130px,1fr) 100px 150px"
    nz_search = "Savol yoki javob matni…"
    nz_empty = ("Hali savol yo'q", "Mijoz mahsulot sahifasida savol berganda shu yerda paydo bo'ladi.")
    nz_css = ("admin/css/nutrizone-reviews.css",)
    hero_icon, hero_tone = "fa-circle-question", "#0ea5e9"

    def has_add_permission(self, request) -> bool:
        return False  # questions are asked by customers

    def has_delete_permission(self, request, obj=None) -> bool:
        return False  # hide instead

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        st = request.GET.get("status__exact")
        return qs.filter(status=st) if st in Q_STATUS else qs

    def get_changelist(self, request, **kwargs):
        from django.contrib.admin.views.main import ChangeList

        class _CL(ChangeList):
            def get_filters_params(self, params=None):
                out = super().get_filters_params(params)
                out.pop("status__exact", None)
                return out

        return _CL

    def nz_stats(self, request):
        k = orm.ProductQuestionModel.objects.aggregate(
            pending=Count("id", filter=Q(status="pending")), answered=Count("id", filter=Q(status="answered")), hidden=Count("id", filter=Q(status="hidden")))
        week = orm.ProductQuestionModel.objects.filter(created_at__gte=timezone.now() - timedelta(days=7)).count()
        return [
            ui.stat_card("Javob kutmoqda", k["pending"], "#d97706" if k["pending"] else "#16a34a", "fa-hourglass-half", "tezroq javob bering" if k["pending"] else "navbat bo'sh", "?status__exact=pending"),
            ui.stat_card("Saytda", k["answered"], "#16a34a", "fa-globe", "javob berilgan", "?status__exact=answered"),
            ui.stat_card("Shu hafta", week, "#0ea5e9", "fa-calendar-week", "yangi savollar"),
            ui.stat_card("Yashirilgan", k["hidden"], "#64748b", "fa-eye-slash", "", "?status__exact=hidden"),
        ]

    def nz_tabs(self, request):
        counts = dict(orm.ProductQuestionModel.objects.values_list("status").annotate(n=Count("id")))
        return ui.tabs_for(request, "status__exact", [("", "Hammasi", sum(counts.values()))] + [(s, v[0], counts.get(s, 0)) for s, v in Q_STATUS.items()],
                           {s: v[1] for s, v in Q_STATUS.items()})

    def nz_prepare(self, request, objs):
        self._p = _products([o.product_id for o in objs])

    def nz_row(self, o):
        p = self._p.get(o.product_id)
        label, color = Q_STATUS.get(o.status, (o.status, "#64748b"))
        return [
            format_html("<b>{}</b>", p["name"] if p else "O'chirilgan mahsulot"),
            format_html("<span>{}</span>{}", o.question[:140], format_html("<br><small>↳ {}</small>", o.answer[:90]) if o.answer else ""),
            format_html("{}", o.author_name or "Mijoz"),
            format_html("<small>{}</small>", ui.local(o.created_at)),
            format_html('<span class="nzi-pill" style="--t:{}">{}</span>', color, label),
        ]

    @admin.display(description="Savol")
    def question_panel(self, obj):
        p = _products([obj.product_id]).get(obj.product_id)
        product = format_html('<a href="{}"><b>{}</b></a>', p["url"], p["name"]) if p else "O'chirilgan mahsulot"
        answered = format_html(" · javob: {} · {}", obj.answered_by or "Do'kon", ui.local(obj.answered_at, "%d.%m.%Y %H:%M")) if obj.answered_at else ""
        templates = (("Ha", "Ha, "), ("Tarkib", "Tarkibi bo'yicha: "), ("Shifokor", "Bu savol bo'yicha shifokor yoki dietolog bilan maslahatlashishingizni tavsiya qilamiz. "),
                     ("Do'konda bor", "Ha, bu mahsulot do'konlarimizda mavjud — sahifadagi «Do'konlarda mavjudlik» bo'limidan yaqin filialni ko'rishingiz mumkin."))
        chips = format_html_join("", '<button type="button" class="nzr-tpl" data-nzq-tpl="{}">{}</button>', ((t, label) for label, t in templates))
        return format_html(
            '<div class="nzi-panel-body"><p style="margin:0 0 6px">{}</p><blockquote style="margin:0 0 8px;padding:10px 14px;border-radius:14px;'
            'background:color-mix(in srgb,#0ea5e9 9%,transparent);font-size:15px">{}</blockquote>'
            '<small>{} · {}{}</small><p style="margin:10px 0 0" class="nzr-tpls">{}</p></div>'
            '<script>document.addEventListener("click",function(e){{var b=e.target.closest("[data-nzq-tpl]");if(!b)return;'
            'var t=document.getElementById("id_answer");if(!t)return;t.value=(t.value?t.value+" ":"")+b.dataset.nzqTpl;t.focus();}});</script>',
            product, obj.question, obj.author_name or "Mijoz", ui.local(obj.created_at, "%d.%m.%Y %H:%M"), answered, chips,
        )

    def save_model(self, request, obj, form, change):
        actor = getattr(request.user, "get_full_name", lambda: "")() or request.user.get_username()
        hide = form.cleaned_data.get("status") == "hidden"
        if not hide:
            q_service.set_hidden(obj.pk, False)  # un-hide first, so a first answer still notifies the asker
        result = q_service.answer(obj.pk, form.cleaned_data.get("answer", ""), actor)
        if hide:
            q_service.set_hidden(obj.pk, True)
        if result == "added":
            messages.success(request, "Javob saqlandi — savol saytda chiqdi va mijozga bildirishnoma yuborildi.")

    @admin.action(description="Tanlanganlarni yashirish")
    def hide_selected(self, request, queryset):
        for pk in queryset.values_list("pk", flat=True):
            q_service.set_hidden(pk, True)
        messages.success(request, "Yashirildi.")
