"""
Smart product search (infrastructure/smart_search.py): prefix, typo,
transliteration and cross-language matching, popularity-aware ranking,
and "did you mean" suggestions.
"""
from __future__ import annotations

import uuid

import pytest

from apps.products.infrastructure import smart_search as ss


def _entry(name: str, *, brand: str = "", category: str = "", codes=(), popularity: int = 0, in_stock: bool = True, other_names=(), tags=(), goals=()):
    """A synthetic index entry built through the same code path as the real index."""

    class _T:
        def __init__(self, name):
            self.name, self.slug = name, ""

    class _Qs(list):
        def all(self):
            return self

    class _V:
        def __init__(self, code):
            self.sku, self.barcode = code, None

    product = type("P", (), {})()
    product.id = uuid.uuid4()
    product.translations = _Qs(_T(n) for n in (name, *other_names))
    product.brand_id = brand or None
    product.brand = type("B", (), {"translations": _Qs([_T(brand)])})() if brand else None
    product.category_id = category or None
    product.category = type("C", (), {"translations": _Qs([_T(category)])})() if category else None
    product.variants = _Qs(_V(c) for c in codes)
    product.tag_links = _Qs(type("L", (), {"tag": type("G", (), {"translations": _Qs([_T(t)])})()})() for t in tags)
    product.flavours = _Qs()
    product.goals = list(goals)
    return ss._index_entry(product, popularity, in_stock)


CREATINE_AN = _entry("Applied Nutrition Creatine Monohydrate 250 g", brand="Applied Nutrition", category="Sports Nutrition", codes=["AN-CREA-250"], popularity=40, other_names=["Applied Nutrition Креатин Моногидрат 250 г"])
CREATINE_ON = _entry("Optimum Nutrition Micronized Creatine Powder 300 g", brand="Optimum Nutrition", category="Sports Nutrition", popularity=120)
CREATINE_CHEAP = _entry("Kreatin monogidrat 500 g", brand="NoName", category="Sports Nutrition", popularity=2)
WHEY = _entry("Gold Standard 100% Whey 2.27 kg", brand="Optimum Nutrition", category="Protein", popularity=300, other_names=["Gold Standard 100% Сывороточный протеин"])
INDEX = [CREATINE_AN, CREATINE_ON, CREATINE_CHEAP, WHEY]
CREATINES = {CREATINE_AN.id, CREATINE_ON.id, CREATINE_CHEAP.id}


def _ids(query):
    return ss.search(query, INDEX).product_ids


class TestNormalization:
    @pytest.mark.parametrize("raw, expected", [
        ("Креатин", "kreatin"),
        ("O‘zbekiston G'isht", "ozbekiston gisht"),
        ("250g", "250 g"),
        ("  Whey-Protein!! ", "whey protein"),
        ("Қатиқ ҳамма", "katik hamma"),
    ])
    def test_normalize(self, raw, expected):
        assert ss.normalize(raw) == expected

    def test_spellings_of_creatine_share_one_phonetic_key(self):
        keys = {ss.phonetic(ss.normalize(w)) for w in ("creatin", "kreatin", "креатин", "kreattin")}
        assert len(keys) == 1


class TestWordScore:
    def test_exact_and_prefix(self):
        assert ss.word_score("kreatin", "kreatin") == 1.0
        assert ss.word_score("krea", "kreatine") >= 0.88

    def test_typos_within_a_prefix_and_a_whole_word(self):
        assert ss.word_score(ss.phonetic("kraet"), ss.phonetic("kreatine")) >= ss.MATCH_THRESHOLD
        assert ss.word_score(ss.phonetic("creatne"), ss.phonetic("creatine")) >= ss.MATCH_THRESHOLD

    def test_vowel_typos_via_consonant_skeleton(self):
        assert ss.word_score(ss.phonetic("applayd"), ss.phonetic("applied")) >= ss.MATCH_THRESHOLD

    def test_unrelated_words_do_not_match(self):
        assert ss.word_score(ss.phonetic("whey"), ss.phonetic("creatine")) < ss.MATCH_THRESHOLD
        assert ss.word_score("250", "300") == 0.0


