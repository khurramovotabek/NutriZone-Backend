"""
One way to name a purchasable variant everywhere it is shown (POS, receipts, stock, transfers, price list, Telegram,
cart / order screens): "2.27 kg · Chocolate" -- size, then flavour, then (optionally) the package.

Each variant of a product family is one size x one flavour (ProductVariant.flavour), so a line that says only
"2.27 kg" can no longer tell a cashier or a picker which tub to take.
"""
from __future__ import annotations


# count units read in the screen's language ("42 capsule" on an Uzbek receipt read as English); g / kg / ml / l are
# international symbols and stay as they are
COUNT_UNITS = {
    "tablet": {"uz": "tabletka", "ru": "табл.", "en": "tablets"},
    "capsule": {"uz": "kapsula", "ru": "капс.", "en": "capsules"},
    "gummy": {"uz": "marmelad", "ru": "мармел.", "en": "gummies"},
    "chewable": {"uz": "chaynaladigan", "ru": "жев. табл.", "en": "chewables"},
}


def size_text(value, unit, locale: str | None = "uz") -> str | None:
    if not value:
        return None
    number = int(value) if float(value).is_integer() else round(float(value), 3)
    names = COUNT_UNITS.get(unit)
    return f"{number} {names.get((locale or 'uz')[:2], names['uz']) if names else unit}"


def translated_name(obj, locale: str | None = "uz") -> str:
    """The name of a Flavour / Package in `locale` (then uz, en, anything) -- uses prefetched translations."""
    if obj is None:
        return ""
    rows = {t.locale_code: t.name for t in obj.translations.all()}
    return rows.get((locale or "uz")[:2]) or rows.get("uz") or rows.get("en") or next(iter(rows.values()), "")


def variant_label(variant, locale: str | None = "uz", *, package: bool = True) -> str | None:
    parts = [size_text(variant.weight_value, variant.weight_unit, locale)]
    if getattr(variant, "flavour_id", None) and getattr(variant, "flavour", None) is not None:
        parts.append(translated_name(variant.flavour, locale))
    if package and getattr(variant, "package_id", None) and getattr(variant, "package", None) is not None:
        parts.append(translated_name(variant.package, locale))
    return " · ".join(p for p in parts if p) or None
