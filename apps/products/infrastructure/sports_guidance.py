"""
Owner's guidance texts for protein, gainer and creatine products (2026-12-06), in uz / ru / en.

- Age rule (owner): protein and gainers from 4 years, creatine from 12 years, in an age-appropriate serving.
- Tone: helpful and confident, no wording that talks the customer out of buying ("not for children", "adults only").
- Warnings are replaced with the category text on every product of the subtree (they were imported English
  boilerplate). Directions keep a product's own text; only an empty one, or an uz / ru one still in English, gets the
  category text.

Applied by migration products 00xx_sports_guidance and by `manage.py apply_sports_guidance` (re-runnable).
"""
from __future__ import annotations

import re

LOCALES = ("uz", "ru", "en")

# English category slug of each subtree root -> kind
ROOTS = {"proteins": "protein", "gainers": "gainer", "creatine": "creatine"}

WARNINGS = {
    "protein": {
        "uz": (
            "4 yoshdan iste'mol qilish mumkin — bolalarga porsiyani yoshi va vazniga mos ravishda kamaytirib bering.\n"
            "Kunlik tavsiya etilgan porsiya yaxshi natija uchun yetarli, uni oshirish shart emas.\n"
            "Protein kunlik ovqatlanishni to'ldiradi: oqsil ehtiyojini qulay va tez yopadi.\n"
            "Biror tarkibiy qismga allergiyangiz bo'lsa, yorliqdagi tarkibni tekshiring.\n"
            "Quruq, salqin joyda, qopqog'ini mahkam yopib saqlang."
        ),
        "ru": (
            "Можно с 4 лет — детям порцию уменьшают в соответствии с возрастом и весом.\n"
            "Рекомендуемой суточной порции достаточно для хорошего результата, увеличивать её не нужно.\n"
            "Протеин дополняет ежедневное питание: удобно и быстро закрывает потребность в белке.\n"
            "Если у вас аллергия на какой-либо компонент, проверьте состав на этикетке.\n"
            "Хранить в сухом прохладном месте, плотно закрыв крышку."
        ),
        "en": (
            "Suitable from 4 years of age — for children, reduce the serving to match their age and body weight.\n"
            "The recommended daily serving is enough for good results; there is no need to exceed it.\n"
            "Protein complements your daily diet and covers your protein needs quickly and conveniently.\n"
            "If you are allergic to any ingredient, check the composition on the label.\n"
            "Store in a cool, dry place with the lid tightly closed."
        ),
    },
    "gainer": {
        "uz": (
            "4 yoshdan iste'mol qilish mumkin — bolalarga porsiyani yoshi va vazniga mos ravishda kamaytirib bering.\n"
            "Gainer kaloriyaga boy: kunlik porsiyani 2–3 marta ichishga bo'lish qulay va yaxshi hazm bo'ladi.\n"
            "Massa olishda gainerni muntazam ovqatlanish va mashg'ulot bilan birga iching.\n"
            "Biror tarkibiy qismga allergiyangiz bo'lsa, yorliqdagi tarkibni tekshiring.\n"
            "Quruq, salqin joyda, qopqog'ini mahkam yopib saqlang."
        ),
        "ru": (
            "Можно с 4 лет — детям порцию уменьшают в соответствии с возрастом и весом.\n"
            "Гейнер калорийный: суточную порцию удобно разделить на 2–3 приёма — так он лучше усваивается.\n"
            "Для набора массы пейте гейнер вместе с регулярным питанием и тренировками.\n"
            "Если у вас аллергия на какой-либо компонент, проверьте состав на этикетке.\n"
            "Хранить в сухом прохладном месте, плотно закрыв крышку."
        ),
        "en": (
            "Suitable from 4 years of age — for children, reduce the serving to match their age and body weight.\n"
            "Gainers are calorie-dense: splitting the daily serving into 2–3 shakes is convenient and easier to digest.\n"
            "For gaining mass, take your gainer alongside regular meals and training.\n"
            "If you are allergic to any ingredient, check the composition on the label.\n"
            "Store in a cool, dry place with the lid tightly closed."
        ),
    },
    "creatine": {
        "uz": (
            "12 yoshdan iste'mol qilish mumkin — yoshga mos dozada.\n"
            "Kreatin eng ko'p o'rganilgan sport qo'shimchalaridan biri: kuch, chidamlilik va tiklanishni qo'llab-quvvatlaydi.\n"
            "Natija muntazam qabul qilishda keladi — har kuni, dam olish kunlari ham iching.\n"
            "Kun davomida yetarli suv iching (taxminan 2–3 litr).\n"
            "Quruq, salqin joyda, qopqog'ini mahkam yopib saqlang."
        ),
        "ru": (
            "Можно с 12 лет — в дозировке, соответствующей возрасту.\n"
            "Креатин — одна из самых изученных спортивных добавок: поддерживает силу, выносливость и восстановление.\n"
            "Результат даёт регулярный приём — принимайте каждый день, в том числе в дни отдыха.\n"
            "В течение дня пейте достаточно воды (примерно 2–3 литра).\n"
            "Хранить в сухом прохладном месте, плотно закрыв крышку."
        ),
        "en": (
            "Suitable from 12 years of age — in an age-appropriate dose.\n"
            "Creatine is one of the most researched sports supplements: it supports strength, endurance and recovery.\n"
            "Results come from regular use — take it every day, rest days included.\n"
            "Drink enough water through the day (about 2–3 litres).\n"
            "Store in a cool, dry place with the lid tightly closed."
        ),
    },
}

