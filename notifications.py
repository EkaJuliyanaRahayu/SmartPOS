"""Modul manajemen notifikasi SmartPOS (stok menipis & aktivitas sistem)."""
from datetime import datetime
import sqlite3
from database import ensure_notifications_table

LOW_STOCK_THRESHOLD = 5
BACKUP_REMINDER_DAYS = 7

NOTIFICATION_META = {
    "stok_habis": {"icon": "bi-x-octagon-fill", "label": "Stok Habis", "group": "stok"},
    "stok_menipis": {"icon": "bi-exclamation-triangle-fill", "label": "Stok Menipis", "group": "stok"},
    "transaksi": {"icon": "bi-receipt-cutoff", "label": "Transaksi", "group": "aktivitas"},
    "produk": {"icon": "bi-box-seam-fill", "label": "Produk", "group": "aktivitas"},
    "kategori": {"icon": "bi-tags-fill", "label": "Kategori", "group": "aktivitas"},
    "laporan": {"icon": "bi-file-earmark-excel-fill", "label": "Laporan", "group": "aktivitas"},
    "backup": {"icon": "bi-database-fill-check", "label": "Backup", "group": "aktivitas"},
    "sistem": {"icon": "bi-shield-exclamation", "label": "Sistem", "group": "aktivitas"},
    "info": {"icon": "bi-info-circle-fill", "label": "Info", "group": "aktivitas"},
}


