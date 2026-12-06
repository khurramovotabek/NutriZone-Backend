import uuid

import pytest

from apps.products.infrastructure import models as orm
from apps.products.infrastructure import sports_guidance as sg


def _cat(slug, parent=None):
    c = orm.Category.objects.create(parent=parent)
    for loc in ("uz", "ru", "en"):
        orm.CategoryTranslation.objects.create(category=c, locale_code=loc, name=slug, slug=f"{slug}-{loc}" if loc != "en" else slug)
    return c


def test_needs_text():
    assert sg.needs_text("", "uz") and sg.needs_text(None, "ru")
    assert sg.needs_text("Mix 1 scoop with 250 ml of water", "uz")
    assert not sg.needs_text("1 porsiyani 250 ml suv bilan aralashtiring", "uz")
    assert sg.needs_text("Mix 1 scoop with water", "ru")
    assert not sg.needs_text("Смешайте 1 порцию с водой", "ru")
    assert not sg.needs_text("Mix 1 scoop", "en")


@pytest.mark.django_db
def test_apply_writes_age_guidance_and_keeps_own_directions():
    proteins = _cat("proteins")
    casein = _cat("casein", proteins)
    creatine = _cat("creatine")
    other = _cat("vitamins")

    def make(cat, **kw):
        return orm.Product.objects.create(id=uuid.uuid4(), status="published", category=cat, **kw)

    p1 = make(casein, warnings_text_en="Not intended for children. For adults only.", directions_text_en="Own EN text",
              directions_text_uz="Mix 1 scoop with water", directions_text_ru="Смешайте свою порцию")
    p2 = make(creatine)
    p3 = make(other, warnings_text_en="Not intended for children.")
    stats = sg.apply(orm.Product, orm.Category, orm.CategoryTranslation)
    for p in (p1, p2, p3):
        p.refresh_from_db()
    assert stats["products"] == 2
    assert p1.warnings_text_uz.startswith("4 yoshdan") and "adults only" not in p1.warnings_text_en
    assert p1.directions_text_en == "Own EN text" and p1.directions_text_ru == "Смешайте свою порцию"
    assert p1.directions_text_uz == sg.DIRECTIONS["casein"]["uz"]
    assert p2.warnings_text_ru.startswith("Можно с 12 лет") and p2.directions_text_uz == sg.DIRECTIONS["creatine"]["uz"]
    assert p3.warnings_text_en == "Not intended for children."
    assert sg.apply(orm.Product, orm.Category, orm.CategoryTranslation)["products"] == 0
