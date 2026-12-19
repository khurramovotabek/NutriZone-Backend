"""
Third batch of long-form /blog articles (2026-12-19): L-carnitine, magnesium, protein types (isolate / concentrate /
hydrolysate / casein), supplements for women, gaining weight -- catalogue topics that had no "how to take it" guide yet.
Same rules as 0006/0007: Uzbek base fields, ru/en in `i18n`, ArticleBody plain-text format, idempotent per slug
(editors' changes are never overwritten), reverse is a no-op.
"""
from datetime import timedelta

from django.db import migrations
from django.utils import timezone

POSTS = [
    # ------------------------------------------------------------------ L-carnitine
    {
        "slug": "l-karnitin-qanday-ichiladi",
        "title": "L-karnitin qanday ichiladi: ozishga yordam beradimi va qancha kerak",
        "excerpt": "L-karnitin nima qiladi, ozishda real foydasi qanday, suyuq yoki kapsula, kuniga necha gramm va qachon ichish kerak.",
        "body": """L-karnitin — organizmda o'zi ham hosil bo'ladigan modda. U yog' kislotalarini hujayraning «energiya stansiyasi» — mitoxondriyaga tashib beradi, u yerda yog' yoqilib energiyaga aylanadi. Shu sababli L-karnitin ozish uchun eng mashhur qo'shimchalardan biri.

L-karnitin nima beradi?
• Yog'ni energiya sifatida ishlatish jarayonida ishtirok etadi.
• Uzoq kardio mashg'ulotlarida chidamlilikni qo'llab-quvvatlaydi.
• Mashg'ulotdan keyingi tiklanishga yordam berishi mumkin.
• Go'shtni kam yeydiganlar (vegetarianlar) uchun ayniqsa foydali.

Ozishga yordam beradimi?
Halol javob: L-karnitin o'zi yog'ni «eritib» yubormaydi. U kaloriya taqchilligi va muntazam mashg'ulot bilan birga ishlaganda foyda beradi. Tadqiqotlarda bir necha oy davomida ichganda vazn biroz ko'proq kamaygan, lekin asosiy natija baribir ovqatlanish va harakatdan keladi. Batafsil: [ozish uchun sport ozuqalari](/blog/ozish-uchun-sport-ozuqalari).

Qancha va qachon ichiladi?
Odatda kuniga 1–3 g. Ko'pincha mashg'ulotdan 20–30 daqiqa oldin yoki ertalab ichiladi. Uglevodli ovqat bilan birga ichilganda mushakka yaxshiroq o'tadi. Natija uchun kamida 1–2 oy muntazam qabul qilish kerak.

Suyuq, kapsula yoki kukun?
• Suyuq L-karnitin — tez so'riladi, ta'mli, dozani o'lchash oson.
• Kapsula — qulay, ta'msiz, yo'lda ham ichish mumkin.
• Kukun — porsiyasi arzonroq chiqadi.
Shakllar orasida samaradorlik farqi katta emas — o'zingizga qulayini tanlang.

L-karnitin tartrat, ALCAR — qaysi biri?
L-karnitin tartrat sport uchun eng ko'p o'rganilgan shakl. Asetil-L-karnitin (ALCAR) miyaga yaxshiroq o'tadi va diqqatni qo'llab-quvvatlash uchun ishlatiladi.

NutriZone'da [L-karnitin](/categories/l-karnitin) suyuq, kapsula va kukun holida, shuningdek boshqa [yog' yoquvchilar](/categories/yog-yoquvchilar) original holda.

Muhim: qalqonsimon bez, buyrak kasalliklari yoki homiladorlikda L-karnitinni shifokor bilan kelishib qabul qiling.""",
        "i18n": {
            "ru": {
                "title": "Как принимать L-карнитин: помогает ли похудеть и сколько нужно",
                "excerpt": "Что делает L-карнитин, реальная польза для похудения, жидкий или капсулы, сколько граммов в день и когда пить.",
                "body": """L-карнитин — вещество, которое организм вырабатывает и сам. Он переносит жирные кислоты в митохондрии — «энергетические станции» клетки, где жир сжигается и превращается в энергию. Поэтому L-карнитин — одна из самых популярных добавок для похудения.

Что даёт L-карнитин?
• Участвует в использовании жира как источника энергии.
• Поддерживает выносливость на длительном кардио.
• Может помогать восстановлению после тренировки.
• Особенно полезен тем, кто ест мало мяса (вегетарианцам).

Помогает ли похудеть?
Честный ответ: сам по себе L-карнитин жир не «растворяет». Он работает вместе с дефицитом калорий и регулярными тренировками. В исследованиях при приёме несколько месяцев вес снижался немного сильнее, но главный результат всё равно дают питание и движение. Подробнее: [спортпит для похудения](/blog/ozish-uchun-sport-ozuqalari).

Сколько и когда пить?
Обычно 1–3 г в день. Чаще всего — за 20–30 минут до тренировки или утром. С углеводной едой он лучше попадает в мышцы. Для результата принимайте регулярно минимум 1–2 месяца.

Жидкий, капсулы или порошок?
• Жидкий L-карнитин — быстро усваивается, вкусный, дозу легко отмерить.
• Капсулы — удобно, без вкуса, можно взять с собой.
• Порошок — порция обходится дешевле.
Разница в эффективности между формами невелика — выбирайте удобную.

L-карнитин тартрат или ALCAR?
L-карнитин тартрат — самая изученная форма для спорта. Ацетил-L-карнитин (ALCAR) лучше проникает в мозг и используется для поддержки концентрации.

В NutriZone — оригинальный [L-карнитин](/categories/l-karnitin) в жидкой форме, капсулах и порошке, а также другие [жиросжигатели](/categories/yog-yoquvchilar).

Важно: при заболеваниях щитовидной железы, почек или во время беременности принимайте L-карнитин после консультации с врачом.""",
            },
            "en": {
                "title": "How to take L-carnitine: does it help weight loss and how much you need",
                "excerpt": "What L-carnitine does, its real effect on fat loss, liquid or capsules, how many grams a day and when to take it.",
                "body": """L-carnitine is a compound the body also makes on its own. It carries fatty acids into the mitochondria — the cell's "power stations" — where fat is burned for energy. That is why L-carnitine is one of the most popular fat-loss supplements.

What does L-carnitine do?
• Takes part in using fat as fuel.
• Supports endurance during long cardio sessions.
• May help recovery after training.
• Especially useful for people who eat little meat (vegetarians).

Does it help you lose weight?
Honest answer: L-carnitine does not "melt" fat by itself. It helps alongside a calorie deficit and regular training. In studies lasting several months, weight dropped slightly more, but most of the result still comes from diet and activity. More: [supplements for weight loss](/blog/ozish-uchun-sport-ozuqalari).

How much and when?
Usually 1–3 g a day, most often 20–30 minutes before training or in the morning. Taken with a carbohydrate meal it reaches the muscles better. Take it daily for at least 1–2 months to judge the result.

Liquid, capsules or powder?
• Liquid L-carnitine — absorbed quickly, flavoured, easy to measure.
• Capsules — convenient, tasteless, easy to carry.
• Powder — the cheapest per serving.
The forms differ little in effect — pick the one you will actually take.

L-carnitine tartrate or ALCAR?
L-carnitine tartrate is the most studied form for sport. Acetyl-L-carnitine (ALCAR) crosses into the brain more easily and is used to support focus.

NutriZone carries genuine [L-carnitine](/categories/l-karnitin) as liquid, capsules and powder, plus other [fat burners](/categories/yog-yoquvchilar).

Important: with thyroid or kidney conditions, or during pregnancy, take L-carnitine only after talking to your doctor.""",
            },
        },
    },
    # ------------------------------------------------------------------ Magnesium
    {
        "slug": "magniy-qanday-ichiladi",
        "title": "Magniy qanday ichiladi: qaysi shakli yaxshi, kimga kerak va qancha",
        "excerpt": "Magniy yetishmovchiligi belgilari, sitrat, glitsinat va oksid farqi, B6 bilan birga ichish, kuniga qancha va qachon.",
        "body": """Magniy — organizmdagi 300 dan ortiq jarayonda qatnashadigan mineral: mushak qisqarishi va bo'shashishi, asab tizimi, uyqu, energiya almashinuvi va yurak ritmi. Faol mashq qiladiganlar ter bilan ko'proq magniy yo'qotadi, shuning uchun sportchilarga u ayniqsa muhim.

Magniy yetishmasligi belgilari
• Mushak tortishishi (ayniqsa kechasi, boldirda).
• Tez charchash, asabiylik, stress.
• Uyquga ketish qiyinligi.
• Ko'z qovog'ining uchishi.
Bu belgilar boshqa sabablardan ham bo'lishi mumkin, aniq bilish uchun shifokorga murojaat qiling.

Qaysi shakli yaxshi?
• Magniy glitsinat (bisglitsinat) — yaxshi so'riladi, oshqozonga yumshoq, kechqurun uyqu uchun qulay.
• Magniy sitrat — yaxshi so'riladi, ko'p dozada ichni yumshatishi mumkin.
• Magniy malat — kunduzgi energiya uchun tanlanadi.
• Magniy oksid — arzon, lekin kam so'riladi.
Yorliqda «elementar magniy» miqdoriga qarang — aynan shu raqam muhim.

Qancha ichiladi?
Kattalar uchun kunlik me'yor taxminan 300–400 mg. Qo'shimcha sifatida odatda 200–400 mg elementar magniy ichiladi, ovqatdan keyin. Uyqu uchun — kechqurun, yotishdan 1 soat oldin.

Nega B6 bilan?
B6 vitamini magniyning hujayraga o'tishiga yordam beradi, shuning uchun ko'p mahsulotlarda «Magniy + B6» birga keladi.

Magniy va boshqa qo'shimchalar
• Rux va magniy (ZMA) — kechqurun tiklanish va uyqu uchun mashhur juftlik.
• Kalsiy bilan bir vaqtda katta dozada ichmang — so'rilishi uchun raqobatlashadi.
• [Vitamin D3](/blog/vitamin-d3-qanday-ichiladi) faol shaklga o'tishi uchun magniy kerak.

NutriZone'da [magniy](/categories/magniy), [rux](/categories/rux) va boshqa [minerallar](/categories/minerallar), shuningdek [sog'lom uyqu](/categories/soglom-uyqu) uchun mahsulotlar original holda.

Muhim: buyrak kasalliklarida magniy qo'shimchalarini faqat shifokor ruxsati bilan qabul qiling.""",
        "i18n": {
            "ru": {
                "title": "Как принимать магний: какая форма лучше, кому нужен и сколько",
                "excerpt": "Признаки нехватки магния, разница цитрата, глицината и оксида, магний с B6, сколько в день и когда принимать.",
                "body": """Магний — минерал, который участвует более чем в 300 процессах организма: сокращение и расслабление мышц, нервная система, сон, энергетический обмен и ритм сердца. Активно тренирующиеся теряют больше магния с потом, поэтому спортсменам он особенно важен.

Признаки нехватки магния
• Судороги в мышцах (особенно ночью, в икрах).
• Быстрая усталость, раздражительность, стресс.
• Трудно заснуть.
• Подёргивание века.
Эти признаки бывают и по другим причинам — точно скажет врач.

Какая форма лучше?
• Глицинат (бисглицинат) магния — хорошо усваивается, мягок для желудка, удобен вечером для сна.
• Цитрат магния — хорошо усваивается, в больших дозах может послаблять.
• Малат магния — выбирают для дневной энергии.
• Оксид магния — дешёвый, но усваивается слабо.
Смотрите на этикетке количество «элементарного магния» — важна именно эта цифра.

Сколько принимать?
Суточная норма для взрослых — примерно 300–400 мг. В виде добавки обычно 200–400 мг элементарного магния после еды. Для сна — вечером, за час до отхода ко сну.

Зачем B6?
Витамин B6 помогает магнию попасть в клетки, поэтому во многих продуктах «Магний + B6» идут вместе.

Магний и другие добавки
• Цинк и магний (ZMA) — популярная пара для вечернего восстановления и сна.
• Не принимайте одновременно с большими дозами кальция — они конкурируют за усвоение.
• Магний нужен, чтобы [витамин D3](/blog/vitamin-d3-qanday-ichiladi) перешёл в активную форму.

В NutriZone — оригинальный [магний](/categories/magniy), [цинк](/categories/rux) и другие [минералы](/categories/minerallar), а также товары для [здорового сна](/categories/soglom-uyqu).

Важно: при заболеваниях почек принимайте магний только с разрешения врача.""",
            },
            "en": {
                "title": "How to take magnesium: the best form, who needs it and how much",
                "excerpt": "Signs of low magnesium, citrate vs glycinate vs oxide, magnesium with B6, how much a day and when to take it.",
                "body": """Magnesium is a mineral involved in more than 300 processes in the body: muscle contraction and relaxation, the nervous system, sleep, energy metabolism and heart rhythm. People who train hard lose more magnesium in sweat, so it matters especially for athletes.

Signs of low magnesium
• Muscle cramps (especially at night, in the calves).
• Tiredness, irritability, stress.
• Trouble falling asleep.
• Eyelid twitching.
These signs can have other causes too — a doctor can tell for sure.

Which form is best?
• Magnesium glycinate (bisglycinate) — well absorbed, gentle on the stomach, handy in the evening for sleep.
• Magnesium citrate — well absorbed; large doses can loosen stools.
• Magnesium malate — chosen for daytime energy.
• Magnesium oxide — cheap but poorly absorbed.
Check the label for "elemental magnesium" — that is the number that counts.

How much?
The daily need for adults is roughly 300–400 mg. As a supplement, usually 200–400 mg of elemental magnesium after a meal. For sleep, take it in the evening, an hour before bed.

Why with B6?
Vitamin B6 helps magnesium get into cells, which is why many products pair "Magnesium + B6".

Magnesium and other supplements
• Zinc and magnesium (ZMA) — a popular evening pair for recovery and sleep.
• Don't take it at the same time as large doses of calcium — they compete for absorption.
• Magnesium is needed to turn [vitamin D3](/blog/vitamin-d3-qanday-ichiladi) into its active form.

NutriZone carries genuine [magnesium](/categories/magniy), [zinc](/categories/rux) and other [minerals](/categories/minerallar), plus products for [healthy sleep](/categories/soglom-uyqu).

Important: with kidney disease, take magnesium only with your doctor's approval.""",
            },
        },
    },
    # ------------------------------------------------------------------ Protein types
    {
        "slug": "protein-turlari-izolyat-konsentrat-gidrolizat",
        "title": "Protein turlari: izolyat, konsentrat, gidrolizat va kazein — qaysi birini tanlash kerak",
        "excerpt": "Whey konsentrat, izolyat va gidrolizat farqi, kazein qachon kerak, laktoza va vegan protein — maqsadingizga mos proteinni tanlang.",
        "body": """Do'konda «whey», «isolate», «hydrolyzed», «casein» degan yozuvlarni ko'rib, qaysi biri yaxshiroq ekanini tushunish qiyin. Aslida hammasi yaxshi protein — farq tozalik darajasi, so'rilish tezligi va narxda.

Whey konsentrat (WPC)
Sut zardobidan olinadigan eng keng tarqalgan protein. Odatda 70–80% oqsil, ozgina laktoza va yog' saqlaydi. Ta'mi yaxshi, narxi eng qulay. Ko'pchilik uchun eng yaxshi boshlang'ich tanlov.

Whey izolyat (WPI)
Qo'shimcha filtrlangan: 85–90% va undan ko'p oqsil, laktoza va yog' juda kam. Kim uchun: laktozani yomon ko'taradiganlar, quritish (ozish) davridagilar, kaloriyani qattiq hisoblaydiganlar. Narxi konsentratdan qimmatroq. Katalog: [izolyat](/categories/izolyat).

Gidrolizat (WPH)
Oqsil oldindan qisman «parchalangan», shuning uchun eng tez so'riladi va oshqozonga eng yengil. Ta'mi biroz achchiqroq, narxi eng yuqori. Ko'proq professional sportchilar tanlaydi: [gidrolizat](/categories/gidrolizat).

Kazein
Sekin so'riladigan sut oqsili: aminokislotalarni 6–8 soat davomida asta-sekin beradi. Shuning uchun yotishdan oldin yoki ovqatlar orasida uzoq tanaffus bo'lganda ichiladi: [kazein](/categories/kazein).

Kompleks (aralash) protein
Tez va sekin oqsillar aralashmasi — kun davomida istalgan vaqtda ichish uchun qulay.

Vegan protein
No'xat, guruch, soya oqsillaridan. Sutga allergiya yoki vegetarianlar uchun: [vegan protein](/categories/vegan-protein).

Qaysi birini tanlash kerak?
• Boshlovchi, byudjet muhim — whey konsentrat.
• Laktozaga sezgir yoki ozish davri — izolyat.
• Kechki payt, uzoq tanaffus — kazein.
• Sut ichmaydiganlar — vegan protein.
Porsiyadagi oqsil grammi va bir porsiya narxini solishtiring — bu eng adolatli o'lchov. Qancha va qachon ichish haqida: [protein qanday ichiladi](/blog/protein-qanday-ichiladi). Vazn olish kerak bo'lsa — [gainer yoki protein](/blog/gainer-yoki-protein).

NutriZone'da barcha [proteinlar](/categories/proteinlar) original holda, porsiya va narx taqqoslanadigan holda — [eng yaxshi proteinlar](/top/protein) ro'yxatiga ham qarang.

Muhim: sut oqsiliga allergiyada whey va kazein ichmang; buyrak kasalliklarida oqsil miqdorini shifokor bilan kelishing.""",
        "i18n": {
            "ru": {
                "title": "Виды протеина: изолят, концентрат, гидролизат и казеин — что выбрать",
                "excerpt": "Чем отличаются концентрат, изолят и гидролизат сывороточного белка, когда нужен казеин, лактоза и веган-протеин — выберите протеин под цель.",
                "body": """Надписи «whey», «isolate», «hydrolyzed», «casein» в магазине сбивают с толку. На самом деле всё это хороший протеин — разница в степени очистки, скорости усвоения и цене.

Сывороточный концентрат (WPC)
Самый распространённый протеин из молочной сыворотки. Обычно 70–80% белка, немного лактозы и жира. Вкусный и самый доступный по цене. Лучший стартовый выбор для большинства.

Сывороточный изолят (WPI)
Дополнительно отфильтрован: 85–90% белка и больше, лактозы и жира очень мало. Кому: тем, кто плохо переносит лактозу, на сушке, строго считает калории. Дороже концентрата. Каталог: [изолят](/categories/izolyat).

Гидролизат (WPH)
Белок частично «расщеплён» заранее, поэтому усваивается быстрее всего и легче всего для желудка. Вкус чуть горче, цена самая высокая. Чаще выбирают профессиональные спортсмены: [гидролизат](/categories/gidrolizat).

Казеин
Медленный молочный белок: отдаёт аминокислоты постепенно 6–8 часов. Поэтому его пьют перед сном или при долгом перерыве между едой: [казеин](/categories/kazein).

Комплексный протеин
Смесь быстрых и медленных белков — удобно пить в любое время дня.

Веган-протеин
Из гороха, риса, сои. Для тех, у кого аллергия на молоко, и вегетарианцев: [веган-протеин](/categories/vegan-protein).

Что выбрать?
• Новичок, важен бюджет — сывороточный концентрат.
• Чувствительность к лактозе или сушка — изолят.
• Вечер, долгий перерыв — казеин.
• Не пьёте молочное — веган-протеин.
Сравнивайте граммы белка в порции и цену одной порции — это самая честная мера. Сколько и когда пить: [как принимать протеин](/blog/protein-qanday-ichiladi). Нужно набрать вес — [гейнер или протеин](/blog/gainer-yoki-protein).

В NutriZone — все оригинальные [протеины](/categories/proteinlar) с порцией и ценой для сравнения; смотрите также [лучшие протеины](/top/protein).

Важно: при аллергии на молочный белок не пейте сывороточный протеин и казеин; при болезнях почек согласуйте количество белка с врачом.""",
            },
            "en": {
                "title": "Protein types: isolate, concentrate, hydrolysate and casein — which to choose",
                "excerpt": "Whey concentrate vs isolate vs hydrolysate, when casein makes sense, lactose and vegan protein — pick the protein that fits your goal.",
                "body": """"Whey", "isolate", "hydrolyzed", "casein" — the labels on the shelf are confusing. In fact all of them are good protein; they differ in purity, absorption speed and price.

Whey concentrate (WPC)
The most common protein, made from milk whey. Usually 70–80% protein with a little lactose and fat. Tastes good and costs the least. The best first choice for most people.

Whey isolate (WPI)
Filtered further: 85–90% protein or more, very little lactose and fat. For people who handle lactose poorly, are cutting, or count calories strictly. Costs more than concentrate. Catalogue: [isolate](/categories/izolyat).

Hydrolysate (WPH)
The protein is partly "pre-digested", so it is absorbed fastest and is the easiest on the stomach. Slightly bitter, the most expensive. Mostly chosen by competitive athletes: [hydrolysate](/categories/gidrolizat).

Casein
A slow milk protein that releases amino acids over 6–8 hours. That is why it is taken before bed or during long gaps between meals: [casein](/categories/kazein).

Blended protein
A mix of fast and slow proteins — convenient at any time of day.

Vegan protein
From pea, rice or soy. For people with a milk allergy and vegetarians: [vegan protein](/categories/vegan-protein).

Which one should you choose?
• Beginner on a budget — whey concentrate.
• Lactose-sensitive or cutting — isolate.
• Evening or long gap between meals — casein.
• No dairy — vegan protein.
Compare grams of protein per serving and the price per serving — the fairest measure. How much and when: [how to take protein](/blog/protein-qanday-ichiladi). Need to gain weight? See [gainer or protein](/blog/gainer-yoki-protein).

NutriZone carries every genuine [protein](/categories/proteinlar) with servings and prices you can compare — see also the [best proteins](/top/protein).

Important: with a milk-protein allergy, avoid whey and casein; with kidney disease, agree your protein intake with your doctor.""",
            },
        },
    },
    # ------------------------------------------------------------------ Women
    {
        "slug": "ayollar-uchun-sport-ozuqalari",
        "title": "Ayollar uchun sport ozuqalari: nima ichish kerak va nimadan qo'rqmaslik kerak",
        "excerpt": "Protein ayolni «katta» qilib qo'yadimi, kreatin ayollarga mumkinmi, temir, D3, kollagen va multivitaminlar — ayollar uchun halol qo'llanma.",
        "body": """Ko'p ayollar sport ozuqalaridan «erkaklar uchun», «mushak shishib ketadi» degan fikr bilan qochadi. Aslida to'g'ri tanlangan qo'shimchalar ayollarga ozish, tana shaklini yaxshilash, energiya va salomatlik uchun yordam beradi.

Protein ayolni «katta» qilib qo'yadimi?
Yo'q. Protein — bu oddiy oziq-ovqat oqsili, faqat qulay shaklda. Ayollarda testosteron kam, shuning uchun katta mushak hajmi faqat yillar davom etgan maxsus mashg'ulot va ovqatlanish bilan keladi. Protein esa to'qlik hissini beradi, ozish davrida mushakni saqlaydi va tana shaklini chiroyli qiladi. Turini tanlash: [protein turlari](/blog/protein-turlari-izolyat-konsentrat-gidrolizat).

Kreatin ayollarga mumkinmi?
Ha. Kreatin eng ko'p o'rganilgan qo'shimcha va ayollarda ham kuch va chidamlilikni oshiradi. Dastlabki haftalarda mushakda suv biroz ushlanishi mumkin — bu yog' emas. Batafsil: [kreatin qanday ichiladi](/blog/kreatin-qanday-ichiladi).

Ayollar uchun muhim vitamin va minerallar
• Temir — hayz tufayli ayollarda yetishmovchilik ko'p uchraydi: charchoq, soch to'kilishi. Qon tahlilisiz katta dozada ichmang.
• Vitamin D3 — O'zbekistonda ham qishda ko'pchilikda kam: [vitamin D3 qanday ichiladi](/blog/vitamin-d3-qanday-ichiladi).
• Kalsiy va magniy — suyak, mushak va uyqu uchun: [magniy qanday ichiladi](/blog/magniy-qanday-ichiladi).
• Omega-3 — yurak, teri va kayfiyat uchun: [omega-3 qanday ichiladi](/blog/omega-3-qanday-ichiladi).
• Foliy kislotasi — homiladorlikni rejalashtirganda shifokor tavsiyasi bilan.

Teri, soch va bo'g'imlar uchun
Kollagen 2–3 oy muntazam ichilganda teri namligi va bo'g'imlarga foyda beradi: [kollagen qanday ichiladi](/blog/kollagen-qanday-ichiladi).

Ozish uchun
Asosiysi — kaloriya taqchilligi, oqsil va harakat. Protein, L-karnitin va stimulyatorsiz yog' yoquvchilar yordamchi bo'lishi mumkin: [ozish uchun sport ozuqalari](/blog/ozish-uchun-sport-ozuqalari), [L-karnitin](/blog/l-karnitin-qanday-ichiladi).

Nimadan ehtiyot bo'lish kerak?
• Kuchli stimulyatorli pre-workout va yog' yoquvchilar — yurak urishi, uyqusizlik, bosim.
• «Testosteron booster»lar — ayollar uchun mo'ljallanmagan.
• «Bir haftada 10 kg» va'da qiladigan noma'lum mahsulotlar.

NutriZone'da [ayollar uchun](/categories/ayollar-uchun) maxsus multivitaminlar, [kollagen](/categories/kollagen), [proteinlar](/categories/proteinlar) va [temir](/categories/temir) original holda.

Muhim: homiladorlik va emizish davrida har qanday qo'shimchani faqat shifokor bilan kelishib qabul qiling.""",
        "i18n": {
            "ru": {
                "title": "Спортпит для женщин: что принимать и чего не бояться",
                "excerpt": "Сделает ли протеин женщину «большой», можно ли креатин женщинам, железо, D3, коллаген и мультивитамины — честный гид для женщин.",
                "body": """Многие женщины избегают спортивного питания, думая, что оно «для мужчин» и «мышцы раздует». На самом деле правильно подобранные добавки помогают женщинам худеть, улучшать фигуру, энергию и здоровье.

Сделает ли протеин женщину «большой»?
Нет. Протеин — это обычный пищевой белок в удобной форме. У женщин мало тестостерона, поэтому большой объём мышц приходит только после лет специальных тренировок и питания. А протеин даёт сытость, сохраняет мышцы при похудении и делает фигуру подтянутой. Как выбрать вид: [виды протеина](/blog/protein-turlari-izolyat-konsentrat-gidrolizat).

Можно ли женщинам креатин?
Да. Креатин — самая изученная добавка, и у женщин он тоже повышает силу и выносливость. В первые недели мышцы могут немного задерживать воду — это не жир. Подробнее: [как принимать креатин](/blog/kreatin-qanday-ichiladi).

Важные для женщин витамины и минералы
• Железо — из-за менструаций дефицит у женщин частый: усталость, выпадение волос. Без анализа крови большие дозы не пейте.
• Витамин D3 — зимой не хватает многим и в Узбекистане: [как принимать витамин D3](/blog/vitamin-d3-qanday-ichiladi).
• Кальций и магний — для костей, мышц и сна: [как принимать магний](/blog/magniy-qanday-ichiladi).
• Омега-3 — для сердца, кожи и настроения: [как принимать омега-3](/blog/omega-3-qanday-ichiladi).
• Фолиевая кислота — при планировании беременности по рекомендации врача.

Для кожи, волос и суставов
Коллаген при регулярном приёме 2–3 месяца помогает увлажнённости кожи и суставам: [как принимать коллаген](/blog/kollagen-qanday-ichiladi).

Для похудения
Главное — дефицит калорий, белок и движение. Протеин, L-карнитин и жиросжигатели без стимуляторов могут помочь: [спортпит для похудения](/blog/ozish-uchun-sport-ozuqalari), [L-карнитин](/blog/l-karnitin-qanday-ichiladi).

С чем осторожнее?
• Предтрены и жиросжигатели с сильными стимуляторами — сердцебиение, бессонница, давление.
• «Бустеры тестостерона» — не предназначены для женщин.
• Неизвестные продукты с обещанием «минус 10 кг за неделю».

В NutriZone — оригинальные мультивитамины [для женщин](/categories/ayollar-uchun), [коллаген](/categories/kollagen), [протеины](/categories/proteinlar) и [железо](/categories/temir).

Важно: во время беременности и кормления грудью любые добавки принимайте только после консультации с врачом.""",
            },
            "en": {
                "title": "Supplements for women: what to take and what not to fear",
                "excerpt": "Will protein make a woman bulky, is creatine safe for women, iron, D3, collagen and multivitamins — an honest guide for women.",
                "body": """Many women avoid sports supplements, thinking they are "for men" and will "make you bulky". In fact, well-chosen supplements help women lose fat, tone up, and support energy and health.

Will protein make a woman bulky?
No. Protein is ordinary food protein in a convenient form. Women have little testosterone, so large muscle size only comes after years of dedicated training and eating. Protein keeps you full, protects muscle while dieting and helps you look toned. Choosing a type: [protein types](/blog/protein-turlari-izolyat-konsentrat-gidrolizat).

Is creatine OK for women?
Yes. Creatine is the most studied supplement and raises strength and endurance in women too. In the first weeks muscles may hold a little water — that is not fat. More: [how to take creatine](/blog/kreatin-qanday-ichiladi).

Key vitamins and minerals for women
• Iron — common shortfall because of periods: tiredness, hair loss. Don't take high doses without a blood test.
• Vitamin D3 — many people run low in winter, Uzbekistan included: [how to take vitamin D3](/blog/vitamin-d3-qanday-ichiladi).
• Calcium and magnesium — bones, muscles and sleep: [how to take magnesium](/blog/magniy-qanday-ichiladi).
• Omega-3 — heart, skin and mood: [how to take omega-3](/blog/omega-3-qanday-ichiladi).
• Folic acid — when planning a pregnancy, on your doctor's advice.

For skin, hair and joints
Collagen taken daily for 2–3 months supports skin hydration and joints: [how to take collagen](/blog/kollagen-qanday-ichiladi).

For weight loss
The basics are a calorie deficit, protein and movement. Protein, L-carnitine and stimulant-free fat burners can help: [supplements for weight loss](/blog/ozish-uchun-sport-ozuqalari), [L-carnitine](/blog/l-karnitin-qanday-ichiladi).

What to be careful with
• Pre-workouts and fat burners with strong stimulants — racing heart, insomnia, blood pressure.
• "Testosterone boosters" — not made for women.
• Unknown products promising "minus 10 kg in a week".

NutriZone carries genuine multivitamins [for women](/categories/ayollar-uchun), [collagen](/categories/kollagen), [protein](/categories/proteinlar) and [iron](/categories/temir).

Important: during pregnancy and breastfeeding, take any supplement only after talking to your doctor.""",
            },
        },
    },
    # ------------------------------------------------------------------ Weight gain
    {
        "slug": "massa-olish-uchun-sport-ozuqalari",
        "title": "Massa olish uchun sport ozuqalari: ozg'in odam qanday vazn oladi",
        "excerpt": "Vazn olish uchun kaloriya qancha kerak, gainer, protein va kreatin qanday ichiladi, ozg'inlar uchun kunlik reja va keng tarqalgan xatolar.",
        "body": """Ba'zilar uchun ozish emas, aksincha vazn olish qiyin: ko'p yeydi-yu, semirmaydi. Bunday odamlarni «hardgainer» yoki ektomorf deyishadi. Yaxshi xabar — to'g'ri ovqatlanish, mashg'ulot va qo'shimchalar bilan massa olish mumkin.

Asosiy qoida: kaloriya ortiqchaligi
Mushak va vazn faqat sarflaganingizdan ko'proq kaloriya olganda o'sadi. Odatda kunlik ehtiyojdan 300–500 kkal ko'proq yeyish tavsiya etiladi. Maqsad — haftasiga taxminan 0,25–0,5 kg vazn qo'shish: tezroq bo'lsa, ko'proq yog' yig'iladi.

Oqsil qancha kerak?
Kuniga tana vaznining har kg'iga 1,6–2 g oqsil. 65 kg odam uchun bu 105–130 g. Go'sht, tuxum, tvorog bilan buni yig'ish qiyin bo'lsa, protein yordam beradi: [protein qanday ichiladi](/blog/protein-qanday-ichiladi).

Gainer — ozg'inlar uchun asosiy yordamchi
Gainer — oqsil va uglevodlar aralashmasi, bir porsiyada 500–1000 kkal gacha. Ovqat bilan kaloriyani yig'a olmaydiganlar uchun eng oson yo'l. Ichish tartibi:
• Mashg'ulotdan keyin bir porsiya.
• Dam olish kunlari — ovqatlar orasida.
• Yarim porsiyadan boshlang, oshqozon o'rgansin.
Gainer va protein farqi: [gainer yoki protein](/blog/gainer-yoki-protein).

Kreatin
Kuch va mushak hajmini oshiradi, massa olishda eng samarali qo'shimchalardan. Kuniga 3–5 g, har kuni: [kreatin qanday ichiladi](/blog/kreatin-qanday-ichiladi).

Kunlik reja namunasi (70 kg yigit)
• Nonushta: tuxum, bo'tqa, non, banan.
• Tushlik: guruch yoki makaron, go'sht, salat.
• Mashg'ulotdan keyin: gainer (1 porsiya) + 5 g kreatin.
• Kechki ovqat: go'sht yoki baliq, kartoshka, sabzavot.
• Yotishdan oldin: tvorog yoki [kazein](/categories/kazein).

Keng tarqalgan xatolar
• Mashg'ulotsiz gainer ichish — vazn yog' hisobiga ortadi.
• Kam uxlash — mushak uyquda tiklanadi, kuniga 7–9 soat kerak.
• Ovqatni gainer bilan to'liq almashtirish — gainer qo'shimcha, asosiy ovqat emas.
• Har hafta dasturni o'zgartirish — og'irlikni asta-sekin oshirib boring.

NutriZone'da [geynerlar](/categories/geynerlar), [proteinlar](/categories/proteinlar) va [kreatin](/categories/kreatin) original holda — [eng yaxshi geynerlar](/top/geyner) ro'yxatida porsiya narxi bilan solishtiring.

Muhim: 18 yoshgacha bo'lganlar, qandli diabet yoki buyrak kasalligi bo'lganlar gainer va boshqa qo'shimchalarni shifokor bilan kelishib qabul qilsin.""",
        "i18n": {
            "ru": {
                "title": "Спортпит для набора массы: как худому человеку набрать вес",
                "excerpt": "Сколько калорий нужно для набора веса, как пить гейнер, протеин и креатин, план на день для худых и частые ошибки.",
                "body": """Для некоторых трудно не похудеть, а наоборот набрать вес: едят много, но не поправляются. Таких людей называют «хардгейнерами» или эктоморфами. Хорошая новость — с правильным питанием, тренировками и добавками массу набрать можно.

Главное правило: профицит калорий
Мышцы и вес растут только тогда, когда вы получаете больше калорий, чем тратите. Обычно советуют есть на 300–500 ккал больше суточной нормы. Цель — примерно 0,25–0,5 кг в неделю: быстрее — значит больше жира.

Сколько нужно белка?
1,6–2 г белка на кг веса в день. Для человека 65 кг это 105–130 г. Если мясом, яйцами и творогом добрать трудно, поможет протеин: [как принимать протеин](/blog/protein-qanday-ichiladi).

Гейнер — главный помощник худых
Гейнер — смесь белка и углеводов, до 500–1000 ккал в порции. Самый простой способ для тех, кто не может добрать калории едой. Как пить:
• Одна порция после тренировки.
• В дни отдыха — между приёмами пищи.
• Начните с половины порции, чтобы желудок привык.
Разница гейнера и протеина: [гейнер или протеин](/blog/gainer-yoki-protein).

Креатин
Повышает силу и объём мышц, одна из самых эффективных добавок для массы. 3–5 г в день, ежедневно: [как принимать креатин](/blog/kreatin-qanday-ichiladi).

Пример плана на день (парень 70 кг)
• Завтрак: яйца, каша, хлеб, банан.
• Обед: рис или макароны, мясо, салат.
• После тренировки: гейнер (1 порция) + 5 г креатина.
• Ужин: мясо или рыба, картофель, овощи.
• Перед сном: творог или [казеин](/categories/kazein).

Частые ошибки
• Пить гейнер без тренировок — вес растёт за счёт жира.
• Мало спать — мышцы восстанавливаются во сне, нужно 7–9 часов.
• Полностью заменять еду гейнером — гейнер дополнение, а не основное питание.
• Менять программу каждую неделю — увеличивайте вес постепенно.

В NutriZone — оригинальные [гейнеры](/categories/geynerlar), [протеины](/categories/proteinlar) и [креатин](/categories/kreatin); сравните цену порции в списке [лучших гейнеров](/top/geyner).

Важно: до 18 лет, при диабете или болезнях почек гейнер и другие добавки принимайте после консультации с врачом.""",
            },
            "en": {
                "title": "Supplements for gaining weight: how a skinny person puts on mass",
                "excerpt": "How many calories you need to gain weight, how to take gainer, protein and creatine, a sample day for hardgainers and common mistakes.",
                "body": """For some people the hard part is not losing weight but gaining it: they eat a lot and still stay thin. They are called "hardgainers" or ectomorphs. The good news: with the right food, training and supplements, you can build mass.

The main rule: a calorie surplus
Muscle and weight only grow when you take in more calories than you burn. The usual advice is 300–500 kcal above your daily need. Aim for roughly 0.25–0.5 kg a week; faster than that adds more fat.

How much protein?
1.6–2 g of protein per kg of body weight a day — 105–130 g for a 65 kg person. If meat, eggs and cottage cheese don't get you there, protein powder helps: [how to take protein](/blog/protein-qanday-ichiladi).

Gainer — the hardgainer's main helper
A gainer is a mix of protein and carbohydrates, up to 500–1000 kcal per serving. The easiest route for people who can't eat enough calories. How to take it:
• One serving after training.
• On rest days, between meals.
• Start with half a serving so your stomach adapts.
Gainer vs protein: [gainer or protein](/blog/gainer-yoki-protein).

Creatine
Raises strength and muscle size — one of the most effective supplements for mass. 3–5 g a day, every day: [how to take creatine](/blog/kreatin-qanday-ichiladi).

Sample day (70 kg man)
• Breakfast: eggs, porridge, bread, banana.
• Lunch: rice or pasta, meat, salad.
• After training: gainer (1 serving) + 5 g creatine.
• Dinner: meat or fish, potatoes, vegetables.
• Before bed: cottage cheese or [casein](/categories/kazein).

Common mistakes
• Drinking gainer without training — the weight comes as fat.
• Too little sleep — muscle recovers during sleep; you need 7–9 hours.
• Replacing meals with gainer — it is an add-on, not your main food.
• Changing the programme every week — add weight to the bar gradually.

NutriZone carries genuine [gainers](/categories/geynerlar), [protein](/categories/proteinlar) and [creatine](/categories/kreatin); compare the price per serving in the [best gainers](/top/geyner) list.

Important: under 18, or with diabetes or kidney disease, take gainers and other supplements only after talking to your doctor.""",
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
    dependencies = [("content", "0007_seed_seo_articles_2")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