class TestSearch:
    @pytest.mark.parametrize("query", ["crea", "creat", "creatin", "creatine", "kreatin", "креатин", "КРЕАТИН", "kreattin", "creatne"])
    def test_every_spelling_of_creatine_finds_all_creatines_and_nothing_else(self, query):
        assert set(_ids(query)) == CREATINES

    def test_generic_query_ranks_best_sellers_first(self):
        assert _ids("kreatin")[0] == CREATINE_ON.id  # 120 sold, the most popular creatine

    @pytest.mark.parametrize("query", ["applayd creat", "applied creatine", "aplied kreatin", "applied nutrtion creatne 250g", "applied креатин"])
    def test_misspelled_brand_plus_product_finds_that_exact_product_first(self, query):
        assert _ids(query)[0] == CREATINE_AN.id

    def test_brand_query_returns_that_brands_products(self):
        assert set(_ids("optimum")) == {CREATINE_ON.id, WHEY.id}

    def test_cross_language_names(self):
        assert _ids("протеин") == [WHEY.id]
        assert _ids("whey")[0] == WHEY.id

    def test_exact_sku_with_or_without_punctuation(self):
        assert _ids("AN-CREA-250")[0] == CREATINE_AN.id
        assert _ids("an crea 250")[0] == CREATINE_AN.id

    def test_nonsense_finds_nothing(self):
        assert _ids("xyzzy") == []
        assert _ids("") == []

    def test_one_noise_word_tolerated_in_a_long_query(self):
        assert _ids("applied creatine blablabla")[0] == CREATINE_AN.id

    def test_in_stock_breaks_a_tie(self):
        a = _entry("Test Creatine A", popularity=0, in_stock=False)
        b = _entry("Test Creatine B", popularity=0, in_stock=True)
        assert ss.search("test creatine", [a, b]).product_ids[0] == b.id


class TestSuggestion:
    def test_suggests_the_correct_spelling_of_mistyped_words(self):
        assert ss.search("applayd creat", INDEX).suggestion == "applied creat"
        assert ss.search("applied nutrtion creatne", INDEX).suggestion == "applied nutrition creatine"

    def test_no_suggestion_when_nothing_was_corrected(self):
        assert ss.search("applied creatine", INDEX).suggestion is None
        assert ss.search("crea", INDEX).suggestion is None


@pytest.mark.django_db
class TestSearchApi:
    """End to end through GET /api/v1/products/search with real rows, the cache, and the index invalidation signals."""

    def _product(self, names: dict[str, str]):
        from apps.products.infrastructure import models as p_models

        product = p_models.Product.objects.create(id=uuid.uuid4(), status="published")
        for locale, name in names.items():
            p_models.ProductTranslation.objects.create(id=uuid.uuid4(), product=product, locale_code=locale, name=name, slug=f"s-{uuid.uuid4().hex[:8]}")
        p_models.ProductVariant.objects.create(id=uuid.uuid4(), product=product, sku=f"SKU-{uuid.uuid4().hex[:8]}", is_default=True)
        return product

    @pytest.mark.parametrize("query, locale", [("crea", "uz"), ("креатин", "en"), ("kreatin", "ru"), ("zorbastic krea", "uz")])
    def test_finds_across_languages_regardless_of_requested_locale(self, client, query, locale):
        suffix = uuid.uuid4().hex[:6]
        product = self._product({"en": f"Zorbastic{suffix} Creatine 300 g", "ru": f"Zorbastic{suffix} Креатин 300 г"})
        query = query.replace("zorbastic", f"zorbastic{suffix}")

        response = client.get("/api/v1/products/search", {"q": query, "filter[locale]": locale})

        assert response.status_code == 200
        assert str(product.id) in [row["id"] for row in response.json()["data"]]

    def test_newly_created_product_is_searchable_immediately(self, client):
        suffix = uuid.uuid4().hex[:6]
        client.get("/api/v1/products/search", {"q": "warmup"})  # build + cache the index first
        product = self._product({"en": f"Quixotal{suffix} Glutamine"})

        response = client.get("/api/v1/products/search", {"q": f"quixotal{suffix} glutamin"})

        assert str(product.id) in [row["id"] for row in response.json()["data"]]

    def test_suggestion_is_returned_in_meta(self, client):
        suffix = "".join(chr(ord("a") + int(c, 16) % 26) for c in uuid.uuid4().hex[:5])  # letters only: digits would be split off as their own word
        self._product({"en": f"Vexamine{suffix} Creatine"})
        response = client.get("/api/v1/products/search", {"q": f"vexamine{suffix} creatne"})
        assert response.json()["meta"]["suggestion"] == f"vexamine{suffix} creatine"


