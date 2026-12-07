"""
Owner's rules (2026-12-06), applied to the knowledge base answers by migration 0020 -- also to entries the shop edited,
because these are policy, not style:

- Age: protein and gainers from 4 years, creatine from 12, in an age-appropriate serving. Pre-workouts, fat burners,
  energy drinks and testosterone boosters stay "not under 18".
- Payment: never "cash on delivery" / "transfer to a card" -- the operator gives the payment details on the
  confirmation call (same wording as the storefront's delivery page, frontend 4298050).

(old text, new text) pairs, replaced wherever the old text appears in answer_uz / answer_ru / answer_en.
"""

REWRITES: tuple[tuple[str, str], ...] = (
    # O'smirlar uchun sport ozuqasi
    ("18 yoshgacha asos — **ovqat**", "O'sayotgan organizm uchun asos — **ovqat**"),
    ("До 18 лет основа — **еда**", "Для растущего организма основа — **еда**"),
    ("Under 18 the base is **food**", "For a growing body the base is **food**"),
    ("• **Protein kokteyl** — ovqatdan yetmasa, ota-ona bilan kelishib, me'yorida (kuniga 1 porsiya) mumkin; bu oddiy oziq-ovqat oqsili.",
     "• **Protein va gainer** — 4 yoshdan mumkin, bu oddiy oziq-ovqat oqsili: o'smirlarga kuniga 1 porsiya, kichik yoshdagilarga porsiyani yoshi va vazniga mos kamaytirib bering."),
    ("• **Протеиновый коктейль** — если белка из еды не хватает, по согласованию с родителями и умеренно (1 порция в день); это обычный пищевой белок.",
     "• **Протеин и гейнер** — можно с 4 лет, это обычный пищевой белок: подросткам 1 порция в день, детям младше порцию уменьшают по возрасту и весу."),
    ("• **Protein shakes** — if food falls short, with parents' agreement and in moderation (1 serving a day); it's ordinary food protein.",
     "• **Protein and gainers** — from 4 years, it's ordinary food protein: 1 serving a day for teens, a smaller serving matched to age and weight for younger children."),
    ("• **Kreatin** — 18 yoshgacha tavsiya etmaymiz (sportchi bo'lsa — faqat sport shifokori bilan).",
     "• **Kreatin** — 12 yoshdan mumkin, yoshga mos dozada: o'smirlarga kuniga 3 g, kattalarga 3–5 g."),
    ("• **Креатин** — до 18 лет не рекомендуем (спортсменам — только со спортивным врачом).",
     "• **Креатин** — можно с 12 лет в дозировке по возрасту: подросткам 3 г в день, взрослым 3–5 г."),
    ("• **Creatine** — we don't recommend it under 18 (young athletes only with a sports doctor).",
     "• **Creatine** — from 12 years in an age-appropriate dose: 3 g a day for teens, 3–5 g for adults."),
    # Kreatin nima
    ("**Kimga mos emas:** buyrak kasalligi bo'lsa (shifokor bilan), 18 yoshgacha.",
     "**Yosh:** 12 yoshdan, yoshga mos dozada. Buyrak kasalligi bo'lsa — shifokor bilan kelishib."),
    ("**Кому не подходит:** при болезнях почек (только с врачом), до 18 лет.",
     "**Возраст:** с 12 лет, в дозировке по возрасту. При болезнях почек — по согласованию с врачом."),
    ("**Not for:** kidney disease (only with a doctor), under 18.",
     "**Age:** from 12 years, in an age-appropriate dose. With kidney disease — agree it with a doctor."),
    # yakkakurash / futbol
    ("⚠️ 18 yoshgacha — faqat oddiy ovqat, protein (zarur bo'lsa) va murabbiy/shifokor maslahati.",
     "⚠️ O'smirlarga: protein 4 yoshdan, kreatin 12 yoshdan — yoshga mos dozada; yog' yoqiruvchi va kuchli stimulyatorlar — 18 yoshdan."),
    ("⚠️ До 18 лет — обычная еда, протеин (если нужно) и совет тренера/врача.",
     "⚠️ Подросткам: протеин с 4 лет, креатин с 12 лет — в дозировке по возрасту; жиросжигатели и сильные стимуляторы — с 18 лет."),
    ("⚠️ Under 18 — regular food, protein if needed and a coach's/doctor's advice.",
     "⚠️ For teens: protein from 4 years, creatine from 12 — in an age-appropriate dose; fat burners and strong stimulants — from 18."),
    ("18 yoshgacha — faqat ovqat, suv va zarur bo'lsa protein.", "Protein 4 yoshdan, kreatin 12 yoshdan — yoshga mos dozada."),
    ("До 18 лет — только еда, вода и при необходимости протеин.", "Протеин — с 4 лет, креатин — с 12 лет, в дозировке по возрасту."),
    ("Under 18 — food, water and protein only if needed.", "Protein from 4 years, creatine from 12, in an age-appropriate dose."),
    # payment
    ("yoki **yetkazib berilganda naqd/karta** bilan to'lashni tanlang.", "yoki operatorga yozing — u to'lovning boshqa usulini aytadi."),
    ("или выберите оплату **наличными/картой при получении**.", "или напишите оператору — он подскажет другой способ оплаты."),
    ("or choose **cash/card on delivery**.", "or message the operator — they'll tell you another way to pay."),
    ("to'lovni do'konda naqd yoki karta bilan qilasiz.", "to'lov tafsilotlarini operator tasdiqlashda aytadi."),
    ("оплатить можно в магазине наличными или картой.", "детали оплаты оператор сообщит при подтверждении."),
    ("pay in the store by cash or card.", "the operator gives you the payment details when confirming."),
    ("Har doim mavjud usul — **naqd yoki karta bilan** do'konda yoki buyurtmani qabul qilganda to'lash. ",
     "Onlayn to'lov bo'lmasa — operator buyurtmani tasdiqlash qo'ng'irog'ida to'lov usulini aytadi. "),
    ("Всегда доступно — **наличными или картой** в магазине или при получении заказа. ",
     "Если онлайн-оплата недоступна — оператор назовёт способ оплаты при подтверждении заказа. "),
    ("Always available: **cash or card** in the store or when you receive the order. ",
     "If online payment isn't available, the operator tells you how to pay on the confirmation call. "),
)
