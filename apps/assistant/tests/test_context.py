"""The conversation layer (advisor/context.py), from the failures found by replaying every real question (2026-11-20)."""
import pytest

from apps.assistant.infrastructure.advisor import brain, context, nlu
from apps.assistant.infrastructure.advisor.engine import answer
from apps.assistant.tests.test_expert_choice import _brand, _cat, _product


@pytest.fixture(autouse=True)
def _fresh_index():
    brain._CACHE.clear()
    brain._CACHE["at"] = 0.0
    yield
    brain._CACHE.clear()
    brain._CACHE["at"] = 0.0


@pytest.fixture
def shop(db):
    sport = _cat("Sports Nutrition")
    proteins = _cat("Proteins", sport)
    creatine = _cat("Creatine", sport)
    vitamins = _cat("Vitamins")
    multi = _cat("Multivitamins", vitamins)
    ostro, dyma, on = _brand("OstroVit"), _brand("Dymatize"), _brand("Optimum Nutrition")
    return {
        "ostro_creatine": _product("OstroVit Creatine Monohydrate", 290_000, creatine, ostro, kg=0.5),
        "cheap_creatine": _product("Budget Kreatin Monohidrat", 150_000, creatine, kg=0.3),
        "iso100": _product("Dymatize ISO100 Hydrolyzed", 1_500_000, proteins, dyma, protein=25, servings=71),
        "gold": _product("Optimum Nutrition Gold Standard 100% Whey", 1_200_000, proteins, on, protein=24, servings=74),
        "on_creatine": _product("Optimum Nutrition Micronized Creatine Powder", 340_000, creatine, on, kg=0.6),
        "mens": _product("Rule 1 Train Daily Men's Multivitamin", 320_000, multi),
        "womens": _product("Opti-Women Multivitamin for women", 300_000, multi),
    }


def test_body_facts_said_the_other_way_round():
    assert nlu.extract_facts(nlu.normalize("165 boyim ogirligim 65")) == {"height": 165, "weight": 65}
    assert nlu.extract_facts(nlu.normalize("vazn 50 buy 180"))["height"] == 180
    assert nlu.parse("creatinew nima uchun").concept == "creatine"
    assert nlu.parse("pumplarni vazifasi nima").concept == "preworkout"


def test_callback_request_is_captured(db):
    reply, ids, _c, meta = answer({}, "Большое спасибо. Можете пожалуйста звонить на номер +998903154499", "ru")
    assert meta["last"] == "callback" and meta["_callback"] == "+998903154499" and "90 315 44 99" in reply
    assert context.callback_phone("narxi 90 315 44 99 mi?") is None  # a number without "call me" isn't a callback


def test_delivery_to_a_named_town_is_delivery_not_prices(shop):
    reply, ids, _c, meta = answer({}, "Toshken viloyat olmaliq shaxriga qanchaga keladi", "uz")
    assert meta["last"] == "faq_delivery" and "Olmaliq" in reply


def test_installment_or_card_is_payment_not_a_comparison(shop):
    reply, _ids, _c, meta = answer({}, "nasiya yoki bo'lib to'lash bormi", "uz")
    assert meta["last"] in ("faq_payment", "knowledge") and "nasiya" in reply.lower()
    _reply, _ids, _c, meta = answer({}, "Картадан утказиб бераман", "uz")
    assert meta["last"] == "faq_payment"


def test_region_without_a_branch_says_so(shop):
    reply, _ids, _c, meta = answer({}, "surxondaryoda filial bormi", "uz")
    assert meta["last"] == "faq_stores" and "Surxondaryo" in reply and "yo'q" in reply


def test_follow_up_how_to_take_uses_the_kind_just_discussed(shop):
    _r, _ids, _c, meta = answer({}, "kreatin kerak", "uz")
    assert meta.get("last_kind") == "creatine"
    reply, _ids, _c, meta = answer(meta, "Qanday ichiladi?", "uz")
    assert "3–5 g" in reply


def test_follow_up_without_context_asks_which_product(db):
    reply, _ids, chips, meta = answer({}, "Qanday ichiladi?", "uz")
    assert meta["last"] == "ask_which" and chips