class TestMeaningVocabulary:
    """Shoppers ask for what a product is and what it is for, in any of the three languages."""

    WHEY = _entry("Gold Standard 100%", brand="Optimum Nutrition", codes=("ON-WHEY-227",), goals=("muscle",))
    BURNER = _entry("Lipo Shred", tags=("L-Carnitine",), goals=("weight_loss",))
    CREATINE = _entry("Creatine Monohydrate 250 g", goals=("muscle", "endurance"))
    INDEX = [WHEY, BURNER, CREATINE]

    @pytest.mark.parametrize("query", ["protein", "протеин", "oqsil", "белок", "whey"])
    def test_product_kind_synonyms_find_the_whey(self, query):
        assert ss.search(query, self.INDEX).product_ids[:1] == [self.WHEY.id]

    @pytest.mark.parametrize("query", ["ozish uchun", "похудение", "weight loss", "карнитин"])
    def test_weight_loss_words_find_only_the_burner(self, query):
        assert ss.search(query, self.INDEX).product_ids == [self.BURNER.id]

    def test_goal_words_find_every_product_for_that_goal(self):
        assert set(ss.search("massa", self.INDEX).product_ids) == {self.WHEY.id, self.CREATINE.id}

    def test_filler_words_are_ignored_but_a_lone_filler_is_kept(self):
        assert ss.search("kreatin для массы", self.INDEX).product_ids == [self.CREATINE.id]
        assert ss.search("uchun", self.INDEX).product_ids == []

    def test_vocabulary_is_not_typo_matched(self):
        assert self.WHEY.id not in ss.search("olish", self.INDEX).product_ids  # "olish" is not "ozish"/"massa olish"

    def test_no_suggestion_for_a_correctly_spelled_vocabulary_word(self):
        assert ss.search("massa", self.INDEX).suggestion is None

    def test_inflected_vocabulary_word_matches_without_a_suggestion(self):
        outcome = ss.search("протеин для массы", self.INDEX)
        assert outcome.product_ids == [self.WHEY.id] and outcome.suggestion is None


class TestRunTogetherAndShorthand:
    """Shoppers glue words, drop spaces and type brand shorthand: "goldstandart" must still be Optimum Nutrition Gold Standard."""

    GSW = _entry("Optimum Nutrition Gold Standard 100% Whey 2.27 kg", brand="Optimum Nutrition", category="Protein", popularity=50)
    MASS = _entry("Optimum Nutrition Serious Mass 5.4 kg", brand="Optimum Nutrition", category="Gainer")
    PRE = _entry("Cellucor C4 Original", brand="Cellucor", category="Pre-workout")
    R1 = _entry("Rule 1 R1 Whey Blend", brand="Rule 1", category="Protein")
    INDEX = [GSW, MASS, PRE, R1]

    @pytest.mark.parametrize("query", ["goldstandart", "goldstandard", "gold standart", "goldstandartwhey", "голд стандарт", "gsw", "on gold"])
    def test_gold_standard_found_however_it_is_typed(self, query):
        assert ss.search(query, self.INDEX).product_ids[0] == self.GSW.id

    def test_run_together_typo_suggests_the_label_spelling(self):
        assert ss.search("goldstandart", self.INDEX).suggestion == "gold standard"

    @pytest.mark.parametrize("query, expected", [("seriousmass", "MASS"), ("preworkout", "PRE"), ("rule one", "R1")])
    def test_glued_category_and_number_words(self, query, expected):
        assert ss.search(query, self.INDEX).product_ids[0] == getattr(self, expected).id

    def test_on_alone_means_optimum_nutrition(self):
        assert set(ss.search("ON", self.INDEX).product_ids) == {self.GSW.id, self.MASS.id}

    def test_one_unknown_word_shows_the_nearest_products_instead_of_nothing(self):
        assert ss.search("gold zzqx", self.INDEX).product_ids == [self.GSW.id]


