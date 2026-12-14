"""
The free NutriZone advisor: one customer turn without any paid AI service.

Same event contract as the Claude engine (status / text / products / chips / done), so the website widget and the
Telegram bot use either one unchanged. Flow: parse the message (nlu) → merge profile facts into the conversation's
memory (meta.profile) → answer by intent: a personal stack with daily needs (recommend), usage guidance, live shop
facts (stores, payment, coins, delivery...), or a catalogue search. Products shown are counted for learning (reco).
"""
from __future__ import annotations

import logging
import re
from collections.abc import AsyncIterator

from asgiref.sync import sync_to_async
from django.utils import timezone

from apps.assistant.infrastructure import knowledge, tools
from apps.assistant.infrastructure.advisor import brain, catalog, context, expert, kb, needs, nlu, reco, talk, tone

logger = logging.getLogger("nutrizone.assistant.local")
LOCALES = ("uz", "ru", "en")
STRONG_MATCH = 8.0  # a knowledge entry this close to the question answers it before the built-in FAQ
WEAK_MATCH = 5.5  # below this a knowledge hit is a coincidence of one common word -- better ask than answer off-topic
KNOWLEDGE_MATCH = 10.0  # ...and this close, it answers "what should I take for X?" instead of asking for height and weight
DEEP_MATCH = 12.0  # ...and this close, it also beats Brain's short "what is X" / "X vs Y" summaries
CHEAPER = ("arzon", "qimmat", "дешевле", "дорого", "бюджет", "cheaper", "too expensive", "budget")

CHIPS = {
    "start": {"uz": ["Massa olish uchun tavsiya", "Ozish uchun nima kerak?", "Kreatin qanday ichiladi?", "Do'konlar qayerda?"],
              "ru": ["Что для набора массы?", "Что нужно для похудения?", "Как принимать креатин?", "Где магазины?"],
              "en": ["What for muscle gain?", "What do I need for fat loss?", "How to take creatine?", "Where are your stores?"]},
    "after_reco": {"uz": ["Arzonroq variant", "Qanday ichiladi?", "Yetkazib berish", "To'lov usullari"],
                   "ru": ["Вариант дешевле", "Как принимать?", "Доставка", "Способы оплаты"],
                   "en": ["Cheaper option", "How to take them?", "Delivery", "Payment methods"]},
    "faq": {"uz": ["Menga mahsulot tanlab bering", "Original ekanini qanday bilaman?", "Coin nima?"],
            "ru": ["Подберите мне продукт", "Как убедиться в оригинальности?", "Что такое коины?"],
            "en": ["Pick a product for me", "How do I know it's original?", "What are coins?"]},
}


def money(v) -> str:
    try:
        return f"{int(v):,}".replace(",", " ")
    except (TypeError, ValueError):
        return "—"


CUR = {"uz": "so'm", "ru": "сум", "en": "UZS"}


def _profile_line(p: dict, loc: str) -> str:
    unit = {"uz": ("sm", "kg", "yosh"), "ru": ("см", "кг", "лет"), "en": ("cm", "kg", "y.o.")}[loc]
    parts = []
    if p.get("height"):
        parts.append(f"{p['height']} {unit[0]}")
    if p.get("weight"):
        parts.append(f"{p['weight']:g} {unit[1]}")
    if p.get("age"):
        parts.append(f"{p['age']} {unit[2]}")
    if p.get("goal"):
        parts.append(kb.T["goal_name"][loc][p["goal"]])
    return " · ".join(parts)


def recommend_answer(profile: dict, loc: str) -> tuple[str, list[str], list[str]]:
    n = needs.compute(profile)
    picks = reco.stack(profile, loc, n)
    L = {
        "uz": ("**Profilingiz:**", "Kunlik ehtiyoj", "kaloriya", "oqsil", "suv", "kreatin", "Sizga mos to'plam", "Qanday ichish", "Jami", "byudjetingiz", "BMI"),
        "ru": ("**Ваш профиль:**", "Суточная потребность", "калории", "белок", "вода", "креатин", "Подходящий набор", "Как принимать", "Итого", "ваш бюджет", "ИМТ"),
        "en": ("**Your profile:**", "Daily needs", "calories", "protein", "water", "creatine", "Your stack", "How to take", "Total", "your budget", "BMI"),
    }[loc]
    band = {"uz": {"under": "kam vazn", "normal": "me'yorda", "over": "ortiqcha vazn", "obese": "semizlik"},
            "ru": {"under": "дефицит веса", "normal": "норма", "over": "избыточный вес", "obese": "ожирение"},
            "en": {"under": "underweight", "normal": "normal", "over": "overweight", "obese": "obese"}}[loc]
    lines = [f"{L[0]} {_profile_line(profile, loc)}"]
    if profile.get("recomp"):
        lines.append({"uz": "_Yog'ni yo'qotib, mushakni saqlash (rekompozitsiya): kaloriya biroz kam, oqsil yuqori, kuch mashg'uloti haftada 3–4 marta._",
                      "ru": "_Сбросить жир и сохранить мышцы (рекомпозиция): небольшой дефицит калорий, много белка, силовые 3–4 раза в неделю._",
                      "en": "_Lose fat, keep muscle (recomposition): a small calorie deficit, high protein, strength training 3–4× a week._"}[loc])
    if n:
        kcal = {"uz": "kkal", "ru": "ккал", "en": "kcal"}[loc]
        lines += ["", f"**{L[1]}:**", f"• {L[10]}: {n.bmi} ({band[n.bmi_band]})", f"• {L[2]}: ~{money(n.calories)} {kcal}",
                  f"• {L[3]}: {n.protein_low}–{n.protein_high} g", f"• {L[4]}: ~{n.water_l:g} l"]
        if n.creatine_g:
            lines.append(f"• {L[5]}: {n.creatine_g} g")
    ids: list[str] = []
    if picks:
        lines += ["", f"**{L[6]}:**"]
        total = 0
        for i, (kind, p) in enumerate(picks, 1):
            total += p.get("price_uzs") or 0
            lines.append(f"{i}. **{kb.T['kind_name'][loc][kind]}** — {p['name']} ({money(p.get('price_uzs'))} {CUR[loc]}): {kb.T['why'][loc][kind]}.")
            lines.append(f"   _{L[7]}:_ {kb.T['usage'][loc][kind]}")
            ids.append(p["id"])
        budget = profile.get("budget")
        lines.append(f"\n**{L[8]}:** {money(total)} {CUR[loc]}" + (f" ({L[9]}: {money(budget)} {CUR[loc]})" if budget else ""))
        if budget and total > budget:
            lines.append({"uz": "_Byudjetga to'liq mos variant hozir omborda yo'q — eng arzon mosini ko'rsatdim. Avval eng muhimidan (protein) boshlashni tavsiya qilaman._",
                          "ru": "_Полностью укладывающегося в бюджет варианта сейчас нет — показал самый доступный. Советую начать с главного (протеин)._",
                          "en": "_Nothing in stock fits the budget fully — I showed the most affordable match. Start with the essential one (protein)._"}[loc])
    sched = expert.day_schedule([k for k, _p in picks], loc)
    if sched:
        lines += ["", sched]
    lines += ["", kb.T["disclaimer"][loc]]
    return "\n".join(lines), ids, [k for k, _p in picks]


REVIEW_WORDS = re.compile(r"sharh|otziv|отзыв|review")
WHICH_ONE = re.compile(r"\bqaysi|\bкак(?:ой|ую|ие)\b|\bwhich\b")
BUY_WHERE = re.compile(r"(?:qayerdan|qaerdan|qayerda|qaerda)\s+(?:sotib\s+)?ol|qayerda\s+sotil|sotib\s+olsam|где\s+(?:купить|приобрести|продают|продаётся|продается|можно\s+купить)|"
                       r"where\s+(?:can|do|should)\s+i\s+(?:buy|get|order)|where\s+to\s+buy")
