# SmartBooks — AI yordamchi uchun qoidalar

Kod yozishdan oldin **`docs/ARCHITECTURE.md` ni to'liq o'qing** (loyiha mantig'i)
va kerak bo'lsa `docs/SPEC.md` ni (biznes kelishuvi). Foydalanuvchi bilan
o'zbek tilida gaplashing.

## Loyiha bir gapda
"Aqlli kitob": o'quvchi darslikdagi misolni **o'zi** yechadi. Tizim misolni
bosqichlarga bo'ladi, har bosqichda javob kutadi, "Topa olmadim" bosilganda
yordamni 3 darajada asta-sekin kuchaytiradi (yo'nalish → formula → ko'rsatish)
va o'quvchining qaysi ko'nikmasi yetishmasligini aniqlaydi. Bu uy vazifasini
yechib beradigan bot EMAS.

## Tuzilma
- `backend/` — FastAPI + SQLAlchemy 2 + PostgreSQL + SymPy. **Mantiq faqat `app/services/`**:
  `tutor.py` (yordam zinapoyasi), `answer_checker.py` (SymPy), `mastery.py` (tashxis),
  `content_rules.py` (tasdiqlash, 30/70). `app/api/` — yupqa HTTP qatlami.
- `apps/mobile/` — Expo SDK 58 + Expo Router (`src/app/` = ekranlar). Ilova hech
  qanday qaror qabul qilmaydi, server qaytargan `SessionOut` holatini chizadi.

## Buzish mumkin bo'lmagan qoidalar
1. To'g'ri javob va `worked_solution` o'quvchiga faqat 3-yordamda va faqat
   `kind="example"` (namuna) misolda beriladi. Mustaqil misolda `max_hint_level = 2`.
2. Xato javob yordamni avtomatik oshiradi, lekin **2-darajadan yuqori emas**.
   3-daraja faqat o'quvchi "Topa olmadim" ni bosganda.
3. "Topa olmadim" darhol ishlamaydi: avval javob yozish yoki `SB_HELP_MIN_SECONDS` kutish kerak.
   3-yordamning kunlik limiti bor (`book.daily_reveal_limit`).
4. Javobni faqat SymPy tekshiradi (`answer_checker.check_answer`). AI ishlatilmaydi.
   Undagi xavfsizlik filtrlarini (belgi va nom filtri, daraja limiti) olib tashlamang.
5. O'quvchi faqat `approved` misol va `published` kitobni ko'radi. AI yaratgan
   kontent faqat `draft` bo'lib saqlanadi va o'qituvchi tasdiqlaydi.
6. Namuna misollar ulushi ≤ `book.example_ratio` (30%). Tasdiqlangan misol tahrirdan
   keyin ham `problem_issues()` dan o'tishi shart, aks holda o'zgarish bekor qilinadi.
7. `correct_answer` va `worked_solution` student API javoblariga qo'shilmaydi.
8. "Bugun" degan barcha limitlar Toshkent vaqti bo'yicha (`core/timeutil.py`).

## Ish tartibi
- Testlar: `cd backend && .venv/bin/python -m pytest -q` (SQLite, PostgreSQL shart emas).
  Har o'zgarishdan keyin ishga tushiring va yangi qoida uchun test yozing.
- Mavjud testlar kelishilgan biznes qoidalardir. **Testni "o'tishi uchun"
  o'zgartirmang**, avval loyiha egasidan so'rang.
- Model o'zgarsa: `models.py` → `.venv/bin/alembic revision --autogenerate -m "..."` →
  faylni tekshirish → `alembic upgrade head`.
- `schemas.py` o'zgarsa, `apps/mobile/src/lib/types.ts` ni ham yangilang.
- Mobil: `cd apps/mobile && npx tsc --noEmit`. Paket qo'shish faqat `npx expo install <paket>` bilan.
- Foydalanuvchiga ko'rinadigan matnlar o'zbek tilida (lotin) yoziladi.
- Demo ma'lumot: `.venv/bin/python -m app.seed` (o'quvchi `998900000003` / `student123`).