class TestEditDistanceSpeedups:
    """damerau()'s early exit and the letter pre-filter in _scores_for() are speedups only -- they must never change a score."""

    @staticmethod
    def _reference(a: str, b: str) -> int:
        prev2, prev = None, list(range(len(b) + 1))
        for i in range(1, len(a) + 1):
            cur = [i] + [0] * len(b)
            for j in range(1, len(b) + 1):
                cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
                if prev2 is not None and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                    cur[j] = min(cur[j], prev2[j - 2] + 1)
            prev2, prev = prev, cur
        return prev[-1]

    def test_limited_distance_agrees_with_the_full_table(self):
        import random

        rng = random.Random(7)
        for _ in range(3000):
            a = "".join(rng.choice("aekrtns") for _ in range(rng.randint(0, 9)))
            b = "".join(rng.choice("aekrtns") for _ in range(rng.randint(0, 9)))
            exact = self._reference(a, b)
            for limit in (0, 1, 2, 3):
                got = ss.damerau(a, b, limit)
                assert got == exact if exact <= limit else got > limit, (a, b, limit)
            assert ss.damerau(a, b) == exact

    def test_prefilter_keeps_every_match(self):
        words = ["kreatin", "kreatine", "proteini", "protein", "goldstandard", "gold", "standard", "vitamin", "massa", "mas", "aplied", "pld", "izolat"]
        prepared = ss._Prepared({w: [(0, "name")] for w in words})
        for query in ("kraet", "creatne", "protien", "goldstandart", "vitamini", "massu", "applayd", "izolyat", "xyz"):
            key = ss.phonetic(query)
            expected = {w: ss.word_score(key, w) for w in words if ss.word_score(key, w) > 0 or ss._same_stem(key, w)}
            assert ss._scores_for(prepared, key) == expected, query


def test_cyrillic_bcaa_misspelt_protein_and_sport_nutrition():
    bcaa, whey, stress = _entry("Olimp BCAA Xplode"), _entry("Optimum Gold Standard Whey Protein", popularity=50), _entry("Solaray Vitamin B-Stress")
    index = [bcaa, whey, stress]
    assert ss.search("бцаа", index).product_ids[:1] == [bcaa.id]
    assert ss.search("protien", index).product_ids[:1] == [whey.id]
    assert ss.search("спортивное питание", index).product_ids[:1] == [whey.id]
    assert ss._expand_aliases(["bcaa", "2", "1", "1"]) == ["bcaa", "2", "1", "1"]  # numbers are never collapsed


class TestShelfAndShoppingWords:
    """Search-engine style queries: "sport pit", "lifesport", "kreatin toshkent", "купить протеин ташкент"."""

    WHEY = _entry("Optimum Gold Standard Whey Protein", category="Proteinlar", popularity=50)
    CREA = _entry("Applied Nutrition Creatine Monohydrate", category="Kreatin", popularity=20)
    SPORT_VIT = _entry("Olimp Vita-Min Multiple Sport", category="Vitaminlar", popularity=90)
    MCT = _entry("Olimp MCT Oil 400 ml", category="Yog'lar", popularity=5)
    LIVER = _entry("FuelUp Liver Support 60 tabletka", category="Salomatlik", popularity=5)
    INDEX = [WHEY, CREA, SPORT_VIT, MCT, LIVER]

    @pytest.mark.parametrize("query", ["sport pit", "спорт пит", "sport ozuqasi", "sport ozuqalari", "sports nutrition", "sport pitanie", "lifesport", "Life Sport", "sport pit toshkent"])
    def test_shelf_names_find_the_protein_shelf(self, query):
        ids = ss.search(query, self.INDEX).product_ids
        assert ids[:1] == [self.WHEY.id], query
        assert self.MCT.id not in ids and self.LIVER.id not in ids, query

    @pytest.mark.parametrize("query", ["kreatin toshkent", "купить креатин ташкент", "creatine narxi", "креатин цена", "sportpit kreatin", "sport ozuqasi kreatin"])
    def test_where_and_price_words_are_ignored(self, query):
        assert ss.search(query, self.INDEX).product_ids == [self.CREA.id], query

    def test_a_query_of_only_shopping_words_still_searches(self):
        assert ss._shelf_tokens(["toshkent"]) == ["toshkent"]
        assert ss.search("toshkent", self.INDEX).product_ids == ss.search("toshkent", self.INDEX).product_ids  # no crash


