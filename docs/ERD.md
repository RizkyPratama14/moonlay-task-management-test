# Entity Relationship Diagram (ERD)

## Diagram (Mermaid)

```mermaid
erDiagram
    USERS ||--o{ TASKS : "assigned_to (assignee_id)"
    USERS {
        int id PK
        varchar(100) name
        varchar(150) email UK
        varchar(255) password_hash
        varchar(50) role
        timestamptz created_at
    }
    TASKS {
        int id PK
        varchar(200) title
        text description
        varchar(30) status
        date deadline
        int assignee_id FK
        timestamptz created_at
        timestamptz updated_at
    }
```

## Penjelasan Relasi

- **One-to-Many (`users.id` -> `tasks.assignee_id`)**: Satu user dapat menjadi assignee untuk banyak task (`0..N`), sedangkan satu task memiliki paling banyak satu assignee (`0..1`).
- **Referential Integrity**: Foreign key `tasks.assignee_id` mereferensikan `users.id` dengan aturan `ON DELETE SET NULL`, sehingga jika user dihapus, riwayat task tetap tersimpan dengan `assignee_id = NULL`.
- **Status Task**: Nilai yang valid pada aplikasi adalah `Todo`, `In Progress`, dan `Done`.

## Cara Ekspor ERD ke PDF / PNG / JPG (Deliverable)

### Opsi 1: Menggunakan dbdiagram.io (Direkomendasikan)
1. Buka [https://dbdiagram.io](https://dbdiagram.io) dan klik **Go to App**.
2. Salin seluruh isi file [`docs/erd.dbml`](./erd.dbml) ke editor dbdiagram.io.
3. Diagram relasi `users` dan `tasks` akan langsung ter-render.
4. Klik menu **Export** di pojok kanan atas, lalu pilih **Export to PDF** atau **Export to PNG**.
5. Simpan hasilnya ke folder `docs/` (misalnya `docs/erd-moonlay-task-management.pdf` atau `.png`).

### Opsi 2: Menggunakan Mermaid Live Editor
1. Buka [https://mermaid.live](https://mermaid.live).
2. Salin blok kode `erDiagram` di atas ke editor.
3. Klik **Actions** -> **PNG** / **SVG** atau cetak ke **PDF** via browser.
