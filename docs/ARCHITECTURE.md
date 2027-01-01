# Catatan Arsitektur — Moonlay Simple Task Management App

## 1. Gambaran Umum Monorepo

Aplikasi ini dibangun sebagai monorepo dengan pemisahan tanggung jawab yang jelas:
- `frontend/`: Next.js App Router (JavaScript murni `.js`/`.jsx`, tanpa TypeScript) sebagai antarmuka pengguna yang minimalis dan responsif.
- `backend/`: Python FastAPI dengan SQLAlchemy 2.0, Alembic, Pydantic v2, dan PyJWT sebagai REST API dan layer akses database PostgreSQL.
- `docs/`: Sumber skema ERD (`erd.dbml`), dokumentasi diagram (`ERD.md`), dan catatan arsitektur ini.
- `postman/`: Koleksi Postman lengkap untuk pengujian seluruh endpoint.

## 2. Alur Autentikasi (JWT)

1. User login melalui `POST /auth/login` dengan `email` dan `password`.
2. Backend memverifikasi password menggunakan `bcrypt` terhadap `users.password_hash` di PostgreSQL.
3. Jika valid, backend menandatangani token JWT (`HS256`) berisi `sub` (user ID), `email`, `role`, `iat`, dan `exp`.
4. Frontend menyimpan token di `localStorage` dan mengirimkannya pada header `Authorization: Bearer <token>` untuk semua endpoint terproteksi (`/users`, `/tasks`, `/chatbot/query`, `/auth/me`).

## 3. Desain Database (PostgreSQL)

- Target database lokal: `task_management_db`.
- Tabel `users`: menyimpan identitas anggota tim, kredensial ter-hash, dan role.
- Tabel `tasks`: menyimpan judul, deskripsi, status (`Todo`, `In Progress`, `Done`), `deadline` (`DATE`), serta `assignee_id` (`FK -> users.id`).
- Migrasi skema dikelola menggunakan Alembic (`backend/alembic/versions/0001_initial_schema.py`), dan seeding awal tersedia di `backend/app/db/seed.py`.

## 4. Arsitektur Fitur AI Chatbot (`POST /chatbot/query`)

1. Saat user mengirim pertanyaan (misal *"Tugas apa saja yang deadlinenya hari ini?"*), backend mengambil data live seluruh task (di-join dengan `users`) dari PostgreSQL.
2. Data task diserialisasi menjadi ringkasan JSON terstruktur beserta tanggal hari ini (`today`) dan statistik jumlah per status.
3. Backend memilih provider LLM berdasarkan `.env`:
   - **Google Gemini** (`GEMINI_API_KEY`, default `gemini-2.5-flash`) via REST API `generateContent`.
   - **OpenAI** (`OPENAI_API_KEY`, default `gpt-4o-mini`) via REST API `chat/completions`.
   - **Rule-Based Fallback**: jika API key belum diisi atau request eksternal gagal, service otomatis menggunakan parser deterministik berbasis data PostgreSQL live sehingga fitur tetap dapat diuji secara lokal tanpa kendala.
