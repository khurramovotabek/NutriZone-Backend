"""
First long-form articles for /blog (2026-12-01 SEO round): the blog was empty while the queries people in Uzbekistan
type most ("protein qanday ichiladi", "креатин как принимать", "где купить спортпит в Ташкенте", ...) need full
answers to rank. Uzbek in the base fields, Russian / English in `i18n`. Bodies use ArticleBody's plain-text format
(short line = heading, "•" = list, "Muhim:" = note, "[label](/path)" = internal link).

Idempotent: a post whose slug already exists is left alone, so editors may change or unpublish these in the
dashboard and a re-run never overwrites them. Reverse is a no-op.
"""
from datetime import timedelta

from django.db import migrations
from django.utils import timezone

CATEGORY = {
    "slug": "qollanmalar",
    "name": "Qo'llanmalar",
    "i18n": {"ru": {"name": "Руководства"}, "en": {"name": "Guides"}},
}

POSTS = [
    # 1 ---------------------------------------------------------------------------------------------------------------
    {
        "slug": "protein-qanday-ichiladi",
        "title": "Protein qanday ichiladi: miqdori, vaqti va qaysi turini tanlash (2026 qo'llanma)",
        "excerpt": "Protein nima, kuniga qancha kerak, qachon ichiladi va whey, izolyat, kazein farqi. Toshkentda original protein tanlash bo'yicha to'liq qo'llanma.",
        "body": """Protein (oqsil) — mushaklar uchun asosiy qurilish materiali. Sport proteini esa sut, tuxum yoki o'simlikdan olingan tozalangan oqsil kukuni: bir porsiyada 20–30 g sifatli oqsil, kam yog' va kam uglevod. U ovqatning o'rnini bosmaydi, balki kundalik oqsil me'yoriga yetishni osonlashtiradi.

Kuniga qancha protein kerak?
Mushak o'stirish va kuch mashg'ulotlari uchun ilmiy tavsiya — tana vaznining har bir kilogrammiga 1,6–2,2 g oqsil. 75 kg og'irlikdagi odamga kuniga taxminan 120–165 g oqsil kerak bo'ladi. Uning asosiy qismi go'sht, tuxum, tvorog, baliq va dukkaklilardan keladi, yetishmayotgan 30–60 g ni esa 1–2 porsiya protein kokteyli bilan to'ldirish qulay.

Protein qachon ichiladi?
• Mashg'ulotdan keyin 1–2 soat ichida — eng ommabop vaqt.
• Nonushtada, agar ertalabki ovqatda oqsil kam bo'lsa.
• Ovqatlar orasida, uzoq tanaffus bo'lganda.
• Kechasi uxlashdan oldin — sekin so'riladigan kazein.
Eng muhimi — kunlik umumiy miqdor. Aniq daqiqani emas, kun davomida oqsilni 3–5 marta teng taqsimlashni o'ylang.

Qanday tayyorlanadi?
Bir o'lchov qoshiq (odatda 30 g) kukunni 250–300 ml suv yoki sutga solib, shakerda 10–15 soniya chayqating. Suvda — yengilroq va tez so'riladi, sutda — to'yimliroq va mazaliroq. Issiq suvga solmang: kukun ivib qoladi.

Protein turlari: qaysi birini tanlash kerak?
1. Whey (zardob) konsentrati
Eng ommabop va hamyonbop tur. Taxminan 70–80% oqsil, ta'mi yaxshi. Ko'pchilik uchun birinchi tanlov — [whey proteinlar](/categories/whey-protein).

2. Izolyat
90% va undan ko'p oqsil, laktoza va yog' deyarli yo'q. Sut yoqmaydiganlar va quruqlash davri uchun mos — [izolyatlar](/categories/izolyat).

3. Gidrolizat
Oldindan qisman parchalangan, eng tez so'riladi. Narxi yuqoriroq — [gidrolizatlar](/categories/gidrolizat).

4. Kazein
Sekin so'riladi, 6–7 soat davomida aminokislota beradi. Kechqurun ichish uchun ideal — [kazein](/categories/kazein).

5. O'simlik proteini
No'xat, guruch yoki soya oqsili. Vegetarianlar va sutga allergiyasi borlar uchun — [vegan protein](/categories/vegan-protein).

Proteinning zarari bormi?
Sog'lom odam uchun tavsiya etilgan miqdorda sport proteini xavfsiz — bu oddiy oziq-ovqat oqsili. Buyrak kasalligi bo'lsa yoki shifokor oqsilni cheklagan bo'lsa, avval mutaxassis bilan maslahatlashing. Ko'p ichish «tezroq mushak» bermaydi: ortiqcha oqsil shunchaki energiyaga aylanadi.

Original proteinni qanday tanlash kerak?
• Rasmiy yetkazib beruvchidan sotuvchi do'kondan oling.
• Qadoqdagi partiya raqami va yaroqlilik muddatini tekshiring.
• Juda arzon narx — qalbaki mahsulotning birinchi belgisi.
Batafsil: [original sport ozuqasini qalbakidan qanday ajratish mumkin](/blog/original-sport-ozuqasini-qanday-ajratish).

NutriZone katalogida Optimum Nutrition, Olimp, OstroVit, Rule 1, Maxler, MyProtein va boshqa brendlarning [barcha proteinlari](/categories/proteinlar) bor. Toshkent bo'ylab tez yetkazib beramiz, viloyatlarga esa pochta orqali jo'natamiz, har bir xariddan NutriZone Coins bonuslari to'planadi. 1 mln so'mdan ortiq protein yoki gainer xaridiga brendli shaker sovg'a qilinadi.

Muhim: sport ozuqasi dori emas. Surunkali kasallik, homiladorlik yoki emizish davrida qabul qilishdan oldin shifokor bilan maslahatlashing.""",
        "i18n": {
            "ru": {
                "title": "Как принимать протеин: дозировка, время и какой выбрать (гид 2026)",
                "excerpt": "Что такое протеин, сколько нужно в день, когда пить и чем отличаются сывороточный, изолят и казеин. Полный гид по выбору оригинального протеина в Ташкенте.",
                "body": """Протеин (белок) — главный строительный материал для мышц. Спортивный протеин — это очищенный белковый порошок из молока, яиц или растений: 20–30 г качественного белка в порции при минимуме жиров и углеводов. Он не заменяет еду, а помогает добрать дневную норму белка.

Сколько протеина нужно в день?
Для роста мышц и силовых тренировок научная рекомендация — 1,6–2,2 г белка на килограмм веса. Человеку весом 75 кг нужно примерно 120–165 г белка в день. Основную часть дают мясо, яйца, творог, рыба и бобовые, а недостающие 30–60 г удобно добрать 1–2 протеиновыми коктейлями.

Когда пить протеин?
• В течение 1–2 часов после тренировки — самое популярное время.
• На завтрак, если в нём мало белка.
• Между приёмами пищи при длинном перерыве.
• Перед сном — медленный казеин.
Главное — общее количество за день. Распределяйте белок на 3–5 приёмов, а не гонитесь за «белковым окном».

Как приготовить?
Одну мерную ложку (обычно 30 г) смешайте с 250–300 мл воды или молока и встряхните в шейкере 10–15 секунд. На воде — легче и быстрее усваивается, на молоке — сытнее и вкуснее. Не используйте горячую воду: порошок свернётся.

Виды протеина: какой выбрать?
1. Сывороточный концентрат
Самый популярный и доступный вариант: 70–80% белка, хороший вкус. Первый выбор для большинства — [сывороточные протеины](/categories/whey-protein).

2. Изолят
90% белка и больше, почти без лактозы и жиров. Для тех, кто плохо переносит молоко, и для сушки — [изоляты](/categories/izolyat).

3. Гидролизат
Частично расщеплён заранее, усваивается быстрее всех. Стоит дороже — [гидролизаты](/categories/gidrolizat).

4. Казеин
Усваивается медленно, отдаёт аминокислоты 6–7 часов. Идеален на ночь — [казеин](/categories/kazein).

5. Растительный протеин
Гороховый, рисовый или соевый белок. Для вегетарианцев и при аллергии на молоко — [веганский протеин](/categories/vegan-protein).

Вреден ли протеин?
Для здорового человека в рекомендуемых дозах спортивный протеин безопасен — это обычный пищевой белок. При болезнях почек или если врач ограничил белок, сначала проконсультируйтесь со специалистом. Больше протеина не значит «быстрее мышцы»: лишний белок просто идёт в энергию.

Как выбрать оригинальный протеин?
• Покупайте в магазине, который работает с официальными поставщиками.
• Проверяйте номер партии и срок годности на упаковке.
• Слишком низкая цена — первый признак подделки.
Подробнее: [как отличить оригинальное спортпитание от подделки](/blog/original-sport-ozuqasini-qanday-ajratish).

В каталоге NutriZone — [все протеины](/categories/proteinlar) Optimum Nutrition, Olimp, OstroVit, Rule 1, Maxler, MyProtein и других брендов. Быстрая доставка по Ташкенту, отправка в регионы почтой, NutriZone Coins с каждой покупки. К заказу протеина или гейнера от 1 млн сум — фирменный шейкер в подарок.

Важно: спортивное питание — не лекарство. При хронических заболеваниях, беременности и кормлении грудью проконсультируйтесь с врачом.""",
            },
            "en": {
                "title": "How to take protein powder: dose, timing and which type to choose (2026 guide)",
                "excerpt": "What protein powder is, how much you need a day, when to drink it and how whey, isolate and casein differ. A complete guide to choosing genuine protein in Tashkent.",
                "body": """Protein is the main building material of muscle. Protein powder is purified protein from milk, eggs or plants: 20–30 g of quality protein per serving with little fat or carbohydrate. It does not replace meals; it makes your daily protein target easier to reach.

How much protein do you need a day?
For muscle gain and strength training the research-based target is 1.6–2.2 g of protein per kilogram of body weight. A 75 kg person needs roughly 120–165 g a day. Most of it should come from meat, eggs, cottage cheese, fish and legumes; one or two shakes conveniently cover the missing 30–60 g.

When should you drink protein?
• Within 1–2 hours after training — the most popular time.
• At breakfast, if your morning meal is low in protein.
• Between meals when there is a long gap.
• Before bed — slow-digesting casein.
What matters most is the daily total. Spread protein over 3–5 meals instead of chasing an "anabolic window".

How to mix it
Mix one scoop (usually 30 g) with 250–300 ml of water or milk and shake for 10–15 seconds. Water makes it lighter and faster to digest, milk makes it more filling and tastier. Avoid hot water: the powder clumps.

Types of protein: which to choose?
1. Whey concentrate
The most popular and affordable type: 70–80% protein and a good taste. The first choice for most people — [whey protein](/categories/whey-protein).

2. Isolate
90% protein or more with almost no lactose or fat. For people who don't tolerate milk well and for cutting — [whey isolates](/categories/izolyat).

3. Hydrolysate
Partly pre-digested and absorbed fastest. Costs more — [hydrolysates](/categories/gidrolizat).

4. Casein
Digests slowly and releases amino acids for 6–7 hours. Ideal at night — [casein](/categories/kazein).

5. Plant protein
Pea, rice or soy protein. For vegetarians and people with a milk allergy — [vegan protein](/categories/vegan-protein).

Is protein powder harmful?
For a healthy person in recommended amounts protein powder is safe — it is ordinary food protein. If you have kidney disease or your doctor limits protein, ask a specialist first. More protein does not mean faster muscle: the excess is simply burned for energy.

How to choose genuine protein
• Buy from a shop that works with official suppliers.
• Check the batch number and expiry date on the tub.
• A price that is too low is the first sign of a fake.
More: [how to tell genuine sports nutrition from a fake](/blog/original-sport-ozuqasini-qanday-ajratish).

The NutriZone catalogue has [every protein](/categories/proteinlar) from Optimum Nutrition, Olimp, OstroVit, Rule 1, Maxler, MyProtein and other brands. Fast delivery across Tashkent, shipping to the regions, NutriZone Coins on every purchase, and a free branded shaker with protein or gainer orders over 1 million sum.

Important: sports nutrition is not medicine. If you have a chronic condition, are pregnant or breastfeeding, talk to your doctor first.""",
            },
        },
    },
    # 2 ---------------------------------------------------------------------------------------------------------------
    {
        "slug": "kreatin-qanday-ichiladi",
        "title": "Kreatin qanday ichiladi: foydasi, zarari va to'g'ri dozasi",
        "excerpt": "Kreatin monogidrat nima beradi, kuniga necha gramm ichiladi, yuklama davri kerakmi va kreatin zararlimi — ilmiy dalillarga asoslangan qisqa qo'llanma.",
        "body": """Kreatin — dunyodagi eng ko'p o'rganilgan va samaradorligi isbotlangan sport qo'shimchasi. U mushaklarda energiya zaxirasini (fosfokreatin) oshiradi, shu sababli qisqa va kuchli harakatlarda — shtanga, sprint, sakrash — ko'proq takror va og'irroq vazn bajarish mumkin bo'ladi.

Kreatin nima beradi?
• Kuch va portlovchi quvvat oshadi.
• Mashg'ulot hajmi ortadi, natijada mushak tezroq o'sadi.
• Seriyalar orasida tiklanish yaxshilanadi.
• Mushaklar suv hisobiga to'laroq ko'rinadi — bu yog' emas.

Kuniga qancha kreatin ichiladi?
Standart doza — kuniga 3–5 g kreatin monogidrat, har kuni, mashg'ulot bo'lmagan kunlarda ham. Mushaklar 3–4 haftada to'liq to'yinadi. Tezroq natija xohlasangiz, 5–7 kun davomida kuniga 20 g (4 × 5 g) «yuklama» qilish mumkin, lekin bu shart emas.

Qachon ichish kerak?
Vaqt unchalik muhim emas — eng muhimi har kuni ichish. Qulaylik uchun mashg'ulotdan keyin protein yoki sharbat bilan qo'shib ichish mumkin. Kunlik suv iste'molini 2–3 litrga yetkazing.

Kreatin turlari
1. Kreatin monogidrat
Eng ko'p tadqiq qilingan, eng arzon va eng samarali. Agar bitta tanlash kerak bo'lsa — aynan shu: [kreatin monogidrat](/categories/kreatin-monogidrat).

2. Kreatin HCl
Kichikroq doza, oshqozonga yengilroq deb hisoblanadi. Monogidrat noqulaylik bergan holatlarda tanlanadi — [kreatin HCl](/categories/kreatin-hcl).

3. Kre-Alkalyn va boshqalar
Marketing ko'p, lekin monogidratdan ustunligi isbotlanmagan.

Kreatin zararlimi?
Sog'lom odamlarda kuniga 3–5 g kreatin 5 yildan ortiq tadqiqotlarda xavfsiz deb topilgan. U steroid emas, gormonlarga ta'sir qilmaydi va sochni to'kmaydi degan xulosaga kelingan. Dastlabki haftalarda 1–2 kg vazn ortishi — mushaklarda saqlangan suv. Buyrak kasalligi bo'lsa, shifokor bilan maslahatlashing.

Kreatinni kurs bilan ichish kerakmi?
Yo'q. Tanaffus qilish ilmiy jihatdan shart emas, uzluksiz ichish mumkin. To'xtatsangiz, darajasi 4–6 haftada asl holiga qaytadi.

Kimga kreatin kerak?
• Kuch sporti, bodibilding va fitnes bilan shug'ullanuvchilar.
• Futbol, kurash, boks kabi sprint va portlovchi harakatli sportlar.
• Go'sht kam yeydigan va vegetarianlar — ularda samarasi kuchliroq.

NutriZone'da [barcha kreatinlar](/categories/kreatin) — Optimum Nutrition, Olimp, OstroVit, Nutricost va boshqa brendlarning original mahsulotlari. Kreatinni [protein](/blog/protein-qanday-ichiladi) bilan birga olish eng mashhur kombinatsiya.

Muhim: tavsiya etilgan dozadan oshirmang. Surunkali kasallik bo'lsa, qabul qilishdan oldin shifokor bilan maslahatlashing.""",
        "i18n": {
            "ru": {
                "title": "Как принимать креатин: польза, вред и правильная дозировка",
                "excerpt": "Что даёт креатин моногидрат, сколько граммов пить в день, нужна ли загрузка и вреден ли креатин — короткий гид на основе научных данных.",
                "body": """Креатин — самая изученная спортивная добавка с доказанной эффективностью. Он повышает запас энергии в мышцах (фосфокреатин), поэтому в коротких мощных усилиях — штанга, спринт, прыжки — получается больше повторений и больший рабочий вес.

Что даёт креатин?
• Растут сила и взрывная мощность.
• Увеличивается объём тренировки, а значит быстрее растут мышцы.
• Улучшается восстановление между подходами.
• Мышцы выглядят полнее за счёт воды — это не жир.

Сколько креатина пить в день?
Стандартная доза — 3–5 г креатина моногидрата каждый день, включая дни отдыха. Мышцы полностью насыщаются за 3–4 недели. Для быстрого эффекта можно сделать «загрузку» — 20 г в день (4 × 5 г) в течение 5–7 дней, но это не обязательно.

Когда принимать?
Время почти не важно — важно принимать ежедневно. Удобно пить после тренировки вместе с протеином или соком. Доведите потребление воды до 2–3 литров в день.

Виды креатина
1. Креатин моногидрат
Самый изученный, самый дешёвый и самый эффективный. Если выбирать один — именно его: [креатин моногидрат](/categories/kreatin-monogidrat).

2. Креатин HCl
Меньшая доза, считается мягче для желудка. Выбирают, если моногидрат вызывает дискомфорт — [креатин HCl](/categories/kreatin-hcl).

3. Kre-Alkalyn и другие
Много маркетинга, но преимущество над моногидратом не доказано.

Вреден ли креатин?
У здоровых людей 3–5 г креатина в день признаны безопасными в исследованиях длительностью более 5 лет. Это не стероид: он не влияет на гормоны, а связь с выпадением волос не подтверждена. Прибавка 1–2 кг в первые недели — это вода в мышцах. При болезнях почек проконсультируйтесь с врачом.

Нужно ли пить креатин курсами?
Нет. Перерывы научно не обязательны, принимать можно постоянно. После отмены уровень креатина возвращается к исходному за 4–6 недель.

Кому нужен креатин?
• Силовые виды спорта, бодибилдинг, фитнес.
• Футбол, борьба, бокс и другие виды со спринтами и рывками.
• Тем, кто ест мало мяса, и вегетарианцам — у них эффект сильнее.

В NutriZone — [все креатины](/categories/kreatin): оригинальная продукция Optimum Nutrition, Olimp, OstroVit, Nutricost и других брендов. Креатин вместе с [протеином](/blog/protein-qanday-ichiladi) — самая популярная связка.

Важно: не превышайте рекомендуемую дозу. При хронических заболеваниях проконсультируйтесь с врачом перед приёмом.""",
            },
            "en": {
                "title": "How to take creatine: benefits, side effects and the right dose",
                "excerpt": "What creatine monohydrate does, how many grams a day, whether you need a loading phase and whether creatine is harmful — a short evidence-based guide.",
                "body": """Creatine is the most researched sports supplement with proven results. It raises the energy store in muscle (phosphocreatine), so in short, powerful efforts — lifting, sprinting, jumping — you can do more reps with heavier weight.

What does creatine do?
• More strength and explosive power.
• Higher training volume, so muscle grows faster.
• Better recovery between sets.
• Fuller-looking muscles thanks to water — not fat.

How much creatine per day?
The standard dose is 3–5 g of creatine monohydrate every day, rest days included. Muscles are fully saturated in 3–4 weeks. For a faster effect you can "load" with 20 g a day (4 × 5 g) for 5–7 days, but it is optional.

When to take it
Timing barely matters — taking it daily does. It is convenient after training with your protein or juice. Drink 2–3 litres of water a day.

Types of creatine
1. Creatine monohydrate
The most studied, cheapest and most effective form. If you pick one, pick this: [creatine monohydrate](/categories/kreatin-monogidrat).

2. Creatine HCl
A smaller dose, considered easier on the stomach. Chosen when monohydrate causes discomfort — [creatine HCl](/categories/kreatin-hcl).

3. Kre-Alkalyn and others
Lots of marketing, no proven advantage over monohydrate.

Is creatine harmful?
In healthy people 3–5 g a day has been found safe in studies lasting more than 5 years. It is not a steroid: it does not affect hormones, and a link to hair loss has not been confirmed. Gaining 1–2 kg in the first weeks is water stored in muscle. If you have kidney disease, talk to your doctor.

Do you need to cycle creatine?
No. Breaks are not required; you can take it continuously. After stopping, levels return to baseline in 4–6 weeks.

Who benefits from creatine?
• Strength sports, bodybuilding and fitness.
• Football, wrestling, boxing and other sports with sprints and bursts.
• People who eat little meat and vegetarians — the effect is stronger.

NutriZone carries [every creatine](/categories/kreatin): genuine Optimum Nutrition, Olimp, OstroVit, Nutricost and more. Creatine with [protein](/blog/protein-qanday-ichiladi) is the most popular combination.

Important: do not exceed the recommended dose. If you have a chronic condition, talk to your doctor before taking it.""",
            },
        },
    },
    # 3 ---------------------------------------------------------------------------------------------------------------
    {
        "slug": "gainer-yoki-protein",
        "title": "Gainer yoki protein: vazn olish uchun qaysi biri kerak?",
        "excerpt": "Gainer va protein farqi, ozg'in odamlar uchun qaysi biri samarali, gainer qanday ichiladi va semirib ketmaslik uchun nimalarga e'tibor berish kerak.",
        "body": """Zalga yangi kelganlarning eng ko'p beradigan savoli: «Menga gainer kerakmi yoki protein?» Javob maqsadingizga va tana tuzilishingizga bog'liq.

Gainer nima?
Gainer — uglevod va oqsil aralashmasi. Bir porsiyada 600–1200 kkal, 30–50 g oqsil va 100–250 g uglevod bo'ladi. Uning vazifasi — kaloriyani ko'paytirish, ya'ni ovqat bilan yetarli energiya ololmaydiganlarga vazn olishda yordam berish.

Protein nima?
Protein — deyarli toza oqsil: porsiyada 100–130 kkal va 20–30 g oqsil. U mushak tiklanishi uchun oqsil beradi, lekin kaloriyani deyarli oshirmaydi. Batafsil: [protein qanday ichiladi](/blog/protein-qanday-ichiladi).

Kimga gainer kerak?
• Ozg'in, tez metabolizmli (ektomorf), ko'p yesa ham semirmaydiganlar.
• Kuniga 3 mahal to'yib ovqatlanishga vaqti yoki ishtahasi yo'qlar.
• Og'ir jismoniy mehnat yoki kuniga 2 marta mashg'ulot qiladiganlar.

Kimga protein yaxshiroq?
• Vazni normal yoki ortiqcha bo'lganlar.
• Quruqlash yoki ozish davridagilar.
• Kaloriyani ovqatdan yetarli olib, faqat oqsil yetishmayotganlar.

Gainer qanday ichiladi?
Boshida yarim porsiyadan boshlang — oshqozon ko'nikishi kerak. Mashg'ulotdan keyin va ovqatlar orasida ichiladi. Haftasiga 0,3–0,5 kg vazn ortishi — sifatli o'sish; undan tez bo'lsa, yog' ham to'planayotgan bo'ladi, dozani kamaytiring.

Gainer turlari
1. Klassik mass gainer
Ko'p kaloriya, ko'p uglevod. Juda ozg'inlar uchun — [mass gainerlar](/categories/mass-gainer).

2. Lean gainer
Oqsil ulushi yuqoriroq, shakar kamroq. Ortiqcha yog'siz «toza» vazn olish uchun — [lean gainerlar](/categories/lean-gainer).

Ikkalasini birga ichsa bo'ladimi?
Ha. Masalan, mashg'ulotdan keyin gainer, kechqurun esa protein yoki kazein. Asosiysi — kunlik kaloriya va oqsil maqsadingizga mos bo'lishi.

Xulosa
Vazn ololmayotgan bo'lsangiz — gainer. Mushakni yog'siz o'stirmoqchi yoki ozmoqchi bo'lsangiz — protein. Ikkala holatda ham [kreatin](/blog/kreatin-qanday-ichiladi) natijani tezlashtiradi.

NutriZone'da [barcha gainerlar](/categories/geynerlar) va [proteinlar](/categories/proteinlar) original holda. 1 mln so'mdan ortiq gainer yoki protein xaridiga shaker sovg'a.

Muhim: gainer ovqatning o'rnini to'liq bosmaydi. Qandli diabet yoki boshqa kasalliklarda shifokor bilan maslahatlashing.""",
        "i18n": {
            "ru": {
                "title": "Гейнер или протеин: что выбрать для набора веса?",
                "excerpt": "Чем гейнер отличается от протеина, что эффективнее худым, как пить гейнер и как не набрать лишний жир.",
                "body": """Самый частый вопрос новичков в зале: «Мне нужен гейнер или протеин?» Ответ зависит от вашей цели и телосложения.

Что такое гейнер?
Гейнер — смесь углеводов и белка. В порции 600–1200 ккал, 30–50 г белка и 100–250 г углеводов. Его задача — добавить калорий тем, кто не может получить достаточно энергии из обычной еды.

Что такое протеин?
Протеин — почти чистый белок: 100–130 ккал и 20–30 г белка в порции. Он даёт белок для восстановления мышц, но почти не добавляет калорий. Подробнее: [как принимать протеин](/blog/protein-qanday-ichiladi).

Кому нужен гейнер?
• Худым людям с быстрым метаболизмом (эктоморфам), которые не набирают вес, даже много едя.
• Тем, у кого нет времени или аппетита полноценно есть 3 раза в день.
• При тяжёлой физической работе или двух тренировках в день.

Кому лучше протеин?
• При нормальном или избыточном весе.
• На сушке или при похудении.
• Если калорий из еды хватает, а не хватает только белка.

Как пить гейнер?
Начните с половины порции — желудку нужно привыкнуть. Пейте после тренировки и между приёмами пищи. Прибавка 0,3–0,5 кг в неделю — качественный набор; если быстрее, копится и жир — уменьшите дозу.

Виды гейнеров
1. Классический масс-гейнер
Много калорий и углеводов. Для очень худых — [масс-гейнеры](/categories/mass-gainer).

2. Lean gainer
Больше белка, меньше сахара. Для «чистого» набора без лишнего жира — [lean-гейнеры](/categories/lean-gainer).

Можно ли пить вместе?
Да. Например, гейнер после тренировки, а вечером протеин или казеин. Главное — чтобы дневные калории и белок соответствовали цели.

Итог
Не получается набрать вес — гейнер. Хотите расти без жира или худеть — протеин. В обоих случаях [креатин](/blog/kreatin-qanday-ichiladi) ускоряет результат.

В NutriZone — [все гейнеры](/categories/geynerlar) и [протеины](/categories/proteinlar), только оригинал. К заказу гейнера или протеина от 1 млн сум — шейкер в подарок.

Важно: гейнер не заменяет полноценное питание. При диабете и других заболеваниях проконсультируйтесь с врачом.""",
            },
            "en": {
                "title": "Mass gainer or protein: which one do you need to gain weight?",
                "excerpt": "How a mass gainer differs from protein, which works better for skinny people, how to take a gainer and how to avoid gaining excess fat.",
                "body": """The most common question from gym beginners: "Do I need a gainer or protein?" The answer depends on your goal and body type.

What is a mass gainer?
A gainer is a mix of carbohydrates and protein: 600–1200 kcal, 30–50 g of protein and 100–250 g of carbohydrate per serving. Its job is to add calories for people who cannot get enough energy from regular food.

What is protein powder?
Protein powder is almost pure protein: 100–130 kcal and 20–30 g of protein per serving. It supports muscle recovery but adds few calories. More: [how to take protein](/blog/protein-qanday-ichiladi).

Who needs a gainer?
• Skinny people with a fast metabolism (ectomorphs) who don't gain weight even when eating a lot.
• People without the time or appetite for three full meals a day.
• Heavy physical work or two training sessions a day.

Who is better off with protein?
• People at a normal weight or overweight.
• Anyone cutting or losing weight.
• Those who get enough calories from food and only lack protein.

How to take a gainer
Start with half a serving so your stomach can adapt. Drink it after training and between meals. Gaining 0.3–0.5 kg a week is quality growth; faster than that means fat is building up too, so reduce the dose.

Types of gainer
1. Classic mass gainer
Lots of calories and carbs. For very skinny people — [mass gainers](/categories/mass-gainer).

2. Lean gainer
More protein, less sugar. For "clean" gains without excess fat — [lean gainers](/categories/lean-gainer).

Can you take both?
Yes. For example a gainer after training and protein or casein in the evening. What matters is that daily calories and protein match your goal.

The bottom line
Can't gain weight — choose a gainer. Want lean muscle or fat loss — choose protein. In both cases [creatine](/blog/kreatin-qanday-ichiladi) speeds up results.

NutriZone has [every gainer](/categories/geynerlar) and [protein](/categories/proteinlar), all genuine, with a free shaker on gainer or protein orders over 1 million sum.

Important: a gainer does not fully replace food. With diabetes or other conditions, talk to your doctor.""",
            },
        },
    },
    # 4 ---------------------------------------------------------------------------------------------------------------
    {
        "slug": "original-sport-ozuqasini-qanday-ajratish",
        "title": "Original sport ozuqasini qalbakidan qanday ajratish mumkin: 9 belgi",
        "excerpt": "O'zbekistonda qalbaki protein va kreatin ko'p. Qadoq, muhr, partiya raqami, ta'm va narx bo'yicha originalni tekshirishning 9 ta amaliy usuli.",
        "body": """Sport ozuqasi bozori o'sgani sari qalbaki mahsulotlar ham ko'paydi. Qalbaki protein yaxshi holatda shunchaki foydasiz bo'ladi, yomon holatda esa sog'liqqa zarar yetkazishi mumkin: noma'lum xomashyo, yashirin stimulyatorlar, noto'g'ri saqlash. Mana xarid paytida tekshirish mumkin bo'lgan 9 ta belgi.

1. Narx haddan tashqari arzon
Original mahsulot importi, bojxona va logistikasi qimmat turadi. Narx bozordagidan 30–40% arzon bo'lsa — bu birinchi ogohlantirish.

2. Himoya muhri (folga)
Qopqoq ostidagi folga tekis, mahkam yopishgan va brend logotipi bilan bo'lishi kerak. Qiyshiq, ko'pikli yoki umuman yo'q muhr — xavf belgisi.

3. Partiya raqami va yaroqlilik muddati
Ular odatda bo'yoq bilan emas, lazer yoki shtamp bilan bosiladi va qadoqning boshqa matnlaridan alohida turadi. O'chirilgan, ustidan yopishtirilgan yoki ikki xil sanali qadoqdan saqlaning.

4. Shtrix-kod va QR-kod
Ko'p brendlar (Optimum Nutrition, Olimp, OstroVit va boshqalar) mahsulotni rasmiy saytda tekshirish imkonini beradi. Kod ishlamasa yoki boshqa mahsulotga olib borsa — shubhalaning.

5. Yorliq sifati
Xira bosma, imlo xatolari, noto'g'ri shrift yoki yopishtirilgan qo'shimcha yorliq ostida boshqa matn — qalbakining tipik belgilari.

6. Kukunning holati
Original protein bir xil rangda, yaxshi eriydi va kesak bo'lmaydi. Qattiq kesaklar, g'alati hid yoki suvda umuman erimaslik — sifatsiz xomashyo belgisi.

7. O'lchov qoshig'i
Qoshiq odatda kukun ustida yotadi. Qoshiq yo'qligi yoki boshqa brend qoshig'i — qayta qadoqlash belgisi bo'lishi mumkin.

8. Og'irlik
Qadoqdagi og'irlik va haqiqiy vazn mos kelishi kerak. Do'konda tortib berishlarini so'rash mumkin.

9. Sotuvchining obro'si
Rasmiy yetkazib beruvchilar bilan ishlaydigan, manzili, filiallari va chek beradigan do'kondan oling. Instagram'dagi «faqat Direct orqali» sotuvchilar xavfliroq.

NutriZone qanday kafolat beradi?
• Mahsulotlar rasmiy yetkazib beruvchilardan keladi va [filiallarimizda](/stores) qabul qilinadi.
• Har bir xarid uchun elektron chek beriladi.
• Qadoq shikastlangan yoki muhri buzilgan bo'lsa — almashtiramiz.
• Har bir mahsulot sahifasida tarkib, kelib chiqish mamlakati va brend ma'lumotlari ko'rsatilgan.

Xarid oldidan [proteinlar](/categories/proteinlar) va [kreatinlar](/categories/kreatin) bo'yicha qo'llanmalarimizni o'qing: [protein qanday ichiladi](/blog/protein-qanday-ichiladi), [kreatin qanday ichiladi](/blog/kreatin-qanday-ichiladi).

Muhim: qalbaki deb gumon qilgan mahsulotni iste'mol qilmang va sotuvchidan hujjatlarini so'rang.""",
        "i18n": {
            "ru": {
                "title": "Как отличить оригинальное спортпитание от подделки: 9 признаков",
                "excerpt": "В Узбекистане много поддельного протеина и креатина. 9 практических способов проверить оригинальность по упаковке, пломбе, номеру партии, вкусу и цене.",
                "body": """С ростом рынка спортивного питания растёт и число подделок. Поддельный протеин в лучшем случае бесполезен, а в худшем вредит здоровью: неизвестное сырьё, скрытые стимуляторы, неправильное хранение. Вот 9 признаков, которые можно проверить при покупке.

1. Слишком низкая цена
Импорт, таможня и логистика оригинала стоят дорого. Если цена на 30–40% ниже рынка — это первый тревожный сигнал.

2. Защитная мембрана (фольга)
Фольга под крышкой должна быть ровной, плотно приклеенной и с логотипом бренда. Кривая, пузырчатая или отсутствующая мембрана — признак риска.

3. Номер партии и срок годности
Обычно нанесены лазером или штампом, отдельно от остального текста. Избегайте упаковок со стёртыми, заклеенными или двумя разными датами.

4. Штрих-код и QR-код
Многие бренды (Optimum Nutrition, Olimp, OstroVit и другие) позволяют проверить продукт на официальном сайте. Если код не работает или ведёт на другой товар — насторожитесь.

5. Качество этикетки
Блёклая печать, опечатки, «не тот» шрифт или наклейка, под которой другой текст — типичные признаки подделки.

6. Состояние порошка
Оригинальный протеин однородного цвета, хорошо растворяется и без комков. Твёрдые комки, странный запах или плохое растворение — признак некачественного сырья.

7. Мерная ложка
Ложка обычно лежит сверху порошка. Её отсутствие или ложка другого бренда может говорить о перефасовке.

8. Вес
Вес на упаковке должен совпадать с фактическим. В магазине можно попросить взвесить банку.

9. Репутация продавца
Покупайте в магазине с официальными поставщиками, адресами филиалов и чеком. Продавцы «только в директ» в Instagram — рискованнее.

Какие гарантии даёт NutriZone?
• Товар приходит от официальных поставщиков и принимается в наших [филиалах](/stores).
• На каждую покупку выдаётся электронный чек.
• Если упаковка повреждена или пломба нарушена — заменим.
• На странице каждого товара указаны состав, страна производства и бренд.

Перед покупкой прочитайте наши гиды: [как принимать протеин](/blog/protein-qanday-ichiladi), [как принимать креатин](/blog/kreatin-qanday-ichiladi), а также смотрите [протеины](/categories/proteinlar) и [креатины](/categories/kreatin) в каталоге.

Важно: не употребляйте продукт, который вы подозреваете в подделке, и попросите у продавца документы.""",
            },
            "en": {
                "title": "How to tell genuine sports nutrition from a fake: 9 signs",
                "excerpt": "Fake protein and creatine are common in Uzbekistan. Nine practical ways to check a product by its packaging, seal, batch number, taste and price.",
                "body": """As the sports nutrition market grows, so do fakes. A counterfeit protein is useless at best and harmful at worst: unknown raw materials, hidden stimulants, poor storage. Here are 9 signs you can check when buying.

1. The price is too low
Importing, customs and logistics make genuine products expensive. A price 30–40% below the market is the first warning sign.

2. The safety seal
The foil under the lid should be flat, firmly sealed and carry the brand's logo. A crooked, bubbled or missing seal is a red flag.

3. Batch number and expiry date
These are usually laser-printed or stamped, apart from the rest of the text. Avoid tubs with scratched-off, covered or two different dates.

4. Barcode and QR code
Many brands (Optimum Nutrition, Olimp, OstroVit and others) let you verify a product on their official site. If the code doesn't work or leads to another product, be suspicious.

5. Label quality
Faded print, typos, the wrong font or a sticker with different text underneath are typical signs of a fake.

6. The powder itself
Genuine protein has an even colour, mixes well and has no lumps. Hard lumps, a strange smell or poor mixing point to low-quality raw material.

7. The scoop
The scoop usually sits on top of the powder. No scoop, or another brand's scoop, can mean the product was repacked.

8. Weight
The weight on the label should match the real weight. You can ask the shop to weigh the tub.

9. The seller's reputation
Buy from a shop with official suppliers, real branch addresses and receipts. "DM only" sellers on Instagram are riskier.

What NutriZone guarantees
• Products come from official suppliers and are received at our [branches](/stores).
• Every purchase comes with an electronic receipt.
• If the packaging is damaged or the seal is broken, we replace it.
• Every product page lists the ingredients, country of origin and brand.

Before you buy, read our guides on [how to take protein](/blog/protein-qanday-ichiladi) and [how to take creatine](/blog/kreatin-qanday-ichiladi), and browse [protein](/categories/proteinlar) and [creatine](/categories/kreatin) in the catalogue.

Important: do not consume a product you suspect is fake; ask the seller for its documents.""",
            },
        },
    },
    # 5 ---------------------------------------------------------------------------------------------------------------
    {
        "slug": "ozish-uchun-sport-ozuqalari",
        "title": "Ozish uchun sport ozuqalari: L-karnitin, termogeniklar va nima haqiqatan ishlaydi",
        "excerpt": "Yog' yoquvchilar, L-karnitin va protein ozishda qanday yordam beradi, qaysi biri reklama va qaysi biri ishlaydi — halol qo'llanma.",
        "body": """Birinchi va eng muhim haqiqat: hech bir qo'shimcha kaloriya defitsitisiz yog'ni yoqmaydi. Ozish uchun kunlik iste'mol sarfdan 300–500 kkal kam bo'lishi kerak. Sport ozuqalari bu jarayonni osonlashtiradi va mushaklarni saqlashga yordam beradi — lekin uning o'rnini bosmaydi.

1. Protein — ozishning asosiy yordamchisi
Oqsil uzoq to'qlik beradi, ishtahani kamaytiradi va defitsitda mushaklarni saqlaydi. Ozish davrida oqsilni kuniga 1,8–2,2 g/kg gacha oshirish tavsiya etiladi. Izolyat kam kaloriyali va laktozasiz — [izolyatlar](/categories/izolyat). Batafsil: [protein qanday ichiladi](/blog/protein-qanday-ichiladi).

2. Termogeniklar (yog' yoquvchilar)
Odatda kofein, yashil choy ekstrakti va qalampir ekstraktlarini o'z ichiga oladi. Ular energiyani oshiradi va kaloriya sarfini biroz ko'paytiradi, mashg'ulotni intensivroq qilish imkonini beradi. Natija mo''jizaviy emas, lekin defitsit bilan birga sezilarli — [termogeniklar](/categories/termogeniklar) va [yog' yoquvchilar](/categories/yog-yoquvchilar).

3. L-karnitin
Yog' kislotalarini energiyaga tashishda qatnashadi. Tadqiqotlarda samarasi o'rtacha: eng ko'p go'sht kam yeydiganlarda va kardio mashg'ulotlari bilan birga foyda beradi. Odatda kuniga 1–2 g, mashg'ulotdan 30 daqiqa oldin — [L-karnitin](/categories/l-karnitin).

4. Kreatin ozishda kerakmi?
Ha, defitsitda kuch va mushakni saqlashga yordam beradi. Dastlabki 1–2 kg vazn ortishi — suv, yog' emas: [kreatin haqida](/blog/kreatin-qanday-ichiladi).

5. Vitaminlar va minerallar
Kam ovqatlanganda vitamin va mineral yetishmasligi ko'payadi. Sifatli [multivitamin](/categories/multivitaminlar), [magniy](/categories/magniy) va [omega-3](/categories/omega-3) foydali.

Ozish uchun namunali kun
• Nonushta: tuxum, sabzavot, non bo'lagi.
• Mashg'ulotdan 30 daqiqa oldin: termogenik yoki L-karnitin.
• Mashg'ulotdan keyin: izolyat protein suvda.
• Tushlik va kechki ovqat: go'sht yoki baliq, sabzavot, garnir porsiyasi kichikroq.
• Kun bo'yi: 2–3 litr suv, 7–8 soat uyqu.

Muhim: stimulyatorli yog' yoquvchilarni yurak, qon bosimi muammolari, homiladorlikda va 18 yoshgacha qabul qilmang. Kunlik kofein 400 mg dan oshmasligi kerak — qahva va energetiklarni ham hisobga oling.""",
        "i18n": {
            "ru": {
                "title": "Спортпит для похудения: L-карнитин, жиросжигатели и что работает на самом деле",
                "excerpt": "Как жиросжигатели, L-карнитин и протеин помогают худеть, что из этого маркетинг, а что действительно работает — честный гид.",
                "body": """Первая и главная правда: ни одна добавка не сжигает жир без дефицита калорий. Чтобы худеть, нужно потреблять на 300–500 ккал меньше, чем вы тратите. Спортивное питание облегчает процесс и помогает сохранить мышцы — но не заменяет дефицит.

1. Протеин — главный помощник при похудении
Белок долго насыщает, снижает аппетит и сохраняет мышцы на дефиците. На похудении рекомендуется поднять белок до 1,8–2,2 г/кг. Изолят низкокалорийный и без лактозы — [изоляты](/categories/izolyat). Подробнее: [как принимать протеин](/blog/protein-qanday-ichiladi).

2. Термогеники (жиросжигатели)
Обычно содержат кофеин, экстракт зелёного чая и экстракты перца. Они повышают энергию, немного увеличивают расход калорий и позволяют тренироваться интенсивнее. Чуда не будет, но вместе с дефицитом эффект заметен — [термогеники](/categories/termogeniklar) и [жиросжигатели](/categories/yog-yoquvchilar).

3. L-карнитин
Участвует в транспорте жирных кислот для получения энергии. Эффект в исследованиях умеренный: больше пользы у тех, кто ест мало мяса, и в связке с кардио. Обычно 1–2 г в день за 30 минут до тренировки — [L-карнитин](/categories/l-karnitin).

4. Нужен ли креатин при похудении?
Да, на дефиците он помогает сохранить силу и мышцы. Первые 1–2 кг — это вода, а не жир: [о креатине](/blog/kreatin-qanday-ichiladi).

5. Витамины и минералы
При урезанном питании чаще возникает дефицит витаминов и минералов. Полезны качественные [мультивитамины](/categories/multivitaminlar), [магний](/categories/magniy) и [омега-3](/categories/omega-3).

Пример дня на похудении
• Завтрак: яйца, овощи, кусочек хлеба.
• За 30 минут до тренировки: термогеник или L-карнитин.
• После тренировки: изолят на воде.
• Обед и ужин: мясо или рыба, овощи, гарнир поменьше.
• Весь день: 2–3 литра воды, 7–8 часов сна.

Важно: не принимайте жиросжигатели со стимуляторами при проблемах с сердцем и давлением, при беременности и до 18 лет. Кофеин — не более 400 мг в день с учётом кофе и энергетиков.""",
            },
            "en": {
                "title": "Supplements for weight loss: L-carnitine, fat burners and what actually works",
                "excerpt": "How fat burners, L-carnitine and protein help with weight loss, what is marketing and what really works — an honest guide.",
                "body": """The first and most important truth: no supplement burns fat without a calorie deficit. To lose weight you need to eat 300–500 kcal less than you burn. Sports nutrition makes the process easier and helps keep muscle — it does not replace the deficit.

1. Protein — your main ally
Protein keeps you full, reduces appetite and preserves muscle in a deficit. While cutting, raise protein to 1.8–2.2 g/kg. Isolate is low in calories and lactose-free — [whey isolates](/categories/izolyat). More: [how to take protein](/blog/protein-qanday-ichiladi).

2. Thermogenics (fat burners)
They usually contain caffeine, green tea extract and pepper extracts. They raise energy, slightly increase calorie burn and let you train harder. Don't expect miracles, but with a deficit the effect is noticeable — [thermogenics](/categories/termogeniklar) and [fat burners](/categories/yog-yoquvchilar).

3. L-carnitine
It helps transport fatty acids to be used for energy. Research shows a modest effect, greatest in people who eat little meat and combined with cardio. Typically 1–2 g a day, 30 minutes before training — [L-carnitine](/categories/l-karnitin).

4. Do you need creatine when cutting?
Yes, it helps keep strength and muscle in a deficit. The first 1–2 kg are water, not fat: [about creatine](/blog/kreatin-qanday-ichiladi).

5. Vitamins and minerals
Eating less makes deficiencies more likely. A quality [multivitamin](/categories/multivitaminlar), [magnesium](/categories/magniy) and [omega-3](/categories/omega-3) help.

A sample cutting day
• Breakfast: eggs, vegetables, a slice of bread.
• 30 minutes before training: a thermogenic or L-carnitine.
• After training: isolate in water.
• Lunch and dinner: meat or fish, vegetables, a smaller side.
• All day: 2–3 litres of water, 7–8 hours of sleep.

Important: avoid stimulant fat burners with heart or blood pressure problems, during pregnancy and under 18. Keep caffeine under 400 mg a day, counting coffee and energy drinks.""",
            },
        },
    },
    # 6 ---------------------------------------------------------------------------------------------------------------
    {
        "slug": "toshkentda-sport-ozuqalari-qayerdan-olish",
        "title": "Toshkentda sport ozuqalarini qayerdan sotib olish mumkin: do'konlar, yetkazib berish va narxlar",
        "excerpt": "Toshkent va O'zbekistonda original protein, kreatin va vitaminlarni qayerdan olish, yetkazib berish qanday ishlaydi va qanday tejash mumkin.",
        "body": """Toshkentda sport ozuqasi sotadigan joylar ko'p: bozor rastalari, Instagram sahifalari, sport zallari ichidagi do'konchalar va ixtisoslashgan do'konlar. Eng muhimi — mahsulot original bo'lishi va to'g'ri saqlanishi. Quyida xaridni qanday xavfsiz va qulay qilish haqida.

Qayerdan sotib olish xavfsiz?
• Ixtisoslashgan do'konlar — rasmiy yetkazib beruvchi, chek va kafolat bor.
• Rasmiy onlayn-do'konlar — narxlar, tarkib va mavjudlik ochiq ko'rsatiladi.
• Bozor va noma'lum Instagram sahifalari — eng ko'p qalbaki shu yerda. Qanday tekshirish: [originalni qalbakidan ajratishning 9 belgisi](/blog/original-sport-ozuqasini-qanday-ajratish).

NutriZone — onlayn-do'kon va filiallar
NutriZone (nutrizone.uz) — Toshkentdagi sport ozuqalari va vitaminlar do'koni. Katalogda 100 dan ortiq brendning 1 200 dan ortiq mahsuloti bor: [proteinlar](/categories/proteinlar), [kreatin](/categories/kreatin), [gainerlar](/categories/geynerlar), [aminokislotalar](/categories/aminokislotalar), [pre-workout](/categories/pre-workout), [vitaminlar](/categories/vitaminlar) va boshqalar. Mahsulotni Toshkent va viloyatlardagi [filiallarimizdan](/stores) ham olish mumkin. Har bir mahsulot sahifasida qaysi filialda borligi ko'rsatiladi.

Yetkazib berish qanday ishlaydi?
• Toshkent bo'ylab — kuryer orqali, narx masofaga qarab hisoblanadi.
• O'zbekiston viloyatlariga — pochta xizmati orqali, odatda 1–2 ish kunida.
• Filialdan olib ketish — bepul.
Batafsil: [yetkazib berish shartlari](/delivery).

To'lov usullari
Payme, Click, Uzum, Uzcard va Humo kartalari, shuningdek naqd pul. Ro'yxatdan o'tmasdan ham buyurtma berish mumkin.

Qanday tejash mumkin?
• NutriZone Coins — har bir xariddan bonus to'planadi va keyingi buyurtmada ishlatiladi: [bonus dasturi](/loyalty).
• 1 mln so'mdan ortiq protein yoki gainer xaridiga brendli shaker sovg'a.
• Katta qadoq (2–5 kg) gramm hisobida arzonroq tushadi.
• Telegram kanalimiz @nutrizonepit'da aksiyalar va yangi mahsulotlar e'lon qilinadi.

Narxlar haqida
Narx brend, qadoq hajmi va kursga qarab o'zgaradi, shuning uchun eng to'g'ri ma'lumot — katalogda. Bir porsiya narxini solishtiring: 2 kg li qadoq odatda 1 kg likdan har porsiyada arzonroq.

Qaysi mahsulotdan boshlash kerak?
Yangi boshlayotganlar uchun: [protein](/blog/protein-qanday-ichiladi), [kreatin](/blog/kreatin-qanday-ichiladi) va multivitamin. Vazn olish yoki ozish maqsadingizga qarab: [gainer yoki protein](/blog/gainer-yoki-protein), [ozish uchun sport ozuqalari](/blog/ozish-uchun-sport-ozuqalari).

Savolingiz bo'lsa, saytdagi chat yoki Telegram bot @nutrizonebot orqali mutaxassisimizga yozing.""",
        "i18n": {
            "ru": {
                "title": "Где купить спортивное питание в Ташкенте: магазины, доставка и цены",
                "excerpt": "Где купить оригинальный протеин, креатин и витамины в Ташкенте и Узбекистане, как работает доставка и как сэкономить.",
                "body": """В Ташкенте спортивное питание продают многие: рынки, страницы в Instagram, точки в спортзалах и специализированные магазины. Главное — чтобы продукт был оригинальным и правильно хранился. Ниже — как купить безопасно и удобно.

Где покупать безопасно?
• Специализированные магазины — официальные поставщики, чек и гарантия.
• Официальные интернет-магазины — открытые цены, состав и наличие.
• Рынки и неизвестные страницы в Instagram — здесь больше всего подделок. Как проверить: [9 признаков подделки спортпита](/blog/original-sport-ozuqasini-qanday-ajratish).

NutriZone — интернет-магазин и филиалы
NutriZone (nutrizone.uz) — магазин спортивного питания и витаминов в Ташкенте. В каталоге более 1 200 товаров от более чем 100 брендов: [протеины](/categories/proteinlar), [креатин](/categories/kreatin), [гейнеры](/categories/geynerlar), [аминокислоты](/categories/aminokislotalar), [предтренировочные комплексы](/categories/pre-workout), [витамины](/categories/vitaminlar) и другое. Товар можно забрать и в наших [филиалах](/stores) в Ташкенте и регионах. На странице каждого товара указано наличие по филиалам.

Как работает доставка?
• По Ташкенту — курьером, стоимость зависит от расстояния.
• В регионы Узбекистана — почтовой службой, обычно за 1–2 рабочих дня.
• Самовывоз из филиала — бесплатно.
Подробнее: [условия доставки](/delivery).

Способы оплаты
Payme, Click, Uzum, карты Uzcard и Humo, а также наличные. Заказать можно и без регистрации.

Как сэкономить?
• NutriZone Coins — бонусы с каждой покупки, которыми можно оплатить следующий заказ: [бонусная программа](/loyalty).
• К заказу протеина или гейнера от 1 млн сум — фирменный шейкер в подарок.
• Большая упаковка (2–5 кг) выгоднее в пересчёте на грамм.
• Акции и новинки — в нашем Telegram-канале @nutrizonepit.

О ценах
Цена зависит от бренда, объёма упаковки и курса, поэтому самая точная информация — в каталоге. Сравнивайте цену порции: банка 2 кг обычно дешевле за порцию, чем 1 кг.

С чего начать?
Новичкам: [протеин](/blog/protein-qanday-ichiladi), [креатин](/blog/kreatin-qanday-ichiladi) и мультивитамины. По цели: [гейнер или протеин](/blog/gainer-yoki-protein), [спортпит для похудения](/blog/ozish-uchun-sport-ozuqalari).

Есть вопросы — напишите специалисту в чат на сайте или в Telegram-бот @nutrizonebot.""",
            },
            "en": {
                "title": "Where to buy sports nutrition in Tashkent: shops, delivery and prices",
                "excerpt": "Where to buy genuine protein, creatine and vitamins in Tashkent and Uzbekistan, how delivery works and how to save.",
                "body": """Many places in Tashkent sell sports nutrition: bazaars, Instagram pages, kiosks inside gyms and specialist shops. What matters is that the product is genuine and stored properly. Here is how to buy safely and conveniently.

Where is it safe to buy?
• Specialist shops — official suppliers, receipts and a guarantee.
• Official online shops — prices, ingredients and stock in the open.
• Bazaars and unknown Instagram pages — where most fakes are. How to check: [9 signs of fake sports nutrition](/blog/original-sport-ozuqasini-qanday-ajratish).

NutriZone — online shop and branches
NutriZone (nutrizone.uz) is a sports nutrition and vitamin shop in Tashkent. The catalogue has more than 1,200 products from over 100 brands: [protein](/categories/proteinlar), [creatine](/categories/kreatin), [gainers](/categories/geynerlar), [amino acids](/categories/aminokislotalar), [pre-workout](/categories/pre-workout), [vitamins](/categories/vitaminlar) and more. You can also pick up at our [branches](/stores) in Tashkent and the regions; every product page shows which branch has it.

How does delivery work?
• Across Tashkent — by courier, priced by distance.
• To the regions of Uzbekistan — by postal service, usually in 1–2 working days.
• Pickup from a branch — free.
More: [delivery terms](/delivery).

Payment
Payme, Click, Uzum, Uzcard and Humo cards, or cash. You can order without signing up.

How to save
• NutriZone Coins — bonus points on every purchase to spend on the next order: [loyalty programme](/loyalty).
• A free branded shaker with protein or gainer orders over 1 million sum.
• Bigger tubs (2–5 kg) cost less per gram.
• Deals and new arrivals are posted in our Telegram channel @nutrizonepit.

About prices
Prices depend on the brand, size and exchange rate, so the catalogue is always the most accurate source. Compare the price per serving: a 2 kg tub is usually cheaper per serving than a 1 kg one.

Where to start?
Beginners: [protein](/blog/protein-qanday-ichiladi), [creatine](/blog/kreatin-qanday-ichiladi) and a multivitamin. By goal: [gainer or protein](/blog/gainer-yoki-protein), [supplements for weight loss](/blog/ozish-uchun-sport-ozuqalari).

Questions? Message our specialist in the site chat or the Telegram bot @nutrizonebot.""",
            },
        },
    },
    # 7 ---------------------------------------------------------------------------------------------------------------
    {
        "slug": "boshlovchilar-uchun-sport-ozuqalari",
        "title": "Boshlovchilar uchun sport ozuqalari: zalga endi kelganlar uchun birinchi xarid ro'yxati",
        "excerpt": "Zalga endi borayotgan bo'lsangiz, qaysi sport ozuqalari haqiqatan kerak, qaysilari keyinroq kerak bo'ladi va pulni qanday tejash mumkin.",
        "body": """Zalga endi kelganda do'kondagi yuzlab banka ko'zni qamashtiradi. Yaxshi xabar: boshlovchiga ularning ko'pchiligi kerak emas. Birinchi 3–6 oyda natijaning 90% i mashg'ulot, ovqat va uyqudan keladi. Sport ozuqalari esa shu asosni qulayroq qiladi.

1-bosqich: asosiy uchlik
1. Protein
Kundalik oqsil me'yoriga yetishning eng oson yo'li. Whey konsentratdan boshlang, ta'mi yoqadiganini tanlang: [whey proteinlar](/categories/whey-protein). Qo'llanma: [protein qanday ichiladi](/blog/protein-qanday-ichiladi).

2. Kreatin monogidrat
Eng arzon va eng samarali qo'shimcha: kuniga 3–5 g. Qo'llanma: [kreatin qanday ichiladi](/blog/kreatin-qanday-ichiladi). Katalog: [kreatin monogidrat](/categories/kreatin-monogidrat).

3. Multivitamin va omega-3
Ovqatlanish bir xil bo'lsa, vitamin va minerallar yetishmasligini yopadi: [multivitaminlar](/categories/multivitaminlar), [omega-3](/categories/omega-3), qishda [vitamin D3](/categories/vitamin-d3).

2-bosqich: maqsadga qarab
• Vazn olish qiyin bo'lsa — gainer: [gainer yoki protein](/blog/gainer-yoki-protein).
• Ozish maqsadi bo'lsa — izolyat va L-karnitin: [ozish uchun sport ozuqalari](/blog/ozish-uchun-sport-ozuqalari).
• Kechki mashg'ulotdan keyin uxlay olmasangiz — [magniy](/categories/magniy).

3-bosqich: keyinroq, kerak bo'lsa
• Pre-workout — energiya va fokus uchun. Kofeinga sezgir bo'lsangiz, stimulyatorsiz turini tanlang: [pre-workout](/categories/pre-workout).
• BCAA va EAA — oqsil yetarli bo'lsa, shart emas, lekin och qoringa mashg'ulotda yoki uzoq kardioda qulay: [aminokislotalar](/categories/aminokislotalar).

Boshlovchilarning 5 ta xatosi
• Ovqatni sport ozuqasi bilan almashtirish.
• Bir vaqtda 6–7 xil mahsulot sotib olish.
• Dozani «tezroq natija» uchun oshirish.
• Qalbakini arzon deb olish — [qanday ajratish mumkin](/blog/original-sport-ozuqasini-qanday-ajratish).
• 2–3 hafta ichib, natija yo'q deb tashlab qo'yish. Natija 2–3 oyda ko'rinadi.

Taxminiy byudjet
Asosiy uchlik bir oyga taxminan bitta 1–2 kg protein, bitta kreatin va bitta multivitamin. Har bir xariddan [NutriZone Coins](/loyalty) bonuslari to'planadi, 1 mln so'mdan ortiq protein yoki gainer xaridiga shaker sovg'a. Yetkazib berish va filiallar: [Toshkentda qayerdan olish](/blog/toshkentda-sport-ozuqalari-qayerdan-olish).

Muhim: 18 yoshgacha, homiladorlikda yoki surunkali kasalliklarda sport ozuqasini qabul qilishdan oldin shifokor bilan maslahatlashing.""",
        "i18n": {
            "ru": {
                "title": "Спортпит для начинающих: что купить в первую очередь новичку в зале",
                "excerpt": "Если вы только начали ходить в зал: какое спортивное питание действительно нужно, что пригодится позже и как сэкономить.",
                "body": """Когда впервые приходишь в магазин, сотни банок сбивают с толку. Хорошая новость: новичку большинство из них не нужно. В первые 3–6 месяцев 90% результата дают тренировки, питание и сон. Спортпит лишь делает эту основу удобнее.

Этап 1: базовая тройка
1. Протеин
Самый простой способ добрать дневную норму белка. Начните с сывороточного концентрата и выберите вкус, который нравится: [сывороточные протеины](/categories/whey-protein). Гид: [как принимать протеин](/blog/protein-qanday-ichiladi).

2. Креатин моногидрат
Самая дешёвая и эффективная добавка: 3–5 г в день. Гид: [как принимать креатин](/blog/kreatin-qanday-ichiladi). Каталог: [креатин моногидрат](/categories/kreatin-monogidrat).

3. Мультивитамины и омега-3
Закрывают дефициты при однообразном питании: [мультивитамины](/categories/multivitaminlar), [омега-3](/categories/omega-3), зимой — [витамин D3](/categories/vitamin-d3).

Этап 2: под цель
• Трудно набрать вес — гейнер: [гейнер или протеин](/blog/gainer-yoki-protein).
• Цель — похудеть: изолят и L-карнитин: [спортпит для похудения](/blog/ozish-uchun-sport-ozuqalari).
• Плохо спите после вечерних тренировок — [магний](/categories/magniy).

Этап 3: позже и по необходимости
• Предтренировочный комплекс — для энергии и фокуса. При чувствительности к кофеину выбирайте без стимуляторов: [предтрены](/categories/pre-workout).
• BCAA и EAA — при достаточном белке не обязательны, но удобны при тренировке натощак и долгом кардио: [аминокислоты](/categories/aminokislotalar).

5 ошибок новичков
• Заменять еду спортпитом.
• Покупать сразу 6–7 разных продуктов.
• Повышать дозу ради «быстрого результата».
• Брать подделку, потому что дешевле — [как отличить](/blog/original-sport-ozuqasini-qanday-ajratish).
• Бросать через 2–3 недели из-за «нет результата». Результат виден через 2–3 месяца.

Примерный бюджет
Базовая тройка на месяц — примерно одна банка протеина 1–2 кг, один креатин и один мультивитамин. С каждой покупки начисляются [NutriZone Coins](/loyalty), к заказу протеина или гейнера от 1 млн сум — шейкер в подарок. Доставка и филиалы: [где купить спортпит в Ташкенте](/blog/toshkentda-sport-ozuqalari-qayerdan-olish).

Важно: до 18 лет, при беременности или хронических заболеваниях проконсультируйтесь с врачом перед приёмом спортивного питания.""",
            },
            "en": {
                "title": "Sports nutrition for beginners: what to buy first when you start the gym",
                "excerpt": "Just started going to the gym? Which supplements you actually need, which can wait, and how to save money.",
                "body": """Walking into a supplement shop for the first time, hundreds of tubs can be confusing. The good news: a beginner needs very few of them. In the first 3–6 months, 90% of your results come from training, food and sleep. Supplements just make that foundation easier.

Step 1: the core three
1. Protein
The easiest way to hit your daily protein. Start with whey concentrate in a flavour you like: [whey protein](/categories/whey-protein). Guide: [how to take protein](/blog/protein-qanday-ichiladi).

2. Creatine monohydrate
The cheapest and most effective supplement: 3–5 g a day. Guide: [how to take creatine](/blog/kreatin-qanday-ichiladi). Catalogue: [creatine monohydrate](/categories/kreatin-monogidrat).

3. Multivitamin and omega-3
They cover gaps in a repetitive diet: [multivitamins](/categories/multivitaminlar), [omega-3](/categories/omega-3), and in winter [vitamin D3](/categories/vitamin-d3).

Step 2: by goal
• Hard to gain weight — a gainer: [gainer or protein](/blog/gainer-yoki-protein).
• Want to lose fat — isolate and L-carnitine: [supplements for weight loss](/blog/ozish-uchun-sport-ozuqalari).
• Poor sleep after evening workouts — [magnesium](/categories/magniy).

Step 3: later, if needed
• Pre-workout for energy and focus. If you are sensitive to caffeine, choose a stimulant-free one: [pre-workout](/categories/pre-workout).
• BCAA and EAA — optional if your protein is high enough, but handy for fasted training or long cardio: [amino acids](/categories/aminokislotalar).

5 beginner mistakes
• Replacing meals with supplements.
• Buying 6–7 different products at once.
• Raising the dose for "faster results".
• Buying a fake because it's cheaper — [how to tell](/blog/original-sport-ozuqasini-qanday-ajratish).
• Quitting after 2–3 weeks. Results show after 2–3 months.

A rough budget
The core three for a month is roughly one 1–2 kg tub of protein, one creatine and one multivitamin. Every purchase earns [NutriZone Coins](/loyalty), and protein or gainer orders over 1 million sum come with a free shaker. Delivery and branches: [where to buy in Tashkent](/blog/toshkentda-sport-ozuqalari-qayerdan-olish).

Important: under 18, during pregnancy or with a chronic condition, talk to your doctor before taking supplements.""",
            },
        },
    },
]


def seed(apps, schema_editor):
    BlogCategory = apps.get_model("content", "BlogCategory")
    BlogPost = apps.get_model("content", "BlogPost")
    category, _ = BlogCategory.objects.get_or_create(slug=CATEGORY["slug"], defaults={"name": CATEGORY["name"], "i18n": CATEGORY["i18n"]})
    now = timezone.now()
    for i, post in enumerate(POSTS):
        if BlogPost.objects.filter(slug=post["slug"]).exists():
            continue
        BlogPost.objects.create(
            category=category,
            slug=post["slug"],
            title=post["title"],
            excerpt=post["excerpt"],
            body=post["body"],
            i18n=post["i18n"],
            status="published",
            # newest first in the list: the first post is the most recent, a few hours apart
            published_at=now - timedelta(hours=3 * i),
        )


class Migration(migrations.Migration):
    dependencies = [("content", "0005_blog_i18n")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
