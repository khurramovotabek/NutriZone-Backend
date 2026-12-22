"""The branches were renamed LifeSport -> NutriZone in the dashboard (2026-12-21). This finishes the move for the two
things that must not change by hand: the URL slug (lifesport-andijon -> nutrizone-andijon; the storefront answers the
old address with a permanent 308 redirect, next.config.ts, shipped in the same deploy) and the old @lifesportpit
Telegram link (-> the NutriZone channel @nutrizonepit). A slug that is already taken is left alone, and running it
twice changes nothing."""
from django.db import migrations

OLD_PREFIX, NEW_PREFIX = "lifesport-", "nutrizone-"


def forwards(apps, schema_editor):
    Store = apps.get_model("stores", "Store")
    taken = set(Store.objects.values_list("slug", flat=True))
    for store in Store.objects.filter(slug__startswith=OLD_PREFIX):
        changed = []
        new_slug = NEW_PREFIX + store.slug[len(OLD_PREFIX):]
        if new_slug not in taken:
            taken.discard(store.slug)
            taken.add(new_slug)
            store.slug = new_slug
            changed.append("slug")
        if store.telegram_username.lstrip("@").lower() == "lifesportpit":
            store.telegram_username = "nutrizonepit"
            changed.append("telegram_username")
        if changed:
            store.save(update_fields=changed)


class Migration(migrations.Migration):
    dependencies = [("stores", "0024_standard_working_hours")]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
