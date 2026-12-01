"""
Second batch of long-form /blog articles (2026-12-01): BCAA, pre-workout, omega-3, vitamin D3, collagen -- the next
most-searched supplement questions in Uzbekistan. Same rules as 0006: Uzbek base fields, ru/en in `i18n`, ArticleBody
plain-text format, idempotent per slug (editors' changes are never overwritten), reverse is a no-op.
"""
from datetime import timedelta

from django.db import migrations
from django.utils import timezone

POSTS = [
    {
        "slug": "bcaa-nima-va-qanday-ichiladi",
        "title": "BCAA nima va qanday ichiladi: kimga kerak, kimga kerak emas",
        "excerpt": "BCAA (leytsin, izoleytsin, valin) nima beradi, qachon va qancha ichiladi, EAA'dan farqi va protein yetarli bo'lsa BCAA kerakmi.",
        "body": """BCAA — uchta tarmoqlangan aminokislota: leytsin, izoleytsin va valin. Ular mushak oqsilining qurilish bloklari bo'lib, ayniqsa leytsin mushak sintezini «ishga tushiradi». Sport ozuqalari ichida BCAA eng ko'p sotiladiganlardan biri, lekin hamma uchun birdek foydali emas.

BCAA nima beradi?
• Uzoq va og'ir mashg'ulotlarda charchoqni biroz kamaytiradi.
• Mashg'ulotdan keyingi mushak og'rig'ini yengillashtirishi mumkin.
• Och qoringa yoki kam ovqatlanib mashq qilganda mushakni himoya qiladi.
• Ta'mli BCAA suv ichishni osonlashtiradi — bu ham foyda.

Qancha va qachon ichiladi?
Odatda 5–10 g, mashg'ulot oldidan, davomida yoki keyin. Klassik nisbat — 2:1:1 (leytsin ikki barobar ko'p). Kukunni 400–500 ml suvga aralashtirib, mashg'ulot davomida ho'plab ichish qulay.

Protein yetarli bo'lsa BCAA kerakmi?
Halol javob: agar kuniga 1,6–2 g/kg oqsil olsangiz va mashg'ulotdan keyin protein ichsangiz, BCAA'ning qo'shimcha foydasi kichik. Proteinning har bir porsiyasida allaqachon 4–6 g BCAA bor. Batafsil: [protein qanday ichiladi](/blog/protein-qanday-ichiladi).

BCAA kimga ko'proq foydali?
• Ertalab och qoringa mashg'ulot qiladiganlar.
• Ozish davrida, kaloriya kam bo'lganda.
• 90 daqiqadan uzoq chidamlilik mashg'ulotlari (yugurish, velosport, futbol).
• Vegetarianlar va oqsilni kam yeydiganlar.

BCAA yoki EAA?
EAA — barcha 9 ta almashtirib bo'lmaydigan aminokislota, BCAA ham shu jumladan. Mushak sintezi uchun to'liq to'plam kerak, shuning uchun EAA odatda samaraliroq tanlov hisoblanadi — [EAA](/categories/eaa).

NutriZone'da [BCAA](/categories/bcaa) va [barcha aminokislotalar](/categories/aminokislotalar) original holda, turli ta'mlarda.

Muhim: buyrak yoki jigar kasalliklarida aminokislota qo'shimchalarini shifokor bilan kelishib qabul qiling.""",
        "i18n": {
            "ru": {
                "title": "Что такое BCAA и как их принимать: кому нужны, а кому нет",
                "excerpt": "Что дают BCAA (лейцин, изолейцин, валин), когда и сколько пить, чем отличаются от EAA и нужны ли BCAA, если белка хватает.",
                "body": """BCAA — три аминокислоты с разветвлённой цепью: лейцин, изолейцин и валин. Это строительные блоки мышечного белка, а лейцин «запускает» мышечный синтез. BCAA — одна из самых продаваемых добавок, но полезны они не всем одинаково.

Что дают BCAA?
• Немного снижают усталость на долгих тяжёлых тренировках.
• Могут уменьшать мышечную боль после нагрузки.
• Защищают мышцы при тренировке натощак или на дефиците.
• Вкусные BCAA помогают пить больше воды — это тоже плюс.

Сколько и когда пить?
Обычно 5–10 г до, во время или после тренировки. Классическое соотношение — 2:1:1 (лейцина вдвое больше). Удобно размешать порошок в 400–500 мл воды и пить во время занятия.

Нужны ли BCAA, если белка хватает?
Честный ответ: если вы получаете 1,6–2 г/кг белка в день и пьёте протеин после тренировки, дополнительная польза BCAA невелика. В каждой порции протеина уже есть 4–6 г BCAA. Подробнее: [как принимать протеин](/blog/protein-qanday-ichiladi).

Кому BCAA полезнее?
• Тем, кто тренируется утром натощак.
• На похудении при низкой калорийности.
• На тренировках на выносливость дольше 90 минут (бег, велоспорт, футбол).
• Вегетарианцам и тем, кто ест мало белка.

BCAA или EAA?
EAA — все 9 незаменимых аминокислот, включая BCAA. Для мышечного синтеза нужен полный набор, поэтому EAA обычно эффективнее — [EAA](/categories/eaa).

В NutriZone — [BCAA](/categories/bcaa) и [все аминокислоты](/categories/aminokislotalar), только оригинал и в разных вкусах.

Важно: при заболеваниях почек или печени согласуйте приём аминокислот с врачом.""",
            },
            "en": {
                "title": "What are BCAAs and how to take them: who needs them and who doesn't",
                "excerpt": "What BCAAs (leucine, isoleucine, valine) do, when and how much to take, how they differ from EAAs and whether you need them if your protein is high enough.",
                "body": """BCAAs are three branched-chain amino acids: leucine, isoleucine and valine. They are building blocks of muscle protein, and leucine in particular "switches on" muscle protein synthesis. BCAAs are among the best-selling supplements, but they don't help everyone equally.

What do BCAAs do?
• Slightly reduce fatigue in long, hard sessions.
• May ease muscle soreness after training.
• Protect muscle when you train fasted or in a calorie deficit.
• Flavoured BCAAs make it easier to drink more water — a bonus.

How much and when?
Usually 5–10 g before, during or after training. The classic ratio is 2:1:1 (twice as much leucine). Mix the powder in 400–500 ml of water and sip during your workout.

Do you need BCAAs if you eat enough protein?
Honestly: if you get 1.6–2 g/kg of protein a day and have a shake after training, the extra benefit of BCAAs is small. Each serving of protein already contains 4–6 g of BCAAs. More: [how to take protein](/blog/protein-qanday-ichiladi).

Who benefits most?
• People who train fasted in the morning.
• Anyone cutting on low calories.
• Endurance sessions longer than 90 minutes (running, cycling, football).
• Vegetarians and people who eat little protein.

BCAA or EAA?
EAAs are all 9 essential amino acids, BCAAs included. Muscle building needs the full set, so EAAs are usually the more effective choice — [EAA](/categories/eaa).

NutriZone carries [BCAAs](/categories/bcaa) and [all amino acids](/categories/aminokislotalar), genuine and in many flavours.

Important: with kidney or liver disease, take amino acid supplements only with your doctor's approval.""",
            },
        },
    },
    {
        "slug": "pre-workout-nima-va-qanday-ichiladi",
        "title": "Pre-workout nima va qanday ichiladi: tarkibi, dozasi va xavfsizligi",
        "excerpt": "Pre-workout (mashg'ulot oldi kompleksi) nima beradi: kofein, beta-alanin, sitrullin. Qachon ichiladi, nega badan qichiydi va kimga mumkin emas.",
        "body": """Pre-workout — mashg'ulotdan oldin energiya, fokus va «pump» uchun ichiladigan kompleks. U zalda kuchsiz kunlarni yaxshi mashg'ulotga aylantirishi mumkin, lekin to'g'ri tanlash va dozaga rioya qilish muhim.

Asosiy tarkibiy qismlar
1. Kofein
Energiya va fokus beradi, charchoqni kamaytiradi. Porsiyada odatda 150–300 mg.

2. Beta-alanin
Mushaklarda kislota to'planishini sekinlashtiradi, 1–4 daqiqalik og'ir seriyalarda chidamlilikni oshiradi. Teri qichishishi (paresteziya) — beta-alaninning zararsiz va vaqtinchalik ta'siri.

3. L-sitrullin
Qon tomirlarini kengaytiradi, «pump» va chidamlilikni oshiradi. Samarali doza — 6–8 g sitrullin yoki 8 g sitrullin malat.

4. Kreatin
Ba'zi pre-workoutlarda bor, lekin dozasi ko'pincha kam. Kreatinni alohida ichish yaxshiroq: [kreatin haqida](/blog/kreatin-qanday-ichiladi).

Qanday ichiladi?
Mashg'ulotdan 20–30 daqiqa oldin, 250–300 ml suvda. Birinchi marta yarim porsiyadan boshlang — kofeinga sezgirlik har kimda har xil. Kechki 17:00 dan keyin stimulyatorli pre-workout uyquni buzadi.

Stimulyatorli yoki stimulyatorsiz?
• Stimulyatorli — kuchli energiya, ertalabki va kunduzgi mashg'ulot uchun: [stimulyatorli](/categories/stimulyatorli).
• Stimulyatorsiz — kofeinsiz «pump», kechki mashg'ulot va kofeinga sezgirlar uchun: [stimulyatorsiz pump](/categories/stimulyatorsiz-pump).

Xavfsizlik qoidalari
• Kunlik kofein 400 mg dan oshmasin — qahva, choy va energetiklarni ham qo'shib hisoblang.
• Ikki xil pre-workoutni bir vaqtda ichmang.
• Har kuni ichsangiz, organizm ko'nikadi — haftada 3–4 marta yetarli.

NutriZone'da [barcha pre-workoutlar](/categories/pre-workout) — C4, Applied Nutrition, Olimp va boshqa brendlarning original mahsulotlari.

Muhim: yurak kasalliklari, yuqori qon bosimi, homiladorlik, emizish davrida va 18 yoshgacha stimulyatorli pre-workout qabul qilmang.""",
        "i18n": {
            "ru": {
                "title": "Что такое предтренировочный комплекс и как его принимать: состав, дозы и безопасность",
                "excerpt": "Что даёт предтрен: кофеин, бета-аланин, цитруллин. Когда пить, почему чешется кожа и кому его принимать нельзя.",
                "body": """Предтренировочный комплекс (предтрен) пьют перед тренировкой ради энергии, фокуса и «пампа». Он может превратить вялый день в хорошую тренировку, но важно правильно выбрать продукт и соблюдать дозу.

Основные компоненты
1. Кофеин
Даёт энергию и фокус, снижает усталость. В порции обычно 150–300 мг.

2. Бета-аланин
Замедляет закисление мышц и повышает выносливость в тяжёлых подходах длительностью 1–4 минуты. Покалывание кожи (парестезия) — безвредный и временный эффект бета-аланина.

3. L-цитруллин
Расширяет сосуды, усиливает «памп» и выносливость. Эффективная доза — 6–8 г цитруллина или 8 г цитруллин малата.

4. Креатин
Есть в некоторых предтренах, но часто в малой дозе. Креатин лучше принимать отдельно: [о креатине](/blog/kreatin-qanday-ichiladi).

Как принимать?
За 20–30 минут до тренировки, в 250–300 мл воды. Первый раз начните с половины порции — чувствительность к кофеину у всех разная. Стимуляторный предтрен после 17:00 мешает сну.

Со стимуляторами или без?
• Со стимуляторами — мощная энергия для утренних и дневных тренировок: [со стимуляторами](/categories/stimulyatorli).
• Без стимуляторов — «памп» без кофеина, для вечерних тренировок и чувствительных к кофеину: [памп без стимуляторов](/categories/stimulyatorsiz-pump).

Правила безопасности
• Кофеин — не более 400 мг в день с учётом кофе, чая и энергетиков.
• Не смешивайте два разных предтрена.
• При ежедневном приёме организм привыкает — достаточно 3–4 раз в неделю.

В NutriZone — [все предтренировочные комплексы](/categories/pre-workout): оригинальные C4, Applied Nutrition, Olimp и другие бренды.

Важно: не принимайте стимуляторные предтрены при болезнях сердца, повышенном давлении, беременности, кормлении грудью и до 18 лет.""",
            },
            "en": {
                "title": "What is pre-workout and how to take it: ingredients, dose and safety",
                "excerpt": "What a pre-workout does: caffeine, beta-alanine, citrulline. When to take it, why your skin tingles and who should avoid it.",
                "body": """A pre-workout is a blend you take before training for energy, focus and "pump". It can turn a flat day into a good session, but choosing the right one and sticking to the dose matters.

Key ingredients
1. Caffeine
Energy and focus, less fatigue. Usually 150–300 mg per serving.

2. Beta-alanine
Buffers muscle acidity and improves endurance in hard sets lasting 1–4 minutes. The skin tingling (paresthesia) is a harmless, temporary effect of beta-alanine.

3. L-citrulline
Widens blood vessels for a better pump and endurance. Effective dose: 6–8 g of citrulline or 8 g of citrulline malate.

4. Creatine
Some pre-workouts include it, often under-dosed. It is better taken separately: [about creatine](/blog/kreatin-qanday-ichiladi).

How to take it
20–30 minutes before training, in 250–300 ml of water. Start with half a serving — caffeine sensitivity varies. A stimulant pre-workout after 5 pm will disturb your sleep.

Stimulant or stimulant-free?
• Stimulant — strong energy for morning and daytime sessions: [stimulant pre-workouts](/categories/stimulyatorli).
• Stimulant-free — pump without caffeine, for evening training and caffeine-sensitive people: [stim-free pump](/categories/stimulyatorsiz-pump).

Safety rules
• Keep caffeine under 400 mg a day, counting coffee, tea and energy drinks.
• Never combine two pre-workouts.
• Your body adapts to daily use — 3–4 times a week is enough.

NutriZone carries [every pre-workout](/categories/pre-workout): genuine C4, Applied Nutrition, Olimp and more.

Important: avoid stimulant pre-workouts with heart disease, high blood pressure, during pregnancy or breastfeeding, and under 18.""",
            },
        },
    },
    {
        "slug": "omega-3-qanday-ichiladi",
        "title": "Omega-3 qanday ichiladi: foydasi, dozasi va sifatli baliq yog'ini tanlash",
        "excerpt": "Omega-3 (EPA va DHA) yurak, miya va bo'g'imlar uchun nima beradi, kuniga qancha kerak va yorliqda nimaga qarash kerak.",
        "body": """Omega-3 — organizm o'zi ishlab chiqara olmaydigan foydali yog' kislotalari. Eng muhimlari — EPA va DHA, ular asosan yog'li dengiz baliqlarida bo'ladi. O'zbekistonda dengiz balig'i kam iste'mol qilinadi, shuning uchun omega-3 eng foydali qo'shimchalardan biri.

Omega-3 nima beradi?
• Yurak va qon tomirlari salomatligini qo'llab-quvvatlaydi, triglitseridlarni kamaytiradi.
• Miya va ko'rish uchun muhim — DHA miya to'qimasining asosiy yog'i.
• Bo'g'imlardagi yallig'lanish va mashg'ulotdan keyingi og'riqni kamaytirishi mumkin.
• Teri va sochlar holatini yaxshilaydi.

Kuniga qancha kerak?
Umumiy salomatlik uchun — kuniga 250–500 mg EPA+DHA. Faol sportchilar ko'pincha 1–2 g EPA+DHA qabul qiladi. Yuqori dozani shifokor bilan kelishing.

Yorliqda nimaga qarash kerak?
Eng ko'p uchraydigan xato — «1000 mg baliq yog'i»ni «1000 mg omega-3» deb o'ylash. Aslida bitta 1000 mg kapsulada odatda 300 mg EPA+DHA bo'ladi. Yorliqdagi EPA va DHA miqdorini qo'shib hisoblang. Konsentrlangan (ultra, triple strength) shakllarda bu 600–900 mg gacha bo'ladi — [ultra omega](/categories/ultra-omega).

Qanday ichiladi?
Ovqat bilan, ayniqsa yog'li ovqat bilan — so'rilishi yaxshilanadi va «baliq ta'mi» kamayadi. Ochilgan qadoqni salqin joyda saqlang.

Omega-3 va D3
Ko'pchilik omega-3 ni [vitamin D3](/blog/vitamin-d3-qanday-ichiladi) bilan birga ichadi — ikkalasi ham yog'da eriydi va ko'pincha birga yetishmaydi.

NutriZone'da [omega-3](/categories/omega-3) — NOW Foods, Solgar, Carlson Labs, California Gold Nutrition va boshqa brendlar, shuningdek [bolalar uchun omega-3](/categories/bolalar-uchun-omega-3).

Muhim: qon suyultiruvchi dorilar ichsangiz yoki operatsiya oldidan omega-3 qabul qilishni shifokor bilan kelishing.""",
        "i18n": {
            "ru": {
                "title": "Как принимать омега-3: польза, дозировка и выбор качественного рыбьего жира",
                "excerpt": "Что омега-3 (EPA и DHA) дают сердцу, мозгу и суставам, сколько нужно в день и на что смотреть на этикетке.",
                "body": """Омега-3 — полезные жирные кислоты, которые организм не может синтезировать сам. Главные — EPA и DHA, их основной источник — жирная морская рыба. В Узбекистане морской рыбы едят мало, поэтому омега-3 — одна из самых полезных добавок.

Что даёт омега-3?
• Поддерживает здоровье сердца и сосудов, снижает триглицериды.
• Важна для мозга и зрения — DHA основной жир мозговой ткани.
• Может уменьшать воспаление в суставах и боль после тренировок.
• Улучшает состояние кожи и волос.

Сколько нужно в день?
Для общего здоровья — 250–500 мг EPA+DHA в день. Активные спортсмены часто принимают 1–2 г EPA+DHA. Высокие дозы согласуйте с врачом.

На что смотреть на этикетке?
Самая частая ошибка — считать «1000 мг рыбьего жира» за «1000 мг омега-3». В капсуле 1000 мг обычно около 300 мг EPA+DHA. Складывайте EPA и DHA на этикетке. В концентрированных формах (ultra, triple strength) это до 600–900 мг — [ультра омега](/categories/ultra-omega).

Как принимать?
Во время еды, особенно жирной — так лучше усваивается и меньше «рыбного» привкуса. Открытую упаковку храните в прохладном месте.

Омега-3 и D3
Многие принимают омега-3 вместе с [витамином D3](/blog/vitamin-d3-qanday-ichiladi): оба жирорастворимы и часто дефицитны одновременно.

В NutriZone — [омега-3](/categories/omega-3) от NOW Foods, Solgar, Carlson Labs, California Gold Nutrition и других брендов, а также [омега-3 для детей](/categories/bolalar-uchun-omega-3).

Важно: если вы принимаете препараты, разжижающие кровь, или готовитесь к операции, согласуйте приём омега-3 с врачом.""",
            },
            "en": {
                "title": "How to take omega-3: benefits, dose and choosing a quality fish oil",
                "excerpt": "What omega-3 (EPA and DHA) does for the heart, brain and joints, how much you need a day and what to check on the label.",
                "body": """Omega-3s are healthy fatty acids the body cannot make itself. The key ones are EPA and DHA, found mainly in oily sea fish. People in Uzbekistan eat little sea fish, which makes omega-3 one of the most useful supplements.

What does omega-3 do?
• Supports heart and blood vessel health and lowers triglycerides.
• Matters for the brain and eyes — DHA is the main fat in brain tissue.
• May reduce joint inflammation and post-training soreness.
• Improves skin and hair.

How much per day?
For general health, 250–500 mg of EPA+DHA a day. Active athletes often take 1–2 g of EPA+DHA. Discuss higher doses with your doctor.

What to check on the label
The most common mistake is reading "1000 mg fish oil" as "1000 mg omega-3". A 1000 mg capsule usually holds about 300 mg of EPA+DHA. Add up EPA and DHA on the label. Concentrated forms (ultra, triple strength) reach 600–900 mg — [ultra omega](/categories/ultra-omega).

How to take it
With food, ideally a meal with some fat — absorption improves and the "fishy" aftertaste fades. Keep an opened bottle somewhere cool.

Omega-3 and D3
Many people take omega-3 together with [vitamin D3](/blog/vitamin-d3-qanday-ichiladi): both are fat-soluble and often low at the same time.

NutriZone carries [omega-3](/categories/omega-3) from NOW Foods, Solgar, Carlson Labs, California Gold Nutrition and more, plus [omega-3 for children](/categories/bolalar-uchun-omega-3).

Important: if you take blood thinners or are preparing for surgery, agree on omega-3 with your doctor.""",
            },
        },
    },
    {
        "slug": "vitamin-d3-qanday-ichiladi",
        "title": "Vitamin D3 qanday ichiladi: yetishmovchilik belgilari, dozasi va K2 bilan birga ichish",
        "excerpt": "Nega O'zbekistonda D vitamini yetishmasligi keng tarqalgan, belgilari, kuniga necha IU ichiladi va D3+K2 kombinatsiyasi nima uchun kerak.",
        "body": """Vitamin D — suyaklar, mushaklar, immunitet va kayfiyat uchun muhim vitamin. Quyoshli O'zbekistonda ham uning yetishmasligi juda keng tarqalgan: qishda quyosh kam, yozda esa ko'pchilik kun bo'yi bino ichida bo'ladi yoki quyoshdan saqlanadi.

Yetishmovchilik belgilari
• Doimiy charchoq va holsizlik.
• Tez-tez shamollash.
• Suyak va mushak og'riqlari.
• Kayfiyat tushishi, ayniqsa qishda.
Aniq bilishning yagona yo'li — qondagi 25(OH)D tahlili. Ko'pchilik uchun me'yor 30–50 ng/ml.

Kuniga qancha ichiladi?
Kattalar uchun profilaktika dozasi odatda kuniga 1000–2000 IU. Kattalar uchun xavfsiz yuqori chegara — kuniga 4000 IU. Yetishmovchilik aniqlansa, shifokor vaqtincha yuqoriroq dozani belgilashi mumkin — o'zingiz katta doza ichmang.

Qanday ichiladi?
D3 — yog'da eriydigan vitamin, shuning uchun uni ovqat bilan, ayniqsa yog'li ovqat bilan iching. Ertalab yoki tushlikda ichish qulay. D3 (xolekalsiferol) D2 ga qaraganda samaraliroq.

Nega D3 ni K2 bilan ichishadi?
D3 kalsiy so'rilishini oshiradi, K2 esa kalsiyni suyakka yo'naltiradi. Shuning uchun D3+K2 kombinatsiyasi mashhur — [vitamin K2](/categories/vitamin-k2) va [omega + D3 + K2](/categories/omega-d3-k2).

Sportchilar uchun
D vitamini yetarli bo'lsa, mushak kuchi va tiklanish yaxshilanadi, jarohat xavfi kamayadi. [Omega-3](/blog/omega-3-qanday-ichiladi) bilan birga ichish qulay.

NutriZone'da [vitamin D3](/categories/vitamin-d3) — tabletka, kapsula va tomchi shaklida, shuningdek [bolalar uchun D3](/categories/bolalar-uchun-vitamin-d3).

Muhim: buyrak kasalligi, sarkoidoz yoki kalsiy almashinuvi buzilishida D vitaminini faqat shifokor nazoratida qabul qiling. Bolalar dozasini pediatr belgilaydi.""",
        "i18n": {
            "ru": {
                "title": "Как принимать витамин D3: признаки дефицита, дозировка и приём с K2",
                "excerpt": "Почему в Узбекистане так распространён дефицит витамина D, его признаки, сколько МЕ пить в день и зачем нужна связка D3+K2.",
                "body": """Витамин D важен для костей, мышц, иммунитета и настроения. Даже в солнечном Узбекистане его дефицит очень распространён: зимой солнца мало, а летом многие весь день проводят в помещении или прячутся от солнца.

Признаки дефицита
• Постоянная усталость и слабость.
• Частые простуды.
• Боли в костях и мышцах.
• Сниженное настроение, особенно зимой.
Точно узнать можно только по анализу крови на 25(OH)D. Для большинства норма — 30–50 нг/мл.

Сколько пить в день?
Профилактическая доза для взрослых обычно 1000–2000 МЕ в день. Безопасный верхний предел для взрослых — 4000 МЕ в день. При выявленном дефиците врач может временно назначить дозу выше — не принимайте большие дозы самостоятельно.

Как принимать?
D3 — жирорастворимый витамин, поэтому принимайте его во время еды, лучше с жирной пищей. Удобно утром или в обед. D3 (холекальциферол) эффективнее D2.

Зачем D3 вместе с K2?
D3 усиливает всасывание кальция, а K2 направляет кальций в кости. Поэтому популярна связка D3+K2 — [витамин K2](/categories/vitamin-k2) и [омега + D3 + K2](/categories/omega-d3-k2).

Для спортсменов
При достаточном уровне витамина D лучше мышечная сила и восстановление, ниже риск травм. Удобно сочетать с [омега-3](/blog/omega-3-qanday-ichiladi).

В NutriZone — [витамин D3](/categories/vitamin-d3) в таблетках, капсулах и каплях, а также [D3 для детей](/categories/bolalar-uchun-vitamin-d3).

Важно: при болезнях почек, саркоидозе или нарушениях обмена кальция принимайте витамин D только под контролем врача. Детскую дозу назначает педиатр.""",
            },
            "en": {
                "title": "How to take vitamin D3: deficiency signs, dose and taking it with K2",
                "excerpt": "Why vitamin D deficiency is so common in Uzbekistan, its signs, how many IU a day to take and why D3+K2 is a popular pairing.",
                "body": """Vitamin D matters for bones, muscles, immunity and mood. Even in sunny Uzbekistan deficiency is very common: there is little sun in winter, and in summer many people spend the day indoors or avoid the sun.

Signs of deficiency
• Constant tiredness and weakness.
• Frequent colds.
• Bone and muscle aches.
• Low mood, especially in winter.
The only way to know for sure is a 25(OH)D blood test. For most people the target is 30–50 ng/ml.

How much per day?
A typical maintenance dose for adults is 1000–2000 IU a day. The safe upper limit for adults is 4000 IU a day. If a deficiency is found, a doctor may prescribe a higher dose for a while — don't take large doses on your own.

How to take it
D3 is fat-soluble, so take it with a meal, ideally one with some fat. Morning or lunch is convenient. D3 (cholecalciferol) works better than D2.

Why take D3 with K2?
D3 increases calcium absorption and K2 helps direct that calcium into bone. That's why D3+K2 is popular — [vitamin K2](/categories/vitamin-k2) and [omega + D3 + K2](/categories/omega-d3-k2).

For athletes
Adequate vitamin D supports muscle strength and recovery and lowers injury risk. It pairs well with [omega-3](/blog/omega-3-qanday-ichiladi).

NutriZone carries [vitamin D3](/categories/vitamin-d3) as tablets, capsules and drops, plus [D3 for children](/categories/bolalar-uchun-vitamin-d3).

Important: with kidney disease, sarcoidosis or calcium metabolism disorders, take vitamin D only under medical supervision. A paediatrician sets children's doses.""",
            },
        },
    },
    {
        "slug": "kollagen-qanday-ichiladi",
        "title": "Kollagen qanday ichiladi: teri, bo'g'imlar uchun foydasi va to'g'ri dozasi",
        "excerpt": "Kollagen nima, gidrolizlangan kollagen peptidlari teri va bo'g'imlarga qanday ta'sir qiladi, kuniga necha gramm va nega C vitamini bilan ichiladi.",
        "body": """Kollagen — tanadagi eng ko'p oqsil: teri, pay, bo'g'im tog'ayi va suyaklarning asosiy qurilish materiali. 25 yoshdan keyin uning ishlab chiqarilishi har yili kamayib boradi, shuning uchun kollagen qo'shimchalari ayollar va sportchilar orasida juda mashhur.

Kollagen nima beradi?
• Teri: tadqiqotlarda 8–12 hafta ichida teri namligi va elastikligi yaxshilangani ko'rsatilgan.
• Bo'g'imlar: faol sport bilan shug'ullanuvchilarda bo'g'im og'rig'ini kamaytirishi mumkin.
• Pay va boylamlar: mashg'ulotdan oldin C vitamini bilan ichish ularning tiklanishini qo'llab-quvvatlaydi.
• Soch va tirnoqlar mustahkamroq bo'lishi mumkin.

Qaysi kollagen yaxshi?
Gidrolizlangan kollagen (kollagen peptidlari) eng yaxshi so'riladi. Turlari:
• I va III tur — teri, soch, tirnoq uchun.
• II tur — bo'g'im tog'ayi uchun.
Kukun shaklida dozani olish oson, kapsulada esa ko'p kapsula ichishga to'g'ri keladi.

Kuniga qancha va qanday ichiladi?
Odatda kuniga 5–10 g kollagen peptidlari. Vaqti muhim emas — eng muhimi har kuni ichish. Suv, sharbat, qahva yoki kokteylga qo'shish mumkin. Natija 2–3 oyda seziladi.

Nega C vitamini bilan?
C vitamini organizmda kollagen hosil bo'lishi uchun zarur. Shuning uchun ko'p mahsulotlarda u allaqachon bor, bo'lmasa — [C vitamini](/categories/vitamin-c) qo'shing.

Kollagen protein o'rnini bosadimi?
Yo'q. Kollagenda leytsin kam va u to'liq oqsil emas, shuning uchun mushak o'stirish uchun [protein](/blog/protein-qanday-ichiladi) kerak. Kollagen — teri va bo'g'imlar uchun qo'shimcha.

NutriZone'da [kollagen](/categories/kollagen) — kukun va kapsula shaklida, shuningdek [bo'g'imlar salomatligi](/categories/bogimlar-salomatligi) va [ayollar uchun](/categories/ayollar-uchun) mahsulotlar.

Muhim: baliq yoki tuxumga allergiya bo'lsa, kollagen manbasini (baliq, mol, tovuq) tekshiring. Homiladorlikda shifokor bilan maslahatlashing.""",
        "i18n": {
            "ru": {
                "title": "Как принимать коллаген: польза для кожи и суставов, правильная дозировка",
                "excerpt": "Что такое коллаген, как гидролизованные пептиды коллагена влияют на кожу и суставы, сколько граммов в день и зачем принимать с витамином C.",
                "body": """Коллаген — самый распространённый белок в организме: основной строительный материал кожи, сухожилий, суставного хряща и костей. После 25 лет его выработка снижается с каждым годом, поэтому коллаген очень популярен у женщин и спортсменов.

Что даёт коллаген?
• Кожа: в исследованиях за 8–12 недель улучшались увлажнённость и упругость кожи.
• Суставы: может уменьшать боль в суставах у активно тренирующихся.
• Связки и сухожилия: приём с витамином C перед тренировкой поддерживает их восстановление.
• Волосы и ногти могут стать крепче.

Какой коллаген лучше?
Лучше всего усваивается гидролизованный коллаген (пептиды коллагена). Типы:
• I и III тип — для кожи, волос, ногтей.
• II тип — для суставного хряща.
В порошке дозу набрать проще, а в капсулах придётся пить много капсул.

Сколько и как принимать?
Обычно 5–10 г пептидов коллагена в день. Время не важно — важно принимать ежедневно. Можно добавлять в воду, сок, кофе или коктейль. Результат заметен через 2–3 месяца.

Зачем витамин C?
Витамин C необходим для синтеза коллагена в организме. Во многих продуктах он уже есть, если нет — добавьте [витамин C](/categories/vitamin-c).

Заменяет ли коллаген протеин?
Нет. В коллагене мало лейцина и он не является полноценным белком, поэтому для роста мышц нужен [протеин](/blog/protein-qanday-ichiladi). Коллаген — дополнение для кожи и суставов.

В NutriZone — [коллаген](/categories/kollagen) в порошке и капсулах, а также товары для [здоровья суставов](/categories/bogimlar-salomatligi) и [для женщин](/categories/ayollar-uchun).

Важно: при аллергии на рыбу или яйца проверьте источник коллагена (рыба, говядина, курица). При беременности проконсультируйтесь с врачом.""",
            },
            "en": {
                "title": "How to take collagen: benefits for skin and joints and the right dose",
                "excerpt": "What collagen is, how hydrolysed collagen peptides affect skin and joints, how many grams a day and why to take it with vitamin C.",
                "body": """Collagen is the body's most abundant protein: the main building material of skin, tendons, joint cartilage and bone. Production falls every year after about 25, which is why collagen supplements are so popular with women and athletes.

What does collagen do?
• Skin: studies show better hydration and elasticity within 8–12 weeks.
• Joints: may reduce joint pain in people who train hard.
• Tendons and ligaments: taken with vitamin C before training, it supports their repair.
• Hair and nails may become stronger.

Which collagen is best?
Hydrolysed collagen (collagen peptides) is absorbed best. Types:
• Types I and III — skin, hair and nails.
• Type II — joint cartilage.
Powder makes the dose easy; with capsules you need to take many.

How much and how?
Usually 5–10 g of collagen peptides a day. Timing doesn't matter — taking it daily does. Add it to water, juice, coffee or a shake. Results show in 2–3 months.

Why vitamin C?
Vitamin C is needed to form collagen in the body. Many products already include it; if not, add [vitamin C](/categories/vitamin-c).

Does collagen replace protein?
No. Collagen is low in leucine and not a complete protein, so muscle building needs [protein](/blog/protein-qanday-ichiladi). Collagen is an add-on for skin and joints.

NutriZone carries [collagen](/categories/kollagen) as powder and capsules, plus products for [joint health](/categories/bogimlar-salomatligi) and [for women](/categories/ayollar-uchun).

Important: if you are allergic to fish or eggs, check the collagen source (fish, bovine, chicken). During pregnancy, ask your doctor first.""",
            },
        },
    },
]


def seed(apps, schema_editor):
    BlogCategory = apps.get_model("content", "BlogCategory")
    BlogPost = apps.get_model("content", "BlogPost")
    category = BlogCategory.objects.filter(slug="qollanmalar").first()
    now = timezone.now()
    for i, post in enumerate(POSTS):
        if BlogPost.objects.filter(slug=post["slug"]).exists():
            continue
        BlogPost.objects.create(
            category=category, slug=post["slug"], title=post["title"], excerpt=post["excerpt"], body=post["body"],
            i18n=post["i18n"], status="published", published_at=now - timedelta(minutes=30 * i),
        )


class Migration(migrations.Migration):
    dependencies = [("content", "0006_seed_seo_articles")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
