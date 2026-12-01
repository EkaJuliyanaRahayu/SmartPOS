"""Fungsi koneksi database SQLite untuk SmartPOS."""
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATABASE_DIR = BASE_DIR / "database"
DATABASE_PATH = DATABASE_DIR / "smartpos.db"


def get_db_connection():
    """Membuka koneksi dengan Row agar kolom dapat diakses memakai nama."""
    DATABASE_DIR.mkdir(exist_ok=True)
    # MATERI 1: Koneksi database SQLite
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def ensure_notifications_table(connection):
    """Memastikan tabel dan indeks notifikasi tersedia pada database yang aktif."""
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS notifikasi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            judul TEXT NOT NULL,
            pesan TEXT NOT NULL,
            kategori TEXT NOT NULL DEFAULT 'info',
            tingkat TEXT NOT NULL DEFAULT 'info',
            tautan TEXT,
            referensi_kode TEXT,
            sudah_dibaca INTEGER NOT NULL DEFAULT 0 CHECK (sudah_dibaca IN (0, 1)),
            diarsipkan INTEGER NOT NULL DEFAULT 0 CHECK (diarsipkan IN (0, 1)),
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
        """
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_notifikasi_status ON notifikasi(diarsipkan, sudah_dibaca, created_at DESC)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_notifikasi_referensi ON notifikasi(referensi_kode)"
    )
    notif_columns = [row[1] for row in connection.execute("PRAGMA table_info(notifikasi)").fetchall()]
    if "diarsipkan" not in notif_columns:
        connection.execute("ALTER TABLE notifikasi ADD COLUMN diarsipkan INTEGER NOT NULL DEFAULT 0")
    if "referensi_kode" not in notif_columns:
        connection.execute("ALTER TABLE notifikasi ADD COLUMN referensi_kode TEXT")
