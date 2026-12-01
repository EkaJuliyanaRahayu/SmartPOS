import os
import re
import sqlite3
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from flask import Flask, flash, jsonify, redirect, render_template, request, send_from_directory, url_for
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from database import get_db_connection, DATABASE_PATH, BASE_DIR, ensure_notifications_table
from notifications import (
    LOW_STOCK_THRESHOLD,
    clear_read_notifications,
    create_notification,
    dismiss_notification,
    get_filtered_notifications,
    get_notification_summary,
    mark_all_notifications_read,
    mark_notification_read,
    sync_system_notifications,
)

app = Flask(__name__)
app.secret_key = os.environ.get("SMARTPOS_SECRET_KEY", "smartpos-development-key")
EXPORT_DIR = BASE_DIR / "exports"
BACKUP_DIR = BASE_DIR / "backups"
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
EXPORT_DIR.mkdir(exist_ok=True)
BACKUP_DIR.mkdir(exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # Batas maksimal ukuran upload 2 MB


def _safe_log_notification(judul, pesan, kategori="info", tingkat="info", tautan=None, referensi_kode=None):
    """Mencatat notifikasi di luar transaksi utama tanpa menggagalkan respons HTTP."""
    db = None
    try:
        db = get_db_connection()
        ensure_notifications_table(db)
        create_notification(
            db,
            judul=judul,
            pesan=pesan,
            kategori=kategori,
            tingkat=tingkat,
            tautan=tautan,
            referensi_kode=referensi_kode,
            auto_commit=True,
        )
    except Exception:
        pass
    finally:
        if db is not None:
            db.close()


def _safe_internal_redirect(target):
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return url_for("notifikasi")


@app.context_processor
def inject_notifications():
    """Menyediakan ringkasan notifikasi global untuk navbar di seluruh halaman."""
    db = None
    try:
        db = get_db_connection()
        summary = get_notification_summary(db, backup_dir=BACKUP_DIR, limit=20)
        return {
            "notif_unread_count": summary["unread_count"],
            "notif_low_stock_count": summary["low_stock_count"],
            "notif_out_of_stock_count": summary["out_of_stock_count"],
            "notif_recent": summary["notifications"],
        }
    except Exception:
        return {
            "notif_unread_count": 0,
            "notif_low_stock_count": 0,
            "notif_out_of_stock_count": 0,
            "notif_recent": [],
        }
    finally:
        if db is not None:
            db.close()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def remove_uploaded_file(filename):
    """Menghapus file dari static/uploads/ dengan path aman (os.path.basename)."""
    if not filename:
        return
    safe_name = os.path.basename(filename)
    target_path = UPLOAD_DIR / safe_name
    try:
        if target_path.is_file():
            target_path.unlink()
    except OSError:
        pass


@app.errorhandler(413)
def request_entity_too_large(error):
    _safe_log_notification(
        judul="Upload Gambar Ditolak",
        pesan="Gagal mengunggah foto produk karena ukuran berkas melebihi batas maksimal 2 MB.",
        kategori="produk",
        tingkat="warning",
        tautan="/produk",
    )
    flash("Ukuran file gambar melebihi batas maksimal 2 MB.", "danger")
    return redirect(request.referrer or url_for("produk"))


def rupiah(value):
    return f"Rp{int(value or 0):,}".replace(",", ".")


app.jinja_env.filters["rupiah"] = rupiah


def read_int(form, field, label, minimum=0):
    try:
        value = int(form.get(field, ""))
        if value < minimum:
            raise ValueError
        return value
    except (TypeError, ValueError):
        raise ValueError(f"{label} harus berupa angka minimal {minimum}.")


BULAN_ID = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
HARI_ID = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]


