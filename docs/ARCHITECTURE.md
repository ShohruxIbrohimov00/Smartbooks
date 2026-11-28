# SmartBooks — loyiha mantig'i (to'liq qo'llanma)

Bu hujjat loyihada ishlaydigan har qanday dasturchi yoki AI yordamchi uchun.
Kod yozishdan oldin to'liq o'qing. Qisqa qoidalar `CLAUDE.md` da,
biznes kelishuvlari `docs/SPEC.md` da.

---

## 1. Loyiha nima va nima EMAS

**SmartBooks — "aqlli kitob".** O'quvchi darslikdagi misolni **o'zi** yechadi.
Tizim esa:
1. misolni kichik **bosqichlarga** bo'ladi (masalan 6 ta);
2. har bosqichda o'quvchidan **javob kutadi** (son, ifoda, to'plam yoki variant);
3. o'quvchi qiynalsa, yordamni **asta-sekin** kuchaytiradi (3 daraja);
4. har bir xatoni yozib boradi va o'quvchining **qaysi bilimi yetishmasligini**
   (tub sababni) aniqlaydi;
5. misol tugagach, **o'xshash (egizak) misolni** mustaqil ishlashga beradi.

**Bu NIMA EMAS:**
- ❌ Uy vazifasini yechib beradigan bot emas. Javobni darhol aytish taqiqlangan.
- ❌ AI-chat emas. Kontentni (bosqichlar, yordamlar, javoblar) **o'qituvchi**
  yozadi yoki tasdiqlaydi. AI faqat qoralama tayyorlashi mumkin (hali yo'q).
- ❌ Ixtiyoriy rasmni yechadigan tizim emas. Faqat bazadagi, o'qituvchi
  tasdiqlagan misollar ishlaydi.

Mahsulot g'oyasi: ota-ona oyiga ~20 000 so'm to'laydi, chunki bola uy vazifasini
**o'zi** bajaradi, tizim nazorat qiladi va ota-onaga halol hisobot beradi
("7 tasini mustaqil, 4 tasini yordam bilan yechdi").

---

## 2. Texnologiyalar va papkalar

```
smartbooks/
├── backend/                  Python 3.13, FastAPI, SQLAlchemy 2, PostgreSQL, SymPy
│   ├── app/
│   │   ├── main.py           FastAPI ilovasi, routerlar ulanadi
│   │   ├── models.py         BARCHA jadvallar (bitta fayl)
│   │   ├── schemas.py        Pydantic kirish/chiqish sxemalari
│   │   ├── seed.py           Demo ma'lumotlar (python -m app.seed)
│   │   ├── core/
│   │   │   ├── config.py     Sozlamalar (SB_ prefiksli env o'zgaruvchilar)
│   │   │   ├── db.py         engine, SessionLocal, get_db
│   │   │   ├── deps.py       get_current_user, require_teacher, require_admin
│   │   │   ├── security.py   bcrypt, JWT (access + refresh)
│   │   │   └── timeutil.py   UTC va Toshkent kuni chegarasi
│   │   ├── services/         ⭐ BIZNES MANTIQ SHU YERDA
│   │   │   ├── tutor.py          yordam zinapoyasi, sessiya holati
│   │   │   ├── answer_checker.py javobni SymPy bilan tekshirish
│   │   │   ├── mastery.py        ko'nikma bali va tub sabab
│   │   │   └── content_rules.py  tasdiqlash shartlari, 30/70 qoidasi
│   │   └── api/              Yupqa HTTP qatlami (mantiq yo'q, services'ni chaqiradi)
│   │       ├── auth.py  catalog.py  player.py  progress.py  teacher.py  billing.py
│   ├── migrations/           Alembic
│   └── tests/                pytest (SQLite'da ishlaydi)
├── apps/mobile/              Expo SDK 58, React Native 0.88, TypeScript, Expo Router
│   └── src/
│       ├── app/              Ekranlar (fayl = marshrut)
│       │   ├── _layout.tsx   Stack navigator + AuthProvider
│       │   ├── login.tsx     Kirish / ro'yxatdan o'tish
│       │   ├── index.tsx     Kitoblar ro'yxati
│       │   ├── book/[id].tsx Raqamli kitob: mavzular, nazariya, misollar + holatim
│       │   ├── problem/[id].tsx  ⭐ Misol o'yinchisi
│       │   └── profile.tsx   Natijalar, ko'nikmalar, kuchsiz joylar
│       ├── components/       ui.tsx, Parabola.tsx, MathKeys.tsx, StatusBadge.tsx
│       └── lib/              api.ts, auth.tsx, storage.ts, types.ts, theme.ts
└── docs/                     SPEC.md (kelishuv), ARCHITECTURE.md (shu fayl)
```

**Asosiy arxitektura qoidasi:** biznes mantiq faqat `backend/app/services/` da.
`api/` fayllari faqat so'rovni qabul qiladi, service'ni chaqiradi va javobni
formatlaydi. Mobil ilova **hech qanday qaror qabul qilmaydi**: qaysi yordam
ko'rsatiladi, tugma faolmi, javob to'g'rimi — hammasini server aytadi. Ilova
faqat server qaytargan holatni chizadi.

---

## 3. Ma'lumotlar modeli (`backend/app/models.py`)

### 3.1. Kontent (o'qituvchi yaratadi)

```
Subject (fan: matematika)
 ├── ConstructorConfig   fan sozlamalari (JSON). Yangi fan = yangi config, kod o'zgarmaydi
 ├── Skill               ko'nikma: "Manfiy sonni kvadratga oshirish", 7-sinf
 │    └── SkillPrerequisite   "A ni bilish uchun avval B kerak" (graf)
 └── Book                kitob
      ├── example_ratio       namuna misollar ulushi chegarasi (0.3 = 30%)
      ├── daily_reveal_limit  3-yordamning kunlik limiti (5)
      ├── display_mode        "digital" (PDF yo'q) | "pdf" (huquqi olingan)
      ├── status              draft | published
      ├── Topic               bob/mavzu + qisqa nazariya matni
      └── Problem             misol
           ├── number, page        kitobdagi raqami ("45") va beti (23)
           ├── kind                "example" (namuna) | "independent" (mustaqil)
           ├── twin_problem_id     egizak misol (shu kitobdan)
           ├── status              draft | approved
           └── Step (order bo'yicha)   bosqich
                ├── prompt               savol: "Parabola uchining x ini top"
                ├── answer_label         "x₀ ="
                ├── answer_kind          number | expression | set | choice
                ├── correct_answer       "2"  (SymPy o'qiy oladigan matn)
                ├── choices              faqat choice uchun: ["Yuqoriga","Pastga"]
                ├── hint_direction       1-yordam (yo'nalish, formulasiz)
                ├── hint_formula         2-yordam (formula + qiymatlar)
                ├── worked_solution      3-yordam (to'liq ko'rsatish) — namunada majburiy
                ├── explanation          to'g'ri javobdan keyin ko'rsatiladi
                ├── misconceptions       tipik xatolar (JSON, pastda)
                ├── visualization        {"template":"parabola","params":{a,b,c}}
                └── skills (StepSkill)   bosqich qaysi ko'nikmalarni tekshiradi
```

**Tipik xato (`misconceptions`) formati:**
```json
[{"answer": "4", "feedback": "Ishorani unutding: b ishorasi bilan olinadi.", "skill_code": "quad_coefficients"}]
```
O'quvchi javobi `answer` ga **matematik teng** bo'lsa (SymPy bilan), shu
`feedback` ko'rsatiladi va `skill_code` ko'nikmasiga jarima beriladi.

### 3.2. O'quvchi jarayoni (tizim yozadi)

```
ProblemSession   o'quvchi × misol: bitta yechish urinishi
 ├── current_step   hozirgi bosqich INDEKSI (0 dan, steps ro'yxatida)
 ├── status         in_progress | completed
 ├── outcome        independent | with_help | shown  (tugaganda)
 └── StepState      har bosqich uchun holat (session × step, unique)
      ├── hint_level           0..3 — hozirgacha ochilgan eng yuqori yordam
      ├── wrong_attempts       shu bosqichdagi xato javoblar soni
      ├── attempts_since_help  oxirgi yordamdan keyingi urinishlar
      ├── shown_at, last_help_at
      └── result               independent | hint1 | hint2 | revealed (tugaganda)
Attempt              HAR BIR javob (to'g'ri/xato, qaysi yordam darajasida, qaysi tipik xato)
StudentSkillMastery  o'quvchi × ko'nikma: mastery (0..1) va evidence (dalillar soni)
```

### 3.3. Obuna
`Tariff` (premium 20 000, family 35 000), `Subscription` (start/end sana,
status), `Payment` (hozir faqat `provider="manual"`; Click/Payme keyin).

### 3.4. Foydalanuvchilar
`User.role`: `student | teacher | parent | admin`. Kirish telefon + parol.
O'zi ro'yxatdan o'tganda faqat `student` yoki `parent` bo'la oladi;
`teacher` va `admin` faqat bazada yoki admin orqali beriladi.
`ParentLink` (ota-ona ↔ bola, `telegram_chat_id`) — Telegram bot uchun zamin.

---

## 4. ⭐ Asosiy oqim: misol o'yinchisi (`services/tutor.py`)

### 4.1. API
| So'rov | Funksiya | Ma'nosi |
|---|---|---|
| `POST /api/problems/{id}/sessions` | `start_or_resume` | Misolni boshlash yoki tugallanmaganini davom ettirish |
| `GET /api/sessions/{id}` | `get_view` | Hozirgi holat |
| `POST /api/sessions/{id}/answer` `{answer}` | `submit_answer` | "✓ Topdim" |
| `POST /api/sessions/{id}/help` | `request_help` | "🤔 Topa olmadim" |

Har to'rttasi **bir xil formatdagi** holatni (`SessionOut`) qaytaradi:
```jsonc
{
  "session_id": 7, "status": "in_progress",
  "problem": {"id":1,"number":"45","page":23,"statement":"...","kind":"example"},
  "step": {"id":3,"index":1,"total":6,"prompt":"...","answer_label":"x₀ =",
           "answer_kind":"number","choices":null,"visualization":null},
  "hint_level": 2, "max_hint_level": 3,
  "hints": [{"level":1,"title":"Yo'nalish","text":"..."},{"level":2,"title":"Formula","text":"..."}],
  "can_ask_help": false, "help_wait_seconds": 30,
  "event": {"type":"wrong","message":"Ishorani tekshir"},   // oxirgi harakat natijasi
  "summary": null        // faqat status=completed bo'lganda
}
```
⚠️ `correct_answer` va `worked_solution` o'quvchiga **hech qachon** qaytarilmaydi.
Yagona istisno: 3-yordam (`event.type = "revealed"`) bo'lganda shu bosqichniki.

### 4.2. Boshlash (`start_or_resume`)
1. Misol `approved` va kitob `published` bo'lmasa → 404.
2. Shu o'quvchida shu misol bo'yicha `in_progress` sessiya bo'lsa → o'shani qaytar
   (limitga hisoblanmaydi).
3. Faol obuna yo'q bo'lsa va bugun (Toshkent vaqti) `free_daily_problems` (3) ta
   yangi sessiya boshlangan bo'lsa → **402** `subscription_required`.
4. Yangi `ProblemSession` yaratiladi, `current_step = 0`.

### 4.3. Javob ("✓ Topdim") — `submit_answer`
```
javob SymPy bilan tekshiriladi (answer_checker.check_answer)
│
├─ javob TUSHUNARSIZ (masalan "salom!")
│     → event "invalid", hech narsa yozilmaydi, xato deb HISOBLANMAYDI
│
├─ TO'G'RI
│     result = hint_level==0 ? "independent" : "hint{hint_level}"
│     → bosqich yopiladi (_resolve_step): ko'nikmalarga ball, keyingi bosqich
│     → event "correct" + explanation
│
└─ XATO
      Attempt yoziladi; wrong_attempts += 1; attempts_since_help += 1
      tipik xatoga mos kelsa → o'sha feedback + skill_code ko'nikmasiga 0 ball
      hint_level < min(2, max_hint_level) bo'lsa → hint_level += 1   (AVTOMATIK)
            (va attempts_since_help = 0, last_help_at = hozir)
      → event "wrong"
```
**Muhim:** xato javob yordamni avtomatik oshiradi, lekin **eng ko'pi 2-darajagacha**.
3-daraja (yechimni ko'rsatish) faqat o'quvchi o'zi "Topa olmadim" ni bosganda.

### 4.4. "Topa olmadim" — `request_help`
Tekshiruvlar tartibi:
1. `hint_level >= max_hint_level` → **409** `no_more_help`.
   `max_hint_level` = 3 namuna misolda, 2 mustaqil misolda.
2. **"Avval o'zing urinib ko'r":** `attempts_since_help == 0` VA oxirgi yordamdan
   (yoki bosqich ko'rsatilganidan) `help_min_seconds` (30) soniya o'tmagan bo'lsa →
   **429** `try_first`. Ilova teskari sanoqni `help_wait_seconds` dan oladi.
3. Keyingi daraja 3 bo'lsa: bugun `daily_reveal_limit` ta ko'rsatish ishlatilgan
   bo'lsa → **429** `reveal_limit`. Aks holda yechim ko'rsatiladi
   (`event.type="revealed"`, `revealed_answer`, `worked_solution`), bosqich
   `result="revealed"` bilan yopiladi va keyingisiga o'tiladi.
4. Aks holda `hint_level += 1`, `event.type = "help"`.

### 4.5. Bosqichni yopish (`_resolve_step`)
- `StepState.result` va `resolved_at` yoziladi.
- Bosqich ko'nikmalariga ball beriladi (`mastery.update_mastery`, 5-bo'lim).
- `current_step += 1`. Oxirgi bosqich bo'lsa sessiya `completed` bo'ladi va
  `outcome` hisoblanadi:
  - birorta bosqich `revealed` → `"shown"`
  - hammasi `independent` → `"independent"`
  - qolgan holat → `"with_help"`
- Tugagan sessiyaning `summary` qismida quyidagilar bor: sonlar, **egizak misol**
  (`twin_problem`, agar u `approved` bo'lsa) va yakuniy grafik (`visualization`).

### 4.6. Holatlar diagrammasi (bitta bosqich)
```
            xato (auto)        xato (auto)
  [0] ───────────────► [1] ───────────────► [2] ──── xato ───► [2] (o'zgarmaydi)
   │   Topa olmadim      │   Topa olmadim     │
   │   (urinib ko'rgach) │                    │ Topa olmadim (faqat NAMUNA, limit ichida)
   │                     │                    ▼
   │                     │                 [3] = REVEALED → keyingi bosqich
   └──── to'g'ri ──► INDEPENDENT    to'g'ri ─► HINT1    to'g'ri ─► HINT2
```

---

## 5. Tashxis: ko'nikmalar va tub sabab (`services/mastery.py`)

### 5.1. Ball
Bosqich yopilganda uning **har bir** ko'nikmasiga ball beriladi:

| Natija | Ball |
|---|---|
| independent | 1.0 |
| hint1 | 0.7 |
| hint2 | 0.4 |
| revealed | 0.0 |

Har bir xato javob uchun −0.1 olinadi (ball 0 dan pastga tushmaydi). Tipik xato
aniqlansa, uning `skill_code` ko'nikmasiga alohida **0** ball yoziladi (bu ham
dalil sifatida hisoblanadi).

### 5.2. Yangilash
`mastery` boshlang'ich qiymati 0.5. Yangilash formulasi:
`mastery += alpha · (ball − mastery)`, bu yerda `alpha = max(0.3, 1/(evidence+1))`.
Ya'ni birinchi dalil darhol katta ta'sir qiladi, keyingilari silliq o'rtacha
sifatida qo'shiladi. Har yangilanishda `evidence += 1`.

### 5.3. "Kuchsiz" va tub sabab (`diagnose`)
- Ko'nikma **kuchsiz** hisoblanadi, agar `evidence >= 3` VA `mastery < 0.6`.
  Bitta xato hech qachon "kuchsiz" degan xulosaga olib kelmaydi.
- Har bir kuchsiz ko'nikmadan `prerequisites` grafi bo'ylab pastga tushiladi:
  - oldingi ko'nikma ham kuchsiz bo'lsa, undan ham pastga davom etiladi;
    eng pastdagi kuchsiz ko'nikma `status="weak"` bilan **tub sabab** bo'ladi;
  - ko'nikma hali tekshirilmagan bo'lsa (`evidence < 3`) → `status="untested"`
    ("buni ham tekshirib ko'rish kerak").
- Natija `GET /api/progress/me` → `weak_spots` orqali qaytadi.

Misol: o'quvchi diskriminantda `(−4)² = −16` deb uch marta xato qildi.
`squaring_negative` kuchsiz chiqadi, tub sabab sifatida
`negative_mult` ("Manfiy sonlarni ko'paytirish", 6-sinf) ko'rsatiladi.

---

## 6. Javobni tekshirish (`services/answer_checker.py`)

`check_answer(student, correct, kind) -> CheckResult(valid, correct)`

| kind | Qoida |
|---|---|
| `number`, `expression` | SymPy bilan `simplify(a − b) == 0` (yoki farq < 1e-9) |
| `set` | `;` yoki "va" bilan ajratiladi, tartib muhim emas, soni teng bo'lishi kerak |
| `choice` | Katta-kichik harfga qaramay matnni solishtirish |

**Normallashtirish:** `x = 2` dan faqat `2` olinadi. `√3` → `sqrt(3)`, `−` → `-`,
`²` → `^2`, `2,5` → `2.5`, `×` va `·` → `*`, `:` → `/`.

**Xavfsizlik (o'zgartirmang!):** `parse_expr` ichida `eval` ishlaydi, shuning uchun:
- faqat `[0-9a-zA-Z+-*/^(). ]` belgilariga ruxsat bor, uzunligi ≤ 120;
- faqat `sqrt` va `pi` nom sifatida qoladi. Boshqa ko'p harfli so'zlar harflarga
  bo'linadi (`factorial` → `f*a*c*...`), shu sabab hech qanday SymPy funksiyasi
  chaqirilmaydi;
- darajaning ko'rsatkichi > 50 bo'lsa rad etiladi (`9^9^9` kabi hujumlarga qarshi).

---

## 7. O'qituvchi kontenti (`services/content_rules.py`, `api/teacher.py`)

### 7.1. Hayot sikli
```
Problem: draft ──approve──► approved ──unapprove──► draft
Book:    draft ──publish──► published
```
O'quvchi faqat **published kitobdagi approved misollarni** ko'radi.

### 7.2. Tasdiqlash shartlari (`problem_issues`)
- kamida 1 ta bosqich bo'lishi kerak;
- har bosqichda: savol matni bor, `correct_answer` SymPy'da o'qiladi, `hint_direction`
  va `hint_formula` bo'sh emas;
- `choice` turida to'g'ri javob `choices` ichida bo'lishi kerak;
- **namuna** misolda har bosqichda `worked_solution` majburiy;
- tipik xato to'g'ri javobga matematik teng bo'lmasligi kerak;
- egizak misol shu kitobdan bo'lishi va misolning o'zi bo'lmasligi kerak.

Kamchiliklar ro'yxati `ProblemFullOut.issues` da qaytadi. O'qituvchi paneli shu
ro'yxatni ko'rsatishi kerak.

### 7.3. 30/70 qoidasi
`namuna_tasdiqlangan / jami_tasdiqlangan <= book.example_ratio` sharti quyidagi
holatlarda tekshiriladi:
- kitobni nashr qilishda (`publish_book`);
- nashr qilingan kitobda misolni tasdiqlashda;
- tasdiqlangan misolning turini o'zgartirishda;
- kitobning `example_ratio` sozlamasini o'zgartirishda.

Qoralama kitobda tekshirilmaydi, chunki misollar birma-bir qo'shiladi va
boshida ulush doim 100% bo'ladi.

### 7.4. Tasdiqlangan misolni tahrirlash
Tahrirlash (misol, bosqich qo'shish/o'zgartirish/o'chirish) bajarilgach
`_revalidate_approved` misolni qayta tekshiradi. Natijada qoidalar buzilsa,
o'zgarish **bekor qilinadi** (422). Ya'ni tasdiqlangan misol hech qachon yaroqsiz
holatga tushmaydi.

### 7.5. Ruxsatlar
`teacher` faqat **o'zi yaratgan** kitoblarni (`created_by`) tahrirlay oladi,
`admin` esa hammasini. `/api/teacher/*` endpointlari student uchun 403 qaytaradi.

---

## 8. Mobil ilova mantig'i (`apps/mobile`)

- `lib/api.ts`: barcha so'rovlar shu yerdan o'tadi. Token `expo-secure-store` da
  (web'da `localStorage`). 401 kelsa refresh token bilan bir marta qayta urinadi,
  bo'lmasa foydalanuvchini chiqaradi. Xatolar `ApiError(status, code, message)`
  ko'rinishida keladi, `message` serverdan o'zbekcha keladi.
- `lib/types.ts`: server sxemalarining TypeScript nusxasi.
  **Backend `schemas.py` o'zgarsa, shu faylni ham yangilang.**
- `problem/[id].tsx` (o'yinchi):
  - ochilganda `startProblem`; 402 bo'lsa "🔒 Bugungi limit" ekrani;
  - `hints[]` ni rang bilan chizadi (1 — ko'k, 2 — sariq);
  - `event` ga qarab yashil ("To'g'ri"), qizil (xato izohi) yoki "👀 ko'rsatildi"
    kartasini chiqaradi;
  - "Topa olmadim" tugmasi `can_ask_help` va `help_wait_seconds` ga bog'liq
    (lokal teskari sanoq bor). Server baribir o'zi ham tekshiradi;
  - `choice` turida variant tugmalari, boshqa turlarda input va `MathKeys`;
  - tugaganda `summary`: natijalar, parabola grafigi va egizak misolga o'tish tugmasi.
- `book/[id].tsx`: `display_mode="digital"` bo'lsa "qog'oz darslikni oching" degan
  eslatma chiqadi. Har misol yonida holat belgisi: Mustaqil / Yordam bilan /
  Ko'rsatildi / Davom etmoqda / Boshlanmagan (eng yaxshi natija olinadi).
- `profile.tsx`: `GET /api/progress/me` dan statistika, kuchsiz joylar + tub sabab,
  ko'nikmalar progress chiziqlari.

---

## 9. Sozlamalar (`backend/app/core/config.py`, env prefiksi `SB_`)

| O'zgaruvchi | Standart | Ma'nosi |
|---|---|---|
| `SB_DATABASE_URL` | postgresql+psycopg://smartbooks:smartbooks@localhost:5432/smartbooks | Baza |
| `SB_JWT_SECRET` | dev qiymat | **Production'da albatta almashtiring** |
| `SB_HELP_MIN_SECONDS` | 30 | "Topa olmadim" dan oldin o'ylash vaqti |
| `SB_FREE_DAILY_PROBLEMS` | 3 | Bepul tarifda kunlik yangi misollar |
| `SB_TIMEZONE` | Asia/Tashkent | "Bugun" shu mintaqada hisoblanadi |
| `SB_BCRYPT_ROUNDS` | 12 | Testlarda 4 |

Kitob darajasidagi sozlamalar bazada saqlanadi: `example_ratio`, `daily_reveal_limit`.

---

## 10. Ishga tushirish va testlar

```bash
docker compose up -d db                       # yoki lokal PostgreSQL
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/alembic upgrade head && .venv/bin/python -m app.seed
.venv/bin/uvicorn app.main:app --reload       # http://localhost:8000/docs
.venv/bin/python -m pytest -q                 # 53 test, SQLite'da
cd ../apps/mobile && npm install && npx expo start
npx tsc --noEmit                              # tip tekshiruvi
```
Demo loginlar: o'quvchi `998900000003/student123`, o'qituvchi
`998900000002/teacher123`, admin `998900000001/admin123`.

**Model o'zgarsa:** `models.py` ni o'zgartiring, keyin
`alembic revision --autogenerate -m "..."` bilan migratsiya yarating, faylni
tekshiring va `alembic upgrade head` qiling. `create_all` faqat seed va testlarda
ishlatiladi.

**Testlar** (`backend/tests/`):
- `test_answer_checker.py` — tenglik, to'plamlar, xavfsizlik;
- `test_tutor.py` — zinapoya, limitlar, egizak misol, tashxis, kirish huquqlari;
- `test_teacher.py` — tasdiqlash shartlari, 30/70, tahrirlash himoyasi, tartib.

Har yangi qoida uchun test yozing. Mavjud testlar kelishilgan biznes qoidalarni
ifodalaydi: **testni "o'tishi uchun" o'zgartirmang**, avval qoida
o'zgarganini loyiha egasi bilan tasdiqlang.

---

## 11. Keyingi vazifalar (va ularni qanday qilish kerak)

1. **O'qituvchi paneli UI.** API tayyor (`/api/teacher/*`). Ekranlar:
   kitoblarim, kitob ichidagi misollar va `issues`, bosqich konstruktori
   (3 yordam maydoni, tipik xatolar, ko'nikmalar), tasdiqlash tugmasi.
   Yangi API yozish shart emas. Expo ichida `src/app/teacher/...` ko'rinishida,
   `user.role` ga qarab ko'rsatiladi.
2. **AI qoralama generatori.** Misol shartidan bosqichlar, 3 yordam va tipik
   xatolar qoralamasini yaratadi va **faqat `draft` holatida** saqlaydi.
   Har bir `correct_answer` SymPy'da qayta tekshiriladi. O'quvchiga hech qachon
   to'g'ridan-to'g'ri chiqmaydi, avval o'qituvchi tasdiqlaydi. Endpoint:
   `POST /api/teacher/problems/{id}/ai-draft`. API kaliti env orqali beriladi.
3. **Click / Payme.** `Payment` jadvali tayyor. Callback'da `Subscription`
   yaratiladi (`billing.activate` mantiqini qayta ishlating: faol obuna bo'lsa
   uning oxiridan uzaytiriladi).
4. **Telegram bot (ota-ona).** `ParentLink.telegram_chat_id`. Haftalik hisobot uchun
   `progress.build_report(db, student_id)` ni qayta ishlating.
5. **KaTeX** formulalar uchun; **rasm orqali misolni topish** (faqat bazadan
   qidirish, yechish emas).

---

## 12. Buzish mumkin bo'lmagan qoidalar (invariantlar)

1. Javob yoki `worked_solution` o'quvchiga faqat 3-yordamda va faqat **namuna**
   misolda chiqadi.
2. Mustaqil misolda `max_hint_level = 2`. Hech qanday yo'l bilan 3-darajaga
   chiqib bo'lmaydi.
3. Xato javob yordamni avtomatik ravishda 2-darajadan yuqoriga ko'tarmaydi.
4. "Topa olmadim" — avval urinish (javob yoki 30 soniya) bo'lishi shart.
5. Javobni SymPy tekshiradi. AI yoki oddiy satr solishtirish ishlatilmaydi
   (`choice` turi bundan mustasno).
6. O'quvchi faqat `approved` misol va `published` kitobni ko'radi.
7. Namuna misollar ulushi `example_ratio` dan oshmaydi.
8. Tasdiqlangan misol tahrirdan keyin ham qoidalarga mos qoladi, aks holda
   o'zgarish bekor qilinadi.
9. Biznes mantiq faqat `services/` da. Mobil ilova qaror qabul qilmaydi.
10. "Bugun" degan barcha limitlar Toshkent vaqti bo'yicha hisoblanadi
    (`timeutil.local_day_start_utc`).
11. `answer_checker` xavfsizlik filtrlari olib tashlanmaydi.