DIET_PLAN = re.compile(r"menyu|ratsion|ovqatlanish reja|ovqat reja|nima yeyish|nima yesam|меню|рацион|план питания|что есть|что кушать|meal plan|diet plan|what to eat|what should i eat")
NUTRIENT = re.compile(r"oqsil|белок|белка|\btemir|желез|\bb12\b|kalsiy|кальци")  # a nutrient, not a product kind ("kreatinni qayerdan olsam" = where to buy)
SOURCE_OF = re.compile(r"(?:qayerdan|qaerdan|nimadan)\s+ol|где\s+(?:взять|брать|получ)|откуда\s+(?:взять|брать|получ)|where\s+(?:do|can)\s+i\s+get")
WHAT_IS = re.compile(r"(?:\bnima\b(?!\s+(?:uchun|ich|olay|kerak|tavsiya))|\bnimadir\b|nima degani|nima o'zi|farqi?\b|что так|что это|чем отлича|разниц|\bwhat is\b|\bwhat's\b|difference)")


def _yes_no(text: str) -> bool:
    """A can-I / does-it-work question ("bo'ladimi", "ozdiradimi", "можно ли", "is it safe"), not "what do you recommend?"."""
    t = nlu.normalize(text)
    return bool(brain.YES_NO.search(t)) or brain._has(f"{t} {t.translate(nlu.LATIN_FROM_CYR)}", brain.CAN_I)


def _expert(meta: dict, p, text: str, loc: str, taught: list):  # noqa: C901 - one plain branch per kind of question
    """The sports-nutrition consultant (expert.py) -- answers that need judgement, not just a search."""
    seen = brain.understand(text)
    issue = expert.dairy_issue(text)
    other_health = [h for h in seen.health if not (issue and h == "allergy")]  # a milk allergy is ours to explain; heart, pregnancy... stay safety-first
    free = expert.free_of(text)  # "kofeinsiz pre-workout", "протеин без сахара есть?" -- a pick that honours it
    if other_health or seen.stores or p.intent in (() if free else ("usage",)) + ("faq_delivery", "faq_payment", "faq_order", "faq_returns", "operator"):
        return None
    age = nlu.body_facts(p.facts).get("age") or (int(m.group(1)) if (m := brain._AGE_RE.search(text.lower())) else None)
    if age and age < 18 and brain._has(seen.both, brain.CAN_I):
        return None  # "16 yoshdaman kreatin ichsam bo'ladimi" asks if it's allowed at that age -- Brain answers by the owner's age rule
    kinds = [c for c in seen.concepts if not (free == "stim" and c == "caffeine")]  # "kofeinsiz" names caffeine only to rule it out
    concept, sub = expert.kind_of(text, p.concept)
    if issue and concept in (None, "protein", "gainer") and not seen.brands:
        reply, ids = expert.dairy_answer(issue, loc)
        meta.update(last="dairy", last_kind="protein")
        meta.setdefault("profile", {})["lactose_free"] = True
        return reply, ids, CHIPS["after_reco"][loc], meta
    # brand-named pairs ("Zorvex yoki Kalmar") go to Brain's compare; tubs named without a brand ("Gold Standard va Iso100") come here
    pair = (expert.pair_in(text) if (expert.wants_which(text) or brain._has(seen.both, brain.COMPARE)) and len(kinds) < 2
            and not seen.brands and not re.search(r"\bon\b", seen.text) else [])
    if pair and all(len(x.split()) <= 2 and (nlu.concepts_in(expert._both(x)) or expert.subtype_in(x)) for x in pair):
        return None  # "bcaa yoki eaa", "izolyat yoki konsentrat" -- two kinds: the knowledge base explains the difference
    if pair:  # "Gold Standard va Iso100 qaysi yaxshi" -- the two named tubs side by side, with numbers
        r = expert.compare_named(pair, concept, loc)
        if r:
            meta["last"] = "compare_named"
            return r[0], r[1], CHIPS["after_reco"][loc], meta
    shown = meta.get("last_shown") or []
    if (expert.wants_which(text) and len(shown) >= 2 and not seen.brands and not nlu.body_facts(p.facts)
            and concept in (None, meta.get("last_kind"))):
        r = expert.compare_shown(shown, meta.get("last_kind"), loc, meta.get("last_sub"), (meta.get("profile") or {}).get("budget"))
        if r:
            meta["last"] = "compare_shown"
            return r[0], r[1], CHIPS["after_reco"][loc], meta
    if SOURCE_OF.search(seen.text) and NUTRIENT.search(seen.text) and taught and taught[0].score >= STRONG_MATCH and not seen.brands:
        return None  # "vegetarianman, oqsilni qayerdan olaman" asks where the nutrient comes from -- food first, not a tub
    if not concept or concept not in expert.KIND_CATEGORY or seen.brands or nlu.body_facts(p.facts) or len(kinds) >= 2:
        # "kreatin va protein farqi" compares two kinds -- Brain's side-by-side answers that
        return None
    what = WHAT_IS.search(p.text) and not p.facts.get("budget")
    if what and taught and taught[0].score >= WEAK_MATCH and _on_topic(taught[0].entry, concept):
        # "gidrolizat nima?", "izolyat va konsentrat farqi" -- the knowledge base explains, products of that kind below
        knowledge.mark_used([taught[0].entry])
        meta["last"] = "knowledge"
        ids = [x["id"] for x in expert.kind_search(concept, loc, sub=sub, limit=3)]
        return taught[0].entry.answer(loc), ids, (CHIPS["after_reco"] if ids else CHIPS["faq"])[loc], meta
    budget = p.facts.get("budget")
    both = f"{p.text} {p.text.translate(nlu.LATIN_FROM_CYR)}"
    cheap = brain._has(both, brain.CHEAP)
    best = brain._has(both, brain.BEST) or expert.wants_which(text) or p.intent == "recommend"
    if seen.health:
        return None
    best = best or bool(free)
    if what or (brain.asks(text) and not (budget or cheap or best)):
        return None  # a question about the kind ("kreatin zararlimi?", "bcaa kerakmi?") -- knowledge / brain answer it
    best = best or brain._has(both, expert.NEED)  # "kreatin kerak" (not "kerakmi?") is a buying request
    if not (budget or cheap or best) or concept in ADVICE_FIRST:  # "uyqum yomon" -- the routine first, engine's own path
        return None
    lean = concept == "protein" and sub is None and p.goal == "weight_loss"  # cutting: isolate -- more protein, least carbs and fat
    r = expert.budget_answer(concept, "isolate" if lean else sub, budget, loc, cheap=cheap and not budget, free=free, sex=p.facts.get("sex"))
    if r and lean:
        r = (kb_lean_note(loc) + "\n\n" + r[0], r[1])
    if r is None:
        return None
    reply, ids = r
    if p.facts.get("sex") == "f" and concept in ("protein", "creatine", "bcaa", "gainer", "preworkout", "carnitine"):
        reply = kb.FOR_WOMEN[loc] + "\n\n" + reply
    meta.update(last="expert_pick", last_query=reco.QUERIES.get(concept, concept), last_sub=sub)
    if budget:
        meta["profile"]["budget"] = budget
    return reply, ids, CHIPS["after_reco"][loc], meta