def test_cheaper_chip_finds_a_cheaper_one_of_the_same_kind(shop):
    _r, ids, _c, meta = answer({}, "kreatin kerak", "uz")
    reply, ids, _c, meta = answer(meta, "Arzonroq variant", "uz")
    assert meta["last"] == "expert_pick" and str(shop["cheap_creatine"].id) in ids


def test_effect_time_from_context(shop):
    _r, _ids, _c, meta = answer({}, "kreatin kerak", "uz")
    reply, _ids, _c, meta = answer(meta, "Ta'siri qancha vaqtda seziladi?", "uz")
    assert meta["last"] == "effect" and "3–4 haftada" in reply


def test_a_product_named_by_name_is_shown_itself(shop):
    _r, ids, _c, meta = answer({}, "Ostovip monogidrat kreatin", "uz")
    assert ids and ids[0] == str(shop["ostro_creatine"].id)
    _r, ids, _c, meta = answer({}, "iso100 olmoqchiman", "uz")
    assert ids == [str(shop["iso100"].id)]
    _r, ids, _c, meta = answer({}, "Optimum Nutrition Gold Standard bormi", "uz")
    assert ids == [str(shop["gold"].id)]  # not the ON creatine


def test_off_topic_sentence_gets_no_random_products(shop):
    _r, ids, _c, meta = answer({}, "bugun ob-havo qanday bo'ladi ertaga", "uz")
    assert ids == [] and meta["last"] == "talk_offtopic"  # outside the shop's field: said so, no random tubs


def test_womens_multivitamin_skips_the_mens_formula(shop):
    _r, ids, _c, _meta = answer({}, "multivitamin ayollarniki kerak", "uz")
    assert str(shop["mens"].id) not in ids and str(shop["womens"].id) in ids


def test_arginine_is_arginine(db):
    reply, _ids, _c, meta = answer({}, "menga arginine kerak va u nima uchun", "uz")
    assert meta["last"] == "arginine" and "L-arginin" in reply


def test_why_without_kerak(shop):
    reply, _ids, _c, meta = answer({}, "kreatin nima uchun", "uz")
    assert meta["last"] in ("why", "knowledge") and "Ha, bor" not in reply


def test_brand_plus_kind_shows_that_brands_kind(shop):
    from apps.assistant.infrastructure.advisor import context as ctx

    names = [x["name"] for x in ctx.named_products("OstroVit kreatin", "uz")]
    assert names and all("Creatine" in n for n in names)


def test_delivery_to_a_city_links_its_city_page(shop):
    reply, _ids, _c, meta = answer({}, "Namanganga yetkazib berasizlarmi", "uz")
    assert meta["last"] == "faq_delivery" and "/sport-ozuqalari/namangan" in reply
    reply, _ids, _c, _meta = answer({}, "доставка в Бухару сколько стоит", "ru")
    assert "/ru/sport-ozuqalari/buxoro" in reply


def test_region_links_its_centre_page(shop):
    reply, _ids, _c, _meta = answer({}, "surxondaryoda filial bormi", "uz")
    assert "/sport-ozuqalari/termiz" in reply


def test_a_place_without_a_city_page_gets_no_link(shop):
    reply, _ids, _c, _meta = answer({}, "Olmaliqqa yetkazib berasizmi", "uz")
    assert "sport-ozuqalari" not in reply


# ----------------------------------------------------------------- owner's rules (2026-12-06): age + payment wording


@pytest.mark.parametrize("question, loc, expect", [
    ("16 yoshdaman kreatin ichsam bo'ladimi", "uz", "Ha — 16 yoshda kreatin"),
    ("8 yoshli bolaga kreatin mumkinmi", "uz", "12 yoshdan"),
    ("10 yoshli bolamga protein bersa bo'ladimi", "uz", "Ha — 10 yoshda protein"),
    ("можно ли подростку 15 лет протеин", "ru", "Да — в 15 лет протеин"),
])
def test_age_questions_get_a_straight_answer_by_the_owners_rule(shop, question, loc, expect):
    reply, _ids, _c, meta = answer({}, question, loc)
    assert expect in reply
    assert "18 yoshgacha" not in reply and "до 18" not in reply.lower() and not reply.startswith("⚠️")


