"""Owner's age guidance (protein / gainer 4+, creatine 12+) and uz / ru directions on protein, gainer and creatine
products -- texts in apps/products/infrastructure/sports_guidance.py (2026-12-06)."""
from django.db import migrations


def forwards(apps, schema_editor):
    from apps.products.infrastructure import sports_guidance

    sports_guidance.apply(apps.get_model("products", "Product"), apps.get_model("products", "Category"),
                          apps.get_model("products", "CategoryTranslation"))
    try:  # cached product pages pick the new texts up at once
        from apps.products.infrastructure.cache import invalidate_all_product_caches

        invalidate_all_product_caches()
    except Exception:  # noqa: BLE001 -- no cache backend during some migrate runs
        pass


class Migration(migrations.Migration):
    dependencies = [("products", "0037_gift_offer")]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