class TestTyposFormsAndPhrases:
    """2026-12-11 probe of the live catalogue: brand typos let unrelated products in, "-li" flavours, chewable forms,
    stimulant-free and plant-protein phrases."""

    OV = [_entry(f"OstroVit {n}", brand="OstroVit", popularity=p) for n, p in (("Creatine Monohydrate", 90), ("Omega 3", 40), ("Ketchup", 5))]
    B12 = _entry("Solgar Vitamin B12 1000 mkg", brand="Solgar", popularity=200)
    NITRO = _entry("MuscleTech Nitro-Tech Whey Protein", brand="MuscleTech", category="Proteinlar", popularity=30)
    MASS = _entry("Labrada Muscle Mass Gainer", brand="Labrada", category="Geynerlar", popularity=80)
    BANANA = _entry("Applied Nutrition Critical Whey — banan ta'mi", brand="Applied Nutrition", category="Proteinlar", popularity=10)
    CHOC = _entry("Rule 1 R1 Protein — shokoladli fadj ta'mi", brand="Rule 1", category="Proteinlar", popularity=90)
    CREA = _entry("Applied Nutrition Creatine Monohydrate", category="Kreatin", popularity=95)
    GUMMIES = _entry("Yava Labs Creatine Gummies 3000 mg", category="Kreatin", popularity=3)
    CHEWS = _entry("GAT Creatine Chews", category="Kreatin", popularity=4)
    STIM = _entry("Insane Labz Psychotic Pre-Workout", category="Pre-Workout", popularity=60)
    STIM_FREE = _entry("Yava Labs PRE Stim Free Pre-Workout", category="Pre-Workout", popularity=5)
    VEGAN = _entry("Yava Labs Vegan Protein", category="Proteinlar", popularity=5)
    GARLIC = _entry("Puritan's Pride Garlic Oil", category="O'simlik ekstraktlari", popularity=50)
    INDEX = [*OV, B12, NITRO, MASS, BANANA, CHOC, CREA, GUMMIES, CHEWS, STIM, STIM_FREE, VEGAN, GARLIC]

    def _ids(self, q):
        return ss.search(q, self.INDEX).product_ids

    def test_a_brand_typo_finds_only_that_brand(self):
        outcome = ss.search("ostrovid", self.INDEX)
        assert set(outcome.product_ids) == {e.id for e in self.OV}
        assert outcome.suggestion == "ostrovit"

    def test_tech_is_read_tek(self):
        assert self._ids("muscletec") == [self.NITRO.id]
        assert self._ids("nitrotek") == [self.NITRO.id]
        assert self.MASS.id not in self._ids("muscletec")

    def test_uzbek_li_suffix(self):
        assert self._ids("bananli protein") == [self.BANANA.id]
        assert self._ids("shokoladli protein")[:1] == [self.CHOC.id]

    def test_gummies_and_chews_are_marmelad(self):
        assert set(self._ids("marmelad kreatin")) == {self.GUMMIES.id, self.CHEWS.id}
        assert set(self._ids("kreatin gummies")) == {self.GUMMIES.id, self.CHEWS.id}

    @pytest.mark.parametrize("query", ["kofeinsiz pre workout", "stim free", "pre workout без кофеина", "stimulyatorsiz"])
    def test_stimulant_free(self, query):
        assert self._ids(query)[:1] == [self.STIM_FREE.id], query

    @pytest.mark.parametrize("query", ["o'simlik proteini", "vegan protein", "растительный белок", "plant protein"])
    def test_plant_protein(self, query):
        ids = self._ids(query)
        assert ids[:1] == [self.VEGAN.id] and self.GARLIC.id not in ids, query