def now_timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def format_relative_time(timestamp_str, now=None):
    """Mengubah timestamp YYYY-MM-DD HH:MM:SS menjadi teks waktu ringkas berbahasa Indonesia."""
    if not timestamp_str:
        return "-"
    current = now or datetime.now()
    try:
        dt = datetime.strptime(str(timestamp_str)[:19], "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return str(timestamp_str)

    diff_seconds = (current - dt).total_seconds()
    if diff_seconds < 60:
        return "Baru saja"
    if diff_seconds < 3600:
        return f"{int(diff_seconds // 60)} menit lalu"
    if dt.date() == current.date() and diff_seconds < 86400:
        return f"{int(diff_seconds // 3600)} jam lalu"
    if (current.date() - dt.date()).days == 1:
        return f"Kemarin, {dt.strftime('%H:%M')}"
    return dt.strftime("%d/%m/%Y %H:%M")


def serialize_notification(row):
    """Mengubah baris tabel notifikasi menjadi dict siap pakai untuk template & JSON API."""
    meta = NOTIFICATION_META.get(row["kategori"], NOTIFICATION_META["info"])
    return {
        "id": row["id"],
        "judul": row["judul"],
        "pesan": row["pesan"],
        "kategori": row["kategori"],
        "tingkat": row["tingkat"],
        "tautan": row["tautan"] or "/notifikasi",
        "referensi_kode": row["referensi_kode"],
        "sudah_dibaca": bool(row["sudah_dibaca"]),
        "created_at": row["created_at"],
        "waktu_relatif": format_relative_time(row["created_at"]),
        "icon": meta["icon"],
        "label": meta["label"],
        "group": meta["group"],
    }


def _run_with_schema_guard(db, fn):
    """Menjalankan operasi DB dan membuat tabel notifikasi otomatis jika belum tersedia."""
    try:
        return fn()
    except sqlite3.OperationalError as error:
        if "no such table" in str(error).lower() or "no such column" in str(error).lower():
            ensure_notifications_table(db)
            return fn()
        raise


def create_notification(
    db,
    judul,
    pesan,
    kategori="info",
    tingkat="info",
    tautan=None,
    referensi_kode=None,
    created_at=None,
    auto_commit=False,
):
    """Menambahkan satu notifikasi baru ke tabel notifikasi."""
    timestamp = created_at or now_timestamp()

    def _insert():
        cursor = db.execute(
            """INSERT INTO notifikasi
               (judul, pesan, kategori, tingkat, tautan, referensi_kode, sudah_dibaca, diarsipkan, created_at)
               VALUES (?, ?, ?, ?, ?, ?, 0, 0, ?)""",
            (judul, pesan, kategori, tingkat, tautan, referensi_kode, timestamp),
        )
        if auto_commit:
            db.commit()
        return cursor.lastrowid

    return _run_with_schema_guard(db, _insert)


def _check_backup_reminder(backup_dir):
    """Menghasilkan notifikasi pengingat jika belum ada backup atau backup melebihi batas hari."""
    if not backup_dir:
        return None
    db_files = [p for p in backup_dir.iterdir() if p.is_file() and p.suffix == ".db"] if backup_dir.exists() else []
    if not db_files:
        return {
            "judul": "Belum Ada Backup Database",
            "pesan": "Belum ditemukan file cadangan (.db). Buat backup database untuk menjaga keamanan data.",
            "kategori": "sistem",
            "tingkat": "warning",
            "tautan": "/backup",
        }
    latest_mtime = max(p.stat().st_mtime for p in db_files)
    age_days = (datetime.now() - datetime.fromtimestamp(latest_mtime)).total_seconds() / 86400
    if age_days >= BACKUP_REMINDER_DAYS:
        return {
            "judul": "Pengingat Backup Database",
            "pesan": f"Belum ada backup database baru dalam {BACKUP_REMINDER_DAYS} hari terakhir. Segera buat cadangan.",
            "kategori": "sistem",
            "tingkat": "warning",
            "tautan": "/backup",
        }
    return None


def sync_system_notifications(db, backup_dir=None, low_stock_threshold=LOW_STOCK_THRESHOLD, auto_commit=True):
    """Menyelaraskan notifikasi stok menipis/habis dan pengingat backup dengan kondisi aktual."""

    def _sync():
        low_products = db.execute(
            "SELECT id, kode_produk, nama_produk, stok FROM produk WHERE stok <= ? ORDER BY stok ASC, nama_produk ASC",
            (low_stock_threshold,),
        ).fetchall()

        expected_by_ref = {}
        for p in low_products:
            ref = f"low_stock:{p['id']}"
            if p["stok"] <= 0:
                expected_by_ref[ref] = {
                    "judul": "Stok Produk Habis",
                    "pesan": f"Stok {p['nama_produk']} ({p['kode_produk']}) telah habis (0 unit). Segera lakukan restock.",
                    "kategori": "stok_habis",
                    "tingkat": "danger",
                    "tautan": f"/produk/edit/{p['id']}",
                }
            else:
                expected_by_ref[ref] = {
                    "judul": "Stok Produk Menipis",
                    "pesan": f"Stok {p['nama_produk']} ({p['kode_produk']}) menipis, tersisa {p['stok']} unit.",
                    "kategori": "stok_menipis",
                    "tingkat": "warning",
                    "tautan": f"/produk/edit/{p['id']}",
                }

        reminder = _check_backup_reminder(backup_dir)
        if reminder:
            expected_by_ref["backup_reminder"] = reminder

        existing_rows = db.execute(
            """SELECT id, judul, pesan, kategori, tingkat, tautan, referensi_kode
               FROM notifikasi
               WHERE referensi_kode LIKE 'low_stock:%' OR referensi_kode = 'backup_reminder'"""
        ).fetchall()
        existing_by_ref = {row["referensi_kode"]: row for row in existing_rows}

        changed = False
        timestamp = now_timestamp()

        for ref, row in existing_by_ref.items():
            if ref not in expected_by_ref:
                db.execute("DELETE FROM notifikasi WHERE id = ?", (row["id"],))
                changed = True

        for ref, spec in expected_by_ref.items():
            existing = existing_by_ref.get(ref)
            if existing is None:
                db.execute(
                    """INSERT INTO notifikasi
                       (judul, pesan, kategori, tingkat, tautan, referensi_kode, sudah_dibaca, diarsipkan, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, 0, 0, ?)""",
                    (
                        spec["judul"],
                        spec["pesan"],
                        spec["kategori"],
                        spec["tingkat"],
                        spec["tautan"],
                        ref,
                        timestamp,
                    ),
                )
                changed = True
            elif (
                existing["judul"] != spec["judul"]
                or existing["pesan"] != spec["pesan"]
                or existing["kategori"] != spec["kategori"]
                or existing["tingkat"] != spec["tingkat"]
                or existing["tautan"] != spec["tautan"]
            ):
                db.execute(
                    """UPDATE notifikasi
                       SET judul = ?, pesan = ?, kategori = ?, tingkat = ?, tautan = ?,
                           sudah_dibaca = 0, diarsipkan = 0, created_at = ?
                       WHERE id = ?""",
                    (
                        spec["judul"],
                        spec["pesan"],
                        spec["kategori"],
                        spec["tingkat"],
                        spec["tautan"],
                        timestamp,
                        existing["id"],
                    ),
                )
                changed = True

        if changed and auto_commit:
            db.commit()

    _run_with_schema_guard(db, _sync)


def get_notification_summary(db, backup_dir=None, limit=20):
    """Mengambil ringkasan notifikasi global untuk header navbar & API."""
    sync_system_notifications(db, backup_dir=backup_dir, auto_commit=True)

    unread_count = db.execute(
        "SELECT COUNT(*) AS jumlah FROM notifikasi WHERE diarsipkan = 0 AND sudah_dibaca = 0"
    ).fetchone()["jumlah"]
    low_stock_counts = db.execute(
        """SELECT
               COUNT(*) AS total_rendah,
               COALESCE(SUM(CASE WHEN stok <= 0 THEN 1 ELSE 0 END), 0) AS total_habis
           FROM produk
           WHERE stok <= ?""",
        (LOW_STOCK_THRESHOLD,),
    ).fetchone()
    rows = db.execute(
        """SELECT * FROM notifikasi
           WHERE diarsipkan = 0
           ORDER BY created_at DESC, id DESC
           LIMIT ?""",
        (limit,),
    ).fetchall()

    return {
        "unread_count": unread_count,
        "low_stock_count": low_stock_counts["total_rendah"],
        "out_of_stock_count": low_stock_counts["total_habis"],
        "notifications": [serialize_notification(row) for row in rows],
    }


def get_filtered_notifications(db, backup_dir=None, kategori="all", status="all"):
    """Mengambil daftar notifikasi terfilter untuk halaman pusat notifikasi."""
    sync_system_notifications(db, backup_dir=backup_dir, auto_commit=True)

    clauses = ["diarsipkan = 0"]
    params = []

    if kategori == "stok":
        clauses.append("kategori IN ('stok_habis', 'stok_menipis')")
    elif kategori in ("transaksi", "produk", "kategori", "laporan", "backup", "sistem"):
        clauses.append("kategori = ?")
        params.append(kategori)

    if status == "unread":
        clauses.append("sudah_dibaca = 0")
    elif status == "read":
        clauses.append("sudah_dibaca = 1")

    sql = "SELECT * FROM notifikasi WHERE " + " AND ".join(clauses) + " ORDER BY created_at DESC, id DESC"
    rows = db.execute(sql, params).fetchall()

    counts = db.execute(
        """SELECT
               COUNT(*) AS total,
               COALESCE(SUM(CASE WHEN sudah_dibaca = 0 THEN 1 ELSE 0 END), 0) AS belum_dibaca,
               COALESCE(SUM(CASE WHEN kategori IN ('stok_habis', 'stok_menipis') THEN 1 ELSE 0 END), 0) AS stok_alert
           FROM notifikasi
           WHERE diarsipkan = 0"""
    ).fetchone()

    low_stock_products = db.execute(
        """SELECT p.id, p.kode_produk, p.nama_produk, p.stok, k.nama_kategori
           FROM produk p
           INNER JOIN kategori k ON k.id = p.kategori_id
           WHERE p.stok <= ?
           ORDER BY p.stok ASC, p.nama_produk ASC""",
        (LOW_STOCK_THRESHOLD,),
    ).fetchall()

    return {
        "notifications": [serialize_notification(row) for row in rows],
        "counts": counts,
        "low_stock_products": low_stock_products,
    }


def mark_notification_read(db, notif_id):
    """Menandai satu notifikasi sebagai sudah dibaca."""
    def _mark():
        row = db.execute(
            "SELECT * FROM notifikasi WHERE id = ? AND diarsipkan = 0",
            (notif_id,),
        ).fetchone()
        if not row:
            return None
        if not row["sudah_dibaca"]:
            db.execute("UPDATE notifikasi SET sudah_dibaca = 1 WHERE id = ?", (notif_id,))
            db.commit()
        return row

    return _run_with_schema_guard(db, _mark)


def mark_all_notifications_read(db, kategori="all"):
    """Menandai seluruh notifikasi aktif (atau kategori tertentu) sebagai sudah dibaca."""
    def _mark_all():
        if kategori == "stok":
            db.execute(
                "UPDATE notifikasi SET sudah_dibaca = 1 WHERE diarsipkan = 0 AND sudah_dibaca = 0 AND kategori IN ('stok_habis', 'stok_menipis')"
            )
        elif kategori in ("transaksi", "produk", "kategori", "laporan", "backup", "sistem"):
            db.execute(
                "UPDATE notifikasi SET sudah_dibaca = 1 WHERE diarsipkan = 0 AND sudah_dibaca = 0 AND kategori = ?",
                (kategori,),
            )
        else:
            db.execute("UPDATE notifikasi SET sudah_dibaca = 1 WHERE diarsipkan = 0 AND sudah_dibaca = 0")
        db.commit()

    _run_with_schema_guard(db, _mark_all)


def dismiss_notification(db, notif_id):
    """Menghapus notifikasi aktivitas atau mengarsipkan peringatan sistem hingga kondisi berubah."""
    def _dismiss():
        row = db.execute("SELECT id, referensi_kode FROM notifikasi WHERE id = ?", (notif_id,)).fetchone()
        if not row:
            return False
        ref = row["referensi_kode"] or ""
        if ref.startswith("low_stock:") or ref == "backup_reminder":
            db.execute(
                "UPDATE notifikasi SET diarsipkan = 1, sudah_dibaca = 1 WHERE id = ?",
                (notif_id,),
            )
        else:
            db.execute("DELETE FROM notifikasi WHERE id = ?", (notif_id,))
        db.commit()
        return True

    return _run_with_schema_guard(db, _dismiss)


def clear_read_notifications(db):
    """Membersihkan notifikasi yang sudah dibaca tanpa memicu pengulangan peringatan stok aktif."""
    def _clear():
        db.execute(
            """UPDATE notifikasi
               SET diarsipkan = 1
               WHERE diarsipkan = 0
                 AND sudah_dibaca = 1
                 AND (referensi_kode LIKE 'low_stock:%' OR referensi_kode = 'backup_reminder')"""
        )
        db.execute(
            """DELETE FROM notifikasi
               WHERE sudah_dibaca = 1
                 AND (referensi_kode IS NULL OR (referensi_kode NOT LIKE 'low_stock:%' AND referensi_kode != 'backup_reminder'))"""
        )
        db.commit()

    _run_with_schema_guard(db, _clear)
