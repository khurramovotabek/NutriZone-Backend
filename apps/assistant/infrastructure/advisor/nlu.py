"""
Understanding a shopper's message without an LLM: intent + profile facts, in Uzbek (Latin / Cyrillic), Russian and English.

`parse(text)` returns the intent ("recommend", "faq_delivery", "usage", "search", ...) and whatever profile facts the
message contains ("180 sm, 82 kg, 25 yosh, massa olmoqchiman" → height 180, weight 82, age 25, goal muscle).
Deliberately rule-based: predictable, instant, free, never invents facts.
"""
from __future__ import annotations

import functools
import re
from dataclasses import dataclass, field

APOS = str.maketrans({"ʻ": "'", "‘": "'", "’": "'", "`": "'", "ʼ": "'"})

# intent -> trigger stems (matched as word prefixes on the normalized text)
INTENTS: dict[str, tuple[str, ...]] = {
    "greet": ("salom", "assalom", "hello", "привет", "здравств", "добрый", "салом", "ассалом"),
    "thanks": ("rahmat", "raxmat", "tashakkur", "спасибо", "благодар", "thank", "thx", "рахмат"),
    "operator": ("operator", "sotuvchi", "konsultant", "maslahatchi bilan", "продавц", "продавец", "консультант", "менеджером", "odam bilan", "jonli", "менеджер", "оператор", "человек", "human", "agent", "support"),
    "faq_delivery": ("yetkaz", "qancha vaqtda keladi", "necha kunda keladi", "qachon yetib keladi", "как долго ид", "сколько дней ид", "how long does delivery", "how long does it take", "dostav", "kuryer", "kurer", "достав", "курьер", "delivery", "deliver", "shipping", "етказ"),
    "faq_payment": ("to'lov", "tolov", "payme", "click", "uzum", "karta", "naqd", "оплат", "карт", "налич", "payment", "pay ", "card", "cash", "тўлов", "to'lash", "tolash", "to'lay", "tolay", "to'lasa", "tolasa", "тўла"),
    "faq_stores": ("do'kon", "dokon", "filial", "manzil", "qayerda", "joylash", "адрес", "магазин", "филиал", "где наход", "store", "shop location", "address", "where are you", "дўкон"),
    "faq_brands": ("brendlar", "qaysi brend", "brendingiz", "бренды", "какие бренды", "brands", "which brand"),
    "faq_flavours": ("ta'mlar", "ta'mlari", "ta'mi bor", "qanday ta'm", "qaysi ta'm", "вкусы", "какие вкусы", "каком вкус", "flavours", "flavors", "which flavour", "which flavor"),
    "faq_referral": ("do'stimni taklif", "do'stni taklif", "do'st taklif", "do'stingizni taklif", "do'stlarimni taklif", "taklif qilsam", "taklif havola", "referal", "referral",
                     "invite", "приглас", "реферал", "привести друга", "привёл друга", "дўстимни"),
    "faq_loyalty": ("coin", "bonus", "keshbek", "cashback", "кешбэк", "бонус", "баллы", "loyalty", "points", "коин"),
    "faq_original": ("original", "sertifikat", "qalbaki", "soxta", "оригинал", "подделк", "сертификат", "fake", "genuine", "authentic", "certificate"),
    "faq_returns": ("qaytar", "almashtir", "vozvrat", "возврат", "вернуть", "вернут", "обмен", "return", "refund", "exchange"),
    "faq_order": ("buyurtmam", "zakazim", "заказ", "где мой", "my order", "order status", "track"),
    "usage": ("qanday ich", "necha marta ich", "necha mahal ich", "сколько раз в день пить", "how often", "how do i take", "qanday qabul", "qachon qabul", "qancha ich", "necha mg", "necha gramm", "kuniga qancha", "сколько пить", "сколько принимать", "сколько мг", "how many mg", "how much a day", "qachon ich", "doza", "dozirovka", "как приним", "как пить", "когда пить", "дозиров", "how to take", "how to use", "when to take", "dosage", "how much should", "per day", "a day", "в день", "в сутки", "daily dose", "should i take", "should take", "do i take", "need to take", "нужно принимать", "надо принимать"),
    "recommend": ("tavsiya", "maslahat", "tanlab", "pick a", "pick me", "pick one", "choose", "help me choose", "nima ich", "qaysi", "taklif", "kerak bo'l", "nima olay", "посовет", "что выбрать", "какой", "какую", "рекоменд", "подбер", "recommend", "suggest", "which", "what should", "advise", "best for", "maqsad"),
    "profile": ("bo'y", "vazn", "yosh", "рост", "вес", "лет", "height", "weight", "years old"),
}