DIRECTIONS = {
    "protein": {
        "uz": (
            "1 porsiyani (o'lchov qoshig'i — miqdori yorliqda) 250–300 ml suv yoki sut bilan shaykerda aralashtiring.\n"
            "Mashg'ulotdan keyin 30–60 daqiqa ichida yoki ovqatlar orasida iching; kuniga 1–3 porsiya — kunlik oqsil ehtiyojingizga qarab.\n"
            "4 yoshdan: bolalarga porsiyani yoshi va vazniga mos kamaytiring."
        ),
        "ru": (
            "Смешайте 1 порцию (мерная ложка — количество указано на этикетке) с 250–300 мл воды или молока в шейкере.\n"
            "Пейте в течение 30–60 минут после тренировки или между приёмами пищи; 1–3 порции в день — по вашей суточной потребности в белке.\n"
            "С 4 лет: детям порцию уменьшают по возрасту и весу."
        ),
        "en": (
            "Mix 1 serving (scoop — amount on the label) with 250–300 ml of water or milk in a shaker.\n"
            "Drink within 30–60 minutes after training or between meals; 1–3 servings a day, depending on your daily protein needs.\n"
            "From 4 years: for children, reduce the serving to match age and body weight."
        ),
    },
    "casein": {
        "uz": (
            "1 porsiyani (o'lchov qoshig'i — miqdori yorliqda) 250–300 ml suv yoki sut bilan shaykerda aralashtiring.\n"
            "Kazein sekin hazm bo'ladi: uxlashdan oldin yoki ovqatlar orasidagi uzoq tanaffusda iching.\n"
            "4 yoshdan: bolalarga porsiyani yoshi va vazniga mos kamaytiring."
        ),
        "ru": (
            "Смешайте 1 порцию (мерная ложка — количество указано на этикетке) с 250–300 мл воды или молока в шейкере.\n"
            "Казеин усваивается медленно: пейте перед сном или при длинном перерыве между приёмами пищи.\n"
            "С 4 лет: детям порцию уменьшают по возрасту и весу."
        ),
        "en": (
            "Mix 1 serving (scoop — amount on the label) with 250–300 ml of water or milk in a shaker.\n"
            "Casein digests slowly: drink it before bed or during a long gap between meals.\n"
            "From 4 years: for children, reduce the serving to match age and body weight."
        ),
    },
    "gainer": {
        "uz": (
            "Yorliqdagi porsiyani 400–600 ml sut yoki suv bilan shaykerda yoki blenderda aralashtiring.\n"
            "Kunlik porsiyani 2–3 marta ichishga bo'ling: nonushta bilan, mashg'ulotdan keyin va ovqatlar orasida.\n"
            "4 yoshdan: bolalarga porsiyani yoshi va vazniga mos kamaytiring."
        ),
        "ru": (
            "Смешайте порцию с этикетки с 400–600 мл молока или воды в шейкере или блендере.\n"
            "Разделите суточную порцию на 2–3 приёма: с завтраком, после тренировки и между приёмами пищи.\n"
            "С 4 лет: детям порцию уменьшают по возрасту и весу."
        ),
        "en": (
            "Mix the serving on the label with 400–600 ml of milk or water in a shaker or blender.\n"
            "Split the daily serving into 2–3 shakes: with breakfast, after training and between meals.\n"
            "From 4 years: for children, reduce the serving to match age and body weight."
        ),
    },
    "creatine": {
        "uz": (
            "Kuniga 1 porsiya (odatda 3–5 g, yorliqqa qarang) — suv, sharbat yoki protein kokteyli bilan.\n"
            "Mashg'ulot kunlari mashg'ulotdan keyin, dam olish kunlari istalgan vaqtda; ovqat bilan birga yaxshi o'zlashtiriladi.\n"
            "12 yoshdan — yoshga mos dozada. Kun davomida yetarli suv iching."
        ),
        "ru": (
            "1 порция в день (обычно 3–5 г, см. этикетку) — с водой, соком или протеиновым коктейлем.\n"
            "В дни тренировок — после тренировки, в дни отдыха — в любое время; лучше усваивается вместе с едой.\n"
            "С 12 лет — в дозировке по возрасту. В течение дня пейте достаточно воды."
        ),
        "en": (
            "1 serving a day (usually 3–5 g, see the label) with water, juice or a protein shake.\n"
            "On training days after your workout, on rest days at any time; it is absorbed best with a meal.\n"
            "From 12 years — in an age-appropriate dose. Drink enough water through the day."
        ),
    },
}

