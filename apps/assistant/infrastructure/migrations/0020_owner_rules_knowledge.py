"""Owner's age and payment rules in every knowledge answer (see _owner_rules.py)."""
from django.db import migrations

from . import _owner_rules


def apply(apps, schema_editor):
    KnowledgeEntry = apps.get_model("assistant", "KnowledgeEntry")
    for e in KnowledgeEntry.objects.all():
        changed = {}
        for field in ("answer_uz", "answer_ru", "answer_en"):
            text = getattr(e, field) or ""
            new = text
            for old, repl in _owner_rules.REWRITES:
                new = new.replace(old, repl)
            if new != text:
                changed[field] = new
        if changed:
            KnowledgeEntry.objects.filter(pk=e.pk).update(**changed)


class Migration(migrations.Migration):
    dependencies = [("assistant", "0019_expert_pro_knowledge")]
    operations = [migrations.RunPython(apply, migrations.RunPython.noop)]