GOALS: dict[str, tuple[str, ...]] = {
    # "vazn olmoqchiman" / "semirmoqchiman" / "поправиться" = put on weight; "protein semirtiradimi" stays a question
    "muscle": ("massa", "mushak", "muskul", "kuch", "bulk", "muscle", "mass", "gain", "набор", "масс", "мышц", "сила", "kattalash",
               "vazn ol", "vazn yig", "vazn qo'sh", "vaznga kir", "semirmoq", "semiray", "semirish", "to'lishmoq", "to'lishay",
               "набрать вес", "поправит", "put on weight"),
    "weight_loss": ("ozish", "ozmoq", "ozay", "ozdir", "ozib", "ozg'in", "vazn tashla", "vazn yo'qot", "vazn kamaytir", "qorin ket", "qornimni", "yog'dan qutul", "подтянут", "рельеф", "стройн", "yog' yoq", "quriti", "sushka", "похуд", "сброс", "сушк", "жиросжиг", "lose weight", "weight loss", "fat loss", "cut", "slim", "lean"),
    "endurance": ("chidam", "suzish", "suzuvchi", "suzaman", "плаван", "swim", "energiya", "yugur", "marafon", "velosiped", "futbol", "boks", "выносл", "энерги", "бег", "марафон", "endurance", "stamina", "running", "cardio", "energy"),
    "health": ("salomat", "sog'l", "immunitet", "vitamin", "здоров", "иммун", "витамин", "health", "immunity", "wellness"),
}

CONCEPT_WORDS: dict[str, tuple[str, ...]] = {
    "protein": ("protein", "proteyn", "whey", "izolyat", "isolate", "kazein", "casein", "oqsil", "протеин", "белок", "изолят", "казеин"),
    "creatine": ("kreatin", "creatine", "креатин"),
    "gainer": ("gainer", "geyner", "гейнер"),
    "bcaa": ("bcaa", "eaa", "amino", "аминокисл"),
    "glutamine": ("glutamin", "glyutamin", "глютамин", "glutamine"),
    "beta_alanine": ("beta-alanin", "beta alanin", "betaalanin", "бета-аланин", "бета аланин", "beta-alanine"),
    "citrulline": ("sitrullin", "citrullin", "цитруллин", "arginin", "аргинин"),
    "preworkout": ("preworkout", "pre-workout", "pre workout", "predtren", "предтрен", "pump", "памп"),
    "caffeine": ("kofein", "caffeine", "кофеин"),
    "carnitine": ("karnitin", "carnitine", "карнитин", "fat burner", "жиросжиг", "yog' yoqiruvchi", "yog' yoquvchi"),
    "test_booster": ("testosteron", "тестостерон", "tribulus", "трибулус", "testobuster", "test booster"),
    "ashwagandha": ("ashvagand", "ashwagand", "ашваганд"),
    "zma": ("zma",),
    "magnesium": ("magniy", "magnesium", "magnez", "магни"),
    "iron": ("temir", "iron", "желез", "ferritin", "ферритин", "kamqonlik", "анеми", "anemia", "anaemia"),
    "calcium": ("kalsiy", "kalciy", "kaltsiy", "calcium", "кальци"),
    "electrolytes": ("elektrolit", "electrolyt", "электролит", "izotonik", "isotonic", "изотоник"),
    "melatonin": ("melatonin", "мелатонин"),
    "sleep": ("uyqu", "uxlay", "uxlol", "uxlash", "uyqusiz", "бессонниц", "засып", "плохо сплю", "не могу уснуть", "sleep", "insomnia"),
    "probiotic": ("probiotik", "probiotic", "пробиотик", "prebiotik", "пребиотик"),
    "glucosamine": ("glyukozamin", "glukozamin", "glucosamin", "глюкозамин", "xondroitin", "chondroitin", "хондроитин", "msm"),
    "omega": ("omega", "baliq yog'", "fish oil", "омега", "рыбий жир"),
    "vitamin": ("vitamin", "multivitamin", "витамин", "мультивитамин"),
    "collagen": ("kollagen", "collagen", "коллаген", "bo'g'im", "сустав", "joint"),
}

