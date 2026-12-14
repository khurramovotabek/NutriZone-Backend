"""Taking two supplements together: the pair's own rule, not the nearest knowledge-base entry."""
import pytest

from apps.assistant.infrastructure.advisor import together


@pytest.mark.parametrize("text, loc, start", [
    ("omega 3 va d3 ni birga ichsa bo'ladimi", "uz", "✅ **Ha, birga ichsa"),
    ("temir va kalsiyni birga ichsam bo'ladimi", "uz", "⚠️ **Bir vaqtda ichmang"),
    ("магний и кальций вместе можно?", "ru", "🕐"),
    ("preworkout va kofe birga", "uz", "⚠️ **Birlashtirmang"),
    ("collagen and vitamin c together?", "en", "✅ **Yes, together"),
])
def test_known_pairs_get_their_rule(text, loc, start):
    assert together.answer(text, loc).startswith(start)


def test_an_unknown_pair_gets_the_general_rules():
    assert "Bir moddani ikki marta olmang" in together.answer("multivitamin va d3 birga ichsa bo'ladimi", "uz")


@pytest.mark.parametrize("text", ["kreatinni suv bilan ichsa bo'ladimi", "protein yoki kreatin qaysi yaxshi", "omega 3 qanday ichiladi"])
def test_other_questions_are_left_alone(text):
    assert together.answer(text, "uz") is None