class TestOppositesAndAudience:
    """"-siz" (without) never finds "-li" / "со стимуляторами" (with); women / kids words order results, never empty them."""

    STIM = _entry("Redcon1 Total War Pre-Workout", category="Stimulyatorli pre-workout", popularity=90)
    STIM_RU = _entry("Reckful Spartan Fury Pre-Workout", category="Предтренировочные со стимуляторами", popularity=80)
    FREE = _entry("Insane Labz Insane Veinz Pre-Workout", category="Stimulyatorsiz pre-workout", popularity=5)
    FREE_NAMED = _entry("Yava Labs PRE Stim Free", category="Stimulyatorsiz pre-workout", popularity=3)
    WHEY = _entry("Optimum Nutrition Gold Standard Whey Protein", category="Proteinlar", popularity=100)
    ISO = _entry("Rule 1 R1 Isolate Protein", category="Proteinlar", popularity=60)
    WOMEN_MULTI = _entry("Myprotein Active Women Multivitamin", brand="Myprotein", category="Multivitaminlar", popularity=20)
    WOMEN_WHEY = _entry("Opti-Women Whey Protein", category="Proteinlar", popularity=1)
    INDEX = [STIM, STIM_RU, FREE, FREE_NAMED, WHEY, ISO, WOMEN_MULTI, WOMEN_WHEY]

    def _ids(self, q):
        return ss.search(q, self.INDEX).product_ids

    @pytest.mark.parametrize("query", ["pre workout kofeinsiz", "stimulyatorsiz pre workout", "stim free pre workout"])
    def test_without_stimulants_lists_no_stimulant(self, query):
        assert set(self._ids(query)) == {self.FREE.id, self.FREE_NAMED.id}, query

    def test_with_stimulants_lists_no_stim_free(self):
        ids = self._ids("pre workout stimulyatorli")
        assert self.STIM.id in ids and self.FREE.id not in ids and self.FREE_NAMED.id not in ids

    @pytest.mark.parametrize("query", ["протеин для девушек", "ayollar uchun protein", "women protein"])
    def test_no_womens_protein_lists_every_protein(self, query):
        index = [e for e in self.INDEX if e is not self.WOMEN_WHEY]
        ids = ss.search(query, index).product_ids
        assert {self.WHEY.id, self.ISO.id} <= set(ids), query
        assert ids.index(self.WHEY.id) < ids.index(self.WOMEN_MULTI.id) if self.WOMEN_MULTI.id in ids else True

    def test_a_womens_protein_comes_first(self):
        ids = self._ids("протеин для девушек")
        assert ids[0] == self.WOMEN_WHEY.id
        assert {self.WHEY.id, self.ISO.id} <= set(ids) and self.WOMEN_MULTI.id not in ids

    def test_audience_kind_in_catalogue_keeps_the_narrow_answer(self):
        kids = [_entry(f"ChildLife Kids Omega 3 {n}", category="Bolalar vitaminlari") for n in ("Gummies", "Liquid")]
        adults = [_entry(f"Olimp Gold Omega 3 {n}", category="Omega-3", popularity=90) for n in ("Sport", "D3")]
        ids = ss.search("bolalar uchun omega", kids + adults).product_ids
        assert set(ids) == {e.id for e in kids}

    def test_audience_alone_still_narrows(self):
        assert set(self._ids("ayollar uchun")) == {self.WOMEN_MULTI.id, self.WOMEN_WHEY.id}


class TestTypedWordTolerance:
    """"d3" / "b12" are one typed word: splitting them into "d 3" must not unlock the one-missed-word allowance."""

    D3 = _entry("NOW Vitamin D3 2000 IU", brand="NOW Foods", category="Vitamins")
    B12 = _entry("Solgar Vitamin B12 1000 mcg", brand="Solgar", category="Vitamins")
    OMEGA3 = _entry("Omega 3 Fish Oil with Vitamin E", brand="NOW Foods", category="Vitamins")
    IDX = [D3, B12, OMEGA3]

    def test_vitamin_d3_finds_only_d3(self):
        assert ss.search("vitamin d3", self.IDX).product_ids == [self.D3.id]

    def test_three_typed_words_still_tolerate_one_miss(self):
        assert self.D3.id in ss.search("now vitamin d3 kapsula", self.IDX).product_ids


def _names(index):
    return [e.phrases[0] for e in index]