# vitamins named by a letter ("D vitamini", "vitamin D3", "витамин Д", "b12") and zinc ("rux" is also the start of "ruxsat")
SPECIFIC: dict[str, re.Pattern] = {
    "vitamin_d": re.compile(r"(?:\b(?:vitamin\w*|витамин\w*)\s*-?\s*[dд]\d?\b|\b[dд]\s*-?\s*3?\s*(?:vitamin\w*|витамин\w*)|\b[dд]3\b|xolekalsiferol|холекальциферол|cholecalciferol)"),
    "vitamin_c": re.compile(r"(?:\b(?:vitamin\w*|витамин\w*)\s*-?\s*[cс]\b|\b[cс]\s*-?\s*(?:vitamin\w*|витамин\w*)|askorbin|аскорбин|ascorbic)"),
    "vitamin_b12": re.compile(r"(?:\b[bв]\s*-?\s*12\b|\b(?:vitamin\w*|витамин\w*)\s*[bв]\s*-?\s*12|kobalamin|кобаламин|cobalamin)"),
    "zinc": re.compile(r"\b(?:rux|ruxni|ruxli|sink|zinc\w*|цинк\w*)\b"),
}


GIFT = ("sovg'a", "sovga", "подароч", "gift")
BODY_FACTS = ("height", "weight", "age")


def body_facts(facts: dict) -> dict:
    """Height / weight / age -- what a personal stack is computed from. Sex, budget, activity and diet flags only refine a
    pick ("ayollar uchun protein", "300 ming so'mgacha kreatin", "best protein for beginners"), so they never trigger the
    "tell me your height and weight" questionnaire on their own."""
    return {k: v for k, v in facts.items() if k in BODY_FACTS}


def concepts_in(text: str) -> list[str]:
    """Every product kind a (normalized, Latin + Cyrillic) message mentions; a named vitamin replaces the generic one."""
    found = [c for c, rx in SPECIFIC.items() if rx.search(text)]
    found += [c for c, stems in CONCEPT_WORDS.items() if _has(text, stems) and c not in found]
    if any(c.startswith("vitamin_") for c in found) and "vitamin" in found and not _has(text, ("multivitamin", "мультивитамин", "vitamin kompleks", "витаминный комплекс")):
        found.remove("vitamin")
    if "zma" in found:  # ZMA = zinc + magnesium + B6 in one product
        found = [c for c in found if c not in ("zinc", "magnesium")]
    return found


LATIN_FROM_CYR = str.maketrans({
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l",
    "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "x", "ц": "ts", "ч": "ch", "ш": "sh",
    "ъ": "'", "ь": "", "э": "e", "ю": "yu", "я": "ya", "ў": "o'", "қ": "q", "ғ": "g'", "ҳ": "h",
})


@dataclass
class Parsed:
    intent: str = "search"
    facts: dict = field(default_factory=dict)
    goal: str | None = None
    recomp: bool = False  # fat loss AND muscle in one message (body recomposition)
    concept: str | None = None
    text: str = ""


