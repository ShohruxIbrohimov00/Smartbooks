# SmartBooks — kelishilgan texnik topshiriq (v3)

> Maqsad: o'quvchi misolni **o'zi** yechadi. Tizim misolni bosqichlarga bo'lib,
> har bosqichda javob talab qiladi, kerak bo'lsa asta-sekin kuchayib boradigan
> yordam beradi va o'quvchi **qaysi bilimni bilmasligini** aniqlaydi.

## 1. Asosiy qoida
Tizim uy vazifasini o'quvchi o'rniga yechmaydi. Har bir bosqich o'quvchining o'z
javobini kutadi. Javob to'g'ri bo'lsa keyingi bosqich ochiladi, xato bo'lsa yordam
biroz kuchayadi.

## 2. "Topa olmadim" zinapoyasi
| Daraja | Nima beradi | Misol |
|---|---|---|
| 1 — Yo'nalish | Nima qilish kerakligi, formulasiz | "Parabola uchi simmetriya o'qida yotadi…" |
| 2 — Formula | Formula + qiymatlar, hisoblashni o'quvchi qiladi | "x₀ = −b / (2a). Bu yerda a = 1, b = −4" |
| 3 — Ko'rsatish | Qanday qo'yilishi va natija | "x₀ = −(−4) / (2·1) = 2" |

* Xato javob yordamni avtomatik 1 daraja oshiradi, lekin **hech qachon 3-darajaga emas**.
* "Topa olmadim" darhol ishlamaydi: kamida 1 ta javob yozilgan bo'lishi yoki
  30 soniya o'tgan bo'lishi kerak (`SB_HELP_MIN_SECONDS`).
* 3-yordam kunlik limitga ega (kitob sozlamasi `daily_reveal_limit`, standart 5).
* Tipik xatolar (`misconceptions`) aniq izoh beradi: "4 emas, ishorani unutding".

## 3. Egizak misol
Misol tugagach, o'qituvchi bog'lagan egizak misol taklif qilinadi:
"Endi shu betdagi 47-misolni o'zing ishla".

## 4. 30/70 qoidasi
| Tur | Ulushi | Yordam |
|---|---|---|
| Namuna (`example`) | ≤ 30% (kitob sozlamasi `example_ratio`) | 1, 2, 3 |
| Mustaqil (`independent`) | ≥ 70% | faqat 1 va 2 |

Qoida tasdiqlashda, kitobni nashr qilishda va tahrirlashda tekshiriladi.

## 5. Kontent sifati
* Har bir misolni o'qituvchi tasdiqlaydi (`draft` → `approved`). O'quvchi faqat
  tasdiqlangan misollarni ko'radi.
* Javoblarni **SymPy** tekshiradi (AI emas): `4/2 = 2`, `2√3 = √12`, `1; 3 = 3; 1`.
* Tasdiqlashdan oldin tekshiriladi: to'g'ri javob o'qiladi, har bosqichda 1- va
  2-yordam bor, namunada 3-yordam bor, tipik xato to'g'ri javobga teng emas.
* AI keyinroq faqat **qoralama** tayyorlaydi; o'qituvchi tahrirlab tasdiqlaydi.
* Rasmdan misolni yechish yo'q. Kelajakda rasm faqat bazadagi misolni
  **topish** uchun ishlatiladi.

## 6. Tashxis
* Har bir bosqich ko'nikmalarga (`skills`) bog'langan, ko'nikmalar orasida
  "oldin buni bilish kerak" bog'lanishi bor (`skill_prerequisites`).
* Bosqich natijasi ball beradi: mustaqil 1.0, 1-yordam 0.7, 2-yordam 0.4,
  ko'rsatildi 0, har xato −0.1. Tipik xato aniq ko'nikmaga 0 ball beradi.
* Kamida 3 ta dalil va < 60% bo'lsa ko'nikma "kuchsiz". Tizim undan pastga,
  oldingi ko'nikmalarga qarab **tub sababni** topadi (masalan 6-sinf "manfiy
  sonlarni ko'paytirish").

## 7. Kitoblar
* `display_mode = "digital"`: PDF ko'rsatilmaydi (huquq yo'q). Bob, qisqa
  nazariya va misol raqamlari ko'rsatiladi; o'quvchi qog'oz darslik bilan ishlaydi.
* `display_mode = "pdf"`: huquqi olingan kitoblar (repetitor qo'llanmalari).

## 8. Obuna
* Bepul: kuniga 3 ta yangi misol (`SB_FREE_DAILY_PROBLEMS`).
* Premium: 20 000 so'm/oy, cheksiz. Oila: 3 bolagacha.
* Hozircha admin to'lovni qo'lda faollashtiradi; Click/Payme keyingi bosqichda.

## 9. Yo'l xaritasi
- [x] Backend: auth, kitob/misol/bosqich, yordam zinapoyasi, 30/70, tashxis, obuna zamini
- [x] Mobil (Expo: Android, iOS, web): kirish, kitoblar, misol o'yinchisi, natijalar
- [ ] O'qituvchi paneli UI (API tayyor)
- [ ] AI qoralama generatori (o'qituvchi tasdig'i bilan)
- [ ] Click / Payme
- [ ] Ota-onalar uchun Telegram bot (haftalik hisobot)
- [ ] Rasm orqali misolni topish
- [ ] Formulalar uchun KaTeX