def kb_lean_note(loc: str) -> str:
    return {"uz": "🔥 **Ozish uchun — izolyat:** porsiyada oqsil ko'proq (25–27 g), uglevod va yog' deyarli yo'q (~100–110 kkal), to'qlik beradi. Proteinni kaloriya defitsiti ichida iching — o'zi ozdirmaydi, lekin mushakni saqlaydi.",
            "ru": "🔥 **Для похудения — изолят:** больше белка в порции (25–27 г), почти нет углеводов и жира (~100–110 ккал), хорошо насыщает. Пейте протеин в рамках дефицита калорий — сам он не сжигает жир, но сохраняет мышцы.",
            "en": "🔥 **For fat loss — an isolate:** more protein per scoop (25–27 g), almost no carbs or fat (~100–110 kcal), keeps you full. Use it inside a calorie deficit — protein doesn't burn fat by itself, it protects muscle."}[loc if loc in ("uz", "ru", "en") else "uz"]


def _kind_ids(concept: str | None, loc: str, text: str = "") -> list[str]:
    """In-stock products of the kind a knowledge answer talks about (none when it isn't about a product kind) -- of the
    sub-kind named ("vegan protein bormi" shows vegan protein, not whey)."""
    if not concept:
        return []
    concept, sub = expert.kind_of(text, concept)
    found = expert.kind_search(concept, loc, sub=sub, limit=6)
    if not SPECIAL_GROUP.search(nlu.normalize(text)):  # "soch to'kilyapti" is not a question for pregnant women or toddlers
        found = [x for x in found if not SPECIAL_GROUP.search(nlu.normalize(x.get("name") or ""))] or found
    return [x["id"] for x in found[:3]]


SPECIAL_GROUP = re.compile(r"(prenatal|homilador|bolalar|kids|child|baby|chaqaloq|беремен|детск|для детей|pregnan)")


ADVICE_FIRST = ("sleep",)  # topics whose how-to is the answer itself, shown above the products


def _on_topic(entry, concept: str | None) -> bool:
    if not concept:
        return True
    about = nlu.concepts_in(nlu.normalize(" ".join((entry.title, entry.questions or "", entry.keywords or ""))))
    # "vitamin" in general vs an entry about vitamin D / C / B12 ("K2 vitamini nima uchun" → "K2 vitamini va D3 bilan birga")
    return not about or concept in about or (concept == "vitamin" and any(a.startswith("vitamin_") for a in about))


def _about_condition(entry, text: str) -> bool:
    """The entry is written for the condition the shopper named (pregnancy, teens, kidneys...)."""
    conds = brain.understand(text).health
    body = nlu.normalize(" ".join((entry.title, entry.questions or "", entry.keywords or "")))
    body = f"{body} {body.translate(nlu.LATIN_FROM_CYR)}"
    return any(nlu._has(body, brain.HEALTH[c]) for c in conds)


def _taught(text: str, concept: str | None) -> list:
    """The best taught entry for the question, as a 0/1-item list. An entry about another product kind never answers
    just because the wording is close ("gainer ichsam semiramanmi" is not "Mashg'ulot qilmasam protein ichsa bo'ladimi";
    "how much creatine per day" is not "Kuniga qancha oqsil kerak") -- only when nothing about the asked kind was taught
    and the match is very strong."""
    hits = knowledge.search(text, limit=3)
    if not hits or hits[0].exact or _on_topic(hits[0].entry, concept):
        return hits[:1]
    on = [h for h in hits if _on_topic(h.entry, concept)]
    if on:
        return on[:1]
    return hits[:1] if hits[0].score >= DEEP_MATCH else []


_UZ_CYR = set("ўқғҳЎҚҒҲ")
_RU_ONLY = set("ыщъёЫЩЪЁ")  # (э is common in Uzbek Cyrillic too: "эмас", "эртага")
# Uzbek typed in Cyrillic without ў/қ/ғ/ҳ ("креатин керак", "протеин нархи канча")
_UZ_CYR_WORDS = {"керак", "керакми", "учун", "нима", "нимага", "менга", "мен", "яхши", "яхшими", "борми", "бор", "йук", "йўқ", "канча", "кандай",
                 "кайси", "билан", "эмас", "хам", "жуда", "олмокчиман", "олсам", "ичсам", "ичиш", "нархи", "нарх", "салом", "рахмат", "ассалому",
                 "алейкум", "сизда", "мумкинми", "буладими", "булади", "килиб", "беринг", "айтинг", "кетади", "ёки", "ва", "ёкмайди", "сут", "махсулот"}
_RU_WORDS = {"что", "как", "какой", "какая", "какие", "для", "где", "есть", "нужно", "можно", "лучше", "сколько", "привет", "здравствуйте",
             "спасибо", "хочу", "мне", "это", "или", "почему", "зачем", "пить", "принимать", "похудения", "массы", "цена", "доставка"}
_UZ_LAT = {"uchun", "qanday", "nima", "qancha", "bormi", "kerak", "menga", "salom", "rahmat", "qaysi", "yaxshi", "ichish", "ichay", "olish",
           "olmoqchiman", "narxi", "qayerda", "bilan", "emas", "ham", "juda", "ekan", "bo'ladimi", "assalomu"}
_EN_WORDS = {"what", "how", "which", "the", "is", "are", "for", "do", "does", "should", "best", "price", "hello", "hi", "thanks", "thank",
             "can", "need", "want", "take", "much", "where", "delivery", "i", "my", "you", "cheapest", "cheap", "cheaper", "better", "under",
             "buy", "good", "any", "have", "recommend", "compare", "vs", "or", "me", "please", "some", "of", "it", "this", "that", "with"}


def detect_locale(text: str, fallback: str) -> str:
    """The language the shopper actually wrote in -- a Russian question gets a Russian answer even on the Uzbek site.
    Only a clear signal switches; short or mixed messages keep `fallback` (the conversation's language)."""
    raw = text or ""
    words = set(re.findall(r"[\w']+", raw.lower()))
    cyr = sum(1 for ch in raw if "\u0400" <= ch <= "\u04ff")
    lat = sum(1 for ch in raw if ch.isascii() and ch.isalpha())
    if cyr > lat:
        if any(ch in _UZ_CYR for ch in raw) or (words & _UZ_CYR_WORDS and not words & _RU_WORDS):
            return "uz"
        if any(ch in _RU_ONLY for ch in raw) or words & _RU_WORDS or cyr >= 12:
            return "ru"
        return fallback
    if lat > cyr:
        uz, en = len(words & _UZ_LAT) + (1 if re.search(r"[og]['ʻ‘’]", raw.lower()) else 0), len(words & _EN_WORDS)
        if (en >= 2 or (en >= 1 and len(words) <= 3)) and uz == 0:
            return "en"
        if uz >= 1 and fallback != "uz" and en == 0:
            return "uz"
        if fallback == "ru" and en == 0 and len(words) >= 2:
            return "uz"  # Russian is typed in Cyrillic: a Latin, non-English sentence ("pulimni qaytaring") is Uzbek
    return fallback


def answer(conv_meta: dict, text: str, loc: str) -> tuple[str, list[str], list[str], dict]:
    """(reply text, product ids to show, quick-reply chips, updated meta). Pure sync -- DB reads only."""
    text = nlu.spell_fix(text)  # "kreotin", "kolagen", "bisiaa", "креотин" -> the words every step below is written with
    # the language of this message, else the one the shopper last wrote in, else the site's
    loc = detect_locale(text, (conv_meta or {}).get("lang") or loc)
    reply, ids, chips, meta = _answer(conv_meta, text, loc)
    reply, chips = tone.soften(reply, chips, text, loc)  # an upset shopper hears an apology and the way to a person first
    meta["lang"] = loc
    if len(ids) >= 2:  # "qaysi biri yaxshi?" next turn compares exactly these
        meta["last_shown"] = [str(i) for i in ids[:6]]
        concept, _sub = expert.kind_of(text, nlu.parse(text).concept)
        meta["last_kind"] = concept or meta.get("last_kind")
    # the product a follow-up ("uning tarkibi qanday?") is about: the one just shown, or none when several were
    if meta.get("last") != "catalog":
        if len(ids) == 1:
            meta["focus"] = ids[0]
        elif ids:
            meta.pop("focus", None)
    return reply, ids, chips, meta