# Uzbek typed without the apostrophe: "ichsa boladimi" is "bo'ladimi" (may I?), not "bola" (a child) -- the most
# common way people ask, so the forms of bo'l- / yo'q / ko'p / og'ri / to'g'ri get their apostrophe back first.
_APOS_FIX = [
    (re.compile(r"(?<![\w'])bol(adi|maydi|masa|moq|ar|sa|ib|gan|ish|ay|di|ing|asiz|aman|ganmi|dimi)"), r"bo'l\1"),
    (re.compile(r"(?<![\w'])yoq(?![\w'])"), "yo'q"),
    (re.compile(r"(?<![\w'])kop(roq|chilik)?(?![\w'])"), r"ko'p\1"),
    (re.compile(r"(?<![\w'])ogri"), "og'ri"),
    (re.compile(r"(?<![\w'])togri"), "to'g'ri"),
    # colloquial / dialect forms of the question words the intents are written with
    (re.compile(r"(?<![\w'])qanaqa(siga)?(?![\w'])"), "qanday"),
    (re.compile(r"(?<![\w'])qandoq(?![\w'])"), "qanday"),
    (re.compile(r"(?<![\w'])nechchi(?![\w'])"), "necha"),
    (re.compile(r"(?<![\w'])ichlad(i|imi)"), r"ichilad\1"),
    (re.compile(r"(?<![\w'])ichamiz(?![\w'])"), "ichish"),
    # the usual typos of product words
    (re.compile(r"(?<![\w'])(protin|proten|protien|proteyin|pratein)"), "protein"),
    (re.compile(r"(?<![\w'])(kriatin|kreyatin|kreatn|kireatin|creatin(?!e))"), "kreatin"),
    (re.compile(r"(?<![\w'])creatine[a-z]+"), "kreatin"),
    (re.compile(r"(?<![\w'])(gayner|geiner|gainr)"), "geyner"),
]


# Product / body words the advisor's intents and knowledge are written with. A shopper's misspelling of one ("kreotin",
# "glutamn", "kolagen", "креотин") is put right before anything else reads the message (spell_fix): every regex
# downstream matches the correct word only, and "kreotin qanday ichiladi" listed electrolytes instead of the creatine dose.
SPELL_VOCAB = (
    "protein", "kreatin", "geyner", "glutamin", "kollagen", "karnitin", "vitamin", "multivitamin", "magniy", "melatonin",
    "izolyat", "kazein", "preworkout", "predtren", "elektrolit", "izotonik", "ashvaganda", "tribulus", "testosteron",
    "probiotik", "glyukozamin", "xondroitin", "sitrullin", "arginin", "kofein", "kalsiy", "omega", "biotin", "gidrolizat",
    "протеин", "креатин", "гейнер", "глютамин", "коллаген", "карнитин", "витамин", "мультивитамин", "мелатонин", "изолят",
    "казеин", "предтрен", "электролит", "магний", "кальций", "аргинин", "цитруллин", "биотин", "омега",
)
# Real words one typo away from a vocabulary word -- never "corrected": potassium is not calcium, carotene / carnosine are
# not carnitine, a prebiotic is not a probiotic; English spellings and declined Russian forms are already right.
SPELL_KNOWN = (
    "kaliy", "kalij", "kofe", "karotin", "karnozin", "prebiotik", "general", "generic", "gidroliz", "glukozamin", "glyutamin",
    "kalciy", "kaltsiy", "kalsii", "electrolyt", "probiotic", "isotonic", "ashwagand", "ashvagand", "glutamine", "creatin",
    "collagen", "carnitin", "melaton", "magnes", "calcium", "biotic", "casein", "isolat", "hydroly", "gainer", "omega",
    "каротин", "карнозин", "калий", "кальци", "магни", "пребиотик", "пробиотик", "аргинин", "глюкозамин", "гидролиз",
)
# Spoken / phonetic spellings no edit distance reaches
SPELL_ALIASES = {
    "bisiaa": "bcaa", "bisiey": "bcaa", "bisiei": "bcaa", "bisia": "bcaa", "bsaa": "bcaa", "бсаа": "bcaa", "бцаа": "bcaa", "бисиаа": "bcaa",
    "tukilyapti": "to'kilyapti", "tukilyapdi": "to'kilyapti", "tokilyapti": "to'kilyapti", "tokilyapdi": "to'kilyapti", "tukilib": "to'kilib", "tokilib": "to'kilib",
}
_WORD = re.compile(r"[a-zа-яёўқғҳ']+", re.IGNORECASE)