@pytest.mark.django_db
class TestBackgroundRebuild:
    """Production mode (SMART_SEARCH_BACKGROUND_REBUILD): a catalog write never makes a shopper wait for the rebuild."""

    @pytest.fixture(autouse=True)
    def _setup(self, settings, monkeypatch):
        settings.SMART_SEARCH_BACKGROUND_REBUILD = True
        self.spawned = []
        monkeypatch.setattr(ss, "_spawn", self.spawned.append)  # run the "thread" by hand
        # own Redis keys: xdist workers share one Redis, and other tests bump the real version key
        tag = uuid.uuid4().hex[:10]
        monkeypatch.setattr(ss, "_CACHE_VERSION_KEY", f"test:{tag}:smart_search:index_version")
        monkeypatch.setattr(ss, "_LAST_KEY", f"test:{tag}:smart_search:index:last")
        monkeypatch.setattr(ss, "_BUILD_LOCK", f"test:{tag}:smart_search:building:")
        monkeypatch.setattr(ss, "_index_cache_key", lambda real=ss._index_cache_key: f"test:{tag}:{real()}")
        ss._LOCAL.clear()
        ss._PREPARED.clear()
        yield
        ss._LOCAL.clear()
        ss._PREPARED.clear()

    def _built(self, monkeypatch, *names):
        calls = []

        def fake_build():
            calls.append(1)
            return [_entry(n) for n in names]

        monkeypatch.setattr(ss, "build_index", fake_build)
        return calls

    def test_serves_the_previous_index_while_one_rebuild_runs(self, monkeypatch):
        calls = self._built(monkeypatch, "Old Whey")
        first = ss.get_index()  # nothing anywhere yet: built in the request, once
        assert _names(first) == ["old whey"] and len(calls) == 1

        ss.invalidate_index()
        calls = self._built(monkeypatch, "New Whey")
        assert ss.get_index() is first  # answered at once from the previous copy
        assert ss.get_index() is first
        assert calls == [] and len(self.spawned) == 1  # one rebuild scheduled, not one per search (lock)

        self.spawned[0]()  # the background build finishes
        assert _names(ss.get_index()) == ["new whey"] and len(calls) == 1

    def test_a_fresh_process_starts_from_the_last_index_built(self, monkeypatch):
        self._built(monkeypatch, "Cached Creatine")
        ss.get_index()
        ss.invalidate_index()
        ss._LOCAL.clear()  # a new worker: no copy of its own
        self._built(monkeypatch, "Rebuilt Creatine")

        assert _names(ss.get_index()) == ["cached creatine"]
        assert ss._LOCAL["key"] is None  # the current version is still due
        self.spawned[0]()
        assert _names(ss.get_index()) == ["rebuilt creatine"]

    def test_without_any_index_the_first_search_builds_it(self, monkeypatch, settings):
        calls = self._built(monkeypatch, "Only Omega")
        ss.invalidate_index()
        assert _names(ss.get_index()) == ["only omega"] and len(calls) == 1 and self.spawned == []

    def test_a_stale_copy_never_writes_the_shared_word_memo(self, monkeypatch):
        from django.core.cache import cache

        self._built(monkeypatch, "Memo Magnesium")
        ss.get_index()
        ss.invalidate_index()
        ss._LOCAL.clear()
        index = ss.get_index()  # stale copy from _LAST_KEY, key=None
        ss._scores_for(ss._prepared(index), "magnesium")
        assert cache.get("None:ts:magnesium") is None


def test_phonetic_cache_returns_the_same_keys():
    ss.phonetic.cache_clear()
    words = ["chocolate", "whey", "isolate", "xtend", "shaker", "kreatin", "100"]
    first = [ss.phonetic(w) for w in words]
    assert [ss.phonetic(w) for w in words] == first
    assert first[0] == "chokolate" and first[-1] == "100"
    assert ss.normalize("Ўзбек  Протеин") == ss.normalize("Ўзбек  Протеин") == "ozbek protein"


class TestCandidateLookup:
    """_candidates() only narrows which indexed words get scored: every score must equal the full-vocabulary scan's."""

    def test_same_scores_as_scanning_every_word(self, monkeypatch):
        import random

        pytest.importorskip("rapidfuzz")
        rnd = random.Random(11)
        names = [CREATINE_AN, WHEY] + [
            _entry(n, brand=b)
            for n, b in [
                ("Ashwagandha KSM-66 600 mg", "Now Foods"), ("L-Carnitine 3000 Liquid", "Biotech"), ("Omega-3 Fish Oil 1000", "Solgar"),
                ("Vitamin D3 5000 IU", "Doctor's Best"), ("Magnesium Bisglycinate", "Ostrovit"), ("BCAA 2:1:1 Xtend", "Scivation"),
                ("Collagen Peptides Unflavored", "Vital Proteins"), ("Serious Mass Gainer 2.7 kg", "Optimum Nutrition"), ("Shaker Bottle 700 ml", "SmartShake"),
                ("Melatonin 5 mg Sleep", "Natrol"), ("Zinc Picolinate 50", "Thorne"), ("Pre-Workout C4 Original", "Cellucor"), ("Isolate 100 Whey Isolate", "Dymatize"),
            ]
        ]
        prepared = ss._Prepared({})
        for i, e in enumerate(names):
            for wk, f in e.words:
                prepared.postings.setdefault(wk, []).append((i, f))
        vocab = sorted(prepared.postings)

        def typo(w):
            i = rnd.randrange(len(w))
            return rnd.choice([w[:i] + w[i + 1 :], w[:i] + "x" + w[i + 1 :], w[:i] + "a" + w[i:], w[:i] + w[i + 1 : i + 2] + w[i : i + 1] + w[i + 2 :]])

        queries = set(vocab) | {typo(w) for w in vocab if len(w) > 2} | {w[:n] for w in vocab for n in (2, 3, 4, 5)} | {"kreatin", "protien", "ashvaganda", "d3", "100", "zzzq"}
        monkeypatch.setattr(ss, "_LOCAL", {})
        real = ss._OSA
        for q in sorted(q for q in queries if q):
            monkeypatch.setattr(ss, "_OSA", None)
            prepared.token_scores.clear()
            full = ss._scores_for(prepared, q)
            monkeypatch.setattr(ss, "_OSA", real)
            prepared.token_scores.clear()
            assert ss._scores_for(prepared, q) == full, q



