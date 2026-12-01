from apps.telegram_bot.infrastructure.orders_rich import size_suffix


def test_size_suffix_drops_what_the_name_already_says():
    name = "Applied Nutrition 100% Kreatin Monohidrat, ta’msiz, 250 g"
    assert size_suffix(name, "250 g · Ta'msiz") == ""
    assert size_suffix("APS Mesomorph", "388 g · Snow Cone") == " · 388 g · Snow Cone"
    assert size_suffix("Whey 900 g", "900 g · Shokolad") == " · Shokolad"
    assert size_suffix("X", None) == ""
