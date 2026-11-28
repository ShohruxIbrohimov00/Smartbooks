# SmartBooks

Bosqichma-bosqich interaktiv ta'lim platformasi. O'quvchi misolni **o'zi** yechadi:
tizim misolni bosqichlarga bo'ladi, har bosqichda javob kutadi, "Topa olmadim"
bosilganda yordamni asta-sekin kuchaytiradi va o'quvchining qaysi bilimi
yetishmasligini aniqlaydi.

Batafsil: [docs/SPEC.md](docs/SPEC.md) (kelishuv) va [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (loyiha mantig'i)

## Tuzilma

```
backend/       FastAPI + SQLAlchemy + PostgreSQL + SymPy
apps/mobile/   Expo (React Native): Android, iOS va web
docs/          Texnik topshiriq
```

## Backend

```bash
docker compose up -d db
```

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env
.venv/bin/alembic upgrade head
.venv/bin/python -m app.seed
.venv/bin/uvicorn app.main:app --reload
```

API hujjatlari: http://localhost:8000/docs

Testlar (SQLite'da ishlaydi, PostgreSQL shart emas):

```bash
cd backend
.venv/bin/python -m pytest -q
```

Demo foydalanuvchilar (`app.seed`):

| Rol | Telefon | Parol |
|---|---|---|
| O'quvchi | 998900000003 | student123 |
| O'qituvchi | 998900000002 | teacher123 |
| Admin | 998900000001 | admin123 |

## Mobil ilova

```bash
cd apps/mobile
npm install
cp .env.example .env
npx expo start
```

Telefonda Expo Go orqali QR kodni skanerlang (`.env` da kompyuter IP manzilini
yozing), yoki brauzerda ochish uchun `w` tugmasini bosing.

```bash
cd apps/mobile
npx tsc --noEmit
```

## Asosiy API

| Metod | Yo'l | Vazifasi |
|---|---|---|
| POST | `/api/auth/register`, `/api/auth/login`, `/api/auth/refresh` | Kirish |
| GET | `/api/books`, `/api/books/{id}` | Kitoblar, mavzular, misollar va holatim |
| POST | `/api/problems/{id}/sessions` | Misolni boshlash / davom ettirish |
| POST | `/api/sessions/{id}/answer` | Bosqich javobi |
| POST | `/api/sessions/{id}/help` | "Topa olmadim" |
| GET | `/api/progress/me` | Natijalar, ko'nikmalar, kuchsiz joylar va tub sabab |
| * | `/api/teacher/...` | Konstruktor: kitob, mavzu, misol, bosqich, tasdiqlash |
| POST | `/api/admin/subscriptions/activate` | Obunani qo'lda faollashtirish |
