"""
Smart product search -- typo-tolerant, prefix-aware, language-agnostic.

Why not Postgres FTS + trigram alone (the previous engine): it matched
only the requester's own locale, only whole stemmed words ("crea" and
"aplied" found nothing), and "kreatin" / "креатин" / "creatine" were
three unrelated strings. A shopper types however they type -- partial,
misspelled, Latin or Cyrillic, Uzbek/Russian/English -- and still means
the same product.

How a query is matched, per word:

1. **normalize** -- lowercase, strip accents, transliterate Russian and
   Uzbek Cyrillic to Latin, drop Uzbek apostrophes (o', g'), split
   "250g" into "250 g". "креатин" -> "kreatin".
2. **phonetic key** -- fold letters that sound alike across the three
   languages' spellings: c/k/q -> k, y -> i, w -> v, h -> g ("hydrate" /
   "гидрат"), ph -> f, doubled letters -> one. "creatine", "kreatin",
   "креатин" all become "kreatin(e)".
3. **word match**, best of:
   exact key (1.0) > key prefix, "crea" -> "creatine" (0.9-1.0) >
   prefix within 1-2 typos, "kraet" -> "kreatin" (~0.8) > whole-word
   Damerau-Levenshtein similarity (~0.7-0.85) > consonant skeleton,
   "applayd" / "applied" both "pld" (0.65).
4. **product score** -- every query word must match something in the
   product's index (names in all three languages, brand, category,
   SKU/barcode); with 3+ words one unmatched word is tolerated. Ranked by
   match quality, a whole-phrase bonus, then popularity (units sold
   online + at the POS) and availability -- so "kreatin" recommends the
   best-selling creatines first.

5. **meaning, not just spelling** -- a product is also indexed under the
   shopper's vocabulary for what it *is* (CONCEPTS: whey/protein/oqsil/
   протеин/белок are one thing), what it is *for* (its training goals:
   "ozish", "похудение", "massa"...), its tags and flavours. Filler words
   ("uchun", "для", "for") are ignored, so "ozish uchun" means "ozish".

The index (all published products) is built once and cached; any
catalog write bumps its version (see `invalidate_index`, wired to
model signals in apps.py). Plain Python over an in-memory index: the
catalog is thousands of products, not millions, and this keeps the
matching rules explicit and testable.
"""
from __future__ import annotations

import logging
import math
from bisect import bisect_left
import re
import threading
import time
import unicodedata
from dataclasses import dataclass, field, replace
from functools import lru_cache

from django.core.cache import cache

# --------------------------------------------------------------------------
# Text normalization
# --------------------------------------------------------------------------

_CYRILLIC = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "j", "з": "z", "и": "i",
    "й": "i", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t",
    "у": "u", "ф": "f", "х": "h", "ц": "s", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "", "ы": "i", "ь": "",
    "э": "e", "ю": "yu", "я": "ya",
    # Uzbek Cyrillic
    "ў": "o", "қ": "k", "ғ": "g", "ҳ": "h",
}
_APOSTROPHES = "'`’‘ʻʼ"
_WORD_RE = re.compile(r"[a-z0-9]+")
_SPLIT_DIGIT_LETTER = re.compile(r"(?<=\d)(?=[a-z])|(?<=[a-z])(?=\d)")


@lru_cache(maxsize=65536)
def normalize(text: str) -> str:
    """Lowercase Latin-only text, words separated by single spaces. Cached: an index build normalizes the same brand,
    category and tag names for every product (28k calls, a few thousand distinct texts)."""
    text = (text or "").lower()
    text = "".join(_CYRILLIC.get(ch, ch) for ch in text)
    text = "".join(ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch))
    for mark in _APOSTROPHES:
        text = text.replace(mark, "")
    text = _SPLIT_DIGIT_LETTER.sub(" ", text)
    return " ".join(_WORD_RE.findall(text))


_PHONETIC_PAIRS = (("tech", "tek"), ("tion", "\x01n"), ("sion", "\x01n"), ("wh", "w"), ("sh", "\x01"), ("ch", "\x02"), ("ph", "f"), ("ck", "k"), ("kh", "g"), ("ts", "s"), ("x", "ks"))
_PHONETIC_LETTERS = str.maketrans({"c": "k", "q": "k", "y": "i", "w": "v", "h": "g", "j": "j"})
_REPEATS = re.compile(r"(.)\1+")


@lru_cache(maxsize=131072)
def phonetic(word: str) -> str:
    """Spelling-insensitive key for one normalized word (numbers pass through). Cached: an index build asks for ~250k
    keys of ~25k distinct words -- uncached that was 8 of the 9 s a rebuild took on prod (2026-11-20)."""
    if word.isdigit():
        return word
    w = word
    for src, dst in _PHONETIC_PAIRS:
        w = w.replace(src, dst)
    w = w.translate(_PHONETIC_LETTERS)
    w = w.replace("\x01", "sh").replace("\x02", "ch")
    return _REPEATS.sub(r"\1", w)


_VOWELS = re.compile(r"[aeiou]")
_VOWEL_SET = frozenset("aeiou")


@lru_cache(maxsize=65536)
def skeleton(key: str) -> str:
    """Consonants of a phonetic key -- survives vowel typos ("applayd" ~ "applied"). Cached: every query word is compared with every indexed word."""
    return _VOWELS.sub("", key)


def damerau(a: str, b: str, limit: int | None = None) -> int:
    """Optimal-string-alignment edit distance (insert/delete/substitute/adjacent swap)."""
    if a == b:
        return 0
    la, lb = len(a), len(b)
    if limit is not None and abs(la - lb) > limit:
        return limit + 1
    prev2: list[int] | None = None
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        ai = a[i - 1]
        cur = [i] + [0] * lb
        for j in range(1, lb + 1):
            bj = b[j - 1]
            best = prev[j - 1] if ai == bj else prev[j - 1] + 1
            if prev[j] + 1 < best:
                best = prev[j] + 1
            if cur[j - 1] + 1 < best:
                best = cur[j - 1] + 1
            if prev2 is not None and j > 1 and ai == b[j - 2] and a[i - 2] == bj and prev2[j - 2] + 1 < best:
                best = prev2[j - 2] + 1
            cur[j] = best
        # a row's minimum never decreases further down the table: once every cell is past the limit, so is the answer
        if limit is not None and min(cur) > limit:
            return limit + 1
        prev2, prev = prev, cur
    return prev[lb]


def _allowed_typos(length: int) -> int:
    return 0 if length < 4 else 1 if length < 7 else 2


@lru_cache(maxsize=131072)
def _prefix_distance(query_key: str, prefix: str, limit: int) -> int:
    """damerau() of a typed word against the start of an indexed word -- thousands of indexed words share each prefix, so it is computed once per distinct prefix."""
    return damerau(query_key, prefix, limit)


