import sys
from datetime import date, timedelta
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.task import Task, TaskStatus
from app.models.user import User

DEMO_USERS = [
    {
        "name": "Admin Moonlay",
        "email": "admin@moonlay.com",
        "password": "password123",
        "role": "admin",
    },
    {
        "name": "Budi Santoso",
        "email": "budi@moonlay.com",
        "password": "password123",
        "role": "member",
    },
    {
        "name": "Siti Rahma",
        "email": "siti@moonlay.com",
        "password": "password123",
        "role": "member",
    },
    {
        "name": "Andi Wijaya",
        "email": "andi@moonlay.com",
        "password": "password123",
        "role": "member",
    },
]


def _build_sample_tasks(user_map: dict[str, User]) -> list[Task]:
    today = date.today()
    return [
        Task(
            title="Perbaikan AC Ruang Meeting Lantai 3",
            description="Menghubungi teknisi gedung untuk servis AC ruang meeting utama yang kurang dingin.",
            status=TaskStatus.DONE.value,
            deadline=today - timedelta(days=1),
            assignee_id=user_map["budi@moonlay.com"].id,
        ),
        Task(
            title="Pengadaan Laptop Baru untuk Tim Operasional",
            description="Verifikasi spesifikasi, pengajuan PO ke finance, dan serah terima unit laptop.",
            status=TaskStatus.DONE.value,
            deadline=today,
            assignee_id=user_map["admin@moonlay.com"].id,
        ),
        Task(
            title="Rekap Laporan Absensi Karyawan Bulan Ini",
            description="Mengumpulkan data keterlambatan, izin, dan lembur untuk diserahkan ke HRD.",
            status=TaskStatus.IN_PROGRESS.value,
            deadline=today,
            assignee_id=user_map["siti@moonlay.com"].id,
        ),
        Task(
            title="Pembaruan Akses Kartu Pintu & Parkir Kantor",
            description="Mendaftarkan kartu akses karyawan baru dan menonaktifkan kartu yang sudah resign.",
            status=TaskStatus.IN_PROGRESS.value,
            deadline=today + timedelta(days=2),
            assignee_id=user_map["andi@moonlay.com"].id,
        ),
        Task(
            title="Audit Inventaris Printer dan Kertas Ruang Kerja",
            description="Mengecek stok toner, kertas A4, dan kondisi printer di setiap divisi.",
            status=TaskStatus.TODO.value,
            deadline=today + timedelta(days=3),
            assignee_id=user_map["budi@moonlay.com"].id,
        ),
        Task(
            title="Persiapan Konsumsi & Proyektor Rapat Bulanan",
            description="Menyiapkan ruang aula, tes koneksi proyektor/HDMI, dan pemesanan snack rapat.",
            status=TaskStatus.TODO.value,
            deadline=today,
            assignee_id=user_map["siti@moonlay.com"].id,
        ),
    ]


def seed_database(db: Session, reset_tasks: bool = False) -> None:
    """Seed initial demo users and sample office tasks."""
    existing_users = list(db.scalars(select(User)).all())
    user_map: dict[str, User] = {u.email: u for u in existing_users}

    if not existing_users:
        for user_data in DEMO_USERS:
            user = User(
                name=user_data["name"],
                email=user_data["email"],
                password_hash=hash_password(user_data["password"]),
                role=user_data["role"],
            )
            db.add(user)
            user_map[user_data["email"]] = user
        db.flush()

    if reset_tasks:
        db.execute(delete(Task))
        db.flush()

    existing_tasks = db.scalars(select(Task)).first()
    if existing_tasks is None:
        db.add_all(_build_sample_tasks(user_map))

    db.commit()


if __name__ == "__main__":
    reset = "--reset" in sys.argv
    with SessionLocal() as session:
        seed_database(session, reset_tasks=reset)
        print("Database seeded successfully." + (" (tasks reset)" if reset else ""))
