"""Count units in a variant's size read in the screen's language (the Dashboard showed "42 capsule" in Uzbek)."""
from apps.products.infrastructure.variant_labels import size_text


def test_count_units_follow_the_language_and_weights_stay_symbols():
    assert size_text(42, "capsule") == "42 kapsula"
    assert size_text(60, "tablet", "ru") == "60 табл."
    assert size_text(90, "gummy", "en") == "90 gummies"
    assert size_text(2.27, "kg", "ru") == "2.27 kg"
    assert size_text(None, "g") is None