def _answer(conv_meta: dict, text: str, loc: str) -> tuple[str, list[str], list[str], dict]:
    meta = dict(conv_meta or {})
    phone = context.callback_phone(text)
    if phone:  # "позвоните на номер +99890…" -- the staff channel gets it (_turn_sync), the shopper gets a confirmation
        meta["last"] = "callback"
        meta["_callback"] = phone
        return context.callback_reply(phone, loc), [], CHIPS["faq"][loc], meta
    from apps.assistant.infrastructure.advisor import together

    if (rule := together.answer(text, loc)) is not None:  # "omega 3 va d3 ni birga ichsa bo'ladimi" -- the pair's rule, not the nearest KB entry
        meta["last"] = "together"
        return rule, [], CHIPS["faq"][loc], meta
    profile = dict(meta.get("profile") or {})
    p = nlu.parse(text)
    profile.update(p.facts)
    if p.goal:
        profile["goal"] = p.goal
        profile["recomp"] = p.recomp
    t = p.text
    repick = meta.get("last") == "recommend" and any(s in t for s in CHEAPER)
    if repick:
        last_total = meta.get("last_total") or profile.get("budget") or 600_000
        profile["budget"] = int(last_total * 0.7)
        p.intent = "recommend"
    meta["profile"] = profile

    name = meta.get("name") or ""
    if p.intent == "greet":
        meta["last"] = "greet"
        greeting = kb.T["greet"][loc]
        if name:  # "Assalomu alaykum, Otabek! ..." -- a signed-in customer is greeted by name
            head, sep, rest = greeting.partition("!")
            greeting = f"{head}, {name}{sep}{rest}" if sep else greeting
        return greeting, [], CHIPS["start"][loc], meta
    if p.intent == "thanks":
        return kb.T["thanks"][loc], [], CHIPS["faq"][loc], meta
    if p.intent == "operator":
        return kb.T["operator"][loc].format(contacts=kb.contacts(loc)), [], [], meta
    quick = talk.special(text, loc)  # "2+2 nechchi", "bugun qanday kun"
    if quick:
        meta["last"] = "quick_fact"
        return quick, [], CHIPS["start"][loc], meta
    if p.concept and _yes_no(p.text) and "age" in p.facts and set(p.facts) <= {"age", "sex"} and not p.goal:
        # "40 yoshda kreatin ichsa bo'ladimi" asks if the kind suits that age -- answer it; the age stays in the profile
        p.facts = {k: v for k, v in p.facts.items() if k == "sex"}
        if p.intent == "profile":
            p.intent = "search"
    small = talk.intent(text)
    seen = brain.understand(text) if small else None
    # "uyqum yomon" is about sleep, not a complaint; "Zorvex yoki Kalmar qaysi biri yaxshi" compares brands, it isn't praise
    if small == "price" and repick:
        small = None  # "qimmatroq" right after a pick = pick again within a lower budget, not the money-feelings reply
    if small and not (p.facts or p.concept or seen.health or seen.brands):  # how are you / who are you / complaints / bye ...
        meta["last"] = f"talk_{small}"
        reply, chips = talk.reply(small, loc, name, kb.contacts(loc) if small == "complaint" else "")
        return reply, [], chips, meta
    meta.pop("_venues", None)
    taught = _taught(text, p.concept)
    if taught and taught[0].exact and not brain.understand(text).health:
        # the shop taught this very question on the dashboard -- its answer wins over everything automatic
        knowledge.mark_used([taught[0].entry])
        meta["last"] = "knowledge"
        ids = _kind_ids(p.concept, loc, text)
        return taught[0].entry.answer(loc), ids, (CHIPS["after_reco"] if ids else CHIPS["faq"])[loc], meta
    routed = _context(meta, p, text, loc, taught)
    if isinstance(routed, str):  # "Qanday ichiladi?" right after creatine -> "Kreatin qanday ichiladi?"
        text = routed
        p = nlu.parse(text)
        taught = _taught(text, p.concept)
    elif routed is not None:
        return routed
    if nlu._has(f"{p.text} {p.text.translate(nlu.LATIN_FROM_CYR)}", nlu.GIFT) and not p.concept:
        # "sovg'a sertifikati bormi" -- the catalogue's fuzzy search would answer with random tubs; the shop knows (and
        # once it teaches this under AI maslahatchini o'qitish, the taught answer above wins)
        meta["last"] = "gift"
        meta["_gap"] = "not_found"
        unsure = {"uz": "Bu haqida menda aniq ma'lumot yo'q — xodimlarimiz aniq aytib berishadi.", "ru": "Точной информации об этом у меня нет — сотрудники подскажут.",
                  "en": "I don't have exact information on that — our team will tell you."}[loc]
        return f"{unsure}\n\n" + kb.T["operator"][loc].format(contacts=kb.contacts(loc)), [], CHIPS["faq"][loc], meta
    if (p.concept and BUY_WHERE.search(f"{p.text} {p.text.translate(nlu.LATIN_FROM_CYR)}") and not (NUTRIENT.search(p.text) and "sotib" not in p.text)
            and not expert.dairy_issue(text) and not WHICH_ONE.search(p.text)):  # "qaysi proteinni qayerdan olay" wants a pick, not directions
        # "kreatinni qayerdan olsam bo'ladi" -- where to buy it: here, online or in a branch, with what's in stock
        meta["last"] = "where_buy"
        found = expert.kind_search(p.concept, loc, limit=4) or expert.kind_search(p.concept, loc, limit=4, in_stock=False)
        kind = kb.T["kind_name"][loc].get(p.concept, p.concept)
        head = {"uz": f"🛒 **{kind}ni NutriZone'dan olasiz** — ikki yo'l bilan:\n\n"
                      "1️⃣ **Saytdan buyurtma** — ro'yxatdan o'tmasdan ham bo'ladi; Toshkentga 1 ish kunida, viloyatlarga BTS orqali yetkazamiz.\n"
                      "2️⃣ **Do'konlarimizdan** — kelib ko'rib olasiz yoki saytda buyurtma berib, do'kondan olib ketasiz (bepul).",
                "ru": f"🛒 **{kind} можно купить в NutriZone** — двумя способами:\n\n"
                      "1️⃣ **Заказ на сайте** — можно без регистрации; по Ташкенту за 1 рабочий день, в регионы — через BTS.\n"
                      "2️⃣ **В наших магазинах** — приходите или закажите на сайте и заберите в магазине (бесплатно).",
                "en": f"🛒 **You can buy {kind} at NutriZone** — two ways:\n\n"
                      "1️⃣ **Order on the website** — no account needed; Tashkent in 1 working day, regions via BTS.\n"
                      "2️⃣ **In our stores** — come in, or order online and pick it up in a store (free)."}[loc]
        tail = {"uz": "\n\nHozir mavjudlari pastda 👇", "ru": "\n\nЧто есть сейчас — ниже 👇", "en": "\n\nWhat's in stock now is below 👇"}[loc] if found else ""
        venues = brain.venues_for(text)
        if venues:
            meta["_venues"] = venues
        return f"{head}{tail}\n\n{kb.stores_text(loc, text)}", [x["id"] for x in found], CHIPS["after_reco"][loc], meta
    if p.intent == "faq_loyalty" and not p.concept and not REVIEW_WORDS.search(f"{p.text} {p.text.translate(nlu.LATIN_FROM_CYR)}"):
        # "coin qanday ishlatiladi" -- the live programme (rates, balance rules), not the review-reward article
        meta["last"] = "faq_loyalty"
        return kb.loyalty_text(loc), [], CHIPS["faq"][loc], meta
    if p.intent == "faq_delivery" and not p.concept and not brain.understand(text).brands:
        # "yetkazib berish qancha turadi" -- the real tariff from the dashboard, before the price handler lists tubs
        meta["last"] = "faq_delivery"
        return kb.delivery_text(loc), [], CHIPS["faq"][loc], meta
    if p.intent == "usage" and p.concept and profile.get("weight") and not brain.understand(text).health:
        # "80 kg man, kreatinni qanday ichay" -- the dose for this body and goal, not the label's average
        mine = expert.personal_usage(p.concept, profile, loc)
        if mine:
            meta["last"] = "personal_usage"
            ids = [x["id"] for x in expert.kind_search(p.concept, loc, limit=3)]
            return mine + "\n\n" + kb.T["disclaimer"][loc], ids, CHIPS["after_reco"][loc], meta
    hit = _expert(meta, p, text, loc, taught)  # the consultant: dairy, "which is better", budget / value picks, "X nima"
    if hit is not None:
        return hit
    about = catalog.respond(meta, text, loc)  # what the catalogue says about one product, a brand or a category
    if about is not None:
        meta["last"] = "catalog"
        if about.focus:
            meta["focus"] = about.focus
        if about.missing:  # the card lacks what was asked -- the shop sees it under AI maslahatchini o'qitish
            meta["_gap"] = "not_found"
        return about.text, about.product_ids, about.chips, meta
    smart = brain.respond(meta, text, loc)  # live-data answers: price, branch stock, best sellers, compare, promo, contacts, hours, safety
    if smart is not None and not smart.named and taught and ((smart.last in ("why", "compare") and taught[0].score >= DEEP_MATCH)
                                         or (smart.last == "listing" and not smart.product_ids and taught[0].score >= STRONG_MATCH)):
        # a dedicated expert entry ("Kreatin haqida miflar", "BCAA yoki EAA") explains more than the one-line kind summary;
        # the products Brain found still come along
        knowledge.mark_used([taught[0].entry])
        meta["last"] = "knowledge"
        return taught[0].entry.answer(loc), smart.product_ids, smart.chips or CHIPS["after_reco"][loc], meta
    if smart is not None and smart.last == "health" and taught and taught[0].score >= STRONG_MATCH and _about_condition(taught[0].entry, text):
        # "витамины при планировании беременности" -- the safety note first, then what was taught about that very condition
        # (never a general "yes, protein is fine" after "homiladorman")
        knowledge.mark_used([taught[0].entry])
        meta["last"] = "health"
        note = smart.text.rsplit("\n\n", 1)[0]  # without the closing "ask me about safe options" line
        return f"{note}\n\n{taught[0].entry.answer(loc)}", smart.product_ids, smart.chips or CHIPS["faq"][loc], meta
    if smart is not None:
        meta["last"] = smart.last
        if smart.last == "listing" and not smart.product_ids:  # "kollagen bormi" -- asked for, not in stock: a buying signal
            meta["_gap"] = "out_of_stock"
        if smart.query:
            meta["last_query"] = smart.query
        if smart.venues:
            meta["_venues"] = smart.venues
        return smart.text, smart.product_ids, smart.chips or CHIPS["faq"][loc], meta
    # "nima ichay?" about a symptom or a named kind ("mushagim tortishyapti", "how much vitamin D should I take") is a
    # knowledge question, not a request for a personal stack -- only a body-shape goal (muscle, fat loss) goes to the stack
    knowledge_question = not p.facts and (p.concept or p.goal in (None, "health"))
    # "tez ozish mumkinmi", "yurish ozdiradimi" ask whether something works -- a yes/no question gets the article, not a profile form
    knowledge_question = knowledge_question or bool(not nlu.body_facts(p.facts) and _yes_no(p.text) and taught and taught[0].score >= KNOWLEDGE_MATCH)
    knowledge_question = knowledge_question or bool(DIET_PLAN.search(p.text) and not nlu.body_facts(p.facts)) or bool(SOURCE_OF.search(p.text) and NUTRIENT.search(p.text) and not nlu.body_facts(p.facts))
    if taught and taught[0].score >= STRONG_MATCH and (p.intent not in ("recommend", "faq_stores") or (knowledge_question and taught[0].score >= KNOWLEDGE_MATCH)):
        # what the shop taught on the dashboard (AI bilimlar bazasi) wins over the built-in texts; products of the kind asked about come along
        knowledge.mark_used([taught[0].entry])
        meta["last"] = "knowledge"
        ids = _kind_ids(p.concept, loc, text)
        return taught[0].entry.answer(loc), ids, (CHIPS["after_reco"] if ids else CHIPS["faq"])[loc], meta
    if p.intent == "faq_delivery":
        meta["last"] = p.intent
        return kb.delivery_text(loc), [], CHIPS["faq"][loc], meta
    if p.intent in kb.FAQ:
        meta["last"] = p.intent
        return kb.FAQ[p.intent][loc], [], CHIPS["faq"][loc], meta
    if p.intent == "faq_stores":
        meta["last"] = p.intent
        venues = brain.venues_for(text)
        if venues:
            meta["_venues"] = venues
        return kb.stores_text(loc, text), [], CHIPS["faq"][loc], meta
    if p.intent in ("faq_brands", "faq_flavours"):
        meta["last"] = p.intent
        return kb.catalog_text("brands" if p.intent == "faq_brands" else "flavours", loc), [], CHIPS["faq"][loc], meta
    if p.intent == "faq_payment":
        return kb.payment_text(loc), [], CHIPS["faq"][loc], meta
    if p.intent == "faq_loyalty":
        return kb.loyalty_text(loc), [], CHIPS["faq"][loc], meta
    if p.intent == "faq_referral":
        meta["last"] = p.intent
        return kb.referral_text(loc), [], CHIPS["faq"][loc], meta
    if p.intent == "usage" and p.concept:
        found = expert.kind_search(p.concept, loc, limit=3)
        head = f"**{kb.T['kind_name'][loc][p.concept]}** — {kb.T['why'][loc][p.concept]}.\n\n{kb.T['usage'][loc][p.concept]}"
        tail = {"uz": "\n\nOmbordagi variantlar:", "ru": "\n\nВ наличии:", "en": "\n\nIn stock:"}[loc] if found else ""
        if expert.personal_usage(p.concept, {"weight": 75}, loc):  # a personal rule exists: offer it
            head += "\n\n" + {"uz": "✍️ Vazningiz va maqsadingizni yozsangiz (masalan, «80 kg, massa»), dozani aynan sizga hisoblab beraman.",
                               "ru": "✍️ Напишите вес и цель (например, «80 кг, масса») — рассчитаю дозировку именно для вас.",
                               "en": "✍️ Tell me your weight and goal (e.g. \"80 kg, muscle\") and I'll work out your exact dose."}[loc]
        return head + tail + "\n\n" + kb.T["disclaimer"][loc], [x["id"] for x in found], CHIPS["after_reco"][loc], meta
    if p.intent == "usage" and meta.get("last_ids") and meta.get("last") == "recommend":
        kinds = meta.get("last_kinds") or []
        body = "\n\n".join(expert.personal_usage(k, profile, loc) or f"• **{kb.T['kind_name'][loc][k]}:** {kb.T['usage'][loc][k]}" for k in kinds)
        sched = expert.day_schedule(kinds, loc)
        body += f"\n\n{sched}" if sched else ""
        return body + "\n\n" + kb.T["disclaimer"][loc], [], CHIPS["after_reco"][loc], meta
    if p.concept and not nlu.body_facts(p.facts) and p.intent in ("recommend", "search"):
        # "qaysi protein yaxshi?", "что лучше для суставов" -- show the best of that kind right away, offer a personal pick instead of interrogating
        q = reco.QUERIES.get(p.concept, p.concept)
        budget = p.facts.get("budget")  # "300 ming so'mgacha protein"
        _c, sub = expert.kind_of(text, p.concept)
        found = expert.kind_search(p.concept, loc, sub=sub, limit=4, max_price=budget) or expert.kind_search(p.concept, loc, sub=sub, limit=4, in_stock=False, max_price=budget)
        found = expert.for_sex(found, p.facts.get("sex"), concept=p.concept, loc=loc, sub=sub, max_price=budget)
        over_budget = False
        if not found and budget:  # nothing that cheap: the cheapest of the kind, and say so
            found = sorted(expert.kind_search(p.concept, loc, sub=sub, limit=8), key=lambda x: x.get("price_uzs") or 0)[:3]
            over_budget = bool(found)
        if taught and taught[0].score >= WEAK_MATCH and _on_topic(taught[0].entry, p.concept) and brain.asks(text):
            # "gainer ichsam semiramanmi?" -- a question about the kind: the taught answer, with what's in stock below it
            knowledge.mark_used([taught[0].entry])
            meta["last"] = "knowledge"
            return taught[0].entry.answer(loc), [x["id"] for x in found], CHIPS["after_reco"][loc], meta
        if not found:
            meta["last"] = "kind_missing"
            meta["_gap"] = "out_of_stock"
            name = kb.T["kind_name"][loc][p.concept]
            msg = {"uz": f"**{name}** — {kb.T['why'][loc][p.concept]}.\n\n{kb.T['usage'][loc][p.concept]}\n\nHozir bu mahsulot sotuvda yo'q. Saytdagi «Mahsulot topib bering» orqali so'rov qoldiring — kelishi bilan xabar beramiz.",
                   "ru": f"**{name}** — {kb.T['why'][loc][p.concept]}.\n\n{kb.T['usage'][loc][p.concept]}\n\nСейчас этого нет в продаже. Оставьте заявку «Найти товар» на сайте — сообщим, как только появится.",
                   "en": f"**{name}** — {kb.T['why'][loc][p.concept]}.\n\n{kb.T['usage'][loc][p.concept]}\n\nIt's not on sale right now. Leave a «Find a product» request on the site and we'll tell you when it arrives."}[loc]
            return msg, [], CHIPS["faq"][loc], meta
        if found:
            meta["last"] = "kind_pick"
            meta["last_query"] = q
            head = {"uz": f"**{kb.T['kind_name'][loc][p.concept]}** — {kb.T['why'][loc][p.concept]}. Eng ko'p tanlanadiganlar:",
                    "ru": f"**{kb.T['kind_name'][loc][p.concept]}** — {kb.T['why'][loc][p.concept]}. Чаще всего выбирают:",
                    "en": f"**{kb.T['kind_name'][loc][p.concept]}** — {kb.T['why'][loc][p.concept]}. Most chosen:"}[loc]
            tail = {"uz": "Bo'y, vazn va maqsadingizni yozsangiz, aynan sizga mos dozani va variantni hisoblab beraman.",
                    "ru": "Напишите рост, вес и цель — рассчитаю дозировку и подберу вариант под вас.",
                    "en": "Tell me your height, weight and goal and I'll work out the dose and the right option for you."}[loc]
            if budget:
                head += "\n" + ({"uz": f"_Byudjetingizga ({money(budget)} so'm) mos keladigani hozir yo'q — eng arzonlarini ko'rsatdim._",
                                  "ru": f"_В бюджет {money(budget)} сум сейчас ничего не укладывается — показал самые доступные._",
                                  "en": f"_Nothing fits {money(budget)} UZS right now — these are the most affordable._"} if over_budget else
                                 {"uz": f"_{money(budget)} so'mgacha:_", "ru": f"_До {money(budget)} сум:_", "en": f"_Up to {money(budget)} UZS:_"})[loc]
            if p.facts.get("sex") == "f" and p.concept in ("protein", "creatine", "bcaa", "gainer", "preworkout", "carnitine"):
                head = kb.FOR_WOMEN[loc] + "\n\n" + head
            if p.concept in ADVICE_FIRST:  # "uyqum yomon" -- the routine matters more than the tub
                head = (f"**{kb.T['kind_name'][loc][p.concept]}** — {kb.T['why'][loc][p.concept]}.\n\n{kb.T['usage'][loc][p.concept]}\n\n"
                        + {"uz": "Ombordagi variantlar:", "ru": "В наличии:", "en": "In stock:"}[loc])
            return f"{head}\n\n{tail}", [x["id"] for x in found], CHIPS["after_reco"][loc], meta
    if p.intent == "recommend" or (p.goal and not p.concept):
        gaps = needs.missing(profile)
        if gaps:
            meta["last"] = "ask"
            fields = ", ".join(kb.T["fields"][loc][g] for g in gaps)
            known = _profile_line(profile, loc)
            prefix = ({"uz": "Tushundim: ", "ru": "Понял: ", "en": "Got it: "}[loc] + known + "\n\n") if known else ""
            goal = kb.T["goal_name"][loc][profile.get("goal") or "muscle"]
            example = {"uz": f"175 sm, 72 kg, 28 yosh, {goal}, haftada 3 marta", "ru": f"175 см, 72 кг, 28 лет, {goal}, 3 раза в неделю",
                       "en": f"175 cm, 72 kg, 28 years, {goal}, 3 times a week"}[loc]
            # "ozish uchun eng yaxshisi qaysi", "massa olmoqchiman, budjet 500 ming": a consultant answers first and asks
            # for the details only to make the plan personal -- the questionnaire alone read as "I can't help yet"
            goal_now = profile.get("goal")
            wants_pick = brain._has(nlu.normalize(text), brain.BEST) or bool(WHICH_ONE.search(nlu.normalize(text)))
            budget_now = p.facts.get("budget") or profile.get("budget")
            if goal_now and (wants_pick or budget_now):
                more = {"uz": f"\n\n📋 Shaxsiy reja va doza uchun yana yozing: {fields}.", "ru": f"\n\n📋 Для личного плана и дозировок напишите ещё: {fields}.",
                        "en": f"\n\n📋 For a personal plan and doses, also send: {fields}."}[loc]
                picked = None
                if budget_now:
                    # the goal's first product kind that the budget actually buys ("vazn olmoqchiman, 300 minggacha":
                    # no protein tub at 300k, creatine is) -- else the first kind with its closest prices
                    stack = reco.STACKS.get(goal_now, reco.STACKS["health"])
                    sub_for = lambda k: "isolate" if (goal_now == "weight_loss" and k == "protein") else None  # noqa: E731
                    kind = next((k for k in stack if expert.kind_search(k, loc, sub=sub_for(k), limit=1, max_price=int(budget_now))), stack[0])
                    sub = sub_for(kind)
                    if (r := expert.budget_answer(kind, sub, int(budget_now), loc, sex=profile.get("sex"))) is not None:
                        picked = (r[0] + more, list(r[1]))
                if picked is None and (best := brain._best_for_goal(goal_now, loc)) is not None:
                    picked = (best.text, list(best.product_ids))  # its own last line asks for height / weight / age
                if picked is not None:
                    meta["last"] = "best"
                    return prefix + picked[0], picked[1], CHIPS["after_reco"][loc], meta
            ids = []
            if profile.get("goal"):  # while we wait for the details, the goal's best sellers are already on screen
                for kind in reco.STACKS.get(profile["goal"], reco.STACKS["health"]):  # the goal's own stack (protein, creatine...), not loose goal tags
                    ids += [x["id"] for x in expert.kind_search(kind, loc, limit=2) if x["id"] not in ids]
                ids = ids[:4]
                if ids:
                    prefix += {"uz": "Bu maqsad uchun eng ko'p tanlanadiganlar pastda. ", "ru": "Самое популярное под эту цель — ниже. ",
                               "en": "The most chosen for this goal are below. "}[loc]
            return prefix + kb.T["ask"][loc].format(fields=fields, example=example), ids, [], meta
        reply, ids, kinds = recommend_answer(profile, loc)
        meta.update(last="recommend", last_ids=ids, last_kinds=kinds, last_total=None)
        return reply, ids, CHIPS["after_reco"][loc], meta
    if taught and taught[0].score >= WEAK_MATCH and not (p.concept or brain.understand(text).brands):  # a weak match never hides a product search
        knowledge.mark_used([taught[0].entry])
        meta["last"] = "knowledge"
        return taught[0].entry.answer(loc), [], CHIPS["faq"][loc], meta
    # plain product question → catalogue search (the smart search understands misspellings and all 3 languages)
    query = text.strip()[:120]
    found = tools.search_products({"query": query, "limit": 4, "in_stock_only": False}, loc)["products"]
    if found and not context.relevant(text, found):  # "bugun ob-havo qanday" -- menopause vitamins are not an answer
        found = []
    meta["last"] = "search"
    if not found and (talk.looks_like_a_sentence(text) or len(text.strip()) < 2):  # a sentence that matched nothing: ask, don't say "nothing found for <sentence>"
        meta["last"] = "unclear"
        meta["_gap"] = "unclear"
        reply, chips = talk.reply("unclear", loc, name)
        return reply, [], chips, meta
    if not found:
        meta["_gap"] = "not_found"
        return kb.T["nothing"][loc].format(q=query[:60]), [], CHIPS["start"][loc], meta
    lines = [kb.T["found"][loc]]
    for x in found:
        price = f"{money(x.get('price_uzs'))} {CUR[loc]}" if x.get("price_uzs") else ""
        old = f" ~~{money(x['old_price_uzs'])}~~" if x.get("old_price_uzs") else ""
        stock = "" if x.get("in_stock") else {"uz": " — hozir yo'q", "ru": " — нет в наличии", "en": " — out of stock"}[loc]
        lines.append(f"• **{x['name']}** — {price}{old}{stock}")
    return "\n".join(lines), [x["id"] for x in found], CHIPS["after_reco"][loc], meta


