"""Schedules ordering.place_review_requests hourly 10:05-19:05 Tashkent: Google/Yandex review ask a day after delivery."""
from __future__ import annotations

from django.db import migrations

TASK_NAME = "Orders: map review requests (Google/Yandex)"


def forwards(apps, schema_editor):
    CrontabSchedule = apps.get_model("django_celery_beat", "CrontabSchedule")
    PeriodicTask = apps.get_model("django_celery_beat", "PeriodicTask")
    schedule, _ = CrontabSchedule.objects.get_or_create(minute="5", hour="10-19", day_of_week="*", day_of_month="*", month_of_year="*", timezone="Asia/Tashkent")
    PeriodicTask.objects.update_or_create(
        name=TASK_NAME,
        defaults={"task": "ordering.place_review_requests", "crontab": schedule, "interval": None, "enabled": True,
                  "description": "apps/ordering/infrastructure/place_reviews.py"},
    )


def backwards(apps, schema_editor):
    apps.get_model("django_celery_beat", "PeriodicTask").objects.filter(name=TASK_NAME).delete()


class Migration(migrations.Migration):
    dependencies = [("ordering", "0016_gift_offer"), ("django_celery_beat", "0019_alter_periodictasks_options")]
    operations = [migrations.RunPython(forwards, backwards)]