@functools.lru_cache(maxsize=8192)
def _fix_word(word: str) -> str:
    w = word.lower()
    if w in SPELL_ALIASES:
        return SPELL_ALIASES[w]
    if len(w) < 5 or "'" in w:
        return word
    if any(v.startswith(w) or w.startswith(v) for v in SPELL_VOCAB) or any(w.startswith(k) for k in SPELL_KNOWN):
        return word  # the word itself, a form of it ("kreatinni"), a stem, or a real word that only looks like a typo
    from apps.products.infrastructure.smart_search import damerau

    best, best_d, tie = None, 99, False
    for v in SPELL_VOCAB:
        if v[0] != w[0] or abs(len(w) - len(v)) > 6:
            continue
        allowed = 1 if len(v) <= 7 else 2
        # the whole word, or its start when an ending follows ("kreotinni", "kolagenmi")
        d, suffix = damerau(w, v, allowed + 1), ""
        if len(w) > len(v):
            for cut in (len(v) - 1, len(v), len(v) + 1):
                dp = damerau(w[:cut], v, allowed + 1)
                if dp < d:
                    d, suffix = dp, w[cut:]
        if d <= allowed:
            if d < best_d:
                best, best_d, tie, best_suffix = v, d, False, suffix
            elif d == best_d and v != best:
                tie = True
    return best + best_suffix if best and not tie else word


def spell_fix(text: str) -> str:
    """The shopper's message with misspelt product words corrected; everything else exactly as typed."""
    return _WORD.sub(lambda m: _fix_word(m.group(0)), text or "")


def normalize(text: str) -> str:
    out = re.sub(r"\s+", " ", (text or "").lower().translate(APOS)).strip()
    for pattern, repl in _APOS_FIX:
        out = pattern.sub(repl, out)
    return out


@functools.lru_cache(maxsize=4096)
def _stems_pattern(stems: tuple) -> re.Pattern:
    # one compiled alternation per keyword list: the per-stem re.search overflowed re's 512-pattern cache and
    # recompiled thousands of patterns per answer
    return re.compile(r"(?:^|[\s,.!?;:(\"'-])(?:" + "|".join(re.escape(s) for s in stems) + ")")


def _has(text: str, stems) -> bool:
    stems = tuple(stems)
    return bool(stems) and _stems_pattern(stems).search(text) is not None


def _num(pattern: str, text: str) -> float | None:
    m = re.search(pattern, text)
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", "."))
    except ValueError:
        return None