_CYRILLIC = re.compile(r"[а-яё]", re.I)
_EN_WORDS = re.compile(r"\b(the|with|and|of|mix|take|serving|scoop|daily|water|before|after|do not|per)\b", re.I)
_UZ_MARKERS = re.compile(r"(o'|g'|o‘|g‘|ʻ|\b(va|bilan|kuniga|porsiya|suv|oldin|keyin|ichida)\b)", re.I)


def needs_text(value: str | None, lang: str) -> bool:
    """True when the field is empty or still holds (imported) English text in an uz / ru field."""
    text = (value or "").strip()
    if not text:
        return True
    if lang == "ru":
        return not _CYRILLIC.search(text)
    if lang == "uz":
        return bool(_EN_WORDS.search(text)) and not _UZ_MARKERS.search(text)
    return False


def _subtree_ids(Category, CategoryTranslation, root_slug: str) -> tuple[set, set]:
    """(all category ids in the subtree, casein category ids) by the English slug of the root."""
    root = CategoryTranslation.objects.filter(locale_code="en", slug=root_slug).values_list("category_id", flat=True).first()
    if root is None:
        return set(), set()
    ids, frontier = {root}, [root]
    while frontier:
        frontier = list(Category.objects.filter(parent_id__in=frontier).values_list("id", flat=True))
        ids.update(frontier)
    casein = set(CategoryTranslation.objects.filter(locale_code="en", slug="casein", category_id__in=ids).values_list("category_id", flat=True))
    return ids, casein


def apply(Product, Category, CategoryTranslation) -> dict:
    """Writes the texts; returns counters. Model classes are passed in so a migration can use its historical models."""
    stats = {"products": 0, "warnings": 0, "directions": 0}
    for root_slug, kind in ROOTS.items():
        ids, casein_ids = _subtree_ids(Category, CategoryTranslation, root_slug)
        if not ids:
            continue
        for product in Product.objects.filter(category_id__in=ids).iterator():
            changed = []
            for lang in LOCALES:
                warn_field = f"warnings_text_{lang}"
                text = WARNINGS[kind][lang]
                if (getattr(product, warn_field) or "").strip() != text:
                    setattr(product, warn_field, text)
                    changed.append(warn_field)
                    stats["warnings"] += 1
                dir_field = f"directions_text_{lang}"
                if needs_text(getattr(product, dir_field), lang):
                    dir_kind = "casein" if product.category_id in casein_ids else kind
                    setattr(product, dir_field, DIRECTIONS[dir_kind][lang])
                    changed.append(dir_field)
                    stats["directions"] += 1
            if changed:
                product.save(update_fields=changed)
                stats["products"] += 1
    return stats