class TestCategoryShelf:
    """The query names a shelf ("protein" -> Proteinlar): its products rank first and are reported as the kind."""

    def _index(self):
        proteins = ss._index_entry(self._product("Isopure Zero Carb Whey Isolate"), 10, True, self._path("cat-iso", "Izolyat", "cat-prot", "Proteinlar"))
        whey = ss._index_entry(self._product("Gold Standard 100% Whey Protein"), 50, True, self._path("cat-whey", "Whey protein", "cat-prot", "Proteinlar"))
        bar = ss._index_entry(self._product("Big Block protein batonchigi"), 400, True, self._path("cat-bar", "Protein batonchiklar", "cat-snack", "Protein sneklar"))
        return [bar, whey, proteins], (bar, whey, proteins)

    @staticmethod
    def _path(*pairs):
        return tuple((pairs[i], (ss._name_keys(pairs[i + 1]),)) for i in range(0, len(pairs), 2))

    @staticmethod
    def _product(name):
        class _Qs(list):
            def all(self):
                return self

        p = type("P", (), {})()
        p.id = uuid.uuid4()
        p.translations = _Qs([type("T", (), {"name": name, "slug": ""})()])
        p.brand_id = p.category_id = None
        p.brand = p.category = None
        p.variants = p.tag_links = p.flavours = _Qs()
        p.goals = []
        return p

    def test_protein_names_the_proteins_shelf(self):
        index, (bar, whey, iso) = self._index()
        outcome = ss.search("protein", index)
        assert outcome.kind_category == "cat-prot"
        assert outcome.kind_ids == frozenset({whey.id, iso.id})
        # the best-selling bar still matches, but the shelf's products outrank it
        assert outcome.product_ids.index(whey.id) < outcome.product_ids.index(bar.id)

    def test_relevance_is_reported_without_popularity(self):
        index, (bar, whey, _) = self._index()
        outcome = ss.search("protein", index)
        assert outcome.relevance[whey.id] > outcome.relevance[bar.id]

    def test_a_brand_query_names_no_shelf(self):
        index, _ = self._index()
        assert ss.search("isopure", index).kind_category is None


@pytest.mark.parametrize("query, name", [
    ("suyak uchun", "Solgar Calcium Magnesium"),
    ("qizlar uchun vitamin", "Opti-Women multivitamin"),
    ("bolalar vitamin", "ChildLife Kids Multi Vitamin"),
    ("sheyker", "NutriZone shaker 600 ml"),
])
def test_audience_and_body_words(query, name):
    target = _entry(name)
    other = _entry("Applied Nutrition Creatine Monohydrate")
    assert ss.search(query, [other, target]).product_ids[:1] == [target.id]


@pytest.mark.parametrize("query, name", [
    ("bisiaa", "OstroVit BCAA 2-1-1"),  # BCAA said letter by letter
    ("sochlar uchun", "Solgar Skin, Nails & Hair"),
    ("teri uchun", "OstroVit Biotin Plus"),
    ("keto", "Olimp MCT Oil 400 ml"),
    ("laktozasiz", "OstroVit Whey Protein Isolate"),
    ("lactose free protein", "OstroVit Whey Protein Isolate"),
])
def test_2026_12_14_vocabulary(query, name):
    target = _entry(name)
    others = [_entry("Optimum Nutrition Serious Mass"), _entry("California Gold Nutrition LactoBif 30 Billion"), _entry("ChildLife Vitamin K2 drops")]
    assert ss.search(query, [*others, target]).product_ids[:1] == [target.id]


def test_suggestion_offers_only_the_words_that_were_typed():
    index = [_entry("Optimum Nutrition Serious Mass 5.4 kg"), _entry("Applied Nutrition Creatine Monohydrate")]
    assert ss.search("siriyus mass", index).suggestion == "serious mass"