def extract_facts(t: str) -> dict:
    """Height (cm), weight (kg), age, sex, activity, budget (so'm), lactose / vegan flags from free text."""
    facts: dict = {}
    h = _num(r"(1[4-9]\d|2[0-2]\d)\s*(?:sm|cm|см|санти)", t) or _num(r"(?:bo'y\w*|boy\w*|buy\w*|рост\w*|height)\D{0,12}(1[4-9]\d|2[0-2]\d)", t) or _num(r"(1[4-9]\d|2[0-2]\d)\s*(?:bo'y|boy|buy)\w*", t)
    if h is None:
        mh = re.search(r"\b(1)[.,]([5-9]\d)\s*(?:m|м)\b", t)
        h = float(mh.group(1) + mh.group(2)) if mh else None
    w = _num(r"(\d{2,3}(?:[.,]\d)?)\s*(?:kg|кг|kilo|кило)", t) or _num(r"(?:vazn\w*|og'irlig\w*|ogirlig\w*|вес\w*|weight)\D{0,12}(\d{2,3}(?:[.,]\d)?)", t)
    a = _num(r"(\d{2})\s*(?:yosh|ёш|лет|год|years?|y\.?o)", t) or _num(r"(?:yosh\w*|возраст\w*|age)\D{0,10}(\d{2})", t)
    if h and 140 <= h <= 229:
        facts["height"] = int(h)
    if w and 30 <= w <= 250:
        facts["weight"] = round(w, 1)
    if a and 12 <= a <= 90:
        facts["age"] = int(a)
    if _has(t, ("ayol", "qiz", "женщин", "девушк", "female", "woman", "girl", "аёл")):
        facts["sex"] = "f"
    elif _has(t, ("erkak", "yigit", "мужчин", "парень", "male", "man ", "guy", "эркак")):
        facts["sex"] = "m"
    per_week = _num(r"(?:haftada|в неделю|раз в неделю|a week|per week|times)\D{0,6}(\d)", t) or _num(r"(\d)\s*(?:marta|kun|раз|times|days)\D{0,10}(?:haftada|в неделю|week)", t)
    if per_week is not None:
        facts["activity"] = "low" if per_week <= 2 else "medium" if per_week <= 4 else "high"
    elif _has(t, ("har kuni", "каждый день", "every day", "daily", "professional", "профессион")):
        facts["activity"] = "high"
    elif _has(t, ("yangi boshla", "endi boshla", "новичок", "начина", "beginner", "just started")):
        facts["activity"] = "low"
    b = re.search(r"(\d[\d\s.,]*)\s*(mln|million|миллион|млн|ming|тыс|k\b|so'm|сум|sum\b|uzs)", t)
    if b:
        try:
            amount = float(b.group(1).replace(" ", "").replace(",", "."))
            unit = b.group(2)
            amount *= 1_000_000 if unit in ("mln", "million", "миллион", "млн") else 1000 if unit in ("ming", "тыс", "k") else 1
            if 50_000 <= amount <= 20_000_000:
                facts["budget"] = int(amount)
        except ValueError:
            pass
    if _has(t, ("laktoza", "лактоз", "lactose", "sut ichol", "molochn")):
        facts["lactose_free"] = True
    if _has(t, ("vegan", "vegetar", "вегетар", "веган", "o'simlik", "plant")):
        facts["vegan"] = True
    return facts


SORE = ("og'ri", "ogri", "болят", "болит", "боль в мыш", "крепатур", "krepatur", "sore", "aching")


def parse(text: str) -> Parsed:
    t = normalize(text)
    latin = t.translate(LATIN_FROM_CYR)  # Uzbek typed in Cyrillic still matches the Latin stems
    both = f"{t} {latin}"
    p = Parsed(text=t, facts=extract_facts(t))
    goal_hay = re.sub(r"\b(?:mushak|muskul|мышц|muscle)\w*", " ", both) if _has(both, SORE) else both  # "mushagim og'riyapti" is soreness, not a mass goal
    found = [g for g, stems in GOALS.items() if _has(goal_hay, stems)]
    # "похудеть и подтянуть мышцы", "ozib mushak chiqarmoqchiman": losing fat while keeping/toning muscle is a cut
    # (calorie deficit + high protein), never a bulk -- weight loss wins over a muscle word in the same message
    p.goal = "weight_loss" if "weight_loss" in found else (found[0] if found else None)
    p.recomp = "weight_loss" in found and "muscle" in found
    p.concept = next(iter(concepts_in(both)), None)
    for intent in ("operator", "faq_returns", "faq_order", "faq_original", "faq_referral", "faq_loyalty", "faq_payment", "faq_delivery", "faq_stores", "faq_brands", "faq_flavours", "usage", "recommend"):
        hay = re.sub(r"qayerdan\w*", " ", both) if intent == "faq_stores" else both  # "qayerdan olsam" asks where to get it, not the shop address
        if _has(hay, INTENTS[intent]) and not (intent == "faq_original" and _has(both, GIFT)):  # a gift certificate isn't a product certificate
            p.intent = intent
            break
    else:
        if p.facts or p.goal:
            p.intent = "recommend"
        elif (_has(both, INTENTS["greet"]) or re.search(r"\b(?:hi|hey)\b", both)) and len(t) < 40:  # "hi" alone -- not "hisoblanadi"
            p.intent = "greet"
        elif _has(both, INTENTS["thanks"]) and len(t) < 40:
            p.intent = "thanks"
    if p.intent == "usage" and not p.concept:
        p.intent = "recommend" if p.goal else "usage"
    return p
