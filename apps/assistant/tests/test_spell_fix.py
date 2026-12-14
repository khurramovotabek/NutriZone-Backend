"""Misspelt product words are corrected before the advisor reads a message; real look-alike words are left alone."""
import pytest

from apps.assistant.infrastructure.advisor import nlu


@pytest.mark.parametrize("typed, fixed", [
    ("kreotin qanday ichiladi", "kreatin qanday ichiladi"),
    ("kreotinni qachon ichay", "kreatinni qachon ichay"),
    ("kolagen kerakmi", "kollagen kerakmi"),
    ("bisiaa nima uchun kerak", "bcaa nima uchun kerak"),
    ("sochim tukilyapti nima ichay", "sochim to'kilyapti nima ichay"),
    ("креотин моногидрат", "креатин моногидрат"),
    ("melotonin dozasi", "melatonin dozasi"),
    ("glutamn", "glutamin"),
])
def test_typos_are_corrected(typed, fixed):
    assert nlu.spell_fix(typed) == fixed


@pytest.mark.parametrize("text", [
    "kaliy va magniy", "beta karotin", "karnozin nima", "prebiotik", "kofeni ko'p ichaman", "general question",
    "ashwagandha", "electrolytes", "кальция мало", "Kreatin Monohydrate 300 g", "qancha turadi", "massa olmoqchiman",
])
def test_real_words_stay(text):
    assert nlu.spell_fix(text) == text


@pytest.mark.django_db
def test_best_for_a_goal_answers_before_asking(monkeypatch):
    from apps.assistant.infrastructure.advisor import brain, engine

    monkeypatch.setattr(brain, "_best_for_goal", lambda goal, loc: brain.Reply(f"BEST {goal}", ["p1", "p2"], last="best"))
    reply, ids, _chips, meta = engine.answer({}, "ozish uchun eng yaxshisi qaysi", "uz")
    assert "BEST weight_loss" in reply and ids == ["p1", "p2"] and meta["last"] == "best"
    # no "best" and no budget: still the questionnaire (with the goal's best sellers under it)
    _r, _ids, _c, meta = engine.answer({}, "massa olmoqchiman", "uz")
    assert meta["last"] == "ask"


@pytest.mark.parametrize("text", ["vazn olmoqchiman", "semirmoqchiman", "хочу набрать вес", "massa olmoqchiman"])
def test_putting_on_weight_is_the_mass_goal(text):
    from apps.assistant.infrastructure.advisor import nlu

    assert nlu.parse(text).goal == "muscle"


def test_does_protein_make_you_fat_stays_a_question():
    from apps.assistant.infrastructure.advisor import nlu

    assert nlu.parse("protein semirtiradimi").goal is None


@pytest.mark.django_db
def test_a_budget_goes_to_the_first_kind_it_buys(monkeypatch):
    """"vazn olmoqchiman, 300 minggacha": no protein tub at 300k -- the answer picks the goal's next kind the budget buys."""
    from apps.assistant.infrastructure.advisor import engine, expert, reco

    stack = reco.STACKS["muscle"]
    affordable = stack[1]
    monkeypatch.setattr(expert, "kind_search", lambda k, loc, **kw: [{"id": "x"}] if k == affordable else [])
    asked = []
    monkeypatch.setattr(expert, "budget_answer", lambda kind, sub, budget, loc, **kw: asked.append((kind, budget)) or (f"PICK {kind}", ["x"]))
    reply, _ids, _c, meta = engine.answer({}, "vazn olmoqchiman 300 ming so'mgacha nima olay", "uz")
    assert asked and asked[0] == (affordable, 300000) and f"PICK {affordable}" in reply
