"""
"Omega-3 va D3 ni birga ichsa bo'ladimi?", "магний и кальций вместе?", "creatine with coffee?" -- taking two supplements
together. Before this, the knowledge base answered with whatever entry looked closest ("D3 bilan birga" -> the K2 note).

One rule per common pair (absorption, timing, stimulant stacking), a general rule for any other pair. Mineral and
stimulant rules follow standard guidance: iron competes with calcium / zinc / magnesium, vitamin C helps iron, vitamin D
helps calcium, caffeine sources add up.
"""
from __future__ import annotations

import re
from itertools import combinations

from apps.assistant.infrastructure.advisor import nlu

TOGETHER = re.compile(
    r"\b(?:birga|birgalikda|qo'shib|aralashtir\w*|bir vaqtda|bilan ichsa|bilan ich\w*|вместе|совмещ\w*|сочета\w*|одновременно|together|combine|combin\w*|stack\w*|at the same time|with each other)\b"
)


COFFEE = re.compile(r"\b(?:kofe\w*|qahva\w*|coffee|кофе\w*|energetik\w*|энергетик\w*|energy drink)\b")


def _l(loc: str, uz: str, ru: str, en: str) -> str:
    return {"ru": ru, "en": en}.get(loc, uz)


# frozenset({a, b}) -> (uz, ru, en)
PAIRS: dict[frozenset, tuple[str, str, str]] = {
    frozenset({"omega", "vitamin_d"}): (
        "✅ **Ha, birga ichsa bo'ladi — bu eng ko'p tavsiya qilinadigan juftliklardan biri.** Ikkalasi ham yog'da eriydi, shuning uchun **yog'li ovqat bilan birga** (masalan, tushlikda) iching — shunda yaxshiroq so'riladi.\n• Odatdagi dozalar: D3 **1000–2000 IU**, omega-3 **1–2 g** (EPA+DHA) kuniga.\n• Qon suyultiruvchi dori ichsangiz — omega-3 dan oldin shifokorga so'rang.",
        "✅ **Да, их можно принимать вместе — это одна из самых рекомендуемых связок.** Оба жирорастворимые, поэтому пейте **во время еды с жирами** (например, в обед) — так они лучше усваиваются.\n• Обычные дозы: D3 **1000–2000 МЕ**, омега-3 **1–2 г** (EPA+DHA) в день.\n• Если принимаете препараты для разжижения крови — перед омега-3 посоветуйтесь с врачом.",
        "✅ **Yes, they go well together — one of the most recommended pairs.** Both are fat-soluble, so take them **with a meal that has some fat** (e.g. lunch) for better absorption.\n• Typical doses: D3 **1000–2000 IU**, omega-3 **1–2 g** (EPA+DHA) a day.\n• On blood thinners — ask your doctor before omega-3.",
    ),
    frozenset({"iron", "calcium"}): (
        "⚠️ **Bir vaqtda ichmang — kamida 2 soat oraliq qiling.** Kalsiy temirning so'rilishini sezilarli kamaytiradi. Temirni och qoringa yoki ovqatdan oldin, **C vitamini** bilan; kalsiyni boshqa mahalda. Temirni choy, qahva va sut bilan ham ichmang.",
        "⚠️ **Не принимайте одновременно — разнесите минимум на 2 часа.** Кальций заметно снижает усвоение железа. Железо — натощак или до еды, вместе с **витамином C**; кальций — в другой приём. Железо также не запивайте чаем, кофе и молоком.",
        "⚠️ **Don't take them at the same time — keep at least 2 hours apart.** Calcium noticeably cuts iron absorption. Iron on an empty stomach or before a meal, with **vitamin C**; calcium at another time. Don't take iron with tea, coffee or milk either.",
    ),
    frozenset({"iron", "vitamin_c"}): (
        "✅ **Ha, birga iching — bu to'g'ri juftlik.** C vitamini temirning so'rilishini oshiradi. Temirni och qoringa yoki ovqatdan oldin, choy-qahvasiz iching; qorin og'risa — ovqat bilan.",
        "✅ **Да, принимайте вместе — это правильная пара.** Витамин C улучшает усвоение железа. Железо — натощак или до еды, без чая и кофе; если беспокоит желудок — с едой.",
        "✅ **Yes, take them together — a good pair.** Vitamin C improves iron absorption. Iron on an empty stomach or before a meal, without tea or coffee; with food if it upsets your stomach.",
    ),
    frozenset({"iron", "zinc"}): (
        "⚠️ **Oraliq bilan iching (2 soat).** Temir va rux so'rilishda bir-biriga raqobat qiladi. Masalan, temir — ertalab, rux — kechqurun.",
        "⚠️ **Разнесите по времени (2 часа).** Железо и цинк конкурируют за всасывание. Например, железо — утром, цинк — вечером.",
        "⚠️ **Take them apart (2 hours).** Iron and zinc compete for absorption — e.g. iron in the morning, zinc in the evening.",
    ),
    frozenset({"iron", "magnesium"}): (
        "⚠️ **Oraliq bilan iching (2 soat).** Magniy temirning so'rilishini kamaytirishi mumkin: temir — ertalab, magniy — kechqurun (uyqu uchun ham qulay).",
        "⚠️ **Разнесите по времени (2 часа).** Магний может снижать усвоение железа: железо — утром, магний — вечером (и для сна удобно).",
        "⚠️ **Take them apart (2 hours).** Magnesium can reduce iron absorption: iron in the morning, magnesium in the evening (good for sleep too).",
    ),
    frozenset({"zinc", "calcium"}): (
        "⚠️ **Oraliq bilan iching.** Katta dozadagi kalsiy rux so'rilishini kamaytiradi — ruxni boshqa mahalda (masalan, kechqurun) iching.",
        "⚠️ **Лучше разнести.** Кальций в больших дозах снижает усвоение цинка — цинк принимайте в другое время (например, вечером).",
        "⚠️ **Better apart.** High-dose calcium reduces zinc absorption — take zinc at another time (e.g. in the evening).",
    ),
    frozenset({"magnesium", "calcium"}): (
        "🕐 **Birga ichsa bo'ladi, lekin katta dozalarda oraliq qilgan ma'qul:** kalsiy — ertalab/kunduzi ovqat bilan, magniy — kechqurun. Shunda ikkalasi ham yaxshi so'riladi.",
        "🕐 **Можно вместе, но при больших дозах лучше разнести:** кальций — утром/днём с едой, магний — вечером. Так оба лучше усваиваются.",
        "🕐 **They can be taken together, but at higher doses it's better to split them:** calcium in the morning/afternoon with food, magnesium in the evening.",
    ),
    frozenset({"magnesium", "vitamin_d"}): (
        "✅ **Ha, birga ichsa bo'ladi — bir-birini to'ldiradi.** Magniy D vitamini organizmda ishlashi uchun kerak. D3 ni ovqat bilan kunduzi, magniyni kunduzi yoki kechqurun ichish mumkin.",
        "✅ **Да, можно вместе — они дополняют друг друга.** Магний нужен для работы витамина D в организме. D3 — днём с едой, магний — днём или вечером.",
        "✅ **Yes, they complement each other.** Magnesium is needed for vitamin D to work in the body. D3 with a daytime meal, magnesium in the day or evening.",
    ),
    frozenset({"calcium", "vitamin_d"}): (
        "✅ **Ha, birga iching — D vitamini kalsiyning so'rilishiga yordam beradi.** Ovqat bilan iching; kalsiyni bir martada 500 mg dan oshirmang.",
        "✅ **Да, вместе — витамин D помогает усваивать кальций.** Принимайте с едой; кальций — не больше 500 мг за один приём.",
        "✅ **Yes, together — vitamin D helps calcium absorption.** Take with food; no more than 500 mg of calcium at a time.",
    ),
    frozenset({"collagen", "vitamin_c"}): (
        "✅ **Ha, birga iching — C vitamini kollagen hosil bo'lishi uchun zarur.** Kollagen 5–10 g kuniga, C vitamini bilan; natija odatda 8–12 haftada seziladi.",
        "✅ **Да, вместе — витамин C нужен для синтеза коллагена.** Коллаген 5–10 г в день вместе с витамином C; эффект обычно заметен через 8–12 недель.",
        "✅ **Yes, together — vitamin C is needed to build collagen.** Collagen 5–10 g a day with vitamin C; results usually show after 8–12 weeks.",
    ),
    frozenset({"protein", "creatine"}): (
        "✅ **Ha, birga ichsa bo'ladi — bitta kokteylga aralashtirsangiz ham bo'ladi.** Kreatin 3–5 g har kuni, protein mashg'ulotdan keyin yoki ovqatlar orasida. Ular bir-birini almashtirmaydi, aksincha to'ldiradi.",
        "✅ **Да, можно вместе — хоть в одном шейке.** Креатин 3–5 г каждый день, протеин — после тренировки или между приёмами пищи. Они не заменяют, а дополняют друг друга.",
        "✅ **Yes, together — even in one shake.** Creatine 3–5 g every day, protein after training or between meals. They don't replace each other, they add up.",
    ),
    frozenset({"gainer", "creatine"}): (
        "✅ **Ha, birga ichsa bo'ladi.** Massa uchun klassik juftlik: kreatin 3–5 g har kuni, geyner — kaloriya yetmagan kunlarda, mashg'ulotdan keyin yoki ovqatlar orasida.",
        "✅ **Да, можно вместе.** Классическая пара для массы: креатин 3–5 г каждый день, гейнер — когда не добираете калорий, после тренировки или между едой.",
        "✅ **Yes, together.** A classic mass pair: creatine 3–5 g daily, gainer on days you lack calories, after training or between meals.",
    ),
    frozenset({"creatine", "caffeine"}): (
        "✅ **Ko'pchilik uchun birga ichsa bo'ladi.** Qorin bezovta qilsa — ularni ajrating (kofein mashg'ulotdan oldin, kreatin boshqa paytda). Kreatin bilan suvni ko'proq iching.",
        "✅ **Большинству можно вместе.** Если беспокоит желудок — разнесите (кофеин перед тренировкой, креатин в другое время). С креатином пейте больше воды.",
        "✅ **Fine together for most people.** If your stomach complains, split them (caffeine before training, creatine at another time). Drink more water with creatine.",
    ),
    frozenset({"creatine", "preworkout"}): (
        "✅ **Ha, birga ichsa bo'ladi.** Avval pre-workout tarkibini tekshiring: ko'plarida kreatin bor — unda alohida kreatin dozasini kamaytiring (jami kuniga 3–5 g).",
        "✅ **Да, можно вместе.** Сначала проверьте состав предтрена: во многих уже есть креатин — тогда уменьшите отдельную дозу (всего 3–5 г в день).",
        "✅ **Yes, together.** Check the pre-workout label first: many already contain creatine — then cut the separate dose (3–5 g a day in total).",
    ),
    frozenset({"preworkout", "caffeine"}): (
        "⚠️ **Birlashtirmang.** Pre-workoutda odatda 150–300 mg kofein bor; ustiga qahva yoki energetik qo'shsangiz — yurak urishi, bosim, uyqusizlik. Jami kofein kuniga **400 mg** dan oshmasin, soat 16:00 dan keyin ichmang.",
        "⚠️ **Не совмещайте.** В предтрене обычно 150–300 мг кофеина; кофе или энергетик сверху — сердцебиение, давление, бессонница. Всего кофеина — не больше **400 мг** в день и не после 16:00.",
        "⚠️ **Don't stack them.** A pre-workout usually has 150–300 mg of caffeine; coffee or an energy drink on top means racing heart, blood pressure, no sleep. Keep total caffeine under **400 mg** a day and none after 4 pm.",
    ),
    frozenset({"preworkout", "carnitine"}): (
        "⚠️ **Tarkibni tekshiring.** Oddiy L-karnitin pre-workout bilan mos keladi. Lekin \"fat burner\" (yog' yoqqich)larda ko'pincha kofein bor — ikkita stimulyatorni birga ichmang, jami kofein kuniga 400 mg dan oshmasin.",
        "⚠️ **Проверьте состав.** Обычный L-карнитин с предтреном сочетается. Но в «жиросжигателях» часто есть кофеин — два стимулятора вместе не принимайте, кофеина всего не больше 400 мг в день.",
        "⚠️ **Check the labels.** Plain L-carnitine goes fine with a pre-workout. But fat burners often contain caffeine — don't take two stimulants together, keep caffeine under 400 mg a day.",
    ),
    frozenset({"carnitine", "caffeine"}): (
        "⚠️ **Tarkibni tekshiring.** Oddiy L-karnitinni qahva bilan ichsa bo'ladi. \"Fat burner\"da kofein bo'lsa — ustiga qahva ichmang, jami kofein kuniga 400 mg dan oshmasin.",
        "⚠️ **Проверьте состав.** Обычный L-карнитин с кофе можно. Если в жиросжигателе есть кофеин — кофе сверху не пейте, кофеина всего не больше 400 мг в день.",
        "⚠️ **Check the label.** Plain L-carnitine with coffee is fine. If the fat burner has caffeine, skip the coffee and keep the total under 400 mg a day.",
    ),
    frozenset({"magnesium", "melatonin"}): (
        "✅ **Ha, kechqurun birga ichsa bo'ladi** — uxlashdan 30–60 daqiqa oldin. Melatoninni qisqa muddat (bir necha hafta) va kichik dozada (0,5–3 mg) iching.",
        "✅ **Да, можно вместе вечером** — за 30–60 минут до сна. Мелатонин — коротким курсом (несколько недель) и в малой дозе (0,5–3 мг).",
        "✅ **Yes, together in the evening** — 30–60 minutes before bed. Keep melatonin short-term (a few weeks) and low-dose (0.5–3 mg).",
    ),
    frozenset({"zma", "melatonin"}): (
        "✅ **Ha, kechqurun birga ichsa bo'ladi** — ZMA uxlashdan 30–60 daqiqa oldin och qoringa (sutsiz), melatonin 0,5–3 mg qisqa muddat.",
        "✅ **Да, можно вместе вечером** — ZMA за 30–60 минут до сна натощак (без молока), мелатонин 0,5–3 мг коротким курсом.",
        "✅ **Yes, together in the evening** — ZMA 30–60 minutes before bed on an empty stomach (no dairy), melatonin 0.5–3 mg short-term.",
    ),
    frozenset({"omega", "glucosamine"}): (
        "✅ **Ha, bo'g'imlar uchun birga ichsa bo'ladi.** Ovqat bilan iching; natijani 8–12 haftadan keyin baholang. Dengiz mahsulotlariga allergiya yoki qon suyultiruvchi dori bo'lsa — avval shifokor.",
        "✅ **Да, для суставов можно вместе.** Принимайте с едой; результат оценивайте через 8–12 недель. При аллергии на морепродукты или приёме разжижающих кровь — сначала к врачу.",
        "✅ **Yes, fine together for joints.** Take with food; judge the effect after 8–12 weeks. Shellfish allergy or blood thinners — ask a doctor first.",
    ),
    frozenset({"collagen", "glucosamine"}): (
        "✅ **Ha, bo'g'im va paylar uchun birga ichsa bo'ladi.** Kollagen 5–10 g (C vitamini bilan), glyukozamin 1500 mg kuniga, ovqat bilan; kamida 8–12 hafta.",
        "✅ **Да, для суставов и связок можно вместе.** Коллаген 5–10 г (с витамином C), глюкозамин 1500 мг в день, с едой; курс не меньше 8–12 недель.",
        "✅ **Yes, together for joints and tendons.** Collagen 5–10 g (with vitamin C), glucosamine 1500 mg a day with food; at least 8–12 weeks.",
    ),
}