def _context(meta: dict, p, text: str, loc: str, taught: list | None = None):  # noqa: C901 - one plain rule per kind of message
    """advisor/context.py: payment, delivery to a place, stores, "when will I feel it", follow-ups ("Qanday ichiladi?",
    "Arzonroq variant"), arginine, products named by name. A reply tuple, a rewritten question (str) or None."""
    both = context._both(text)
    seen = brain.understand(text)
    if (p.intent == "faq_payment" or nlu._has(both, context.INSTALLMENT)) and not p.concept and not seen.brands:
        meta["last"] = "faq_payment"
        return context.payment_reply(text, loc), [], CHIPS["faq"][loc], meta
    if taught and taught[0].score >= KNOWLEDGE_MATCH and nlu._has(both, context.SYMPTOMS) and not seen.health and not seen.brands:
        # "soch to'kilyapti qaysi vitamin" -- the reason and what helps (taught), not the "best multivitamin" ranking
        knowledge.mark_used([taught[0].entry])
        meta["last"] = "knowledge"
        ids = _kind_ids(p.concept, loc, text)
        return taught[0].entry.answer(loc), ids, (CHIPS["after_reco"] if ids else CHIPS["faq"])[loc], meta
    place = context.place_in(text)
    if (place or nlu._has(both, context.REGION_WORDS)) and nlu._has(both, context.ARRIVE) and not seen.health:
        # "Olmaliqqa qanchaga keladi?" -- delivery, with the price of the product named before the place
        named = context.named_products(context.before_place(text), loc, limit=3) if (p.concept or seen.brands or context._words(context.before_place(text))) else []
        reply = context.delivery_reply(text, loc, place)
        if named:
            reply = context._l(loc, "💰 **Narxi:**", "💰 **Цена:**", "💰 **Price:**") + "\n" + context.product_lines(named, loc) + "\n\n" + reply
        meta["last"] = "faq_delivery"
        return reply, [x["id"] for x in named], CHIPS["faq"][loc], meta
    if p.intent == "faq_stores" and not p.concept and not seen.brands and not seen.cats and not nlu._has(both, brain.HOURS + brain.CONTACT):
        meta["last"] = "faq_stores"
        venues = brain.venues_for(text)
        if venues:
            meta["_venues"] = venues
        return context.stores_reply(text, loc), [], CHIPS["faq"][loc], meta
    if nlu._has(both, context.ARGININE) and not nlu._has(both, ("sitrul", "citrul", "цитрул")) and not seen.health:
        reply, ids = context.arginine_reply(loc)
        meta.update(last="arginine", last_kind="citrulline")
        return reply, ids, CHIPS["after_reco"][loc], meta
    if nlu._has(both, context.EFFECT) and not seen.health and not place:
        kind = p.concept or context.kind_of_focus(meta, loc) or meta.get("last_kind")
        reply = context.effect_reply(kind, loc) if kind else None
        if reply:
            meta.update(last="effect", last_kind=kind)
            return reply + "\n\n" + kb.T["disclaimer"][loc], [], CHIPS["after_reco"][loc], meta
        if not kind and not p.goal and len(p.text.split()) <= 6:
            meta["last"] = "ask_which"
            reply, chips = context.which_product_reply(loc)
            return reply, [], chips, meta
    follow_up = not p.concept and not seen.brands and not context._words(text) and len(p.text.split()) <= 5
    if p.intent == "usage" and follow_up and meta.get("last") != "recommend" and not p.facts:
        if meta.get("focus"):  # one product on screen: its own directions
            r = catalog.product_answer(text, loc, ["directions"], meta["focus"])
            if r is not None:
                meta["last"] = "catalog"
                return r.text, r.product_ids, r.chips, meta
        kind = meta.get("last_kind") or context.kind_of_focus(meta, loc)
        if kind and kind in kb.T["kind_name"]["uz"]:
            return f"{kb.T['kind_name']['uz'][kind]} {text}"
        meta["last"] = "ask_which"
        reply, chips = context.which_product_reply(loc)
        return reply, [], chips, meta
    if nlu._has(both, context.CHEAPER) and meta.get("last") != "recommend" and not p.facts.get("budget") and not seen.brands:
        kind = p.concept or meta.get("last_kind") or context.kind_of_focus(meta, loc)
        if kind in expert.KIND_CATEGORY:
            shown = meta.get("last_shown") or ([meta["focus"]] if meta.get("focus") else [])
            prices = [r.price for r in expert.rows_for(shown, loc) if r.price] if shown and kind == meta.get("last_kind") else []
            cap = int(min(prices)) - 1 if prices else None
            sub = meta.get("last_sub") if kind == meta.get("last_kind") else None
            r = expert.budget_answer(kind, sub, cap, loc, cheap=True)
            if r:
                meta.update(last="expert_pick", last_kind=kind, last_sub=sub)
                return r[0], r[1], CHIPS["after_reco"][loc], meta
        elif follow_up:
            meta["last"] = "ask_which"
            return (context._l(loc, "Qaysi mahsulotning arzonrog'ini ko'rsatay?", "Какой продукт подобрать подешевле?", "Which product should I find cheaper?"), [],
                    {"uz": ["Arzon protein", "Arzon kreatin", "Arzon geyner"], "ru": ["Недорогой протеин", "Недорогой креатин", "Недорогой гейнер"],
                     "en": ["Cheap protein", "Cheap creatine", "Cheap gainer"]}.get(loc, []), meta)
    wants = nlu._has(both, context.WANT) or len(p.text.split()) <= 4
    if (wants and not p.facts and not seen.health and not seen.stores and not catalog.aspects_in(text) and not nlu._has(both, brain.CHEAP) and not expert.free_of(text)
            and not context.NOT_A_LISTING.search(both)):
        items = context.named_products(text, loc)
        if items:  # "Ostovip monogidrat kreatin", "iso100 olmoqchiman" -- that very product, not the best of its kind
            found = nlu.concepts_in(context._both(items[0].get("name") or ""))
            meta.update(last="listing", last_kind=found[0] if found else meta.get("last_kind"))
            if len({x["name"] for x in items}) == 1:
                meta["focus"] = items[0]["id"]
            return context.named_reply(items, loc), [x["id"] for x in items], CHIPS["after_reco"][loc], meta
    return None