def _prefix_typo_score(query_key: str, word_key: str) -> float:
    """The typed word is the start of the indexed word, within 1-2 typos ("kraet" -> "kreatin")."""
    ql, wl = len(query_key), len(word_key)
    typos = _allowed_typos(ql)
    if not typos or wl < ql:
        return 0.0
    best = 0.0
    d = _prefix_distance(query_key, word_key[:ql], typos)
    if d <= typos:
        best = 0.82 - 0.08 * d
    if wl > ql:  # one inserted/deleted letter inside the typed prefix
        d = _prefix_distance(query_key, word_key[: ql + 1], typos)
        if d <= typos:
            best = max(best, 0.8 - 0.08 * d)
    return best


def _whole_word_score(query_key: str, word_key: str) -> float:
    """Whole-word Damerau-Levenshtein similarity ("creatne" -> "creatine")."""
    if len(query_key) < 4:
        return 0.0
    longest = max(len(query_key), len(word_key))
    # similarity >= 0.7 means at most 30% of the letters differ -- a tighter limit lets damerau() stop early on everything else
    similarity = 1 - damerau(query_key, word_key, int(longest * 0.3)) / longest
    return 0.85 * similarity if similarity >= 0.7 else 0.0


def _skeleton_score(query_key: str, word_key: str) -> float:
    """Same consonants, different vowels ("applayd" -> "applied")."""
    sq, sw = skeleton(query_key), skeleton(word_key)
    if len(sq) >= 3 and (sw == sq or sw.startswith(sq)) and abs(len(query_key) - len(word_key)) <= max(3, len(word_key) // 2):
        return 0.65
    return 0.0


def word_score(query_key: str, word_key: str) -> float:
    """How well one query word matches one indexed word, 0..1 (0 = no match)."""
    if not query_key or not word_key:
        return 0.0
    if query_key == word_key:
        return 1.0
    if query_key.isdigit() or word_key.isdigit():
        # numbers (weights, sizes) match exactly or as a prefix, never fuzzily
        return 0.85 if query_key.isdigit() and word_key.isdigit() and word_key.startswith(query_key) else 0.0
    if len(word_key) > len(query_key) >= 2 and word_key.startswith(query_key):
        return 0.88 + 0.12 * (len(query_key) / len(word_key))
    return max(_prefix_typo_score(query_key, word_key), _whole_word_score(query_key, word_key), _skeleton_score(query_key, word_key))


# --------------------------------------------------------------------------
# Index
# --------------------------------------------------------------------------

_CACHE_VERSION_KEY = "smart_search:index_version"
_CACHE_TTL = 60 * 30
_FIELD_WEIGHTS = {"name": 1.0, "brand": 0.97, "category": 0.9, "code": 1.0, "tag": 0.9, "concept": 0.86, "goal": 0.84}

# What shoppers call each kind of product, in Uzbek / Russian / English (any script -- normalize() handles it).
# A product whose own name/category/tags contain any word of a group is indexed under the whole group.
CONCEPTS: tuple[tuple[str, ...], ...] = (
    ("protein", "proteini", "whey", "vey", "izolyat", "isolate", "kazein", "casein", "oqsil", "протеин", "белок", "сывороточный", "изолят", "казеин"),
    # hair / skin / nails: the shopper names the body part, the label "Skin, Nails & Hair", "Biotin", "Hair Vitamins"
    ("soch", "sochlar", "teri", "tirnoq", "tirnoqlar", "hair", "skin", "nails", "nail", "biotin", "волосы", "волос", "кожа", "кожи", "ногти", "ногтей", "биотин"),
    # keto: MCT oil / ketone products; without them "keto" corrected itself to "K2" and ketchup
    ("keto", "ketogenic", "ketone", "ketones", "mct", "кето", "кетогенный"),
    ("kreatin", "creatine", "креатин"),
    ("gainer", "geyner", "гейнер", "углеводы", "carbs"),
    ("bcaa", "eaa", "amino", "aminokislota", "aminokislotalar", "аминокислоты", "глютамин", "glutamine", "glutamin"),
    ("vitamin", "vitaminlar", "multivitamin", "витамин", "витамины", "мультивитамины"),
    ("omega", "omega3", "baliq", "fish", "oil", "омега", "рыбий"),
    ("preworkout", "predtren", "предтрен", "предтреник", "предтренировочный", "pump", "pamp"),
    ("karnitin", "carnitine", "карнитин", "burner", "жиросжигатель", "yogyoqar", "termogenik", "thermogenic"),
    ("kollagen", "collagen", "коллаген", "bogim", "суставы", "joint"),
    ("magniy", "magnesium", "магний", "rux", "zinc", "цинк", "mineral", "minerallar", "минералы"),
    ("batonchik", "bar", "bars", "батончик", "батончики"),
    ("massa", "mass", "масса", "массы"),
    # who / what for -- the shopper names the person or the body part, the label names the nutrient or the audience
    ("kalsiy", "calcium", "кальций", "suyak", "suyaklar", "кости", "костей", "bone", "bones"),
    ("ayollar", "ayol", "women", "womens", "woman", "female", "женщин", "женский", "женские", "qizlar", "девушек", "девушки", "девушка", "девочек", "girls"),
    ("bolalar", "bola", "kids", "kid", "children", "child", "детей", "детские", "детский", "детям"),
    ("erkaklar", "erkak", "men", "mens", "male", "мужчин", "мужской", "мужские"),
    ("uyqu", "sleep", "melatonin", "мелатонин", "сон"),
    ("shaker", "sheyker", "shakerlar", "шейкер", "шейкеры"),
    # chewable forms: the label says "Gummies" / "Chews", the shopper "marmelad" / "жевательные"
    ("marmelad", "marmeladlar", "gummies", "gummy", "chews", "chewables", "chewable", "chaynaladigan", "мармелад", "мармеладки", "жевательные"),
    # without stimulants: "Stim Free" / "stimulyatorsiz" on the label, "kofeinsiz" / "без кофеина" in the query
    ("stimulyatorsiz", "stimfree", "nonstim", "kofeinsiz", "decaf", "безкофеина", "безстимуляторов"),
    ("vegan", "plant", "vegetarian", "веган", "веганский", "растительный"),
)

# Training goals (goals.py codes) -> how people ask for them.
GOAL_TERMS: dict[str, tuple[str, ...]] = {
    "muscle": ("mushak", "mushaklar", "massa", "muscle", "mass", "bulk", "мышцы", "мышечная", "масса", "набор", "рост"),
    "weight_loss": ("ozish", "ozdirish", "ozg'in", "vazn", "yog'", "yoqish", "weight", "loss", "fat", "slim", "похудение", "похудеть", "сжигание", "жира", "сушка"),
    "endurance": ("chidamlilik", "energiya", "kuch", "endurance", "energy", "stamina", "выносливость", "энергия", "сила"),
    "health": ("salomatlik", "sog'liq", "immunitet", "health", "immunity", "wellness", "здоровье", "иммунитет"),
}

# Shorthand shoppers type for brands and lines -> the words on the label (every alias word is replaced by its expansion).
ALIASES: dict[str, str] = {
    "on": "optimum nutrition", "optimum": "optimum", "gsw": "gold standard whey", "gs": "gold standard",
    "r1": "rule 1", "one": "1", "bir": "1", "iso": "iso", "smass": "serious mass", "bcaa": "bcaa",
    "predtrenik": "predtren", "pretren": "predtren", "предтрен": "predtren", "предтреник": "predtren",
    # Cyrillic spellings whose letter-by-letter transliteration misses the Latin name ("бцаа" -> "bsaa")
    "bsaa": "bcaa", "bsa": "bcaa", "btsaa": "bcaa", "vsaa": "bcaa", "eaa": "eaa", "eaa9": "eaa",
    # common misspellings of the commonest word (a typo match found "B-Stress" before any protein)
    "protien": "protein", "protin": "protein", "proteyn": "protein", "proteen": "protein", "protei": "protein",
    # "спортивное питание" / "спортпит" = the whole shelf: the best-selling proteins, not a word match on "sport"
    "sportpit": "protein", "sportivnoe": "protein", "pitanie": "protein", "pitaniya": "protein",
    # LifeSport is the chain whose branches sell our catalogue -- its name means the shelf, not "Liver Support"
    "lifesport": "protein",
    "stimsiz": "stimulyatorsiz", "kofeinsiz": "stimulyatorsiz",
    # BCAA said letter by letter ("би-си-эй-эй" -> "bisiaa") -- no typo distance reaches "bcaa" from these
    "bisiaa": "bcaa", "bisiey": "bcaa", "bisiei": "bcaa", "bisieyey": "bcaa", "bisieiei": "bcaa", "bisia": "bcaa", "bitsaa": "bcaa",
    # lactose-free = an isolate (the advisor's answer too): "laktozasiz" had corrected itself to "LactoBif ... asiz"
    "laktozasiz": "izolyat", "laktozsiz": "izolyat", "lactosefree": "izolyat", "bezlaktoznii": "izolyat", "bezlaktozny": "izolyat",
}

# Words that carry no product meaning in a query ("ozish uchun", "протеин для массы", "protein for women" keeps "women").
STOPWORDS = frozenset({
    "uchun", "va", "bilan", "eng", "yaxshi", "ham", "для", "и", "с", "лучший", "for", "and", "with", "the", "best", "of", "a",
    # question words a shopper (or the AI advisor) wraps around the product words: "massa olish uchun nima ichay",
    # "какой протеин лучше" -- never a product's name, and each one was a fuzzy scan of the whole vocabulary
    "nima", "qaysi", "qanday", "qancha", "bormi", "kerak", "menga", "tavsiya", "qilasiz", "maslahat", "ichay", "ichsam", "olsam",
    "что", "какой", "какая", "какие", "лучше", "нужно", "есть", "посоветуйте", "мне", "сколько",
    "what", "which", "need", "recommend", "me", "is", "there",
    # where / buy / price words of a search-engine style query ("kreatin toshkent", "купить протеин ташкент",
    # "omega 3 цена"): no label says them, and as fuzzy words they let hundreds of unrelated products through
    "toshkent", "toshkentda", "tashkent", "ташкент", "ташкенте", "uzbekistan", "o'zbekiston", "ozbekiston", "узбекистан",
    "узбекистане", "narxi", "narx", "narxlari", "narxlar", "цена", "цены", "price", "prices", "купить", "куплю", "sotib",
    "olish", "buy", "магазин", "magazin", "do'kon", "dokon", "do'koni", "shop", "store", "onlayn", "online", "internet",
    "интернет", "доставка", "dostavka", "yetkazib", "berish", "delivery", "uz",
})

# Two words that together name the whole shelf, as "sportpit" does ("sport pit", "sport ozuqasi", "sports nutrition",
# "life sport"): as separate words "sport" found Olimp "Sport Edition" vitamins and "pit" an MCT oil.
SHELF_PAIRS = frozenset({
    ("sport", "pit"), ("sport", "pitanie"), ("sport", "pitaniya"), ("sport", "ozuqa"), ("sport", "ozuqasi"),
    ("sport", "ozuqalari"), ("sport", "ozuqalar"), ("sport", "oziqa"), ("sport", "nutrition"), ("sports", "nutrition"),
    ("life", "sport"),
})
# Other two-word phrases that mean one thing: "stim free" / "без кофеина" = stimulant-free, "o'simlik proteini" = a plant
# protein (alone, "o'simlik" names the herbal extracts shelf).
PAIR_ALIASES: dict[tuple[str, str], str] = {
    ("stim", "free"): "stimulyatorsiz", ("caffeine", "free"): "stimulyatorsiz", ("non", "stim"): "stimulyatorsiz",
    ("bez", "kofeina"): "stimulyatorsiz", ("bez", "stimulyatorov"): "stimulyatorsiz",
    ("osimlik", "proteini"): "vegan protein", ("osimlik", "protein"): "vegan protein", ("osimlik", "oqsili"): "vegan protein",
    ("rastitelnii", "protein"): "vegan protein", ("rastitelnii", "belok"): "vegan protein", ("plant", "protein"): "plant protein",
    ("lactose", "free"): "izolyat", ("laktoza", "free"): "izolyat", ("bez", "laktozi"): "izolyat", ("bez", "laktozy"): "izolyat",
}
# Words that mean "sports nutrition in general": the query's other words ("sportpit kreatin") say which kind.
SHELF_WORDS = frozenset({"sportpit", "sportivnoe", "pitanie", "pitaniya", "lifesport"})
MATCH_THRESHOLD = 0.6
TAIL_SHARE = 0.7  # with an exact match on the page, results under 70 % of its relevance are noise, not alternatives


@dataclass
class IndexedProduct:
    id: str
    # (phonetic key, field) pairs; a word may appear under several fields
    words: list[tuple[str, str]] = field(default_factory=list)
    phrases: list[str] = field(default_factory=list)  # normalized full names, for the whole-phrase bonus
    display_words: dict[str, str] = field(default_factory=dict)  # phonetic key -> a readable normalized word
    popularity: int = 0
    in_stock: bool = False
    # the product's category and its ancestors, leaf first: (category id, word keys of its name per locale) --
    # what the shopper's query says the product *is* ("protein" names the Proteinlar shelf, not every protein bar)
    category_path: tuple = ()


def _fresh_version() -> int:
    # Never restarts at a small number: if the cache is flushed/restarted, a process's in-memory copy of an old
    # "v1" must not match the new "v1" (see _LOCAL) -- a millisecond timestamp is new every time.
    return int(time.time() * 1000)


def invalidate_index(**_kwargs) -> None:
    """Signal receiver: any catalog write makes the next search rebuild the index."""
    try:
        cache.incr(_CACHE_VERSION_KEY)
    except ValueError:
        cache.set(_CACHE_VERSION_KEY, _fresh_version(), None)


def _index_cache_key() -> str:
    version = cache.get(_CACHE_VERSION_KEY)
    if version is None:
        version = _fresh_version()
        if not cache.add(_CACHE_VERSION_KEY, version, None):  # another process set it first -- use theirs
            version = cache.get(_CACHE_VERSION_KEY) or version
    return f"smart_search:index:{_SCHEMA}:v{version}"


_SCHEMA = "s4"  # bump when IndexedProduct changes shape or CONCEPTS change (s4: hair/skin, keto): a pickled older index must not be served
_LOCAL: dict = {}  # this process's copy of the current index version -- unpickling thousands of entries per search is the slow part
_LAST_KEY = "smart_search:index:last"  # the newest index ever built, any version: what a process serves while a rebuild runs
_BUILD_LOCK = "smart_search:building:"
_log = logging.getLogger(__name__)


def _background_rebuild() -> bool:
    """Production: a catalog write never makes a shopper wait for the rebuild -- searches answer from the previous
    index (seconds old) while ONE process builds the new one. Off in tests/dev, which search right after a write."""
    from django.conf import settings

    return bool(getattr(settings, "SMART_SEARCH_BACKGROUND_REBUILD", False))


def _store(key: str, index: list[IndexedProduct]) -> None:
    cache.set(key, index, _CACHE_TTL)
    cache.set(_LAST_KEY, index, None)


def _spawn(fn) -> None:
    threading.Thread(target=fn, name="smart-search-rebuild", daemon=True).start()


def _rebuild_in_background(key: str) -> None:
    if not cache.add(_BUILD_LOCK + key, 1, 120):  # another process is already building this version
        return

    def run():
        from django.db import close_old_connections, connection

        try:
            close_old_connections()
            _store(key, build_index())
        except Exception:  # noqa: BLE001 -- the lock expires and the next search tries again
            _log.exception("smart search index rebuild failed")
        finally:
            connection.close()

    _spawn(run)


def get_index() -> list[IndexedProduct]:
    key = _index_cache_key()
    if _LOCAL.get("key") == key:
        return _LOCAL["index"]
    index = cache.get(key)
    if index is None:
        if _background_rebuild():
            stale = _LOCAL.get("index")
            if stale is None:
                stale = cache.get(_LAST_KEY)
                if stale is not None:
                    _LOCAL.clear()
                    _LOCAL.update(key=None, index=stale)  # keep it in memory; key=None: the current version is still due
            if stale is not None:
                _rebuild_in_background(key)
                return stale
        index = build_index()
        _store(key, index)
    _LOCAL.clear()
    _LOCAL.update(key=key, index=index)
    return index


def warm() -> None:
    """Web processes at start-up (config/asgi.py): load the index and its inverted view in the background, so the first
    search after a deploy doesn't pay for them."""

    def run():
        from django.db import close_old_connections, connection

        try:
            close_old_connections()
            _prepared(get_index())
        except Exception:  # noqa: BLE001 -- warming is best-effort; a search builds what is missing
            _log.exception("smart search warm-up failed")
        finally:
            connection.close()

    threading.Thread(target=run, name="smart-search-warm", daemon=True).start()


@dataclass
class _Prepared:
    """An inverted view of one index: each distinct word -> the (entry position, field) pairs it appears under."""

    postings: dict[str, list[tuple[int, str]]]
    token_scores: dict[str, dict[str, float]] = field(default_factory=dict)  # memo: query word -> {matching word: raw score}
    letters: dict[str, frozenset] = field(default_factory=dict)  # indexed word -> its set of letters (pre-filter)
    lookup: _Lookup | None = None  # sorted / bucketed views of the vocabulary for _candidates()


class _Lookup:
    """The vocabulary arranged so a query word's possible matches are found without scoring all ~24k words."""

    def __init__(self, words) -> None:
        self.sorted_words = sorted(words)
        self.sorted_skeletons = sorted((skeleton(w), w) for w in words)
        self.by_length: dict[int, list[str]] = {}
        for w in words:
            self.by_length.setdefault(len(w), []).append(w)
        self._prefixes: dict[int, dict[str, list[str]]] = {}

    def starting_with(self, prefix: str):
        i = bisect_left(self.sorted_words, prefix)
        while i < len(self.sorted_words) and self.sorted_words[i].startswith(prefix):
            yield self.sorted_words[i]
            i += 1

    def skeleton_starting_with(self, prefix: str):
        i = bisect_left(self.sorted_skeletons, (prefix,))
        while i < len(self.sorted_skeletons) and self.sorted_skeletons[i][0].startswith(prefix):
            yield self.sorted_skeletons[i][1]
            i += 1

    def prefixes(self, length: int) -> dict[str, list[str]]:
        """Distinct first-`length`-letter prefixes -> the words (at least that long) that start with them."""
        table = self._prefixes.get(length)
        if table is None:
            table = {}
            for w in self.sorted_words:
                if len(w) >= length:
                    table.setdefault(w[:length], []).append(w)
            self._prefixes[length] = table
        return table


_PREPARED: dict = {}


def _prepared(index: list[IndexedProduct]) -> _Prepared:
    if _PREPARED.get("index") is not index:
        postings: dict[str, list[tuple[int, str]]] = {}
        for i, entry in enumerate(index):
            for wk, field_name in entry.words:
                postings.setdefault(wk, []).append((i, field_name))
        _PREPARED.clear()
        _PREPARED.update(index=index, prepared=_Prepared(postings))
    return _PREPARED["prepared"]


def _scores_for(prepared: _Prepared, token_key: str) -> dict[str, float]:
    """Every indexed word the query word matches, scored once per distinct word (not once per product)."""
    scores = prepared.token_scores.get(token_key)
    if scores is None:
        # shared across the web workers: a new query word costs a full fuzzy scan of the vocabulary (~0.3 s at 23k words)
        # (only for the shared index of the current version -- an index passed in by a caller has its own words)
        # (never for a stale copy served during a rebuild: key=None, its words belong to no version's memo)
        shared = bool(_LOCAL.get("key")) and _LOCAL.get("index") is not None and _PREPARED.get("index") is _LOCAL.get("index")
        shared_key = f"{_LOCAL['key']}:ts:{token_key}" if shared else None
        try:
            scores = cache.get(shared_key) if shared_key else None
        except Exception:  # noqa: BLE001 -- the shared memo is an optimisation, never a failure
            scores = None
        if scores is not None:
            prepared.token_scores[token_key] = scores
            return scores
        scores = {}
        if not prepared.letters:
            prepared.letters = {wk: frozenset(wk) for wk in prepared.postings}
        query_letters = frozenset(token_key)
        lq = len(token_key)
        typos = _allowed_typos(lq)
        candidates = _candidates(prepared, token_key)
        pool = prepared.letters.items() if candidates is None else ((wk, prepared.letters[wk]) for wk in candidates)
        for wk, letters in pool:
            missing = query_letters - letters
            # Cheap exact pre-filter: each of the query's letters absent from the word costs at least one edit, so a word
            # missing more than any rule tolerates -- and missing a consonant, which the skeleton/stem rules need -- cannot match.
            if missing and len(missing) > max(typos, int(max(lq, len(wk)) * 0.3)) and not missing <= _VOWEL_SET:
                continue
            s = word_score(token_key, wk)
            if s > 0 or _same_stem(token_key, wk):
                scores[wk] = s
        if len(prepared.token_scores) > 2000:
            prepared.token_scores.clear()
        prepared.token_scores[token_key] = scores
        if shared_key:
            try:
                cache.set(shared_key, scores, _CACHE_TTL)
            except Exception:  # noqa: BLE001
                pass
    return scores


try:  # C implementation of the same optimal-string-alignment distance damerau() computes
    from rapidfuzz import process as _rf_process
    from rapidfuzz.distance import OSA as _OSA
except ImportError:  # pragma: no cover -- without it _scores_for scans the whole vocabulary, as before
    _rf_process = _OSA = None


def _candidates(prepared: _Prepared, q: str) -> set[str] | None:
    """
    Every indexed word that word_score() could score above 0, or _same_stem() accept, for the query word `q` -- a
    superset built from the necessary condition of each scoring rule, so the scores themselves stay exactly the same
    (word_score() still decides). A new query word used to be scored against all ~24k words (0.2-1.2 s on prod,
    2026-11-20); this finds the few hundred candidates in milliseconds. None: no rapidfuzz, scan everything.
    """
    if _OSA is None or not q:
        return None
    lookup = prepared.lookup
    if lookup is None:
        lookup = prepared.lookup = _Lookup(prepared.postings.keys())
    lq = len(q)
    found: set[str] = set(lookup.starting_with(q))  # equal, prefix, digit prefix
    stem = _ENDING.sub("", q)
    if len(stem) >= 3:
        found.update(lookup.starting_with(stem))  # same stem: the word is the stem plus vowels
    sq = skeleton(q)
    if len(sq) >= 3:
        found.update(lookup.skeleton_starting_with(sq))  # same consonants
    if q.isdigit() or lq < 4:
        return found  # the typo rules below need a non-numeric word of 4+ letters
    typos = _allowed_typos(lq)
    for length in (lq, lq + 1):  # typed prefix within `typos` edits of the word's first lq / lq+1 letters
        table = lookup.prefixes(length)
        for prefix, _score, _i in _rf_process.extract(q, list(table), scorer=_OSA.distance, score_cutoff=typos, limit=None):
            found.update(table[prefix])
    for wl, words in lookup.by_length.items():  # whole word within 30% edits
        limit = int(max(lq, wl) * 0.3)
        if abs(wl - lq) > limit:
            continue
        found.update(w for w, _score, _i in _rf_process.extract(q, words, scorer=_OSA.distance, score_cutoff=limit, limit=None))
    return found


def _units_sold_by_product() -> dict[str, int]:
    """Real sales volume -- confirmed online orders plus completed POS sales."""
    from django.db.models import Sum

    from apps.products.infrastructure import models as orm

    sold: dict[str, int] = {}
    try:
        from apps.ordering.infrastructure.models import OrderLineItemModel

        rows = (
            OrderLineItemModel.objects.filter(order__status__in=["confirmed", "processing", "shipped", "delivered", "completed"])
            .values("product_variant_id")
            .annotate(total=Sum("quantity"))
        )
        variant_to_product = dict(orm.ProductVariant.objects.filter(id__in=[r["product_variant_id"] for r in rows]).values_list("id", "product_id"))
        for r in rows:
            product_id = variant_to_product.get(r["product_variant_id"])
            if product_id:
                sold[str(product_id)] = sold.get(str(product_id), 0) + (r["total"] or 0)
    except Exception:  # noqa: BLE001 -- popularity is a ranking hint; search must work without it
        pass
    try:
        from apps.pos.infrastructure.models import SaleLineItemModel

        for r in SaleLineItemModel.objects.filter(sale__status="completed").values("product_id").annotate(total=Sum("quantity")):
            sold[str(r["product_id"])] = sold.get(str(r["product_id"]), 0) + (r["total"] or 0)
    except Exception:  # noqa: BLE001
        pass
    return sold


def _in_stock_products(product_ids: list) -> set[str]:
    from apps.products.infrastructure import models as orm
    from apps.stores.infrastructure.availability import sellable

    product_by_variant = dict(orm.ProductVariant.objects.filter(product_id__in=product_ids).values_list("id", "product_id"))
    return {str(product_by_variant[v]) for v, units in sellable(list(product_by_variant)).items() if units > 0}


def build_index() -> list[IndexedProduct]:
    from apps.products.domain.enums import ProductStatus
    from apps.products.infrastructure import models as orm

    products = list(
        orm.Product.objects.filter(status=ProductStatus.PUBLISHED.value)
        .select_related("brand", "category")
        .prefetch_related("translations", "variants", "brand__translations", "category__translations", "tag_links__tag__translations", "flavours__translations")
    )
    sold = _units_sold_by_product()
    stocked = _in_stock_products([p.id for p in products])
    paths = _category_paths()

    return [_index_entry(p, sold.get(str(p.id), 0), str(p.id) in stocked, paths.get(str(p.category_id))) for p in products]


def _category_paths() -> dict[str, tuple]:
    """category id -> ((id, word keys per locale), ...) from the category up to its root."""
    from apps.products.infrastructure import models as orm

    nodes = {}
    for c in orm.Category.objects.prefetch_related("translations"):
        nodes[str(c.id)] = (str(c.parent_id) if c.parent_id else None, tuple(_name_keys(t.name) for t in c.translations.all() if t.name))
    out = {}
    for cid in nodes:
        path, seen, cur = [], set(), cid
        while cur and cur in nodes and cur not in seen:
            seen.add(cur)
            path.append((cur, nodes[cur][1]))
            cur = nodes[cur][0]
        out[cid] = tuple(path)
    return out


def _name_keys(name: str) -> tuple[str, ...]:
    return tuple(k for k in (phonetic(w) for w in normalize(name).split()) if k not in _STOP_KEYS)


def _searchable_texts(product):
    """(text, field) pairs: name and slug in every locale, brand and category names in every locale, SKUs and barcodes."""
    for t in product.translations.all():
        yield t.name, "name"
        yield t.slug.replace("-", " "), "name"
    brand_translations = product.brand.translations.all() if product.brand_id else []
    category_translations = product.category.translations.all() if product.category_id else []
    yield from ((t.name, "brand") for t in brand_translations)
    yield from ((t.name, "category") for t in category_translations)
    for v in product.variants.all():
        yield from ((code, "code") for code in (v.sku, v.barcode) if code)
    for link in product.tag_links.all():
        yield from ((t.name, "tag") for t in link.tag.translations.all())
    for flavour in product.flavours.all():
        yield from ((t.name, "tag") for t in flavour.translations.all())


def _index_entry(product, popularity: int, in_stock: bool, category_path: tuple | None = None) -> IndexedProduct:
    """Every searchable word of one product, each kept under its highest-weight field."""
    entry = IndexedProduct(id=str(product.id), popularity=popularity, in_stock=in_stock)
    if category_path is None and product.category_id:  # no tree at hand (tests): the product's own category alone
        category_path = ((str(product.category_id), tuple(_name_keys(t.name) for t in product.category.translations.all() if t.name)),)
    entry.category_path = tuple(category_path or ())
    entry.phrases = [normalize(t.name) for t in product.translations.all() if t.name]
    best_field: dict[str, str] = {}
    for text, field_name in _searchable_texts(product):
        words = normalize(text).split()
        keys = [phonetic(word) for word in words]
        for key, word in zip(keys, words, strict=False):
            entry.display_words.setdefault(key, word)
        if field_name == "code":
            keys.append(normalize(text).replace(" ", ""))  # the whole code, typed with or without its punctuation
        else:
            # neighbours written as one word -- "goldstandard", "preworkout", "seriousmass", "iso100"
            for n in (2, 3):
                for start in range(len(words) - n + 1):
                    joined = "".join(words[start : start + n])
                    if len(joined) >= 5:
                        keys.append(phonetic(joined))
                        entry.display_words.setdefault(phonetic(joined), " ".join(words[start : start + n]))
        for key in keys:
            if key not in best_field or _FIELD_WEIGHTS[field_name] > _FIELD_WEIGHTS[best_field[key]]:
                best_field[key] = field_name

    def add(keys, field_name):
        for key in keys:
            if key not in best_field:
                best_field[key] = field_name  # no display word: a vocabulary match is never offered as a "did you mean"

    for group in {g for k in list(best_field) if (g := _concept_of(k)) is not None}:
        add(_CONCEPT_KEYS[group], "concept")
    for goal in product.goals or []:
        add(_GOAL_KEYS.get(goal, ()), "goal")
    entry.words = list(best_field.items())
    return entry


def _keys(phrases) -> tuple[str, ...]:
    return tuple(dict.fromkeys(phonetic(w) for phrase in phrases for w in normalize(phrase).split()))


_CONCEPT_KEYS = [_keys(group) for group in CONCEPTS]
_CONCEPT_OF = {key: i for i, keys in enumerate(_CONCEPT_KEYS) for key in keys}
_CONCEPT_STEMS = sorted(((key, i) for key, i in _CONCEPT_OF.items() if len(key) >= 5 and not key.isdigit()), key=lambda kv: -len(kv[0]))


# Uzbek / Russian endings a group word takes on a label or a category ("proteinlar", "batonchigi", "vitaminlari",
# "протеина") -- not English "-s": "Fat Burners" must not join the carnitine group through "burner".
_INFLECTIONS = frozenset({"lar", "lari", "larni", "larga", "larda", "i", "si", "gi", "ni", "ga", "da", "dan", "ning", "a", "ov", "ami", "e", "u", "om"})


def _concept_of(key: str) -> int | None:
    """The concept group a product word belongs to -- as written, or a group word with an Uzbek/Russian ending
    (k -> g before a vowel as Uzbek writes it: "batonchik" -> "batonchigi")."""
    group = _CONCEPT_OF.get(key)
    if group is not None or len(key) < 6:
        return group
    for stem, i in _CONCEPT_STEMS:
        if key.startswith(stem) and key[len(stem):] in _INFLECTIONS:
            return i
        if stem.endswith("k") and key.startswith(stem[:-1] + "g") and key[len(stem):] in _INFLECTIONS:
            return i
    return None
_GOAL_KEYS = {goal: _keys(terms) for goal, terms in GOAL_TERMS.items()}
# women / kids / men: who the product is for -- orders results, never narrows them to nothing useful
_QUALIFIER_GROUPS = frozenset(_CONCEPT_OF[phonetic(normalize(w))] for w in ("stimulyatorsiz", "vegan", "marmelad"))
_AUDIENCE_GROUPS = frozenset(_CONCEPT_OF[phonetic(normalize(w))] for w in ("ayollar", "bolalar", "erkaklar"))
_VOCAB_FIELDS = frozenset({"concept", "goal"})
_ENDING = re.compile(r"[aeiou]+$")


def _same_stem(a: str, b: str) -> bool:
    """Same word up to a final-vowel ending -- Russian/Uzbek inflection: "massi"/"massu" ~ "massa", "vitamini" ~ "vitamin"."""
    stem_a, stem_b = _ENDING.sub("", a), _ENDING.sub("", b)
    return len(stem_a) >= 3 and stem_a == stem_b
_STOP_KEYS = frozenset(phonetic(normalize(w)) for w in STOPWORDS if normalize(w))


# --------------------------------------------------------------------------
# Search
# --------------------------------------------------------------------------


@dataclass
class SearchOutcome:
    product_ids: list[str]
    suggestion: str | None
    relevance: dict[str, float] = field(default_factory=dict)  # product id -> match quality (no popularity in it)
    # the category the query names ("protein" -> Proteinlar, "shaker" -> Shakerlar) and the products on that shelf:
    # with "arzon protein" the cheapest *proteins* come first, not a shaker whose description says "protein"
    kind_category: str | None = None
    kind_ids: frozenset = frozenset()


def search(query: str, index: list[IndexedProduct] | None = None) -> SearchOutcome:
    """Ranked product ids for `query`, plus a "did you mean" suggestion when the query only matched fuzzily."""
    normalized = normalize(query)
    tokens = normalized.split()
    # words as typed: "d3", "b12", "5lb" are one word each although normalize() splits them ("d 3") -- the one-missed-word
    # allowance is counted on these, otherwise "vitamin d3" (3 tokens) let any vitamin with a "3" or any "D" product through
    typed_words = len([w for w in (query or "").split() if normalize(w) and phonetic(normalize(w).split()[0]) not in _STOP_KEYS]) or 1
    meaningful = [t for t in tokens if phonetic(t) not in _STOP_KEYS]
    if meaningful and len(meaningful) < len(tokens):
        tokens = meaningful
        normalized = " ".join(tokens)
    if not tokens:
        return SearchOutcome([], None)
    shelf = _shelf_tokens(tokens)
    if shelf != tokens:
        tokens, normalized = shelf, " ".join(shelf)
        typed_words = min(typed_words, len(shelf))
    index = get_index() if index is None else index
    prepared = _prepared(index)
    joined_code = normalized.replace(" ", "")
    tokens = _expand_aliases(tokens)
    tokens = [_strip_suffix(prepared, t) for t in tokens]
    tokens = [part for t in tokens for part in _split_compound(prepared, t)]
    token_keys = [phonetic(t) for t in tokens]
    normalized = " ".join(tokens)

    audience = [i for i, tk in enumerate(token_keys) if _CONCEPT_OF.get(tk) in _AUDIENCE_GROUPS]
    if audience and len(audience) < len(tokens):
        return _search_for_audience(index, prepared, tokens, token_keys, audience, joined_code, typed_words)
    outcome = _rank(index, prepared, tokens, token_keys, normalized, joined_code, relaxed=False, typed_words=typed_words)
    if not outcome.product_ids and len(tokens) > 1:
        # nothing matched every word: the nearest products (most words matched) beat an empty page
        outcome = _rank(index, prepared, tokens, token_keys, normalized, joined_code, relaxed=True, typed_words=typed_words)
    return outcome


def _search_for_audience(index, prepared, tokens, token_keys, audience, joined_code, typed_words) -> SearchOutcome:
    """"protein for women" / "протеин для девушек": when the catalogue has that kind for that audience, those products;
    when it has none (no women's protein), requiring both words listed two women's multivitamins (Myprotein's brand name
    says "protein") -- then the whole shelf is listed, any product naming the audience first."""
    rest_tokens = [t for i, t in enumerate(tokens) if i not in audience]
    rest_keys = [k for i, k in enumerate(token_keys) if i not in audience]
    rest_norm = " ".join(rest_tokens)
    words = max(1, typed_words - len(audience))
    rest = _rank(index, prepared, rest_tokens, rest_keys, rest_norm, rest_norm.replace(" ", ""), relaxed=False, typed_words=words)
    if not rest.product_ids and len(rest_tokens) > 1:
        rest = _rank(index, prepared, rest_tokens, rest_keys, rest_norm, rest_norm.replace(" ", ""), relaxed=True, typed_words=words)
    if not rest.product_ids:
        normalized = " ".join(tokens)
        return _rank(index, prepared, tokens, token_keys, normalized, joined_code, relaxed=len(tokens) > 1, typed_words=typed_words)
    full = _rank(index, prepared, tokens, token_keys, " ".join(tokens), joined_code, relaxed=False, typed_words=typed_words)
    # a product "is" the kind when it is a close match for the kind words alone (Myprotein's women's multivitamin is not
    # a protein: "protein" only matches its brand)
    top = max(rest.relevance.values(), default=0.0)
    strong = {i for i, r in rest.relevance.items() if r >= top * AUDIENCE_KIND_SHARE}
    matched = [i for i in full.product_ids if i in strong]
    # the catalogue has the kind for that audience ("ayollar uchun vitamin" -> women's multivitamins): those, as before
    if full.product_ids and len(matched) >= min(2, len(full.product_ids)):
        return full
    first = set(matched)
    ordered = [i for i in rest.product_ids if i in first] + [i for i in rest.product_ids if i not in first]
    return replace(rest, product_ids=ordered)


def _shelf_tokens(tokens: list[str]) -> list[str]:
    """"sport pit" -> "sportpit"; and "sportpit kreatin" -> "kreatin" (the general word only matters on its own)."""
    out: list[str] = []
    i = 0
    while i < len(tokens):
        pair = (tokens[i], tokens[i + 1]) if i + 1 < len(tokens) else None
        if pair in SHELF_PAIRS:
            out.append("sportpit")
            i += 2
            continue
        if pair in PAIR_ALIASES:
            out.extend(PAIR_ALIASES[pair].split())
            i += 2
            continue
        out.append(tokens[i])
        i += 1
    rest = [t for t in out if t not in SHELF_WORDS]
    return rest or out


def _expand_aliases(tokens: list[str]) -> list[str]:
    if len(tokens) == 1 and tokens[0] in ("on", "one", "bir"):
        return ["optimum", "nutrition"] if tokens[0] == "on" else tokens
    out: list[str] = []
    for t in tokens:
        for part in (ALIASES[t].split() if t in ALIASES else [t]):
            if t not in ALIASES or part not in out:  # "sportivnoe pitanie" -> one "protein"; "2 1 1" keeps its numbers
                out.append(part)
    return out


def _best_word_score(prepared: _Prepared, token: str) -> float:
    scores = _scores_for(prepared, phonetic(token))
    return max(scores.values(), default=0.0)


def _strip_suffix(prepared: _Prepared, token: str) -> str:
    """Uzbek "-li" (with / flavoured): "bananli" -> "banan" when only the bare word is in the catalogue ("banan ta'mi").
    A word the catalogue has as typed ("shokoladli") is kept."""
    if len(token) < 6 or not token.endswith("li") or _best_word_score(prepared, token) >= 0.86:
        return token
    bare = token[:-2]
    return bare if _best_word_score(prepared, bare) >= 0.86 else token


def _split_compound(prepared: _Prepared, token: str) -> list[str]:
    """A word that matches nothing as typed but is two indexed words run together ("goldstandartwhey" -> "goldstandart whey")."""
    # >= 0.72: one typo away from a real word ("ostrovid" -> OstroVit) -- a correction, not two words ("ostro" + "vid")
    if len(token) < 7 or token.isdigit() or _best_word_score(prepared, token) >= 0.72:
        return [token]
    best: tuple[float, list[str]] | None = None
    for cut in range(3, len(token) - 2):
        left, right = token[:cut], token[cut:]
        ls = _best_word_score(prepared, left)
        if ls < 0.7:
            continue
        rs = _best_word_score(prepared, right)
        parts = [left, right]
        if rs < 0.7 and len(right) >= 7:
            sub = _split_compound(prepared, right)
            if len(sub) > 1:
                rs, parts = min(_best_word_score(prepared, p) for p in sub), [left, *sub]
        if rs >= 0.7 and (best is None or ls + rs > best[0]):
            best = (ls + rs, parts)
    return best[1] if best else [token]


CORRECTION_SPREAD = 0.04
QUALIFIED_TAIL_SHARE = 0.6
AUDIENCE_KIND_SHARE = 0.85


_WITHOUT, _WITH = "siz", ("li", "lik", "liq", "lig")


def _drop_opposites(token_key: str, scores: dict[str, float]) -> dict[str, float]:
    """Uzbek "-siz" (without) and "-li" (with) are opposites, though one edit apart: "stimulyatorsiz" must not find
    "stimulyatorli" pre-workouts, nor "shakarli" a "shakarsiz" product."""
    if token_key.endswith(_WITHOUT) and len(token_key) > 5:
        # "-siz" keeps only its own "-siz" words: any other form of the stem ("stimulyatorli", Russian "со стимуляторами")
        # names the product that has it
        stem = token_key[: -len(_WITHOUT)]
        return {wk: sc for wk, sc in scores.items() if not (wk.startswith(stem) and not wk[len(stem):].startswith(_WITHOUT))}
    end = next((e for e in _WITH if token_key.endswith(e)), None)
    if end and len(token_key) > 4 + len(end):
        stem = token_key[: -len(end)]
        return {wk: sc for wk, sc in scores.items() if not (wk.startswith(stem) and wk[len(stem):].startswith(_WITHOUT))}
    return scores


def _correction_family(scores: dict[str, float]) -> dict[str, float]:
    """A mistyped word ("ostrovid", "muscletec", "nutrtion") matches nothing exactly: keep only its best correction (and
    the joined forms that score the same), not every word that is merely similar -- those let "Solgar B12" or a ketchup
    through. A word with an exact, prefix or inflected match keeps all its matches."""
    top = max(scores.values(), default=0.0)
    if top >= 0.86 or top == 0.0:
        return scores
    best = [wk for wk, s in scores.items() if s == top]
    # the same word in another spelling stays: same consonants ("kreatin" / "kreatine") or the same concept group
    skeletons = {skeleton(wk) for wk in best}
    groups = {g for wk in best if (g := _concept_of(wk)) is not None}
    return {
        wk: s
        for wk, s in scores.items()
        if s >= top - CORRECTION_SPREAD or s == 0.0 or skeleton(wk) in skeletons or (groups and _concept_of(wk) in groups)
    }


def _rank(index, prepared, tokens, token_keys, normalized, joined_code, relaxed: bool, typed_words: int | None = None) -> SearchOutcome:
    # Per query word: entry position -> its best (word, weighted score), built from the postings of the words it matches.
    best_by_token: list[dict[int, tuple[str, float]]] = []
    for tk in token_keys:
        best: dict[int, tuple[str, float]] = {}
        for wk, raw in _correction_family(_drop_opposites(tk, _scores_for(prepared, tk))).items():
            for i, field_name in prepared.postings[wk]:
                r = raw
                if field_name in _VOCAB_FIELDS and r < 0.9:
                    if not _same_stem(tk, wk):
                        continue  # vocabulary words match as typed, a prefix, or an inflection -- a typo of "olish" is not "ozish"
                    r = 0.95
                weighted = r * _FIELD_WEIGHTS[field_name]
                if weighted > best.get(i, ("", 0.0))[1]:
                    best[i] = (wk, weighted)
        best_by_token.append(best)
    # an exact SKU/barcode typed with its punctuation ("an-crea-250")
    exact_code = {i for i, f in prepared.postings.get(joined_code, []) if f == "code"} if joined_code else set()
    # a qualifier ("stimulyatorsiz", "vegan") is the point of the query: never the one word a product may miss
    must = [j for j, tk in enumerate(token_keys) if _CONCEPT_OF.get(tk) in _QUALIFIER_GROUPS and best_by_token[j]] if not relaxed else []

    scored: list[tuple[float, IndexedProduct, list[tuple[str, float]]]] = []
    for i in sorted(set().union(*best_by_token) | exact_code):  # index order, so equal scores rank as before
        entry = index[i]
        per_token = [best.get(i, ("", 0.0)) for best in best_by_token]
        if i in exact_code:
            per_token = [(joined_code, 1.0)] * len(token_keys)

        matched = [s for _, s in per_token if s >= MATCH_THRESHOLD]
        tolerated_misses = len(token_keys) - 1 if relaxed else 1 if min(len(token_keys), typed_words or len(token_keys)) >= 3 else 0
        if len(matched) < len(token_keys) - tolerated_misses or not matched:
            continue
        if any(per_token[j][1] < MATCH_THRESHOLD for j in must):
            continue

        relevance = sum(s for _, s in per_token) / len(per_token)
        if len(tokens) > 1 and any(normalized in phrase for phrase in entry.phrases):
            relevance += 0.15
        affinity, kind = _category_affinity(token_keys, getattr(entry, "category_path", ()))
        relevance += 0.15 if affinity == 1.0 else 0.03 * affinity  # on the named shelf > half-named ("Protein sneklar")
        score = relevance * 100 + 3 * math.log1p(entry.popularity) + (1.5 if entry.in_stock else 0)
        scored.append((score, entry, per_token, relevance, kind))

    scored.sort(key=lambda row: row[0], reverse=True)
    # a strong match exists: drop the far-fetched tail (typo neighbours "ketchup" / "gummy" for "shaker", "ananas" for "banan")
    top_relevance = max((row[3] for row in scored), default=0.0)
    # with a qualifier every row already has it, so the cut is milder: "Yava PRE Stim Free" (no "workout" in its name)
    # stays for "pre workout kofeinsiz"
    if top_relevance >= 0.95 and not relaxed:
        share = QUALIFIED_TAIL_SHARE if must else TAIL_SHARE
        scored = [row for row in scored if row[3] >= top_relevance * share]
    kind_category, kind_ids = _kind_shelf(scored)
    return SearchOutcome(
        [row[1].id for row in scored],
        _suggestion(tokens, [row[:3] for row in scored]),
        relevance={row[1].id: row[3] for row in scored},
        kind_category=kind_category,
        kind_ids=kind_ids,
    )


@lru_cache(maxsize=131072)
def _token_names_word(token_key: str, word_key: str, by_concept: bool = False) -> bool:
    """A query word names a category word: as typed, a prefix either way ("protein" ~ "proteinlar"), an inflection or a
    close typo -- or, with `by_concept`, another word of its concept group ("gainer" ~ "Geynerlar")."""
    if token_key == word_key or _same_stem(token_key, word_key):
        return True
    if len(token_key) >= 3 and (word_key.startswith(token_key) or (len(word_key) >= 4 and token_key.startswith(word_key))):
        return True
    if word_score(token_key, word_key) >= 0.86:
        return True
    if by_concept:
        group = _concept_of(token_key)
        return group is not None and group == _concept_of(word_key)
    return False


def _category_affinity(token_keys: list[str], path: tuple) -> tuple[float, str | None]:
    """How completely the query names one of the product's categories: 1.0 = a whole category name ("Proteinlar",
    "Whey protein"), 0.5 = half of it ("Protein sneklar" for "protein"). Returns (best share, the deepest fully named
    category). The words as written decide first; the concept groups only when they name no category on the path
    ("protein" names Proteinlar, not the Whey protein leaf through whey = protein)."""
    best, kind = 0.0, None
    for by_concept in (False, True):
        for category_id, names in path:
            for keys in names:
                if not keys:
                    continue
                named = sum(1 for wk in keys if any(_token_names_word(tk, wk, by_concept) for tk in token_keys))
                share = named / len(keys)
                if share >= 0.5 and share > best:
                    best = share
                if share == 1.0 and kind is None:
                    kind = category_id  # path is leaf first: the first full match is the most specific shelf
                    break
            if kind:
                break
        if kind:
            break
    return best, kind


def _kind_shelf(scored) -> tuple[str | None, frozenset]:
    """The shelf the query names, read off the best results: the category most of the top 12 fully match, and every
    result under that category (or beneath it)."""
    top = [row for row in scored[:12] if row[4]]
    if not top:
        return None, frozenset()
    counts: dict[str, int] = {}
    for row in top:
        counts[row[4]] = counts.get(row[4], 0) + 1
    kind = max(counts, key=lambda k: counts[k])
    if counts[kind] * 2 < len(top) and len(counts) > 1:
        # results spread over several fully named shelves: take their common ancestor if they share one
        paths = [[cid for cid, _ in row[1].category_path] for row in top]
        common = [cid for cid in paths[0] if all(cid in p for p in paths[1:])]
        if not common:
            return None, frozenset()
        kind = common[0]
    ids = frozenset(row[1].id for row in scored if any(cid == kind for cid, _ in getattr(row[1], "category_path", ())))
    return kind, ids


def _closest_words(display: str, original: str) -> str:
    """A typed word matched a run of words written together ("siriyus" ~ "seriousmass", "izolat" ~ "isolatechocolate..."):
    offer only the leading words that spell it -- "serious", not "serious mass" (+ the shopper's own "mass" = "mass mass")."""
    words = display.split()
    if len(words) < 2:
        return display
    target = phonetic(normalize(original))
    best = min(range(1, len(words) + 1), key=lambda n: (damerau(phonetic(normalize("".join(words[:n]))), target), n))
    return " ".join(words[:best])


def _suggestion(tokens: list[str], scored) -> str | None:
    """The top result's own spelling of each word the shopper mistyped -- offered only when something was actually corrected."""
    if not scored:
        return None
    _, top, per_token = scored[0]
    corrected = []
    changed = False
    for original, (word_key, score) in zip(tokens, per_token, strict=True):
        display = _closest_words(top.display_words.get(word_key, original), original)
        # a completed word ("batonchik" -> "batonchiklar") is not a typo: only a real correction is offered
        if score >= MATCH_THRESHOLD and score < 0.88 and phonetic(display) != phonetic(original) and not phonetic(display).startswith(phonetic(original)):
            corrected.append(display)
            changed = True
        else:
            corrected.append(original)
    return " ".join(corrected) if changed else None
