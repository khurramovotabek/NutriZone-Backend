"""
Fourth batch of long-form /blog articles (2026-12-22): glutamine, choosing a multivitamin, melatonin, electrolytes,
casein -- catalogue topics with live categories (and /top lists for glutamine + multivitamins) but no guide yet.
Same rules as 0006-0008: Uzbek base fields, ru/en in `i18n`, ArticleBody plain-text format, idempotent per slug
(editors' changes are never overwritten), reverse is a no-op.
"""
from datetime import timedelta

from django.db import migrations
from django.utils import timezone

POSTS = [
    # ------------------------------------------------------------------ glutamine
    {
        "slug": "glutamin-qanday-ichiladi",
        "title": "Glutamin qanday ichiladi: kimga kerak, qancha va qachon",
        "excerpt": "Glutamin nima, sportchiga real foydasi, kuniga necha gramm, mashg'ulotdan oldin yoki keyin, kimga kerak emas.",
        "body": """Glutamin — organizmda eng ko'p uchraydigan aminokislota. Uning katta qismi mushaklarda saqlanadi, ichak hujayralari va immun tizimi esa uni asosiy «yoqilg'i» sifatida ishlatadi. Organizm glutaminni o'zi ham hosil qiladi, lekin og'ir mashg'ulot, stress yoki kasallik davrida ehtiyoj oshadi.

Glutamin nima beradi?
• Og'ir va uzoq mashg'ulotlardan keyin tiklanishni qo'llab-quvvatlaydi.
• Ichak devori va hazm qilish salomatligi uchun muhim.
• Intensiv mashg'ulot davrida immun tizimini qo'llab-quvvatlashi mumkin.
• Kaloriya taqchilligida (quritishda) mushak to'qimasini saqlashga yordam berishi mumkin.

Halol javob: mushak o'sadimi?
Ovqat bilan yetarli protein olsangiz, glutamin mushakni sezilarli o'stirmaydi — bu ishni [protein](/blog/protein-qanday-ichiladi) va [kreatin](/blog/kreatin-qanday-ichiladi) yaxshiroq qiladi. Glutaminning foydasi ko'proq tiklanish, ichak va immunitet tomonida, ayniqsa kuniga ikki marta yoki juda og'ir mashq qiladiganlarda.

Qancha va qachon ichiladi?
Odatda kuniga 5–10 g, ikki qismga bo'lib: mashg'ulotdan keyin va kechqurun uxlashdan oldin. Dam olish kunlari ertalab nahorga ichish mumkin. Kukunning ta'mi deyarli yo'q — suv, sharbat yoki protein kokteyliga qo'shib ichiladi.

Kimga ko'proq foyda beradi?
• Kuniga 1–2 marta og'ir mashq qiladiganlar va chidamlilik sportchilari (yugurish, kurash, futbol).
• Quritish davridagilar.
• Tez-tez shamollab qoladigan, kam uxlaydigan va stressda yuradiganlar.

Kimga shart emas?
Haftasiga 2–3 marta yengil mashq qiladigan va ovqatdan yetarli protein oladigan odamga glutamin majburiy emas. Avval asosiylarni yoping: protein, kreatin, uyqu.

NutriZone'da [glutamin](/categories/glutamin) kukun va kapsula holida original; narxni porsiya bo'yicha [eng yaxshi glutaminlar](/top/glutamin) ro'yxatida solishtiring. Tiklanish uchun boshqa qo'shimchalar: [tiklanish](/categories/tiklanish) va [aminokislotalar](/categories/aminokislotalar).

Muhim: jigar yoki buyrak kasalligida, homiladorlikda va 18 yoshgacha glutaminni shifokor bilan kelishib qabul qiling.""",
        "i18n": {
            "ru": {
                "title": "Как принимать глютамин: кому нужен, сколько и когда",
                "excerpt": "Что такое глютамин, реальная польза для спортсмена, сколько граммов в день, до или после тренировки, кому он не нужен.",
                "body": """Глютамин — самая распространённая аминокислота в организме. Большая её часть хранится в мышцах, а клетки кишечника и иммунная система используют её как основное «топливо». Организм вырабатывает глютамин сам, но при тяжёлых тренировках, стрессе или болезни потребность растёт.

Что даёт глютамин?
• Поддерживает восстановление после тяжёлых и длительных тренировок.
• Важен для стенки кишечника и пищеварения.
• Может поддерживать иммунитет в период интенсивных тренировок.
• Может помогать сохранять мышцы при дефиците калорий (на сушке).

Честный ответ: растут ли мышцы?
Если вы получаете достаточно белка из еды, глютамин заметно мышцы не растит — с этим лучше справляются [протеин](/blog/protein-qanday-ichiladi) и [креатин](/blog/kreatin-qanday-ichiladi). Польза глютамина — скорее восстановление, кишечник и иммунитет, особенно у тех, кто тренируется дважды в день или очень тяжело.

Сколько и когда пить?
Обычно 5–10 г в день в два приёма: после тренировки и вечером перед сном. В дни отдыха можно утром натощак. У порошка почти нет вкуса — его добавляют в воду, сок или протеиновый коктейль.

Кому полезнее всего?
• Тем, кто тренируется тяжело 1–2 раза в день, и спортсменам на выносливость (бег, борьба, футбол).
• Тем, кто на сушке.
• Тем, кто часто простужается, мало спит и много нервничает.

Кому не обязателен?
Если вы тренируетесь легко 2–3 раза в неделю и получаете достаточно белка из еды, глютамин не обязателен. Сначала закройте основу: протеин, креатин, сон.

В NutriZone — оригинальный [глютамин](/categories/glutamin) в порошке и капсулах; сравните цену за порцию в списке [лучших глютаминов](/top/glutamin). Другие добавки для восстановления: [восстановление](/categories/tiklanish) и [аминокислоты](/categories/aminokislotalar).

Важно: при болезнях печени или почек, во время беременности и до 18 лет принимайте глютамин после консультации с врачом.""",
            },
            "en": {
                "title": "How to take glutamine: who needs it, how much and when",
                "excerpt": "What glutamine is, its real benefit for athletes, how many grams a day, before or after training, and who can skip it.",
                "body": """Glutamine is the most abundant amino acid in the body. Most of it is stored in muscle, and gut cells and the immune system use it as a main fuel. The body makes glutamine on its own, but the need rises with hard training, stress or illness.

What does glutamine do?
• Supports recovery after hard, long training sessions.
• Matters for the gut lining and digestion.
• May support the immune system during intense training blocks.
• May help preserve muscle in a calorie deficit (when cutting).

Honest answer: does it build muscle?
If you already get enough protein from food, glutamine will not noticeably build muscle — [protein](/blog/protein-qanday-ichiladi) and [creatine](/blog/kreatin-qanday-ichiladi) do that job better. Glutamine's benefit is mostly recovery, gut and immunity, especially for people who train twice a day or very hard.

How much and when?
Usually 5–10 g a day split into two doses: after training and in the evening before bed. On rest days you can take it in the morning on an empty stomach. The powder is almost tasteless — mix it into water, juice or a protein shake.

Who benefits most?
• People who train hard once or twice a day, and endurance athletes (running, wrestling, football).
• People who are cutting.
• People who catch colds often, sleep little and live under stress.

Who can skip it?
If you train lightly 2–3 times a week and get enough protein from food, glutamine is optional. Cover the basics first: protein, creatine, sleep.

NutriZone carries genuine [glutamine](/categories/glutamin) as powder and capsules; compare the price per serving in the [best glutamine](/top/glutamin) list. More for recovery: [recovery](/categories/tiklanish) and [amino acids](/categories/aminokislotalar).

Important: with liver or kidney disease, during pregnancy and under 18, take glutamine only after talking to your doctor.""",
            },
        },
    },
    # ------------------------------------------------------------------ multivitamins
    {
        "slug": "multivitamin-qanday-tanlanadi",
        "title": "Multivitamin qanday tanlanadi: erkaklar, ayollar va bolalar uchun",
        "excerpt": "Multivitamin kimga kerak, tarkibda nimaga qarash kerak, erkak va ayol formulalarining farqi, qachon va qanday ichiladi.",
        "body": """Multivitamin — bir tabletka yoki kapsulada asosiy vitaminlar va minerallar to'plami. U to'g'ri ovqatlanishni almashtirmaydi, lekin ratsiondagi «teshiklarni» yopishga yordam beradi: qishda meva-sabzavot kam, ish ko'p, uyqu yetmaydi, mashg'ulot esa ehtiyojni oshiradi.

Multivitamin kimga kerak?
• Sport bilan muntazam shug'ullanadiganlar — terlash bilan minerallar yo'qoladi.
• Parhezda yoki kam kaloriya bilan yuradiganlar.
• Meva, sabzavot va baliqni kam yeydiganlar.
• Ko'p charchaydigan, qishda tez-tez shamollaydiganlar.

Tarkibda nimaga qarash kerak?
• Vitamin D3 — O'zbekistonda qishda ko'pchilikda yetishmaydi. Batafsil: [vitamin D3 qanday ichiladi](/blog/vitamin-d3-qanday-ichiladi).
• B guruhi vitaminlari — energiya almashinuvi va asab tizimi uchun.
• Rux, selen, magniy — immunitet, gormonlar va uyqu uchun.
• Temir — asosan ayollar uchun; erkaklar formulalarida odatda kam yoki umuman yo'q.
• Dozalar kunlik me'yorning taxminan 100% atrofida bo'lgani ma'qul — «1000%» degan yozuv sifat belgisi emas.

Erkaklar, ayollar va bolalar formulasi farqi
• [Erkaklar uchun](/categories/erkaklar-uchun) — ko'proq rux, selen, B vitaminlari, temirsiz yoki kam temirli.
• [Ayollar uchun](/categories/ayollar-uchun) — temir, foliy kislotasi, biotin, ko'pincha kollagen yoki kalsiy qo'shilgan.
• [Bolalar uchun](/categories/bolalar-multivitaminlari) — yoshga mos past dozalar, ko'pincha chaynaladigan yoki marmelad shaklida.

Qachon va qanday ichiladi?
Ovqat bilan — ayniqsa yog'li ovqat bilan: A, D, E, K vitaminlari yog'da eriydi va shunda yaxshi so'riladi. Odatda kuniga 1 porsiya ertalab yoki tushlikda. Kechqurun ichsangiz, B vitaminlari ba'zilarda uyquga xalaqit berishi mumkin. Odatda 2–3 oy ichib, keyin tanaffus qilinadi.

Ko'p uchraydigan xatolar
• Bir vaqtda bir nechta kompleks ichish — dozalar ustma-ust tushadi.
• Kofe yoki choy bilan ichish — temir va ba'zi minerallar yomon so'riladi.
• Natijani bir haftada kutish — farq odatda 3–4 haftadan keyin seziladi.

NutriZone'da [multivitaminlar](/categories/multivitaminlar) erkaklar, ayollar va bolalar uchun original holda; narxni porsiya bo'yicha [eng yaxshi multivitaminlar](/top/multivitamin) ro'yxatida solishtiring. Alohida [vitaminlar](/categories/vitaminlar) va [minerallar](/categories/minerallar) ham bor.

Muhim: homiladorlikda, surunkali kasallikda yoki doimiy dori ichsangiz, multivitaminni shifokor bilan kelishib tanlang.""",
        "i18n": {
            "ru": {
                "title": "Как выбрать мультивитамины: для мужчин, женщин и детей",
                "excerpt": "Кому нужны мультивитамины, на что смотреть в составе, чем отличаются мужские и женские формулы, когда и как принимать.",
                "body": """Мультивитамины — набор основных витаминов и минералов в одной таблетке или капсуле. Они не заменяют нормальное питание, но помогают закрыть «дыры» в рационе: зимой мало овощей и фруктов, много работы, мало сна, а тренировки повышают потребность.

Кому нужны мультивитамины?
• Тем, кто регулярно тренируется — с потом теряются минералы.
• Тем, кто на диете или ест мало калорий.
• Тем, кто редко ест фрукты, овощи и рыбу.
• Тем, кто быстро устаёт и часто простужается зимой.

На что смотреть в составе?
• Витамин D3 — в Узбекистане зимой его не хватает у многих. Подробнее: [как принимать витамин D3](/blog/vitamin-d3-qanday-ichiladi).
• Витамины группы B — для энергетического обмена и нервной системы.
• Цинк, селен, магний — для иммунитета, гормонов и сна.
• Железо — в основном для женщин; в мужских формулах его обычно мало или нет совсем.
• Лучше, когда дозы около 100% суточной нормы — надпись «1000%» не признак качества.

Чем отличаются мужские, женские и детские формулы
• [Для мужчин](/categories/erkaklar-uchun) — больше цинка, селена, витаминов B, без железа или с малым его количеством.
• [Для женщин](/categories/ayollar-uchun) — железо, фолиевая кислота, биотин, часто добавлены коллаген или кальций.
• [Для детей](/categories/bolalar-multivitaminlari) — дозы по возрасту, часто в жевательной форме или в виде мармелада.

Когда и как принимать?
Во время еды — особенно с жирной: витамины A, D, E, K жирорастворимые и так лучше усваиваются. Обычно 1 порция в день утром или в обед. Вечером витамины B у некоторых мешают сну. Обычно пьют 2–3 месяца, затем делают перерыв.

Частые ошибки
• Пить несколько комплексов одновременно — дозы суммируются.
• Запивать кофе или чаем — железо и некоторые минералы усваиваются хуже.
• Ждать эффекта через неделю — разница обычно заметна через 3–4 недели.

В NutriZone — оригинальные [мультивитамины](/categories/multivitaminlar) для мужчин, женщин и детей; сравните цену за порцию в списке [лучших мультивитаминов](/top/multivitamin). Есть и отдельные [витамины](/categories/vitaminlar) и [минералы](/categories/minerallar).

Важно: при беременности, хронических заболеваниях или постоянном приёме лекарств выбирайте мультивитамины вместе с врачом.""",
            },
            "en": {
                "title": "How to choose a multivitamin: for men, women and kids",
                "excerpt": "Who needs a multivitamin, what to check on the label, how men's and women's formulas differ, and when and how to take one.",
                "body": """A multivitamin packs the main vitamins and minerals into one tablet or capsule. It does not replace a proper diet, but it helps fill the gaps: in winter there is little fresh produce, work is busy, sleep is short, and training raises your needs.

Who needs a multivitamin?
• People who train regularly — minerals are lost in sweat.
• People on a diet or eating few calories.
• People who rarely eat fruit, vegetables and fish.
• People who tire easily and catch colds often in winter.

What to check on the label
• Vitamin D3 — many people in Uzbekistan run low in winter. More: [how to take vitamin D3](/blog/vitamin-d3-qanday-ichiladi).
• B vitamins — for energy metabolism and the nervous system.
• Zinc, selenium, magnesium — for immunity, hormones and sleep.
• Iron — mainly for women; men's formulas usually have little or none.
• Doses around 100% of the daily value are best — "1000%" on the label is not a sign of quality.

Men's, women's and kids' formulas
• [For men](/categories/erkaklar-uchun) — more zinc, selenium and B vitamins, with little or no iron.
• [For women](/categories/ayollar-uchun) — iron, folic acid, biotin, often with added collagen or calcium.
• [For kids](/categories/bolalar-multivitaminlari) — age-appropriate doses, often chewable or gummies.

When and how to take it
With a meal — ideally one with some fat: vitamins A, D, E and K are fat-soluble and absorb better that way. Usually one serving a day at breakfast or lunch. Taken in the evening, B vitamins keep some people awake. A common pattern is 2–3 months on, then a break.

Common mistakes
• Taking several multis at once — the doses add up.
• Washing it down with coffee or tea — iron and some minerals absorb worse.
• Expecting results in a week — the difference usually shows after 3–4 weeks.

NutriZone carries genuine [multivitamins](/categories/multivitaminlar) for men, women and kids; compare the price per serving in the [best multivitamins](/top/multivitamin) list. Single [vitamins](/categories/vitaminlar) and [minerals](/categories/minerallar) are there too.

Important: if you are pregnant, have a chronic condition or take regular medication, choose a multivitamin together with your doctor.""",
            },
        },
    },
    # ------------------------------------------------------------------ melatonin
    {
        "slug": "melatonin-qanday-ichiladi",
        "title": "Melatonin qanday ichiladi: uyqu uchun doza, vaqt va ehtiyot choralari",
        "excerpt": "Melatonin nima, kimga yordam beradi, necha mg va qachon ichiladi, odat qiladimi, kimlar ichmasligi kerak.",
        "body": """Melatonin — miya qorong'ida ishlab chiqaradigan «uyqu gormoni». U organizmga «kun tugadi, uxlash vaqti» degan signal beradi. Kechgacha telefon ekrani, kech ishlash, smenali ish yoki vaqt mintaqasini almashtirish bu signalni buzadi — shunda melatonin qo'shimchasi yordam berishi mumkin.

Melatonin kimga yordam beradi?
• Uxlab qolish qiyin bo'lganlarga — yotib, uzoq vaqt uxlay olmaganlarga.
• Uchishdan keyin (jet lag) yangi vaqtga moslashishda.
• Smenali ishlaydiganlarga — kunduzi uxlash kerak bo'lganda.
• Kechki mashg'ulotdan keyin tinchlana olmaydiganlarga.

Halol javob: bu uxlatadigan dori emasmi?
Yo'q. Melatonin uxlatuvchi dori kabi «o'chirib qo'ymaydi» — u uyqu vaqtini to'g'rilaydi. Uyqu buzilishining sababi stress, kofein yoki kasallik bo'lsa, faqat melatonin bilan muammo hal bo'lmaydi.

Qancha va qachon ichiladi?
• Kattalar uchun odatda 1–3 mg yetarli; kichik dozadan boshlang. Ko'proq ichish har doim yaxshiroq ishlamaydi.
• Uxlashdan 30–60 daqiqa oldin ichiladi.
• Ichgandan keyin chiroqni pasaytiring va telefonni chetga qo'ying — yorug'lik melatoninning ta'sirini kamaytiradi.
• Jet lagda yangi joyning uyqu vaqtida 3–5 kun ichiladi.

Odat qiladimi?
Melatonin uxlatuvchi dorilar kabi qaramlik keltirib chiqarmaydi deb hisoblanadi. Shunga qaramay, u qisqa muddatli yordamchi sifatida ishlatiladi — odatda bir necha hafta. Uyqu muammosi uzoq davom etsa, shifokorga murojaat qiling.

Uyqu uchun boshqa yordamchilar
[Magniy](/blog/magniy-qanday-ichiladi) asab tizimini tinchlantiradi va mushak taranglashuvini kamaytiradi. Tayyor [uyqu komplekslarida](/categories/uyqu-kompleksi) melatonin, magniy, L-teanin va o'simlik ekstraktlari birga keladi.

Kechki mashg'ulotdan keyin uxlay olmasangiz
Ko'pincha sabab pre-workout yoki kofein bo'ladi — kofein 6–8 soatgacha ta'sir qiladi. Kechqurun mashq qilsangiz, [stimulyatorsiz pre-workout](/categories/stimulyatorsiz) tanlang. Batafsil: [pre-workout qanday ichiladi](/blog/pre-workout-nima-va-qanday-ichiladi).

NutriZone'da [melatonin](/categories/melatonin) va [sog'lom uyqu](/categories/soglom-uyqu) uchun boshqa qo'shimchalar original holda.

Muhim: homiladorlik va emizish davrida, 18 yoshgacha, autoimmun kasallik, depressiya yoki qon bosimiga, qonni suyultiruvchi yoki tinchlantiruvchi dori ichsangiz, melatoninni faqat shifokor bilan kelishib qabul qiling. Ichgandan keyin mashina haydamang.""",
        "i18n": {
            "ru": {
                "title": "Как принимать мелатонин: доза, время и меры предосторожности для сна",
                "excerpt": "Что такое мелатонин, кому он помогает, сколько мг и когда пить, вызывает ли привыкание, кому нельзя.",
                "body": """Мелатонин — «гормон сна», который мозг вырабатывает в темноте. Он даёт организму сигнал: «день закончился, пора спать». Экран телефона допоздна, поздняя работа, сменный график или смена часового пояса сбивают этот сигнал — и тогда добавка мелатонина может помочь.

Кому помогает мелатонин?
• Тем, кому трудно заснуть — кто долго лежит и не может уснуть.
• При перелётах (джетлаг) — чтобы привыкнуть к новому времени.
• Тем, кто работает посменно и должен спать днём.
• Тем, кто не может успокоиться после вечерней тренировки.

Честный ответ: это не снотворное?
Нет. Мелатонин не «выключает» как снотворное — он настраивает время сна. Если причина плохого сна — стресс, кофеин или болезнь, одним мелатонином проблему не решить.

Сколько и когда пить?
• Взрослым обычно хватает 1–3 мг; начинайте с малой дозы. Больше — не всегда лучше.
• Пьют за 30–60 минут до сна.
• После приёма приглушите свет и отложите телефон — свет снижает действие мелатонина.
• При джетлаге — 3–5 дней в час сна по новому времени.

Вызывает ли привыкание?
Считается, что мелатонин не вызывает зависимости, как снотворные. Но всё же это краткосрочная помощь — обычно на несколько недель. Если проблемы со сном длятся долго, обратитесь к врачу.

Другие помощники для сна
[Магний](/blog/magniy-qanday-ichiladi) успокаивает нервную систему и снимает мышечное напряжение. В готовых [комплексах для сна](/categories/uyqu-kompleksi) мелатонин, магний, L-теанин и растительные экстракты идут вместе.

Если не можете уснуть после вечерней тренировки
Чаще всего причина — предтреник или кофеин: кофеин действует до 6–8 часов. Если тренируетесь вечером, выбирайте [предтреник без стимуляторов](/categories/stimulyatorsiz). Подробнее: [как принимать предтреник](/blog/pre-workout-nima-va-qanday-ichiladi).

В NutriZone — оригинальный [мелатонин](/categories/melatonin) и другие добавки для [здорового сна](/categories/soglom-uyqu).

Важно: при беременности и кормлении, до 18 лет, при аутоиммунных заболеваниях, депрессии, а также если вы принимаете препараты от давления, разжижающие кровь или успокоительные, принимайте мелатонин только после консультации с врачом. После приёма не садитесь за руль.""",
            },
            "en": {
                "title": "How to take melatonin: dose, timing and precautions for sleep",
                "excerpt": "What melatonin is, who it helps, how many mg and when to take it, whether it is habit-forming, and who should avoid it.",
                "body": """Melatonin is the "sleep hormone" the brain releases in the dark. It tells the body that the day is over and it is time to sleep. Late-night screens, late work, shift work or crossing time zones disrupt that signal — and that is where a melatonin supplement can help.

Who does melatonin help?
• People who struggle to fall asleep — who lie awake for a long time.
• Travellers adjusting to a new time zone (jet lag).
• Shift workers who need to sleep during the day.
• People who cannot wind down after an evening workout.

Honest answer: is it a sleeping pill?
No. Melatonin does not knock you out like a sleeping pill — it resets the timing of sleep. If poor sleep comes from stress, caffeine or illness, melatonin alone will not fix it.

How much and when?
• For adults 1–3 mg is usually enough; start low. More is not always better.
• Take it 30–60 minutes before bed.
• Afterwards dim the lights and put the phone away — light blunts melatonin's effect.
• For jet lag, take it at bedtime in the new time zone for 3–5 days.

Is it habit-forming?
Melatonin is not considered addictive the way sleeping pills are. Even so, it is meant as short-term help — usually for a few weeks. If sleep problems last, see a doctor.

Other sleep helpers
[Magnesium](/blog/magniy-qanday-ichiladi) calms the nervous system and eases muscle tension. Ready-made [sleep complexes](/categories/uyqu-kompleksi) combine melatonin, magnesium, L-theanine and herbal extracts.

If you cannot sleep after an evening workout
The usual cause is a pre-workout or caffeine — caffeine acts for up to 6–8 hours. If you train in the evening, choose a [stimulant-free pre-workout](/categories/stimulyatorsiz). More: [how to take a pre-workout](/blog/pre-workout-nima-va-qanday-ichiladi).

NutriZone carries genuine [melatonin](/categories/melatonin) and other supplements for [healthy sleep](/categories/soglom-uyqu).

Important: during pregnancy and breastfeeding, under 18, with autoimmune disease or depression, or if you take blood-pressure medicine, blood thinners or sedatives, take melatonin only after talking to your doctor. Do not drive after taking it.""",
            },
        },
    },
    # ------------------------------------------------------------------ electrolytes
    {
        "slug": "elektrolitlar-nima-uchun-kerak",
        "title": "Elektrolitlar nima uchun kerak: sportda, issiqda va terlaganda",
        "excerpt": "Natriy, kaliy, magniy nima qiladi, elektrolit yetishmovchiligi belgilari, izotonik kimga kerak va qanday ichiladi.",
        "body": """Elektrolitlar — suvda eriganda elektr zaryadini tashiydigan minerallar: natriy, kaliy, magniy, kalsiy va xlorid. Ular mushaklarning qisqarishini, asab signallarini va organizmdagi suv muvozanatini boshqaradi. Terlaganda biz faqat suv emas, shu minerallarni ham yo'qotamiz.

Elektrolitlar nima qiladi?
• Natriy — suvni organizmda ushlab turadi, ter bilan eng ko'p yo'qoladi.
• Kaliy — mushak va yurak ishi uchun muhim.
• [Magniy](/blog/magniy-qanday-ichiladi) — mushak bo'shashishi, tortishishlarning oldini olish va uyqu uchun.
• Kalsiy — mushak qisqarishi va suyaklar uchun.

Yetishmovchilik belgilari
• Mashg'ulot paytida yoki kechasi mushak tortishishi (sudorga).
• Bosh og'rig'i, bosh aylanishi, holsizlik.
• Ko'p suv ichsangiz ham chanqoq bosilmasligi.
• Kiyimda oq tuz izlari — ter tarkibida natriy ko'p.

Kimga elektrolit kerak?
• Bir soatdan uzoq mashq qiladiganlarga — yugurish, futbol, kurash, velosiped.
• Yozgi issiqda ochiq havoda mashq qiladigan yoki ishlaydiganlarga.
• Ko'p terlaydiganlarga.
• Quritish va past uglevodli parhezda — bu davrda organizm ko'proq suv va natriy chiqaradi.

Oddiy suv yetmaydimi?
Bir soatgacha yengil mashg'ulotda oddiy suv yetarli. Uzoq yoki issiqdagi mashg'ulotda faqat suv ichish elektrolitlarni yanada «suyultirib» yuborishi mumkin — shunda [izotonik](/categories/izotonik) yoki elektrolit kukuni yaxshiroq.

Qanday ichiladi?
• Mashg'ulotdan oldin: 300–500 ml suv.
• Mashg'ulot paytida: har 15–20 daqiqada bir necha qultum, soatiga taxminan 0,5–0,8 l elektrolitli ichimlik.
• Mashg'ulotdan keyin: yo'qotilgan vazn qancha bo'lsa, shuncha suyuqlikning 1,5 baravarini asta-sekin ichish.
• Kukunni qadoqdagi nisbatda suyultiring — juda quyuq ichimlik oshqozonni bezovta qiladi.

Izotonik, elektrolit va energetik ichimlik farqi
• Izotonik — elektrolitlar + bir oz uglevod, uzoq mashg'ulot uchun.
• Elektrolit (shakarsiz) — faqat minerallar, parhez va kundalik ichish uchun.
• Energetik ichimlik — kofein va shakar, suyuqlik o'rnini bosmaydi.

NutriZone'da [elektrolitlar](/categories/elektrolitlar) va [izotoniklar](/categories/izotonik) original holda; uzoq mashg'ulot uchun [uglevodlar](/categories/uglevodlar) ham bor.

Muhim: buyrak yoki yurak kasalligida, qon bosimi yuqori bo'lsa yoki tuzsiz parhezda elektrolit qo'shimchalarini shifokor bilan kelishib qabul qiling.""",
        "i18n": {
            "ru": {
                "title": "Зачем нужны электролиты: на тренировках, в жару и при потоотделении",
                "excerpt": "Что делают натрий, калий и магний, признаки нехватки электролитов, кому нужен изотоник и как его пить.",
                "body": """Электролиты — минералы, которые в воде переносят электрический заряд: натрий, калий, магний, кальций и хлорид. Они управляют сокращением мышц, нервными сигналами и водным балансом организма. С потом мы теряем не только воду, но и эти минералы.

Что делают электролиты?
• Натрий — удерживает воду в организме, больше всего теряется с потом.
• Калий — важен для работы мышц и сердца.
• [Магний](/blog/magniy-qanday-ichiladi) — для расслабления мышц, профилактики судорог и сна.
• Кальций — для сокращения мышц и костей.

Признаки нехватки
• Судороги в мышцах во время тренировки или ночью.
• Головная боль, головокружение, слабость.
• Жажда не проходит, даже если пьёте много воды.
• Белые солевые следы на одежде — в поте много натрия.

Кому нужны электролиты?
• Тем, кто тренируется дольше часа — бег, футбол, борьба, велосипед.
• Тем, кто тренируется или работает на улице в летнюю жару.
• Тем, кто сильно потеет.
• На сушке и низкоуглеводной диете — в этот период организм выводит больше воды и натрия.

Разве обычной воды мало?
На лёгкой тренировке до часа обычной воды достаточно. На долгой тренировке или в жару одна только вода может ещё сильнее «разбавить» электролиты — тогда лучше [изотоник](/categories/izotonik) или порошок электролитов.

Как пить?
• До тренировки: 300–500 мл воды.
• Во время: несколько глотков каждые 15–20 минут, примерно 0,5–0,8 л напитка с электролитами в час.
• После: постепенно выпить в 1,5 раза больше жидкости, чем потеряно веса.
• Разводите порошок в пропорции с упаковки — слишком концентрированный напиток раздражает желудок.

Изотоник, электролиты и энергетик — в чём разница
• Изотоник — электролиты + немного углеводов, для долгих тренировок.
• Электролиты (без сахара) — только минералы, для диеты и ежедневного приёма.
• Энергетик — кофеин и сахар, жидкость не восполняет.

В NutriZone — оригинальные [электролиты](/categories/elektrolitlar) и [изотоники](/categories/izotonik); для долгих тренировок есть и [углеводы](/categories/uglevodlar).

Важно: при болезнях почек или сердца, повышенном давлении или бессолевой диете принимайте электролиты после консультации с врачом.""",
            },
            "en": {
                "title": "Why you need electrolytes: in training, in the heat and when you sweat",
                "excerpt": "What sodium, potassium and magnesium do, signs of low electrolytes, who needs an isotonic drink and how to drink it.",
                "body": """Electrolytes are minerals that carry an electric charge in water: sodium, potassium, magnesium, calcium and chloride. They control muscle contraction, nerve signals and the body's water balance. When we sweat we lose not only water but these minerals too.

What do electrolytes do?
• Sodium — holds water in the body and is the one lost most in sweat.
• Potassium — key for muscle and heart function.
• [Magnesium](/blog/magniy-qanday-ichiladi) — for muscle relaxation, preventing cramps and sleep.
• Calcium — for muscle contraction and bones.

Signs you are running low
• Muscle cramps during training or at night.
• Headache, dizziness, weakness.
• Thirst that will not go away however much water you drink.
• White salt marks on your clothes — your sweat is high in sodium.

Who needs electrolytes?
• People who train for more than an hour — running, football, wrestling, cycling.
• People who train or work outdoors in summer heat.
• Heavy sweaters.
• People cutting or on a low-carb diet — the body sheds more water and sodium then.

Isn't plain water enough?
For light training under an hour, plain water is fine. For long sessions or in the heat, water alone can dilute your electrolytes further — an [isotonic drink](/categories/izotonik) or electrolyte powder is the better choice.

How to drink
• Before training: 300–500 ml of water.
• During: a few sips every 15–20 minutes, roughly 0.5–0.8 l of electrolyte drink per hour.
• After: slowly drink about 1.5 times the weight you lost.
• Mix powders at the ratio on the pack — a drink that is too strong upsets the stomach.

Isotonic vs electrolyte vs energy drink
• Isotonic — electrolytes plus some carbohydrate, for long sessions.
• Electrolyte (sugar-free) — minerals only, for dieting and everyday use.
• Energy drink — caffeine and sugar; it does not replace fluids.

NutriZone carries genuine [electrolytes](/categories/elektrolitlar) and [isotonic drinks](/categories/izotonik), plus [carbohydrates](/categories/uglevodlar) for long sessions.

Important: with kidney or heart disease, high blood pressure or a low-salt diet, take electrolyte supplements only after talking to your doctor.""",
            },
        },
    },
    # ------------------------------------------------------------------ casein
    {
        "slug": "kazein-qanday-ichiladi",
        "title": "Kazein qanday ichiladi: «tungi protein» kimga kerak va whey'dan farqi",
        "excerpt": "Kazein nima, whey proteindan farqi, uxlashdan oldin ichish kerakmi, porsiya, ozish va massa olishda foydasi.",
        "body": """Kazein — sutdagi asosiy oqsil: sut oqsilining taxminan 80% i kazein, 20% i zardob (whey). Uning asosiy xususiyati — sekin hazm bo'lishi. Oshqozonda u quyuq massaga aylanadi va aminokislotalarni 6–8 soat davomida asta-sekin qonga chiqarib turadi. Shuning uchun uni «tungi protein» deb atashadi.

Kazein va whey farqi
• Whey — tez so'riladi (1–2 soat), mashg'ulotdan keyin eng qulay.
• Kazein — sekin so'riladi (6–8 soat), uzoq vaqt ovqat yemaydigan paytlar uchun.
• Kazein kokteyli quyuqroq, krem yoki puding kabi bo'ladi va uzoqroq to'q tutadi.
Batafsil: [protein turlari: izolyat, konsentrat, gidrolizat](/blog/protein-turlari-izolyat-konsentrat-gidrolizat).

Kazein nima beradi?
• Uyqu paytida mushakni aminokislotalar bilan ta'minlab, parchalanishini kamaytiradi.
• Uzoq to'qlik hissi beradi — ozishda kechki ochlikni bosishga yordam beradi.
• Ovqatlar orasida uzoq tanaffus bo'lganda (ish, o'qish) qulay.
• Kalsiyga boy.

Qancha va qachon ichiladi?
• Uxlashdan 30–60 daqiqa oldin 30–40 g (odatda 1 porsiya).
• Ovqatlar orasida 4–5 soatdan ko'p tanaffus bo'lsa — 1 porsiya.
• 250–300 ml suv yoki sut bilan aralashtiring; quyuqroq ichish uchun kamroq suyuqlik qo'shing yoki qoshiq bilan puding qilib yeng.
• Mashg'ulotdan keyin whey yaxshiroq; kazein uni almashtirmaydi, to'ldiradi.

Ozish va massa olishda
Ozishda kazein kechki ovqatdagi shirinlik yoki yengil ovqat o'rnini bosishi mumkin: kaloriyasi past, oqsili yuqori, uzoq to'q tutadi. Massa olishda esa kunlik oqsil me'yorini (vazniga 1,6–2 g/kg) yopishga yordam beradi. Batafsil: [ozish uchun sport ozuqalari](/blog/ozish-uchun-sport-ozuqalari) va [massa olish uchun sport ozuqalari](/blog/massa-olish-uchun-sport-ozuqalari).

Kazein o'rniga nima bo'ladi?
Tvorog — tabiiy kazein manbai: 200 g tvorogda taxminan 30–35 g oqsil bor. Kukun esa qulayroq, aniq dozali va har xil ta'mlarda.

Kimga to'g'ri kelmaydi?
Sut oqsiliga allergiyasi borlarga. Laktozani yomon hazm qiladiganlar uchun misellyar kazein odatda ancha yengil o'tadi, lekin avval kichik porsiyadan boshlang. Muqobil — [vegan protein](/categories/vegan-protein).

NutriZone'da [kazein](/categories/kazein) va boshqa [proteinlar](/categories/proteinlar) original holda; narxni 25 g oqsil bo'yicha [eng yaxshi proteinlar](/top/protein) ro'yxatida solishtiring.

Muhim: buyrak kasalligida yoki 18 yoshgacha protein qo'shimchalarini shifokor bilan kelishib qabul qiling.""",
        "i18n": {
            "ru": {
                "title": "Как принимать казеин: «ночной протеин» и отличие от сывороточного",
                "excerpt": "Что такое казеин, чем отличается от whey, нужно ли пить перед сном, порция, польза при похудении и наборе массы.",
                "body": """Казеин — основной белок молока: примерно 80% молочного белка — казеин, 20% — сыворотка (whey). Его главная особенность — медленное усвоение. В желудке он превращается в густую массу и 6–8 часов постепенно отдаёт аминокислоты в кровь. Поэтому его называют «ночным протеином».

Казеин и whey — в чём разница
• Whey — усваивается быстро (1–2 часа), удобнее всего после тренировки.
• Казеин — усваивается медленно (6–8 часов), для долгих перерывов без еды.
• Коктейль из казеина гуще, похож на крем или пудинг и дольше насыщает.
Подробнее: [виды протеина: изолят, концентрат, гидролизат](/blog/protein-turlari-izolyat-konsentrat-gidrolizat).

Что даёт казеин?
• Снабжает мышцы аминокислотами во время сна и снижает их распад.
• Даёт долгое чувство сытости — помогает справиться с вечерним голодом при похудении.
• Удобен при долгих перерывах между приёмами пищи (работа, учёба).
• Богат кальцием.

Сколько и когда пить?
• 30–40 г (обычно 1 порция) за 30–60 минут до сна.
• Если между приёмами пищи больше 4–5 часов — 1 порция.
• Смешайте с 250–300 мл воды или молока; для густоты добавьте меньше жидкости или ешьте ложкой как пудинг.
• После тренировки лучше whey; казеин его не заменяет, а дополняет.

При похудении и наборе массы
При похудении казеин может заменить вечерний десерт или перекус: мало калорий, много белка, долго держит сытость. При наборе массы он помогает добрать дневную норму белка (1,6–2 г на кг веса). Подробнее: [спортпит для похудения](/blog/ozish-uchun-sport-ozuqalari) и [спортпит для набора массы](/blog/massa-olish-uchun-sport-ozuqalari).

Чем заменить казеин?
Творог — натуральный источник казеина: в 200 г творога примерно 30–35 г белка. Порошок удобнее, с точной дозой и разными вкусами.

Кому не подходит?
Людям с аллергией на молочный белок. Тем, кто плохо переносит лактозу, мицеллярный казеин обычно заходит заметно легче, но начинайте с небольшой порции. Альтернатива — [веганский протеин](/categories/vegan-protein).

В NutriZone — оригинальный [казеин](/categories/kazein) и другие [протеины](/categories/proteinlar); сравните цену за 25 г белка в списке [лучших протеинов](/top/protein).

Важно: при болезнях почек или до 18 лет принимайте протеиновые добавки после консультации с врачом.""",
            },
            "en": {
                "title": "How to take casein: the night-time protein vs whey",
                "excerpt": "What casein is, how it differs from whey, whether to take it before bed, serving size, and its role in fat loss and gaining.",
                "body": """Casein is milk's main protein: about 80% of milk protein is casein and 20% is whey. Its defining trait is slow digestion. In the stomach it forms a thick curd and releases amino acids into the blood gradually over 6–8 hours. That is why it is called the "night-time protein".

Casein vs whey
• Whey — absorbed fast (1–2 hours), ideal after training.
• Casein — absorbed slowly (6–8 hours), for long stretches without food.
• A casein shake is thicker, like a cream or pudding, and keeps you full longer.
More: [protein types: isolate, concentrate, hydrolysate](/blog/protein-turlari-izolyat-konsentrat-gidrolizat).

What does casein do?
• Feeds muscle with amino acids during sleep and reduces breakdown.
• Keeps you full for a long time — helps with evening hunger when losing fat.
• Handy when meals are far apart (work, study).
• Rich in calcium.

How much and when?
• 30–40 g (usually one serving) 30–60 minutes before bed.
• If there are more than 4–5 hours between meals — one serving.
• Mix with 250–300 ml of water or milk; for a thicker texture use less liquid, or eat it with a spoon as a pudding.
• After training whey is better; casein complements it rather than replacing it.

For fat loss and gaining
When losing fat, casein can replace an evening dessert or snack: few calories, lots of protein, long-lasting fullness. When gaining, it helps you hit your daily protein target (1.6–2 g per kg of body weight). More: [supplements for weight loss](/blog/ozish-uchun-sport-ozuqalari) and [supplements for gaining weight](/blog/massa-olish-uchun-sport-ozuqalari).

What can replace casein?
Cottage cheese (tvorog) is a natural casein source: 200 g has about 30–35 g of protein. The powder is more convenient, precisely dosed and comes in many flavours.

Who should avoid it?
People with a milk-protein allergy. Micellar casein is usually much easier on people who handle lactose poorly, but start with a small serving. The alternative is [vegan protein](/categories/vegan-protein).

NutriZone carries genuine [casein](/categories/kazein) and other [proteins](/categories/proteinlar); compare the price per 25 g of protein in the [best proteins](/top/protein) list.

Important: with kidney disease or under 18, take protein supplements only after talking to your doctor.""",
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
    dependencies = [("content", "0008_seed_seo_articles_3")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