@pytest.mark.parametrize("question, loc", [("naqd pulda to'lasam bo'ladimi", "uz"), ("qanday to'lash mumkin", "uz"), ("можно ли оплатить наличными", "ru")])
def test_payment_never_promises_cash_on_delivery(shop, question, loc):
    reply, _ids, _c, meta = answer({}, question, loc)
    assert meta["last"] in ("faq_payment", "knowledge")
    low = reply.lower()
    assert "naqd" not in low and "наличн" not in low and "yetkazib berishda" not in low and "при доставке" not in low


def test_knowledge_base_follows_the_owners_rules(db):
    from apps.assistant.infrastructure.models import KnowledgeEntry

    texts = " ".join(f"{e.answer_uz} {e.answer_ru} {e.answer_en}" for e in KnowledgeEntry.objects.all())
    for banned in ("yetkazib berilganda naqd", "наличными/картой при получении", "cash/card on delivery", "Kreatin** — 18 yoshgacha", "**Kimga mos emas:** buyrak kasalligi bo'lsa (shifokor bilan), 18 yoshgacha"):
        assert banned not in texts


def test_store_hours_question_gives_hours(db):
    from apps.stores.infrastructure.models import Store

    Store.objects.create(name="LifeSport Andijon", slug="ls-andijon", kind="store", status="active", city="Andijon",
                         working_hours={d: {"open": "10:00", "close": "20:00"} for d in ("mon", "tue", "wed", "thu", "fri", "sat", "sun")})
    reply, _ids, _c, meta = answer({}, "Andijondagi do'kon soat nechigacha ishlaydi", "uz")
    assert meta["last"] == "hours" and "LifeSport Andijon" in reply


def test_best_for_a_goal_lists_the_goal_stack_not_a_random_shelf(shop):
    reply, ids, _c, meta = answer({}, "massa uchun eng yaxshi sport ozuqa", "uz")
    assert meta["last"] in ("best", "ask", "recommend")
    names = reply
    assert "Multivitamin" not in names.split("\n")[1] if meta["last"] == "best" else True


def test_allowed_age_question_shows_that_kind_not_kids_vitamins(shop):
    reply, ids, _c, _m = answer({}, "16 yoshdaman kreatin ichsam bo'ladimi", "uz")
    creatines = {str(shop[k].id) for k in ("ostro_creatine", "cheap_creatine", "on_creatine")}
    assert ids and set(map(str, ids)) <= creatines


# -- 2026-12-19 replay: the asker's own place first, and a plain yes to cash ---------------------------------------------

@pytest.mark.django_db
def test_delivery_to_a_region_leads_with_that_regions_carrier_time_and_price():
    text = context.delivery_reply("Andijonga yetkazib berasizlarmi? Necha kunda keladi", "uz", "Andijon")
    first = text.split("\n")[0]
    assert first.startswith("✅ **Andijonga**") and "BTS" in first and "so'mdan" in first
    tashkent = context.delivery_reply("Toshkentda yetkazish qancha", "uz", "Toshkent").split("\n")[0]
    assert "Toshkent shahri bo'ylab" in tashkent and "Yandex" in tashkent


@pytest.mark.django_db
@pytest.mark.parametrize(("q", "loc"), [("naqd pul bilan to'lasa bo'ladimi", "uz"), ("можно оплатить наличными?", "ru"), ("can I pay cash", "en")])
def test_cash_question_gets_the_payment_methods_not_the_failed_payment_guide(q, loc):
    reply = context.payment_reply(q, loc)
    assert reply.startswith("💳 **") and "o'tmasa" not in reply and "naqd" not in reply.lower() and "наличн" not in reply.lower()


@pytest.mark.django_db
def test_failed_payment_still_gets_the_troubleshooting_path():
    assert not context.payment_reply("naqd emas karta bilan to'lov o'tmadi", "uz").startswith("💳 **To'lov usullari**")