def _parse_iso_date(value):
    try:
        return datetime.strptime((value or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def _format_id_date(date_obj, include_day=False):
    text = f"{date_obj.day:02d} {BULAN_ID[date_obj.month]} {date_obj.year}"
    if include_day:
        return f"{HARI_ID[date_obj.weekday()]}, {text}"
    return text


def get_revenue_summary_by_date(db, periode="14d", start_date="", end_date=""):
    """Menghitung ringkasan dan deret waktu pendapatan berdasarkan tanggal transaksi."""
    today = datetime.now().date()
    parsed_start = _parse_iso_date(start_date)
    parsed_end = _parse_iso_date(end_date)

    if parsed_start and parsed_end and parsed_start > parsed_end:
        parsed_start, parsed_end = parsed_end, parsed_start

    if parsed_start or parsed_end:
        active_periode = "custom"
        range_start = parsed_start or (parsed_end - timedelta(days=13))
        range_end = parsed_end or max(today, range_start)
    elif periode == "7d":
        active_periode = "7d"
        range_end = today
        range_start = today - timedelta(days=6)
    elif periode == "30d":
        active_periode = "30d"
        range_end = today
        range_start = today - timedelta(days=29)
    elif periode == "all":
        active_periode = "all"
        bounds = db.execute(
            "SELECT MIN(date(tanggal_transaksi)) AS min_tgl, MAX(date(tanggal_transaksi)) AS max_tgl FROM transaksi"
        ).fetchone()
        min_d = _parse_iso_date(bounds["min_tgl"]) if bounds and bounds["min_tgl"] else None
        max_d = _parse_iso_date(bounds["max_tgl"]) if bounds and bounds["max_tgl"] else None
        if min_d:
            range_start = min_d
            range_end = max(today, max_d or today)
        else:
            range_end = today
            range_start = today - timedelta(days=13)
    else:
        active_periode = "14d"
        range_end = today
        range_start = today - timedelta(days=13)

    start_iso = range_start.strftime("%Y-%m-%d")
    end_iso = range_end.strftime("%Y-%m-%d")

    rows = db.execute(
        """SELECT date(tanggal_transaksi) AS tanggal,
                  COUNT(*) AS jumlah_transaksi,
                  COALESCE(SUM(CASE WHEN subtotal > 0 THEN subtotal ELSE total_harga END), 0) AS total_subtotal,
                  COALESCE(SUM(pajak), 0) AS total_pajak,
                  COALESCE(SUM(total_harga), 0) AS total_pendapatan,
                  COALESCE(SUM(CASE WHEN metode_pembayaran = 'Cash' THEN total_harga ELSE 0 END), 0) AS total_cash,
                  COALESCE(SUM(CASE WHEN metode_pembayaran = 'QRIS' THEN total_harga ELSE 0 END), 0) AS total_qris
           FROM transaksi
           WHERE date(tanggal_transaksi) >= ? AND date(tanggal_transaksi) <= ?
           GROUP BY date(tanggal_transaksi)
           ORDER BY tanggal ASC""",
        (start_iso, end_iso),
    ).fetchall()

    row_by_date = {row["tanggal"]: row for row in rows}
    total_pendapatan = sum(int(r["total_pendapatan"]) for r in rows)
    total_subtotal = sum(int(r["total_subtotal"]) for r in rows)
    total_pajak = sum(int(r["total_pajak"]) for r in rows)
    total_transaksi = sum(int(r["jumlah_transaksi"]) for r in rows)
    total_cash = sum(int(r["total_cash"]) for r in rows)
    total_qris = sum(int(r["total_qris"]) for r in rows)
    hari_aktif = len(rows)

    daily_rows = []
    for row in reversed(rows):
        d_obj = _parse_iso_date(row["tanggal"])
        pendapatan = int(row["total_pendapatan"])
        jml = int(row["jumlah_transaksi"])
        daily_rows.append(
            {
                "tanggal": row["tanggal"],
                "tanggal_short": f"{d_obj.day:02d} {BULAN_ID[d_obj.month]}" if d_obj else row["tanggal"],
                "tanggal_label": _format_id_date(d_obj, include_day=True) if d_obj else row["tanggal"],
                "is_today": row["tanggal"] == today.strftime("%Y-%m-%d"),
                "jumlah_transaksi": jml,
                "total_subtotal": int(row["total_subtotal"]),
                "total_pajak": int(row["total_pajak"]),
                "total_pendapatan": pendapatan,
                "total_cash": int(row["total_cash"]),
                "total_qris": int(row["total_qris"]),
                "rata_rata": pendapatan // jml if jml else 0,
                "persentase": round((pendapatan / total_pendapatan) * 100, 1) if total_pendapatan > 0 else 0.0,
            }
        )

    span_days = (range_end - range_start).days + 1
    chart_points = []
    if span_days <= 45:
        for offset in range(span_days):
            d_obj = range_start + timedelta(days=offset)
            iso = d_obj.strftime("%Y-%m-%d")
            r = row_by_date.get(iso)
            chart_points.append(
                {
                    "tanggal": iso,
                    "tanggal_short": f"{d_obj.day:02d} {BULAN_ID[d_obj.month]}",
                    "tanggal_label": _format_id_date(d_obj, include_day=True),
                    "is_today": d_obj == today,
                    "jumlah_transaksi": int(r["jumlah_transaksi"]) if r else 0,
                    "total_pendapatan": int(r["total_pendapatan"]) if r else 0,
                    "total_pajak": int(r["total_pajak"]) if r else 0,
                    "total_cash": int(r["total_cash"]) if r else 0,
                    "total_qris": int(r["total_qris"]) if r else 0,
                }
            )
    else:
        for row in rows[-45:]:
            d_obj = _parse_iso_date(row["tanggal"])
            chart_points.append(
                {
                    "tanggal": row["tanggal"],
                    "tanggal_short": f"{d_obj.day:02d} {BULAN_ID[d_obj.month]}" if d_obj else row["tanggal"],
                    "tanggal_label": _format_id_date(d_obj, include_day=True) if d_obj else row["tanggal"],
                    "is_today": row["tanggal"] == today.strftime("%Y-%m-%d"),
                    "jumlah_transaksi": int(row["jumlah_transaksi"]),
                    "total_pendapatan": int(row["total_pendapatan"]),
                    "total_pajak": int(row["total_pajak"]),
                    "total_cash": int(row["total_cash"]),
                    "total_qris": int(row["total_qris"]),
                }
            )

    peak_day = None
    if daily_rows:
        top_row = max(daily_rows, key=lambda item: (item["total_pendapatan"], item["jumlah_transaksi"], item["tanggal"]))
        if top_row["total_pendapatan"] > 0:
            peak_day = {
                "tanggal": top_row["tanggal"],
                "tanggal_label": top_row["tanggal_label"],
                "total_pendapatan": top_row["total_pendapatan"],
                "jumlah_transaksi": top_row["jumlah_transaksi"],
            }

    return {
        "periode": active_periode,
        "range_start": start_iso,
        "range_end": end_iso,
        "range_label": f"{_format_id_date(range_start)} – {_format_id_date(range_end)}",
        "summary": {
            "total_pendapatan": total_pendapatan,
            "total_subtotal": total_subtotal,
            "total_pajak": total_pajak,
            "total_transaksi": total_transaksi,
            "total_cash": total_cash,
            "total_qris": total_qris,
            "hari_aktif": hari_aktif,
            "rata_rata_harian": total_pendapatan // hari_aktif if hari_aktif > 0 else 0,
            "rata_rata_transaksi": total_pendapatan // total_transaksi if total_transaksi > 0 else 0,
            "hari_tertinggi": peak_day,
        },
        "chart_points": chart_points,
        "daily_rows": daily_rows,
    }


@app.route("/")
def dashboard():
    periode = request.args.get("periode", "14d").strip()
    start_date = request.args.get("mulai", "").strip()
    end_date = request.args.get("sampai", "").strip()

    db = get_db_connection()
    # MATERI 4: SELECT data; MATERI 8: ORDER BY dan LIMIT
    stats = db.execute("SELECT COUNT(*) AS total_produk, COALESCE(SUM(stok), 0) AS total_stok FROM produk").fetchone()
    today = datetime.now().strftime("%Y-%m-%d")
    today_stats = db.execute("SELECT COUNT(*) AS jumlah, COALESCE(SUM(total_harga), 0) AS pendapatan FROM transaksi WHERE date(tanggal_transaksi) = ?", (today,)).fetchone()
    low_stock = db.execute("SELECT p.*, k.nama_kategori FROM produk p INNER JOIN kategori k ON k.id = p.kategori_id WHERE p.stok <= ? ORDER BY p.stok, p.nama_produk", (LOW_STOCK_THRESHOLD,)).fetchall()
    latest = db.execute("SELECT * FROM transaksi ORDER BY tanggal_transaksi DESC, id DESC LIMIT 5").fetchall()

    # FITUR 1: Mengambil lima produk terlaris berdasarkan akumulasi kuantitas terjual
    # (SUM(jumlah)) dan total pendapatan (SUM(subtotal)) menggunakan snapshot nama_produk
    # dari detail_transaksi, dikelompokkan dengan GROUP BY, diurutkan DESC, dan dibatasi 5 baris (LIMIT 5).
    top_products = db.execute(
        """SELECT d.nama_produk,
                  SUM(d.jumlah) AS total_terjual,
                  SUM(d.subtotal) AS total_pendapatan
           FROM detail_transaksi d
           GROUP BY d.nama_produk
           ORDER BY total_terjual DESC, total_pendapatan DESC
           LIMIT 5"""
    ).fetchall()

    revenue_report = get_revenue_summary_by_date(
        db,
        periode=periode,
        start_date=start_date,
        end_date=end_date,
    )

    db.close()
    return render_template(
        "dashboard.html",
        stats=stats,
        today_stats=today_stats,
        low_stock=low_stock,
        latest=latest,
        top_products=top_products,
        revenue_report=revenue_report,
    )


@app.route("/kategori")
def kategori():
    db = get_db_connection()
    rows = db.execute("SELECT k.*, COUNT(p.id) AS jumlah_produk FROM kategori k LEFT JOIN produk p ON p.kategori_id = k.id GROUP BY k.id ORDER BY k.nama_kategori").fetchall()
    db.close()
    return render_template("kategori.html", categories=rows)


@app.post("/kategori/tambah")
def kategori_tambah():
    name = request.form.get("nama_kategori", "").strip()
    if not name:
        flash("Nama kategori wajib diisi.", "danger")
    else:
        db = get_db_connection()
        try:
            db.execute("INSERT INTO kategori (nama_kategori) VALUES (?)", (name,))
            create_notification(
                db,
                judul="Kategori Baru Ditambahkan",
                pesan=f'Kategori "{name}" berhasil ditambahkan.',
                kategori="kategori",
                tingkat="success",
                tautan="/kategori",
            )
            db.commit()
            flash("Kategori berhasil ditambahkan.", "success")
        except sqlite3.IntegrityError:
            flash("Nama kategori sudah digunakan.", "danger")
        finally:
            db.close()
    return redirect(url_for("kategori"))


@app.post("/kategori/edit/<int:category_id>")
def kategori_edit(category_id):
    name = request.form.get("nama_kategori", "").strip()
    if not name:
        flash("Nama kategori wajib diisi.", "danger")
        return redirect(url_for("kategori"))
    db = get_db_connection()
    try:
        old_category = db.execute("SELECT * FROM kategori WHERE id = ?", (category_id,)).fetchone()
        db.execute("UPDATE kategori SET nama_kategori = ? WHERE id = ?", (name, category_id))
        if old_category and old_category["nama_kategori"] != name:
            create_notification(
                db,
                judul="Kategori Diperbarui",
                pesan=f'Kategori "{old_category["nama_kategori"]}" diubah menjadi "{name}".',
                kategori="kategori",
                tingkat="info",
                tautan="/kategori",
            )
        db.commit()
        flash("Kategori berhasil diubah.", "success")
    except sqlite3.IntegrityError:
        flash("Nama kategori kosong atau sudah digunakan.", "danger")
    finally:
        db.close()
    return redirect(url_for("kategori"))


@app.post("/kategori/hapus/<int:category_id>")
def kategori_hapus(category_id):
    db = get_db_connection()
    cat = db.execute("SELECT * FROM kategori WHERE id = ?", (category_id,)).fetchone()
    used = db.execute("SELECT COUNT(*) AS jumlah FROM produk WHERE kategori_id = ?", (category_id,)).fetchone()["jumlah"]
    if used:
        flash("Kategori tidak dapat dihapus karena masih digunakan produk.", "danger")
    else:
        db.execute("DELETE FROM kategori WHERE id = ?", (category_id,))
        if cat:
            create_notification(
                db,
                judul="Kategori Dihapus",
                pesan=f'Kategori "{cat["nama_kategori"]}" telah dihapus.',
                kategori="kategori",
                tingkat="info",
                tautan="/kategori",
            )
        db.commit()
        flash("Kategori berhasil dihapus.", "success")
    db.close()
    return redirect(url_for("kategori"))


def product_form(product=None):
    db = get_db_connection(); categories = db.execute("SELECT * FROM kategori ORDER BY nama_kategori").fetchall(); db.close()
    return render_template("produk_form.html", product=product, categories=categories)


@app.route("/produk")
def produk():
    keyword = request.args.get("q", "").strip(); category = request.args.get("kategori", ""); low = request.args.get("stok_rendah", ""); sort = request.args.get("sort", "nama")
    allowed = {"nama": "p.nama_produk ASC", "harga_asc": "p.harga ASC", "harga_desc": "p.harga DESC", "stok": "p.stok ASC"}
    clauses, params = [], []
    if keyword: clauses.append("(p.kode_produk LIKE ? OR p.nama_produk LIKE ?)"); params += [f"%{keyword}%", f"%{keyword}%"]
    if category.isdigit(): clauses.append("p.kategori_id = ?"); params.append(int(category))
    if low: clauses.append("p.stok <= ?"); params.append(LOW_STOCK_THRESHOLD)
    sql = "SELECT p.*, k.nama_kategori FROM produk p INNER JOIN kategori k ON p.kategori_id = k.id"
    if clauses: sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY " + allowed.get(sort, allowed["nama"])
    db = get_db_connection(); products = db.execute(sql, params).fetchall(); categories = db.execute("SELECT * FROM kategori ORDER BY nama_kategori").fetchall(); db.close()
    return render_template("produk.html", products=products, categories=categories, q=keyword, selected_category=category, low=low, sort=sort)


@app.route("/produk/tambah", methods=["GET", "POST"])
def produk_tambah():
    if request.method == "GET":
        return product_form()
    new_filename = None
    try:
        code, name = request.form.get("kode_produk", "").strip(), request.form.get("nama_produk", "").strip()
        category = read_int(request.form, "kategori_id", "Kategori", 1)
        price = read_int(request.form, "harga", "Harga")
        stock = read_int(request.form, "stok", "Stok")
        if not code or not name:
            raise ValueError("Kode dan nama produk wajib diisi.")

        image_file = request.files.get("gambar")
        if image_file and image_file.filename:
            if not allowed_file(image_file.filename):
                raise ValueError("Format file gambar tidak didukung. Gunakan format PNG, JPG, JPEG, atau WEBP.")
            ext = image_file.filename.rsplit(".", 1)[1].lower()
            new_filename = f"{uuid.uuid4().hex}.{ext}"
            image_file.save(UPLOAD_DIR / new_filename)

        db = get_db_connection()
        cursor = db.execute(
            "INSERT INTO produk (kode_produk, nama_produk, kategori_id, harga, stok, gambar) VALUES (?, ?, ?, ?, ?, ?)",
            (code, name, category, price, stock, new_filename),
        )
        new_product_id = cursor.lastrowid
        create_notification(
            db,
            judul="Produk Baru Ditambahkan",
            pesan=f'Produk "{name}" ({code}) ditambahkan (Harga {rupiah(price)}, Stok {stock} unit).',
            kategori="produk",
            tingkat="success",
            tautan=f"/produk/edit/{new_product_id}",
        )
        sync_system_notifications(db, backup_dir=BACKUP_DIR, auto_commit=False)
        db.commit()
        db.close()
        flash("Produk berhasil ditambahkan.", "success")
        if stock <= 0:
            flash(f'Peringatan: Stok produk "{name}" masih kosong (0 unit).', "warning")
        elif stock <= LOW_STOCK_THRESHOLD:
            flash(f'Peringatan: Stok produk "{name}" menipis (tersisa {stock} unit).', "warning")
        return redirect(url_for("produk"))
    except (ValueError, sqlite3.IntegrityError) as error:
        # Jika database gagal, hapus file baru yang sudah terlanjur tersimpan
        if new_filename:
            remove_uploaded_file(new_filename)
        if "db" in locals():
            db.close()
        flash("Gagal menambah produk: " + ("Kode duplikat atau kategori tidak valid." if isinstance(error, sqlite3.IntegrityError) else str(error)), "danger")
        return product_form()


@app.route("/produk/edit/<int:product_id>", methods=["GET", "POST"])
def produk_edit(product_id):
    db = get_db_connection()
    product = db.execute("SELECT * FROM produk WHERE id = ?", (product_id,)).fetchone()
    db.close()
    if not product:
        flash("Produk tidak ditemukan.", "danger")
        return redirect(url_for("produk"))
    if request.method == "GET":
        return product_form(product)
    
    new_filename = None
    old_image = product["gambar"]
    try:
        name = request.form.get("nama_produk", "").strip()
        category = read_int(request.form, "kategori_id", "Kategori", 1)
        price = read_int(request.form, "harga", "Harga")
        stock = read_int(request.form, "stok", "Stok")
        if not name:
            raise ValueError("Nama produk wajib diisi.")

        image_file = request.files.get("gambar")
        if image_file and image_file.filename:
            if not allowed_file(image_file.filename):
                raise ValueError("Format file gambar tidak didukung. Gunakan format PNG, JPG, JPEG, atau WEBP.")
            ext = image_file.filename.rsplit(".", 1)[1].lower()
            new_filename = f"{uuid.uuid4().hex}.{ext}"
            image_file.save(UPLOAD_DIR / new_filename)
            final_image = new_filename
        else:
            final_image = old_image

        old_name = product["nama_produk"]
        old_price = product["harga"]
        old_stock = product["stok"]
        old_category = product["kategori_id"]
        code = product["kode_produk"]

        db = get_db_connection()
        db.execute(
            "UPDATE produk SET nama_produk = ?, kategori_id = ?, harga = ?, stok = ?, gambar = ? WHERE id = ?",
            (name, category, price, stock, final_image, product_id),
        )
        if stock > old_stock:
            create_notification(
                db,
                judul="Restock Produk",
                pesan=f'Stok "{name}" ({code}) bertambah dari {old_stock} menjadi {stock} unit (+{stock - old_stock}).',
                kategori="produk",
                tingkat="success",
                tautan=f"/produk/edit/{product_id}",
            )
        elif stock < old_stock:
            stock_tone = "danger" if stock <= 0 else ("warning" if stock <= LOW_STOCK_THRESHOLD else "info")
            create_notification(
                db,
                judul="Pengurangan Stok Produk",
                pesan=f'Stok "{name}" ({code}) berkurang dari {old_stock} menjadi {stock} unit (-{old_stock - stock}).',
                kategori="produk",
                tingkat=stock_tone,
                tautan=f"/produk/edit/{product_id}",
            )
        elif name != old_name or price != old_price or category != old_category or new_filename:
            create_notification(
                db,
                judul="Produk Diperbarui",
                pesan=f'Data produk "{name}" ({code}) diperbarui (Harga {rupiah(price)}, Stok {stock} unit).',
                kategori="produk",
                tingkat="info",
                tautan=f"/produk/edit/{product_id}",
            )
        sync_system_notifications(db, backup_dir=BACKUP_DIR, auto_commit=False)
        db.commit()
        db.close()

        # Hapus file lama dari disk HANYA setelah commit database berhasil
        if new_filename and old_image:
            remove_uploaded_file(old_image)

        flash("Produk berhasil diubah.", "success")
        if stock != old_stock and stock <= 0:
            flash(f'Peringatan: Stok produk "{name}" sekarang habis (0 unit).', "warning")
        elif stock != old_stock and stock <= LOW_STOCK_THRESHOLD:
            flash(f'Peringatan: Stok produk "{name}" menipis (tersisa {stock} unit).', "warning")
        return redirect(url_for("produk"))
    except (ValueError, sqlite3.IntegrityError) as error:
        # Jika database gagal, hapus file baru yang sudah terlanjur tersimpan
        if new_filename:
            remove_uploaded_file(new_filename)
        if "db" in locals():
            db.close()
        flash("Gagal mengubah produk: " + str(error), "danger")
        return product_form(product)


@app.post("/produk/hapus/<int:product_id>")
def produk_hapus(product_id):
    db = get_db_connection()
    product = db.execute("SELECT * FROM produk WHERE id = ?", (product_id,)).fetchone()
    if not product:
        db.close()
        flash("Produk tidak ditemukan.", "danger")
        return redirect(url_for("produk"))
    
    old_image = product["gambar"]
    try:
        db.execute("DELETE FROM produk WHERE id = ?", (product_id,))
        create_notification(
            db,
            judul="Produk Dihapus",
            pesan=f'Produk "{product["nama_produk"]}" ({product["kode_produk"]}) telah dihapus dari katalog.',
            kategori="produk",
            tingkat="info",
            tautan="/produk",
        )
        sync_system_notifications(db, backup_dir=BACKUP_DIR, auto_commit=False)
        db.commit()
        db.close()

        # Hapus file lama HANYA setelah commit database berhasil
        if old_image:
            remove_uploaded_file(old_image)

        flash("Produk berhasil dihapus.", "success")
    except sqlite3.IntegrityError:
        db.close()
        flash("Produk tidak dapat dihapus karena memiliki riwayat transaksi.", "danger")
    return redirect(url_for("produk"))


@app.route("/kasir")
def kasir():
    selected_category = request.args.get("kategori", "").strip()
    db = get_db_connection()
    categories = db.execute("SELECT * FROM kategori ORDER BY nama_kategori").fetchall()
    # Mengambil produk yang masih memiliki stok beserta nama kategorinya menggunakan INNER JOIN
    sql = (
        "SELECT p.*, k.nama_kategori "
        "FROM produk p INNER JOIN kategori k ON k.id = p.kategori_id "
        "WHERE p.stok > 0"
    )
    params = []
    if selected_category.isdigit():
        sql += " AND p.kategori_id = ?"
        params.append(int(selected_category))
    sql += " ORDER BY p.nama_produk"
    products = db.execute(sql, params).fetchall()
    db.close()
    return render_template(
        "kasir.html",
        products=products,
        categories=categories,
        selected_category=selected_category,
    )


@app.post("/kasir/checkout")
def checkout():
    try:
        items = request.form.get("items", "")
        payment_method = request.form.get("metode_pembayaran", "Cash").strip()
        if payment_method not in ("Cash", "QRIS"):
            raise ValueError("Metode pembayaran harus Cash atau QRIS.")
        order_type = request.form.get("tipe_pesanan", "Dine In").strip()
        if order_type not in ("Dine In", "Take Away"):
            raise ValueError("Tipe pesanan harus Dine In atau Take Away.")
        payment = int(request.form.get("jumlah_bayar", "0"))
        requested = {}
        for part in items.split(","):
            if part:
                pid, qty = part.split(":"); requested[int(pid)] = requested.get(int(pid), 0) + int(qty)
        if not requested: raise ValueError("Keranjang masih kosong.")
        if any(qty <= 0 for qty in requested.values()): raise ValueError("Jumlah pembelian tidak valid.")
        db = get_db_connection()
        ensure_notifications_table(db)
        db.execute("BEGIN IMMEDIATE")
        verified = []
        for pid, qty in requested.items():
            # Ambil data produk beserta kategori untuk menghitung pajak 10% khusus Makanan & Minuman
            product = db.execute(
                "SELECT p.*, k.nama_kategori FROM produk p INNER JOIN kategori k ON k.id = p.kategori_id WHERE p.id = ?",
                (pid,),
            ).fetchone()
            if not product: raise ValueError("Produk tidak tersedia.")
            if product["stok"] < qty: raise ValueError(f"Stok {product['nama_produk']} tidak mencukupi.")
            verified.append((product, qty))
        subtotal = sum(product["harga"] * qty for product, qty in verified)
        taxable_subtotal = sum(
            product["harga"] * qty
            for product, qty in verified
            if product["nama_kategori"].strip().lower() in ("makanan", "minuman")
        )
        # Pajak 10% hanya dikenakan pada produk kategori Makanan dan Minuman
        tax = (taxable_subtotal * 10 + 50) // 100
        total = subtotal + tax
        if payment < total: raise ValueError("Uang pembayaran kurang dari total transaksi.")
        code = "TRX-" + datetime.now().strftime("%Y%m%d%H%M%S%f")
        cursor = db.execute(
            "INSERT INTO transaksi (kode_transaksi, tanggal_transaksi, metode_pembayaran, tipe_pesanan, subtotal, pajak, total_harga, jumlah_bayar, kembalian) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (code, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), payment_method, order_type, subtotal, tax, total, payment, payment - total),
        )
        transaction_id = cursor.lastrowid
        low_stock_alerts = []
        for product, qty in verified:
            db.execute("INSERT INTO detail_transaksi (transaksi_id, produk_id, nama_produk, harga_satuan, jumlah, subtotal) VALUES (?, ?, ?, ?, ?, ?)", (transaction_id, product["id"], product["nama_produk"], product["harga"], qty, product["harga"] * qty))
            updated = db.execute("UPDATE produk SET stok = stok - ? WHERE id = ? AND stok >= ?", (qty, product["id"], qty))
            if updated.rowcount != 1: raise ValueError("Stok berubah dan tidak mencukupi.")
            remaining_stock = product["stok"] - qty
            if remaining_stock <= 0:
                low_stock_alerts.append(f"{product['nama_produk']} (habis)")
            elif remaining_stock <= LOW_STOCK_THRESHOLD:
                low_stock_alerts.append(f"{product['nama_produk']} (sisa {remaining_stock})")

        total_qty = sum(qty for _, qty in verified)
        create_notification(
            db,
            judul="Transaksi Berhasil",
            pesan=f"Kode {code} • {total_qty} item • {rupiah(total)} ({order_type}, {payment_method}).",
            kategori="transaksi",
            tingkat="success",
            tautan=f"/transaksi/{transaction_id}",
            referensi_kode=f"trx:{transaction_id}",
        )
        sync_system_notifications(db, backup_dir=BACKUP_DIR, auto_commit=False)
        # MATERI 11: COMMIT dan ROLLBACK — atomicity: semua berhasil atau semua dibatalkan.
        db.commit()
        db.close()
        flash("Transaksi berhasil disimpan.", "success")
        if low_stock_alerts:
            flash("Peringatan stok setelah transaksi: " + ", ".join(low_stock_alerts) + ".", "warning")
        return redirect(url_for("transaksi_detail", transaction_id=transaction_id))
    except Exception as error:
        if "db" in locals(): db.rollback(); db.close()
        if "stok" in str(error).lower():
            _safe_log_notification(
                judul="Transaksi Gagal — Kendala Stok",
                pesan=str(error),
                kategori="transaksi",
                tingkat="warning",
                tautan="/kasir",
            )
        flash("Transaksi gagal: " + str(error), "danger"); return redirect(url_for("kasir"))


def transaction_filters():
    code = request.args.get("kode", "").strip(); start = request.args.get("mulai", ""); end = request.args.get("sampai", "")
    clauses, params = [], []
    if code: clauses.append("kode_transaksi LIKE ?"); params.append(f"%{code}%")
    if start: clauses.append("date(tanggal_transaksi) >= ?"); params.append(start)
    if end: clauses.append("date(tanggal_transaksi) <= ?"); params.append(end)
    return code, start, end, clauses, params


@app.route("/transaksi")
def transaksi():
    code, start, end, clauses, params = transaction_filters()
    sql = "SELECT * FROM transaksi" + ((" WHERE " + " AND ".join(clauses)) if clauses else "") + " ORDER BY tanggal_transaksi DESC, id DESC"
    db = get_db_connection()
    rows = db.execute(sql, params).fetchall()
    db.close()

    total_pendapatan = sum(int(r["total_harga"] or 0) for r in rows)
    total_pajak = sum(int(r["pajak"] or 0) for r in rows)
    total_transaksi = len(rows)
    distinct_days = len({str(r["tanggal_transaksi"])[:10] for r in rows if r["tanggal_transaksi"]})
    filtered_summary = {
        "total_transaksi": total_transaksi,
        "total_pendapatan": total_pendapatan,
        "total_pajak": total_pajak,
        "rata_rata": total_pendapatan // total_transaksi if total_transaksi else 0,
        "hari_aktif": distinct_days,
    }
    return render_template(
        "transaksi.html",
        transactions=rows,
        code=code,
        start=start,
        end=end,
        filtered_summary=filtered_summary,
    )


@app.route("/transaksi/<int:transaction_id>")
def transaksi_detail(transaction_id):
    db = get_db_connection(); transaction = db.execute("SELECT * FROM transaksi WHERE id = ?", (transaction_id,)).fetchone(); details = db.execute("SELECT d.*, p.kode_produk FROM detail_transaksi d INNER JOIN produk p ON p.id = d.produk_id WHERE d.transaksi_id = ?", (transaction_id,)).fetchall(); db.close()
    if not transaction: flash("Transaksi tidak ditemukan.", "danger"); return redirect(url_for("transaksi"))
    return render_template("transaksi_detail.html", transaction=transaction, details=details)


def make_excel(rows, details, recap=None):
    workbook = Workbook()
    summary = workbook.active
    summary.title = "Ringkasan Transaksi"
    detail_sheet = workbook.create_sheet("Detail Penjualan")
    recap_sheet = workbook.create_sheet("Rekap per Produk")

    # Sheet 1: Ringkasan Transaksi
    headers = ["Nomor", "Kode transaksi", "Tanggal", "Total harga", "Jumlah bayar", "Kembalian"]
    summary.append(headers)
    for number, row in enumerate(rows, 1):
        summary.append([number, row["kode_transaksi"], row["tanggal_transaksi"], row["total_harga"], row["jumlah_bayar"], row["kembalian"]])

    # Sheet 2: Detail Penjualan
    detail_sheet.append(["Kode transaksi", "Tanggal", "Nama produk", "Harga satuan", "Jumlah", "Subtotal"])
    for row in details:
        detail_sheet.append(list(row))

    # Sheet 3: Rekap per Produk (FITUR 2)
    recap_headers = ["No", "Kode Produk", "Nama Produk", "Total Terjual", "Total Pendapatan"]
    recap_sheet.append(recap_headers)
    if recap:
        for number, r in enumerate(recap, 1):
            recap_sheet.append([
                number,
                r["kode_produk"],
                r["nama_produk"],
                int(r["total_terjual"]),
                int(r["total_pendapatan"])
            ])
        # Baris total di bagian bawah
        total_terjual_sum = sum(int(r["total_terjual"]) for r in recap)
        total_pendapatan_sum = sum(int(r["total_pendapatan"]) for r in recap)
        total_row_idx = recap_sheet.max_row + 1
        recap_sheet.cell(total_row_idx, 3, "Total").font = Font(bold=True)
        cell_tot_terjual = recap_sheet.cell(total_row_idx, 4, total_terjual_sum)
        cell_tot_terjual.font = Font(bold=True)
        cell_tot_terjual.number_format = '#,##0'
        cell_tot_pendapatan = recap_sheet.cell(total_row_idx, 5, total_pendapatan_sum)
        cell_tot_pendapatan.font = Font(bold=True)
        cell_tot_pendapatan.number_format = '"Rp"#,##0'
    else:
        recap_sheet.append(["Tidak ada data", "", "", "", ""])

    header_fill = PatternFill("solid", fgColor="173B63")
    thin = Side(style="thin", color="B7C4D3")
    for sheet in workbook.worksheets:
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = header_fill
            cell.border = Border(bottom=thin)
        for column in sheet.columns:
            sheet.column_dimensions[get_column_letter(column[0].column)].width = min(max(max(len(str(c.value or "")) for c in column) + 2, 12), 28)
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.border = Border(bottom=thin)

    for row in summary.iter_rows(min_row=2, min_col=4, max_col=6):
        for cell in row:
            cell.number_format = '"Rp"#,##0'
    for row in detail_sheet.iter_rows(min_row=2, min_col=4, max_col=4):
        row[0].number_format = '"Rp"#,##0'
    for row in detail_sheet.iter_rows(min_row=2, min_col=6, max_col=6):
        row[0].number_format = '"Rp"#,##0'
    total_row = summary.max_row + 2
    summary.cell(total_row, 3, "Total pendapatan")
    summary.cell(total_row, 4, f"=SUM(D2:D{summary.max_row})")
    summary.cell(total_row, 4).number_format = '"Rp"#,##0'

    # Format kolom angka pada sheet Rekap per Produk
    if recap:
        for row in recap_sheet.iter_rows(min_row=2, max_row=recap_sheet.max_row, min_col=4, max_col=4):
            if isinstance(row[0].value, (int, float)):
                row[0].number_format = '#,##0'
        for row in recap_sheet.iter_rows(min_row=2, max_row=recap_sheet.max_row, min_col=5, max_col=5):
            if isinstance(row[0].value, (int, float)):
                row[0].number_format = '"Rp"#,##0'

    filename = "laporan_penjualan_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".xlsx"
    path = EXPORT_DIR / filename
    workbook.save(path)
    return filename


@app.route("/transaksi/export")
def export_excel():
    code, start, end, clauses, params = transaction_filters()
    sql = "SELECT * FROM transaksi" + ((" WHERE " + " AND ".join(clauses)) if clauses else "") + " ORDER BY tanggal_transaksi DESC"
    db = get_db_connection()
    rows = db.execute(sql, params).fetchall()
    ids = [row["id"] for row in rows]
    details = []
    recap = []
    if ids:
        placeholders = ",".join("?" * len(ids))
        details = db.execute(
            f"SELECT t.kode_transaksi, t.tanggal_transaksi, d.nama_produk, d.harga_satuan, d.jumlah, d.subtotal "
            f"FROM detail_transaksi d INNER JOIN transaksi t ON t.id = d.transaksi_id "
            f"WHERE t.id IN ({placeholders}) ORDER BY t.tanggal_transaksi DESC",
            ids
        ).fetchall()

        # FITUR 2: Rekap penjualan per produk mengikuti filter transaksi yang aktif
        # Mengelompokkan berdasarkan snapshot nama_produk di detail_transaksi dan kode_produk
        recap = db.execute(
            f"""SELECT COALESCE(p.kode_produk, '-') AS kode_produk,
                       d.nama_produk,
                       SUM(d.jumlah) AS total_terjual,
                       SUM(d.subtotal) AS total_pendapatan
                FROM detail_transaksi d
                INNER JOIN transaksi t ON t.id = d.transaksi_id
                LEFT JOIN produk p ON p.id = d.produk_id
                WHERE t.id IN ({placeholders})
                GROUP BY d.nama_produk
                ORDER BY total_terjual DESC, total_pendapatan DESC""",
            ids
        ).fetchall()
    db.close()
    filename = make_excel(rows, details, recap)
    _safe_log_notification(
        judul="Laporan Excel Diekspor",
        pesan=f'File "{filename}" ({len(rows)} transaksi) berhasil dibuat dan diunduh.',
        kategori="laporan",
        tingkat="info",
        tautan="/transaksi",
    )
    return send_from_directory(EXPORT_DIR, filename, as_attachment=True)


@app.route("/backup")
def backup():
    files = sorted([p for p in BACKUP_DIR.iterdir() if p.is_file() and p.suffix == ".db"], key=lambda p: p.stat().st_mtime, reverse=True); return render_template("backup.html", files=files)


@app.post("/backup/create")
def backup_create():
    filename = "smartpos_backup_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".db"; target = BACKUP_DIR / filename
    source = get_db_connection(); destination = sqlite3.connect(target)
    try:
        source.backup(destination)
        destination.close()
        destination = None
        create_notification(
            source,
            judul="Backup Database Dibuat",
            pesan=f'File cadangan "{filename}" berhasil dibuat.',
            kategori="backup",
            tingkat="success",
            tautan="/backup",
        )
        sync_system_notifications(source, backup_dir=BACKUP_DIR, auto_commit=False)
        source.commit()
        flash("Backup berhasil dibuat.", "success")
    finally:
        if destination is not None:
            destination.close()
        source.close()
    return redirect(url_for("backup"))


@app.get("/backup/download/<path:filename>")
def backup_download(filename):
    if Path(filename).name != filename or not filename.endswith(".db"): return "Nama file tidak valid", 400
    target = BACKUP_DIR / filename
    if target.is_file():
        _safe_log_notification(
            judul="Backup Database Diunduh",
            pesan=f'Cadangan database "{filename}" telah diunduh.',
            kategori="backup",
            tingkat="info",
            tautan="/backup",
        )
    return send_from_directory(BACKUP_DIR, filename, as_attachment=True)


@app.route("/notifikasi")
def notifikasi():
    selected_category = request.args.get("kategori", "all").strip() or "all"
    selected_status = request.args.get("status", "all").strip() or "all"
    db = get_db_connection()
    data = get_filtered_notifications(
        db,
        backup_dir=BACKUP_DIR,
        kategori=selected_category,
        status=selected_status,
    )
    db.close()
    return render_template(
        "notifikasi.html",
        notifications=data["notifications"],
        counts=data["counts"],
        low_stock_products=data["low_stock_products"],
        selected_category=selected_category,
        selected_status=selected_status,
    )


@app.get("/notifikasi/buka/<int:notif_id>")
def notifikasi_buka(notif_id):
    db = get_db_connection()
    row = mark_notification_read(db, notif_id)
    db.close()
    target = row["tautan"] if row else None
    return redirect(_safe_internal_redirect(target))


@app.post("/notifikasi/baca/<int:notif_id>")
def notifikasi_baca(notif_id):
    selected_category = request.form.get("kategori", "all")
    selected_status = request.form.get("status", "all")
    db = get_db_connection()
    mark_notification_read(db, notif_id)
    db.close()
    return redirect(url_for("notifikasi", kategori=selected_category, status=selected_status))


@app.post("/notifikasi/baca-semua")
def notifikasi_baca_semua():
    selected_category = request.form.get("kategori", "all")
    selected_status = request.form.get("status", "all")
    db = get_db_connection()
    mark_all_notifications_read(db, kategori=selected_category)
    db.close()
    flash("Semua notifikasi ditandai sudah dibaca.", "success")
    return redirect(url_for("notifikasi", kategori=selected_category, status=selected_status))


@app.post("/notifikasi/hapus/<int:notif_id>")
def notifikasi_hapus(notif_id):
    selected_category = request.form.get("kategori", "all")
    selected_status = request.form.get("status", "all")
    db = get_db_connection()
    dismiss_notification(db, notif_id)
    db.close()
    flash("Notifikasi berhasil dihapus dari daftar.", "info")
    return redirect(url_for("notifikasi", kategori=selected_category, status=selected_status))


@app.post("/notifikasi/hapus-dibaca")
def notifikasi_hapus_dibaca():
    selected_category = request.form.get("kategori", "all")
    selected_status = request.form.get("status", "all")
    db = get_db_connection()
    clear_read_notifications(db)
    db.close()
    flash("Notifikasi yang sudah dibaca berhasil dibersihkan.", "success")
    return redirect(url_for("notifikasi", kategori=selected_category, status=selected_status))


@app.get("/api/notifikasi")
def api_notifikasi():
    db = get_db_connection()
    try:
        summary = get_notification_summary(db, backup_dir=BACKUP_DIR, limit=20)
        return jsonify(summary)
    finally:
        db.close()


@app.post("/api/notifikasi/<int:notif_id>/baca")
def api_notifikasi_baca(notif_id):
    db = get_db_connection()
    try:
        mark_notification_read(db, notif_id)
        summary = get_notification_summary(db, backup_dir=BACKUP_DIR, limit=20)
        return jsonify({"ok": True, **summary})
    finally:
        db.close()


@app.post("/api/notifikasi/baca-semua")
def api_notifikasi_baca_semua():
    payload = request.get_json(silent=True) or {}
    kategori = (payload.get("kategori") or request.form.get("kategori") or "all").strip()
    db = get_db_connection()
    try:
        mark_all_notifications_read(db, kategori=kategori)
        summary = get_notification_summary(db, backup_dir=BACKUP_DIR, limit=20)
        return jsonify({"ok": True, **summary})
    finally:
        db.close()


@app.post("/api/notifikasi/<int:notif_id>/hapus")
def api_notifikasi_hapus(notif_id):
    db = get_db_connection()
    try:
        dismiss_notification(db, notif_id)
        summary = get_notification_summary(db, backup_dir=BACKUP_DIR, limit=20)
        return jsonify({"ok": True, **summary})
    finally:
        db.close()


@app.get("/api/pendapatan")
def api_pendapatan():
    periode = request.args.get("periode", "14d").strip()
    start_date = request.args.get("mulai", "").strip()
    end_date = request.args.get("sampai", "").strip()
    db = get_db_connection()
    try:
        report = get_revenue_summary_by_date(
            db,
            periode=periode,
            start_date=start_date,
            end_date=end_date,
        )
        return jsonify(report)
    finally:
        db.close()


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
