"""Re-applies the protein / gainer / creatine warnings + directions texts (sports_guidance.py).

    python manage.py apply_sports_guidance [--dry-run]
"""
from django.core.management.base import BaseCommand
from django.db import transaction


class Command(BaseCommand):
    help = "Writes owner's age guidance and uz/ru directions on protein, gainer and creatine products."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, dry_run=False, **options):
        from apps.products.infrastructure import models as orm
        from apps.products.infrastructure import sports_guidance
        from apps.products.infrastructure.cache import invalidate_all_product_caches

        with transaction.atomic():
            stats = sports_guidance.apply(orm.Product, orm.Category, orm.CategoryTranslation)
            if dry_run:
                transaction.set_rollback(True)
        if not dry_run:
            invalidate_all_product_caches()
        self.stdout.write(self.style.SUCCESS(f"{'would update' if dry_run else 'updated'}: {stats}"))