GENERAL = (
    "Ko'pchilik qo'shimchalarni birga ichish mumkin. Asosiy qoidalar:\n• **Bir moddani ikki marta olmang** — multivitamin + alohida vitamin/mineral bo'lsa, jami dozani tekshiring (ayniqsa temir, A va D vitamini, rux).\n• **Stimulyatorlarni birlashtirmang** — kofein, pre-workout, yog' yoqqich: jami kofein kuniga 400 mg gacha.\n• **Minerallarni oraliq bilan** — temir, kalsiy, rux, magniy o'rtasida ~2 soat.\n• **Yog'da eriydiganlar** (D, A, E, K, omega-3) — yog'li ovqat bilan.\nDori ichsangiz — farmatsevt yoki shifokordan so'rang.",
    "Большинство добавок можно сочетать. Главные правила:\n• **Не дублируйте вещество** — если пьёте мультивитамины и отдельный витамин/минерал, проверьте общую дозу (особенно железо, витамины A и D, цинк).\n• **Не складывайте стимуляторы** — кофеин, предтрен, жиросжигатель: кофеина всего до 400 мг в день.\n• **Минералы — с промежутком** — между железом, кальцием, цинком и магнием ~2 часа.\n• **Жирорастворимые** (D, A, E, K, омега-3) — с едой, где есть жиры.\nЕсли принимаете лекарства — уточните у фармацевта или врача.",
    "Most supplements can be combined. The main rules:\n• **Don't double up** — with a multivitamin plus a single vitamin/mineral, check the total dose (iron, vitamins A and D, zinc especially).\n• **Don't stack stimulants** — caffeine, pre-workout, fat burner: under 400 mg of caffeine a day in total.\n• **Space minerals** — about 2 hours between iron, calcium, zinc and magnesium.\n• **Fat-soluble ones** (D, A, E, K, omega-3) — with a meal that has fat.\nOn medication — ask a pharmacist or doctor.",
)


def answer(text: str, loc: str) -> str | None:
    """The together-rule for the supplements a message names, or None when it isn't a "together" question."""
    t = nlu.normalize(text)
    both = f"{t} {t.translate(nlu.LATIN_FROM_CYR)}"
    if not TOGETHER.search(both):
        return None
    kinds = list(dict.fromkeys(nlu.concepts_in(both)))
    if "caffeine" not in kinds and COFFEE.search(both):  # coffee is the caffeine people actually stack
        kinds.append("caffeine")
    if "vitamin" in kinds and len(kinds) > 2:
        kinds.remove("vitamin")  # "vitamin d va omega" -- the generic word next to a named one
    if len(kinds) < 2:
        return None
    rules = [PAIRS[frozenset(pair)] for pair in combinations(kinds[:3], 2) if frozenset(pair) in PAIRS]
    if not rules:
        return _l(loc, *GENERAL)
    return "\n\n".join(_l(loc, *r) for r in rules[:2])
