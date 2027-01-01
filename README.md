# Moonlay Simple Task Management App

Aplikasi **Simple Task Management** monorepo untuk Technical Test **Front-End & Back-End Developer Intern — Moonlay Technologies**.

Dibangun menggunakan **Next.js (App Router, JavaScript murni)** di sisi frontend, **Python FastAPI + SQLAlchemy + Alembic + JWT** di sisi backend, **PostgreSQL** sebagai database utama, serta fitur bonus **AI Task Assistant Chatbot**.

---

## Struktur Folder

```text
moonlay-task-management-test/
├── backend/                  # FastAPI + SQLAlchemy + Alembic + JWT + AI Chatbot
│   ├── alembic/              # Skrip migrasi database PostgreSQL
│   ├── app/
│   │   ├── api/              # Dependency auth & route handlers (auth, users, tasks, chatbot)
│   │   ├── core/             # Konfigurasi environment & utilitas JWT/bcrypt
│   │   ├── db/               # Engine, session, dan seed data awal
│   │   ├── models/           # Model SQLAlchemy (User, Task)
│   │   ├── schemas/          # Skema validasi Pydantic v2
│   │   ├── services/         # Service AI Chatbot (Gemini/OpenAI + fallback)
│   │   └── main.py           # Entrypoint aplikasi FastAPI
│   ├── alembic.ini
│   └── requirements.txt
├── frontend/                 # Next.js App Router (JavaScript .js/.jsx, tanpa TypeScript)
│   ├── src/
│   │   ├── app/              # Layout, global CSS, dan halaman utama dashboard
│   │   ├── components/       # LoginView, TaskModal, ChatbotPanel
│   │   └── lib/              # Fetch API client dengan Bearer JWT
│   ├── jsconfig.json
│   ├── next.config.mjs
│   └── package.json
├── docs/                     # Dokumentasi ERD (DBML + Mermaid) & Arsitektur
│   ├── ARCHITECTURE.md
│   ├── ERD.md
│   └── erd.dbml
├── postman/                  # Postman Collection JSON lengkap
│   └── moonlay-task-management.postman_collection.json
├── .env.example
├── .gitignore
└── README.md
```

---

## Prasyarat

- **PostgreSQL** (v14+ direkomendasikan)
- **Python** 3.10+
- **Node.js** 18+ & **npm**

---

## 1. Setup Database PostgreSQL

1. Buat database lokal bernama `task_management_db` melalui `psql` atau pgAdmin:
   ```sql
   CREATE DATABASE task_management_db;
   ```
2. Salin file `.env.example` menjadi `.env` di root repository:
   ```bash
   cp .env.example .env
   ```
3. Sesuaikan `DATABASE_URL` pada `.env` jika username/password/port PostgreSQL lokal Anda berbeda:
   ```env
   DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/task_management_db
   ```

---

## 2. Menjalankan Backend (FastAPI)

Masuk ke folder `backend/`, buat virtual environment, instal dependensi, jalankan migrasi + seed, lalu jalankan server:

```bash
cd backend
python -m venv .venv

# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt

# Jalankan migrasi tabel PostgreSQL
alembic upgrade head

# (Opsional) Seed data user & task awal secara manual (juga otomatis berjalan saat startup)
python -m app.db.seed

# Jalankan FastAPI server
uvicorn app.main:app --reload --port 8000
```

- API berjalan di: `http://localhost:8000`
- Dokumentasi interaktif Swagger UI: `http://localhost:8000/docs`

---

## 3. Menjalankan Frontend (Next.js - JavaScript)

Buka terminal baru, masuk ke folder `frontend/`, instal dependensi, dan jalankan dev server:

```bash
cd frontend
npm install
npm run dev
```

- Aplikasi frontend berjalan di: `http://localhost:3000`
- Pastikan `NEXT_PUBLIC_API_URL` di `.env` (atau `frontend/.env.local`) mengarah ke `http://localhost:8000`.

---

## 4. Akun Demo

Saat pertama kali dijalankan, backend otomatis mengisi (*seed*) 4 akun demo dengan password yang sama (`password123`):

| Nama | Email | Password | Role |
| :--- | :--- | :--- | :--- |
| Admin Moonlay | `admin@moonlay.com` | `password123` | `admin` |
| Budi Santoso | `budi@moonlay.com` | `password123` | `member` |
| Siti Rahma | `siti@moonlay.com` | `password123` | `member` |
| Andi Wijaya | `andi@moonlay.com` | `password123` | `member` |

---

## 5. Fitur AI Chatbot (Bonus)

### Cara Kerja
1. User mengirim pertanyaan melalui panel **AI Task Assistant** di frontend (atau langsung via `POST /chatbot/query` dengan header `Authorization: Bearer <token>`).
2. Backend (`backend/app/services/chatbot_service.py`) mengambil data **live** seluruh tabel `tasks` (beserta relasi `assignee` dari `users`) langsung dari PostgreSQL.
3. Data task diserialisasi menjadi ringkasan JSON terstruktur (lengkap dengan tanggal hari ini dan statistik status `Todo`, `In Progress`, `Done`) dan disuntikkan ke *system prompt*.
4. Backend mengirimkan pertanyaan + konteks live ke model LLM agar jawaban selalu akurat berdasarkan isi database saat itu.

### Library & Model yang Dipakai
- **HTTP Client**: `httpx` (async REST calls tanpa konflik versi SDK).
- **Model LLM yang didukung**:
  - **Google Gemini** (`gemini-2.5-flash` via Gemini REST API `generateContent`) — aktif jika `GEMINI_API_KEY` diisi.
  - **OpenAI** (`gpt-4o-mini` via OpenAI Chat Completions API) — aktif jika `OPENAI_API_KEY` diisi.
  - **Rule-Based Fallback**: jika API key belum dikonfigurasi, endpoint otomatis menggunakan *rule-based query parser* terhadap data PostgreSQL live sehingga seluruh contoh pertanyaan tetap berjalan lancar saat demo lokal.

### Cara Menjalankan Fitur Chatbot
1. (Opsional) Isi salah satu API key pada `.env`:
   ```env
   LLM_PROVIDER=auto
   GEMINI_API_KEY=your_gemini_api_key_here
   # atau
   OPENAI_API_KEY=your_openai_api_key_here
   ```
2. Restart backend FastAPI jika mengubah `.env`.
3. Login di frontend (`http://localhost:3000`), lalu gunakan panel **AI Task Assistant** di sisi kanan untuk mencoba pertanyaan seperti:
   - *"Tampilkan semua task yang statusnya belum selesai."*
   - *"Berapa jumlah task yang sudah selesai?"*
   - *"Tugas apa saja yang deadlinenya hari ini?"*
   - *"Siapa assignee dari task Setup Database PostgreSQL & Alembic?"*

---

## 6. Dokumentasi API (Postman) & ERD

- **Postman Collection**: Impor file [`postman/moonlay-task-management.postman_collection.json`](./postman/moonlay-task-management.postman_collection.json) ke Postman. Jalankan request `Authentication -> Login (Obtain JWT)` terlebih dahulu agar variabel `{{token}}` terisi otomatis.
- **ERD**: Lihat [`docs/ERD.md`](./docs/ERD.md) dan [`docs/erd.dbml`](./docs/erd.dbml) untuk skema relasi `users` -> `tasks` serta panduan ekspor ke PDF/PNG/JPG.