def _alert_callback(conversation_id, phone: str, transcript: list) -> None:
    """A shopper asked the AI chat to be called back -> the staff Telegram channel (once per number per 6 hours)."""
    from html import escape

    from django.core.cache import cache

    try:
        if not cache.add(f"assistant:callback:{phone}", 1, 6 * 3600):
            return
        from apps.telegram_bot.infrastructure.orders_chat import chat_id

        chat = chat_id()
        if not chat:
            return
        asked = [m.get("text", "") for m in transcript if m.get("role") == "user"][-4:]
        lines = ["📞 <b>Qayta qo'ng'iroq so'rovi (AI maslahatchi)</b>", f"Raqam: <b>{escape(phone)}</b>", "Mijoz yozgan:"]
        lines += [f"• {escape(t[:200])}" for t in asked]
        lines.append(f"Suhbat: <code>{escape(str(conversation_id))}</code>")
        from apps.notifications.infrastructure import composition

        composition.build_orders_telegram_gateway().send_message_with_keyboard(str(chat), "\n".join(lines), [])
    except Exception:  # noqa: BLE001 - an alert must never break the chat
        logger.exception("assistant callback alert failed")


GOAL_FROM_ACCOUNT = {"muscle_gain": "muscle", "fat_loss": "weight_loss", "healthy_lifestyle": "health"}
GOAL_TO_ACCOUNT = {v: k for k, v in GOAL_FROM_ACCOUNT.items()}


