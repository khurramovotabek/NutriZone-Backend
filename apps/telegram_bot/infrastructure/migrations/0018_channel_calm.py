"""A calmer shop channel (2026-12-02): event posts capped per day, spaced from other posts, folded into one «🆕 Yangi
kelganlar» digest when many are waiting, and silent; daily slots after the first one of the day silent too."""
from __future__ import annotations

from django.db import migrations, models


def forwards(apps, schema_editor):
    Slot = apps.get_model("telegram_bot", "ChannelPostSlot")
    first = Slot.objects.filter(is_active=True).order_by("time").first()
    Slot.objects.exclude(pk=getattr(first, "pk", None)).update(silent=True)


class Migration(migrations.Migration):
    dependencies = [("telegram_bot", "0017_channel_daily_tip")]
    operations = [
        migrations.AddField("channelautopostsettings", "events_per_day", models.PositiveSmallIntegerField(
            "Hodisa postlari kuniga ko'pi bilan", default=1, help_text="Yangi mahsulot / chegirma / yana sotuvda postlari. 0 — cheklovsiz.")),
        migrations.AddField("channelautopostsettings", "event_gap_minutes", models.PositiveSmallIntegerField(
            "Postlar orasidagi minimal vaqt (daqiqa)", default=120,
            help_text="Hodisa posti kanaldagi boshqa postdan (jadval, qo'lda) kamida shuncha keyin va keyingi jadval postidan oldin chiqadi. 0 — yo'q.")),
        migrations.AddField("channelautopostsettings", "digest_min", models.PositiveSmallIntegerField(
            "Jamlanma: navbatda shuncha bo'lsa", default=3,
            help_text="Navbatda shuncha yoki ko'proq hodisa bo'lsa, ular bitta «🆕 Yangi kelganlar» postiga jamlanadi. 0 — jamlanmasiz.")),
        migrations.AddField("channelautopostsettings", "events_silent", models.BooleanField(
            "Hodisa postlari ovozsiz", default=True,
            help_text="Obunachilarga bildirishnoma ovozsiz keladi — kanal ko'p post qilsa ham bezovta qilmaydi.")),
        migrations.AddField("channelpostslot", "silent", models.BooleanField(
            "Ovozsiz", default=False, help_text="Obunachilarga bildirishnoma ovozsiz keladi. Odatda kuniga faqat bitta post ovozli bo'ladi.")),
        migrations.AddField("telegrampost", "bundle", models.JSONField(default=list, blank=True)),
        migrations.RunPython(forwards, migrations.RunPython.noop),
    ]