def account_facts(customer_id) -> dict:
    """What a signed-in customer already told us in their profile (height, weight, age, goal) -- never asked again."""
    from apps.identity.infrastructure.models import User

    user = User.objects.filter(pk=customer_id).only("height_cm", "weight_kg", "goal", "birthday").first() if customer_id else None
    if user is None:
        return {}
    facts: dict = {}
    if user.height_cm:
        facts["height"] = int(round(user.height_cm))
    if user.weight_kg:
        facts["weight"] = float(user.weight_kg)
    if user.birthday:
        today = timezone.localdate()
        age = today.year - user.birthday.year - ((today.month, today.day) < (user.birthday.month, user.birthday.day))
        if 10 <= age <= 100:
            facts["age"] = age
    if user.goal in GOAL_FROM_ACCOUNT:
        facts["goal"] = GOAL_FROM_ACCOUNT[user.goal]
    return facts


def first_name(customer_id) -> str:
    """The signed-in customer's first name, to address them like a person ("Assalomu alaykum, Otabek!")."""
    from apps.identity.infrastructure.models import User

    full = User.objects.filter(pk=customer_id).values_list("full_name", flat=True).first() if customer_id else ""
    return (full or "").strip().split(" ")[0][:30]


def save_account_facts(customer_id, profile: dict) -> None:
    """Facts told in the chat fill the customer's empty profile fields (what they set themselves is never overwritten)."""
    from apps.identity.infrastructure.models import User

    user = User.objects.filter(pk=customer_id).only("height_cm", "weight_kg", "goal").first() if customer_id else None
    if user is None:
        return
    changes = {}
    if not user.height_cm and profile.get("height") and 30 <= float(profile["height"]) <= 300:
        changes["height_cm"] = float(profile["height"])
    if not user.weight_kg and profile.get("weight") and 10 <= float(profile["weight"]) <= 500:
        changes["weight_kg"] = float(profile["weight"])
    if not user.goal and profile.get("goal") in GOAL_TO_ACCOUNT:
        changes["goal"] = GOAL_TO_ACCOUNT[profile["goal"]]
    if changes:
        User.objects.filter(pk=user.pk).update(**changes)


def _turn_sync(conversation_id, user_text: str) -> dict:
    from django.db import transaction
    from django.db.models import F

    from apps.assistant.infrastructure.models import AssistantConversation

    conv = AssistantConversation.objects.get(pk=conversation_id)
    loc = conv.locale if conv.locale in LOCALES else "uz"
    start = dict(conv.meta or {})
    if conv.customer_id:
        start["profile"] = {**account_facts(conv.customer_id), **(start.get("profile") or {})}
        start.setdefault("name", first_name(conv.customer_id))
    reply, ids, chips, meta = answer(start, user_text, loc)
    venues = meta.pop("_venues", None) or []
    gap = meta.pop("_gap", None)
    callback = meta.pop("_callback", None)
    if conv.customer_id:
        save_account_facts(conv.customer_id, meta.get("profile") or {})
    cards = tools.cards([tools._uuid(i) for i in ids], loc) if ids else []
    if cards:
        reco.record_shown([c["id"] for c in cards])
        if meta.get("last") == "recommend":
            meta["last_total"] = sum(int(float(c["price"])) for c in cards if c.get("price"))
    now = timezone.now().isoformat()
    with transaction.atomic():
        row = AssistantConversation.objects.select_for_update().get(pk=conversation_id)
        row.transcript = list(row.transcript) + [
            {"role": "user", "text": user_text, "at": now},
            {"role": "assistant", "text": reply, "products": cards, "at": now, "feedback": None},
        ]
        row.meta = meta
        row.engine = "local"
        row.turns = F("turns") + 1
        row.products_shown = F("products_shown") + len(cards)
        row.last_message = user_text[:300]
        row.save()
        row.refresh_from_db(fields=["turns"])
    if callback:
        _alert_callback(conversation_id, callback, row.transcript)
    if gap:  # Dashboard → AI maslahatchini o'qitish
        from apps.assistant.infrastructure import gaps

        gaps.record(user_text, loc, gap, reply)
    return {"reply": reply, "cards": cards, "chips": chips, "turns": row.turns, "venues": venues}


async def run_turn(conversation_id, user_text: str) -> AsyncIterator[dict]:
    yield {"type": "status", "stage": "searching"}
    result = await sync_to_async(_turn_sync)(conversation_id, user_text)
    yield {"type": "text", "delta": result["reply"]}
    if result["cards"]:
        yield {"type": "products", "items": result["cards"]}
    if result["chips"]:
        yield {"type": "chips", "items": result["chips"]}
    yield {"type": "done", "conversation_id": str(conversation_id), "turns": result["turns"], "saved": True}
