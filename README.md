# SmartPOS — Sajiwa Edition

SmartPOS — Sajiwa Edition adalah aplikasi **Point of Sale (POS)** berbahasa Indonesia yang dikembangkan untuk praktikum **Flask dan SQLite**. Aplikasi ini menyediakan pengelolaan produk dan kategori, proses kasir, riwayat transaksi, analitik pendapatan, pusat notifikasi stok dan aktivitas, ekspor laporan Excel, serta backup database.

Fokus pembelajaran proyek ini meliputi operasi CRUD, SQL `JOIN`, *parameterized query*, transaksi database atomik (ACID), agregasi data, pengelolaan berkas, dan pembuatan laporan.

## Teknologi

| Lapisan | Teknologi / Implementasi |
|---|---|
| Backend | Python 3, Flask, Jinja2 |
| Database | SQLite melalui modul bawaan `sqlite3`, tanpa ORM atau SQLAlchemy |
| Query database | *Parameterized query* menggunakan placeholder `?`, transaksi `BEGIN IMMEDIATE`, `COMMIT`, dan `ROLLBACK` |
| Frontend | Bootstrap 5, Bootstrap Icons, font Inter, CSS kustom bertema Sajiwa, JavaScript vanilla |
| Grafik | Grafik SVG interaktif tanpa dependensi chart eksternal |
| Laporan | OpenPyXL untuk ekspor spreadsheet `.xlsx` |
| Backup | `sqlite3.Connection.backup()` |
| Upload foto | Modul bawaan Python `uuid`, `os`, dan `pathlib` |

## Daftar Isi

1. [Nama Aplikasi dan Anggota Kelompok](#1-nama-aplikasi-dan-anggota-kelompok)
2. [Fitur Aplikasi](#2-fitur-aplikasi)
3. [Perubahan dan Skema Database](#3-perubahan-dan-skema-database)
4. [Query SQL Penting](#4-query-sql-penting)
5. [Struktur Proyek](#5-struktur-proyek)
6. [Instalasi dan Menjalankan Aplikasi](#6-instalasi-dan-menjalankan-aplikasi)
7. [Panduan Pengujian](#7-panduan-pengujian)
8. [Screenshot Aplikasi](#8-screenshot-aplikasi)
9. [Kendala dan Solusi](#9-kendala-dan-solusi)
10. [Pembagian Tugas Anggota Kelompok](#10-pembagian-tugas-anggota-kelompok)
11. [Catatan dan Keterbatasan](#11-catatan-dan-keterbatasan)

---

## 1. Nama Aplikasi dan Anggota Kelompok

**Nama aplikasi:** SmartPOS — Sajiwa Edition

| No. | Nama | NIM |  |
|---|---|---|---|
| 1 | Aaqilah Aathirah Sutisna | 312310621 | 
| 2 | Silfa Salsa Bila Putri | 312310607 | 
| 3 | Eka Juliyana Rahayu | 312310594 | 
| 4 | Laras Sakti | 312310627 | 

## 2. Fitur Aplikasi

### 2.1 Dashboard dan Analitik Pendapatan

Dashboard menampilkan ringkasan aktivitas penjualan, informasi stok rendah, lima produk terlaris, serta grafik pendapatan berdasarkan tanggal.

**Grafik dan ringkasan pendapatan:**
- Preset periode: **7 Hari** (`7d`), **14 Hari** (`14d`, default), **30 Hari** (`30d`), dan **Semua** (`all`).
- Filter tanggal kustom melalui pilihan **Dari Tanggal** dan **Sampai Tanggal**.
- Grafik SVG interaktif dengan pilihan tampilan **Batang** dan **Tren Garis**.
- Tooltip grafik berisi pendapatan, jumlah transaksi, serta rincian pembayaran Cash dan QRIS.
- Tanggal pada grafik dapat diklik untuk membuka riwayat transaksi pada tanggal terkait.
- Ringkasan KPI meliputi total pendapatan periode, rincian Cash dan QRIS, jumlah transaksi, hari aktif, rata-rata pendapatan per hari aktif dan per struk, serta pendapatan tertinggi.
- Tabel harian menyajikan jumlah transaksi, Cash, QRIS, pajak 10%, total pendapatan, dan persentase kontribusi.
- Endpoint JSON `GET /api/pendapatan` mendukung pembaruan data tanpa memuat ulang seluruh halaman. Filter juga memiliki fallback melalui query parameter HTML standar.

Halaman Riwayat Transaksi (`/transaksi`) turut menampilkan ringkasan berdasarkan filter aktif, seperti jumlah transaksi, total pajak, rata-rata per struk, dan total pendapatan.

### 2.2 Lima Produk Terlaris

Dashboard menampilkan peringkat lima produk dengan akumulasi kuantitas penjualan terbanyak.

- Menampilkan peringkat #1 sampai #5, nama produk, total kuantitas terjual, dan total omzet dalam format Rupiah.
- Data menggunakan snapshot `nama_produk` pada tabel `detail_transaksi`, sehingga laporan historis tidak berubah ketika nama produk pada data master diedit.
- Urutan berdasarkan jumlah terjual terbanyak. Jika jumlah sama, produk dengan pendapatan lebih besar ditempatkan lebih dahulu.
- Jika belum ada transaksi, dashboard menampilkan pesan **"Belum ada data penjualan."**

### 2.3 Pusat Notifikasi dan Peringatan Stok

Ikon lonceng notifikasi tersedia pada navbar seluruh halaman dan terhubung ke halaman **Pusat Notifikasi** (`/notifikasi`).

**Deteksi stok otomatis:**
- Batas stok rendah menggunakan `LOW_STOCK_THRESHOLD = 5`.
- Produk dengan stok `<= 5` mendapatkan peringatan **Stok Produk Menipis**.
- Produk dengan stok `<= 0` mendapatkan peringatan **Stok Produk Habis**.
- Jika stok kembali menipis atau habis, notifikasi dapat muncul kembali sebagai belum dibaca.
- Jika stok di-restock hingga `> 5`, peringatan stok aktif otomatis dibersihkan.

**Aktivitas yang dicatat:**
- **Kasir / Checkout:** transaksi berhasil, peringatan stok menipis atau habis setelah checkout, dan checkout gagal akibat kendala stok.
- **Produk:** penambahan produk, restock, pengurangan stok, pembaruan data, penghapusan produk, serta penolakan upload gambar yang melebihi 2 MB (HTTP 413).
- **Kategori:** penambahan, perubahan, dan penghapusan kategori.
- **Laporan dan Backup:** ekspor laporan Excel, pembuatan backup database, pengunduhan file backup, serta pengingat otomatis jika belum ada backup baru dalam 7 hari (`BACKUP_REMINDER_DAYS = 7`).

**Kontrol dan API notifikasi:**
- Filter dropdown **Semua**, **Stok**, dan **Aktivitas**.
- Tandai notifikasi sebagai dibaca per item atau sekaligus.
- Toast peringatan real-time.
- Pembersihan notifikasi yang sudah dibaca.
- Endpoint JSON:
  - `/api/notifikasi`
  - `/api/notifikasi/<id>/baca`
  - `/api/notifikasi/baca-semua`
  - `/api/notifikasi/<id>/hapus`

### 2.4 Kasir POS

Halaman Kasir (`/kasir`) menyediakan pemilihan produk, keranjang belanja, validasi stok, tipe pesanan, dan metode pembayaran.

- Produk dapat difilter berdasarkan kategori menggunakan tombol kategori (*pill*).
- Hanya produk dengan stok tersedia yang dapat dijual.
- Terdapat penghitung **Menu Tersedia** dan *empty state* ketika kategori tidak memiliki produk.
- Sistem memvalidasi jumlah produk dalam keranjang agar tidak melebihi stok yang tersedia.

**Pajak 10%:**
- Pajak 10% hanya dikenakan pada produk berkategori **Makanan** dan **Minuman**.
- Kategori lain tidak dikenakan pajak.
- Keranjang menampilkan subtotal, pajak, dan total tagihan.
- Server menghitung ulang harga, kategori, dan pajak dari database, bukan mempercayai angka yang dikirim browser.
- Nilai pajak dibulatkan ke rupiah terdekat.

**Metode pembayaran:**
- **Cash:** kasir mengisi jumlah bayar dan sistem menghitung kembalian secara otomatis.
- **QRIS:** jumlah bayar terisi otomatis sebesar total tagihan dan kolomnya dikunci (*read-only*). Pembayaran QRIS pada aplikasi ini masih berupa simulasi dan belum terhubung ke *payment gateway*.

**Tipe pesanan:**
- **Dine In**
- **Take Away**

Tipe pesanan dan metode pembayaran tersimpan pada transaksi serta ditampilkan pada riwayat transaksi dan struk.

### 2.5 Riwayat Transaksi dan Struk

Halaman Riwayat Transaksi menyediakan pencarian berdasarkan kode transaksi serta filter tanggal mulai dan tanggal sampai.

Informasi transaksi mencakup:
- Kode dan tanggal transaksi.
- Tipe pesanan.
- Metode pembayaran.
- Subtotal.
- Pajak.
- Total harga.
- Jumlah bayar.
- Kembalian.

Halaman detail transaksi menampilkan struk yang dapat dicetak melalui tombol **Cetak Struk**.

### 2.6 Ekspor Excel

Laporan penjualan diekspor dalam format `.xlsx` menggunakan OpenPyXL. File memiliki tiga worksheet:

1. **Ringkasan Transaksi**
2. **Detail Penjualan**
3. **Rekap per Produk**

Fitur worksheet **Rekap per Produk**:
- Mengikuti filter aktif pada halaman Riwayat Transaksi, yaitu kode transaksi, tanggal mulai, dan tanggal sampai.
- Menyajikan kode produk, nama produk, total terjual, dan total pendapatan.
- Kolom Total Terjual dan Total Pendapatan disimpan sebagai angka numerik, bukan teks, sehingga dapat digunakan dalam formula Excel.
- Memiliki baris total, header tebal berwarna navy, *freeze panes*, dan lebar kolom yang disesuaikan.
- Jika tidak ada data sesuai filter, worksheet tetap dibuat dengan header dan keterangan **"Tidak ada data"**.

**Catatan:** Total Pendapatan pada Rekap per Produk merupakan jumlah subtotal item sebelum pajak.

### 2.7 Pengelolaan Produk, Kategori, dan Foto

Aplikasi menyediakan CRUD produk dan kategori, termasuk pencarian, filter, dan pengurutan.

Fitur upload foto produk:
- Format yang diizinkan: PNG, JPG, JPEG, dan WEBP.
- Ukuran maksimum: 2 MB.
- Foto disimpan di `static/uploads/` menggunakan nama file acak berbasis UUID.
- Foto ditampilkan pada daftar produk, form edit, dan kartu produk di halaman Kasir.
- Produk tanpa foto menampilkan ikon *placeholder*.
- Jika upload melebihi batas ukuran, aplikasi menampilkan pesan berbahasa Indonesia dan mencatat notifikasi peringatan.
- File lama hanya dihapus setelah transaksi database berhasil di-*commit*. Jika query database gagal, file baru yang terlanjur diunggah akan dihapus kembali.

### 2.8 Backup Database

Aplikasi menyediakan halaman Backup Database untuk membuat dan mengunduh salinan database. Backup dilakukan menggunakan `sqlite3.Connection.backup()` agar menghasilkan salinan database yang konsisten.

Pusat Notifikasi juga mencatat aktivitas pembuatan dan pengunduhan backup serta memberikan pengingat jika tidak ada backup database baru dalam 7 hari.

### 2.9 Tampilan Sajiwa

Antarmuka menggunakan tema visual **Sajiwa** dengan CSS kustom, font Inter, Bootstrap 5, dan Bootstrap Icons. Tampilan mencakup navbar, kartu produk, panel kasir, grafik, dan komponen ringkasan yang dirancang konsisten.

## 3. Perubahan dan Skema Database

Database menggunakan SQLite tanpa ORM. Query dijalankan secara langsung melalui `sqlite3` dengan placeholder `?`.

### 3.1 Tabel Utama

| Tabel | Fungsi |
|---|---|
| `kategori` | Menyimpan master kategori produk (`id`, `nama_kategori`). |
| `produk` | Menyimpan master produk, kode, harga, stok, kategori, dan foto (`gambar` nullable). |
| `transaksi` | Menyimpan header transaksi, tanggal, metode pembayaran, tipe pesanan, subtotal, pajak, total, jumlah bayar, dan kembalian. |
| `detail_transaksi` | Menyimpan item transaksi, termasuk snapshot nama produk dan harga satuan pada saat transaksi. |
| `notifikasi` | Menyimpan notifikasi stok dan aktivitas sistem. |

### 3.2 Kolom Tambahan

Kolom tambahan dibandingkan skema awal praktikum:

| Tabel | Kolom | Tipe dan Default | Fungsi |
|---|---|---|---|
| `produk` | `gambar` | `TEXT`, nullable | Nama file foto produk. |
| `transaksi` | `metode_pembayaran` | `TEXT NOT NULL DEFAULT 'Cash'` | Metode pembayaran Cash atau QRIS. |
| `transaksi` | `tipe_pesanan` | `TEXT NOT NULL DEFAULT 'Dine In'` | Tipe pesanan Dine In atau Take Away. |
| `transaksi` | `subtotal` | `INTEGER NOT NULL DEFAULT 0` | Total sebelum pajak. |
| `transaksi` | `pajak` | `INTEGER NOT NULL DEFAULT 0` | Nilai pajak 10%. |

Hubungan nilai pada tabel `transaksi`:

- `total_harga = subtotal + pajak`
- `kembalian = jumlah_bayar - total_harga`

### 3.3 Tabel Notifikasi

Tabel `notifikasi` menyimpan pesan, kategori, tingkat, tautan, referensi, status baca, status arsip, dan waktu pembuatan.

```sql
CREATE TABLE IF NOT EXISTS notifikasi (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    judul TEXT NOT NULL,
    pesan TEXT NOT NULL,
    kategori TEXT NOT NULL DEFAULT 'info',
    tingkat TEXT NOT NULL DEFAULT 'info',
    tautan TEXT,
    referensi_kode TEXT,
    sudah_dibaca INTEGER NOT NULL DEFAULT 0
        CHECK (sudah_dibaca IN (0, 1)),
    diarsipkan INTEGER NOT NULL DEFAULT 0
        CHECK (diarsipkan IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
```

### 3.4 Migrasi Database

Skrip `init_db.py`, dibantu `ensure_notifications_table()` pada `database.py`, memeriksa struktur tabel menggunakan `PRAGMA table_info(...)`. Kolom yang belum tersedia akan ditambahkan melalui migrasi sehingga skrip aman dijalankan berulang kali.

Contoh migrasi kolom pada database lama:

```sql
ALTER TABLE produk
ADD COLUMN gambar TEXT;

ALTER TABLE transaksi
ADD COLUMN metode_pembayaran TEXT NOT NULL DEFAULT 'Cash';

ALTER TABLE transaksi
ADD COLUMN tipe_pesanan TEXT NOT NULL DEFAULT 'Dine In';

ALTER TABLE transaksi
ADD COLUMN subtotal INTEGER NOT NULL DEFAULT 0;

ALTER TABLE transaksi
ADD COLUMN pajak INTEGER NOT NULL DEFAULT 0;

-- Transaksi lama belum menggunakan pajak.
UPDATE transaksi
SET subtotal = total_harga
WHERE subtotal = 0 AND total_harga > 0;
```

Pada instalasi baru, kolom-kolom tersebut sudah tersedia di `schema.sql`. Migrasi memeriksa kolom yang ada terlebih dahulu agar tidak menambahkan kolom yang sama dua kali.

## 4. Query SQL Penting

Seluruh query menggunakan *placeholder* `?` (*parameterized query*) untuk memisahkan perintah SQL dari nilai masukan.

### 4.1 Ringkasan Pendapatan Berdasarkan Tanggal

```sql
SELECT date(tanggal_transaksi) AS tanggal,
       COUNT(*) AS jumlah_transaksi,
       COALESCE(
           SUM(CASE WHEN subtotal > 0 THEN subtotal ELSE total_harga END), 0
       ) AS total_subtotal,
       COALESCE(SUM(pajak), 0) AS total_pajak,
       COALESCE(SUM(total_harga), 0) AS total_pendapatan,
       COALESCE(
           SUM(CASE WHEN metode_pembayaran = 'Cash'
                    THEN total_harga ELSE 0 END), 0
       ) AS total_cash,
       COALESCE(
           SUM(CASE WHEN metode_pembayaran = 'QRIS'
                    THEN total_harga ELSE 0 END), 0
       ) AS total_qris
FROM transaksi
WHERE date(tanggal_transaksi) >= ?
  AND date(tanggal_transaksi) <= ?
GROUP BY date(tanggal_transaksi)
ORDER BY tanggal ASC;
```

`date(tanggal_transaksi)` dan `GROUP BY` mengelompokkan transaksi berdasarkan tanggal. *Conditional aggregation* melalui `SUM(CASE WHEN ...)` menghitung pendapatan berdasarkan metode pembayaran Cash dan QRIS dalam satu query.

### 4.2 Lima Produk Terlaris

```sql
SELECT d.nama_produk,
       SUM(d.jumlah) AS total_terjual,
       SUM(d.subtotal) AS total_pendapatan
FROM detail_transaksi d
GROUP BY d.nama_produk
ORDER BY total_terjual DESC, total_pendapatan DESC
LIMIT 5;
```

- `SUM(d.jumlah)` menjumlahkan kuantitas produk yang terjual.
- `SUM(d.subtotal)` menjumlahkan nilai penjualan produk.
- `GROUP BY d.nama_produk` mengelompokkan item berdasarkan nama produk snapshot.
- `ORDER BY` mengurutkan berdasarkan jumlah terjual, kemudian pendapatan.
- `LIMIT 5` membatasi hasil menjadi lima produk teratas.

### 4.3 Rekap Penjualan per Produk

```sql
SELECT COALESCE(p.kode_produk, '-') AS kode_produk,
       d.nama_produk,
       SUM(d.jumlah) AS total_terjual,
       SUM(d.subtotal) AS total_pendapatan
FROM detail_transaksi d
INNER JOIN transaksi t ON t.id = d.transaksi_id
LEFT JOIN produk p ON p.id = d.produk_id
WHERE t.id IN (?, ?, ...)
GROUP BY d.nama_produk
ORDER BY total_terjual DESC, total_pendapatan DESC;
```

- `INNER JOIN transaksi` memastikan detail terhubung ke transaksi yang valid.
- `LEFT JOIN produk` mengambil kode produk jika data master masih tersedia.
- `COALESCE(p.kode_produk, '-')` menampilkan tanda `-` jika data produk master tidak ditemukan.
- `WHERE t.id IN (?, ...)` menyaring transaksi yang sesuai filter aktif menggunakan placeholder dinamis.
- Total Pendapatan pada rekap ini adalah subtotal item sebelum pajak.

### 4.4 Checkout Atomik (ACID)

```sql
BEGIN IMMEDIATE;

-- Ambil produk beserta kategori untuk validasi dan perhitungan.
SELECT p.*, k.nama_kategori
FROM produk p
INNER JOIN kategori k ON k.id = p.kategori_id
WHERE p.id = ?;

INSERT INTO transaksi (
    kode_transaksi, tanggal_transaksi, metode_pembayaran,
    tipe_pesanan, subtotal, pajak, total_harga,
    jumlah_bayar, kembalian
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);

INSERT INTO detail_transaksi (
    transaksi_id, produk_id, nama_produk,
    harga_satuan, jumlah, subtotal
) VALUES (?, ?, ?, ?, ?, ?);

UPDATE produk
SET stok = stok - ?
WHERE id = ? AND stok >= ?;

-- Pencatatan notifikasi transaksi dan sinkronisasi stok
-- dilakukan dalam transaksi yang sama.

COMMIT;
-- ROLLBACK jika stok kurang atau data tidak valid.
```

Perhitungan pajak di sisi Python, khusus untuk kategori Makanan dan Minuman:

```python
pajak = (subtotal_kena_pajak * 10 + 50) // 100
total = subtotal + pajak
```

`BEGIN IMMEDIATE` memulai transaksi penulisan sejak awal. Kondisi `AND stok >= ?` mencegah stok menjadi negatif. Jika pembaruan stok tidak berhasil (`rowcount != 1`), transaksi dibatalkan dengan `ROLLBACK`.

### 4.5 Statistik Dashboard dan Stok Rendah

```sql
-- Jumlah transaksi dan pendapatan hari ini.
SELECT COUNT(*) AS jumlah,
       COALESCE(SUM(total_harga), 0) AS pendapatan
FROM transaksi
WHERE date(tanggal_transaksi) = ?;

-- Produk dengan stok rendah (<= 5).
SELECT p.*, k.nama_kategori
FROM produk p
INNER JOIN kategori k ON k.id = p.kategori_id
WHERE p.stok <= 5
ORDER BY p.stok, p.nama_produk;
```

### 4.6 Produk yang Tersedia di Kasir

```sql
SELECT p.*, k.nama_kategori
FROM produk p
INNER JOIN kategori k ON k.id = p.kategori_id
WHERE p.stok > 0
  AND p.kategori_id = ?
ORDER BY p.nama_produk;
```

Kondisi kategori ditambahkan ketika pengguna memilih filter kategori.

### 4.7 Filter Riwayat Transaksi

```sql
SELECT *
FROM transaksi
WHERE kode_transaksi LIKE ?
  AND date(tanggal_transaksi) >= ?
  AND date(tanggal_transaksi) <= ?
ORDER BY tanggal_transaksi DESC, id DESC;
```

Klausa `WHERE` dirakit secara dinamis. Hanya filter yang diisi pengguna yang ditambahkan. Fungsi filter yang sama digunakan pada halaman Riwayat Transaksi dan ekspor Excel agar hasilnya konsisten.

### 4.8 Deteksi Kolom untuk Migrasi

```sql
PRAGMA table_info(produk);
PRAGMA table_info(transaksi);
```

## 5. Struktur Proyek

Struktur berkas utama:

```text
smartpos/
├── app.py                 # Route Flask: dashboard, produk, kategori, kasir,
│                          # transaksi, notifikasi, export, backup, dan API
├── database.py            # Koneksi SQLite dan helper skema notifikasi
├── notifications.py       # Pencatatan aktivitas dan sinkronisasi notifikasi
├── init_db.py             # Inisialisasi skema, migrasi, dan seed data
├── schema.sql             # Definisi tabel, constraint, dan index
├── requirements.txt       # Dependensi Python
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── kasir.html
│   ├── produk.html
│   ├── produk_form.html
│   ├── kategori.html
│   ├── transaksi.html
│   ├── transaksi_detail.html
│   ├── backup.html
│   └── notifikasi.html
├── static/
│   ├── css/
│   │   └── style.css     # Tema visual Sajiwa
│   ├── js/
│   │   └── script.js     # Interaksi kasir, grafik, filter, dan UI
│   └── uploads/           # Foto produk dengan nama file UUID
├── database/              # smartpos.db dibuat oleh init_db.py
├── exports/               # Hasil ekspor laporan Excel
├── backups/               # Hasil backup database
└── docs/
    └── screenshots/       # Screenshot dokumentasi aplikasi
```

## 6. Instalasi dan Menjalankan Aplikasi

**Prasyarat:** Python 3.9 atau lebih baru dan `pip`. Proyek dikembangkan menggunakan Python 3.14.

> Jika proyek diterima dalam bentuk ZIP, jangan menggunakan folder `.venv` dari komputer pembuat karena virtual environment bergantung pada sistem operasi dan lingkungan masing-masing. Buat ulang virtual environment di komputer sendiri.

### Windows

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python init_db.py
python app.py
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python init_db.py
python app.py
```

Setelah server berjalan, buka alamat berikut pada browser:

**http://127.0.0.1:5000**

**Catatan:**
- `init_db.py` membuat tabel, menjalankan migrasi kolom baru, dan mengisi data awal berupa 5 kategori serta 15 produk contoh.
- Skrip inisialisasi dirancang agar aman dijalankan ulang tanpa menggandakan data.
- Untuk mengosongkan data dan memulai dari awal, hentikan aplikasi, hapus `database/smartpos.db`, lalu jalankan kembali `python init_db.py`.
- Kunci sesi dapat diatur melalui variabel lingkungan `SMARTPOS_SECRET_KEY`. Nilai default hanya ditujukan untuk pengembangan.
- Bootstrap, Bootstrap Icons, dan font Inter dimuat dari CDN sehingga koneksi internet diperlukan agar tampilan lengkap.

## 7. Panduan Pengujian

Pastikan dependensi sudah terpasang dan `python init_db.py` sudah dijalankan.

### 7.1 Dashboard dan Empty State

1. Jalankan aplikasi dan buka Dashboard (`/`).
2. Pada database yang belum memiliki transaksi, periksa bagian Lima Produk Terlaris.
3. **Hasil yang diharapkan:** muncul pesan **"Belum ada data penjualan."**
4. Uji preset periode 7 Hari, 14 Hari, 30 Hari, dan Semua.
5. Uji filter tanggal kustom dan pergantian mode grafik Batang serta Tren Garis.
6. Arahkan kursor ke batang atau titik grafik untuk melihat detail. Klik tanggal untuk membuka transaksi pada tanggal tersebut.

### 7.2 Transaksi Cash + Dine In + Pajak

1. Buka halaman Kasir.
2. Tambahkan **Kopi Susu** dua kali dan **Pulpen** satu kali.
3. Pilih tipe pesanan **Dine In** dan pembayaran **Cash**.
4. Isi Jumlah Bayar `40000`, lalu proses transaksi.

Hasil yang diharapkan:

| Komponen | Nilai | Keterangan |
|---|---:|---|
| Subtotal | Rp33.000 | 2 × Rp15.000 + Rp3.000 |
| Pajak 10% | Rp3.000 | Hanya Kopi Susu (Minuman) yang dikenakan pajak |
| Total Tagihan | Rp36.000 | Subtotal + pajak |
| Kembalian | Rp4.000 | Rp40.000 − Rp36.000 |

Struk menampilkan badge Dine In dan Cash. Stok Kopi Susu berkurang dua dan stok Pulpen berkurang satu.

### 7.3 Transaksi QRIS + Take Away

1. Tambahkan **Roti Cokelat** dan **Keyboard USB**, masing-masing satu.
2. Pilih **Take Away** dan **QRIS**.
3. Sebelum transaksi diproses, periksa nilai berikut:
   - Subtotal: Rp93.000.
   - Pajak: Rp800 (hanya Roti Cokelat).
   - Total: Rp93.800.
   - Jumlah Bayar otomatis menjadi `93800` dan kolom terkunci.
4. Proses transaksi.

**Hasil yang diharapkan:** struk menampilkan Take Away, QRIS, Jumlah Bayar Rp93.800, dan Kembalian Rp0.

### 7.4 Validasi Uang Pembayaran Kurang

1. Tambahkan **Mouse Wireless** seharga Rp120.000.
2. Pilih Cash dan isi Jumlah Bayar `100000`.
3. Proses transaksi.

**Hasil yang diharapkan:** transaksi ditolak dengan pesan bahwa uang pembayaran kurang dari total transaksi. Tidak ada transaksi baru dan stok tidak berubah.

### 7.5 Filter Kategori di Kasir

1. Buka halaman Kasir.
2. Klik kategori **Minuman**.
3. **Hasil yang diharapkan:** hanya produk kategori Minuman yang tampil. Pada data awal terdapat tiga produk Minuman dan penghitung Menu Tersedia ikut berubah.

### 7.6 Lima Produk Terlaris

1. Lakukan beberapa transaksi dengan kombinasi produk dan kuantitas berbeda.
2. Buka Dashboard.
3. Periksa tabel Lima Produk Terlaris.
4. **Hasil yang diharapkan:** maksimal lima produk ditampilkan, diurutkan berdasarkan kuantitas terjual terbanyak. Jika kuantitas sama, pendapatan menjadi penentu urutan. Cocokkan hasil dengan perhitungan manual dari riwayat transaksi.

### 7.7 Upload Foto Produk

1. Buka **Produk → Tambah Produk**.
2. Isi data produk dan pilih gambar PNG, JPG, JPEG, atau WEBP dengan ukuran di bawah 2 MB.
3. **Hasil yang diharapkan:** foto tampil pada daftar produk dan kartu produk di halaman Kasir.
4. Coba unggah file lebih dari 2 MB. Aplikasi diharapkan menampilkan pesan **"Ukuran file gambar melebihi batas maksimal 2 MB."**
5. Coba unggah format yang tidak didukung, misalnya GIF. Aplikasi diharapkan menampilkan pesan format file tidak didukung.
6. Edit produk dan ganti fotonya. Pastikan file foto lama dihapus setelah perubahan database berhasil.

### 7.8 Ekspor Excel dan Rekap per Produk

1. Buka **Riwayat Transaksi**.
2. Terapkan filter tanggal atau kode transaksi jika diperlukan.
3. Klik **Export Excel**.
4. Buka file `.xlsx` yang diunduh.
5. **Hasil yang diharapkan:** terdapat tiga sheet, yaitu Ringkasan Transaksi, Detail Penjualan, dan Rekap per Produk.
6. Pastikan Rekap per Produk mengikuti filter yang digunakan pada Riwayat Transaksi.
7. Pastikan Total Pendapatan pada Rekap per Produk merupakan subtotal sebelum pajak.

Contoh hasil salah satu pengujian:

| No. | Kode Produk | Nama Produk | Total Terjual | Total Pendapatan |
|---:|---|---|---:|---:|
| 1 | PRD001 | Kopi Susu | 23 | 345000 |
| 2 | PRD004 | Roti Cokelat | 12 | 96000 |
| 3 | PRD002 | Americano | 10 | 120000 |
| 4 | PRD012 | Mi Instan | 10 | 35000 |
| 5 | KASIR-FOTO-01 | Avocado Toast Sajiwa | 7 | 245000 |
| 6 | PRD005 | Pulpen | 3 | 9000 |
| 7 | PRD009 | Keyboard USB | 1 | 85000 |
| | | **Total** | **66** | **935000** |

### 7.9 Backup Database

1. Buka menu **Backup Database**.
2. Klik **Buat Backup Database Baru**.
3. **Hasil yang diharapkan:** muncul pesan **"Backup berhasil dibuat."**
4. File `smartpos_backup_<waktu>.db` muncul pada daftar dan dapat diunduh melalui tombol **Unduh File**.

### 7.10 Notifikasi Stok dan Aktivitas

1. Lakukan transaksi melalui Kasir atau ubah stok produk melalui menu Produk hingga stok tersisa `<= 5` atau `0`.
2. Periksa badge jumlah notifikasi belum dibaca pada ikon lonceng di navbar.
3. Buka dropdown notifikasi dan halaman `/notifikasi`.
4. Periksa filter Stok dan Aktivitas.
5. Lakukan restock hingga stok `> 5`. Pastikan peringatan stok aktif dibersihkan dan aktivitas Restock Produk tercatat.
6. Uji aktivitas lain seperti tambah/edit/hapus produk, tambah/edit/hapus kategori, ekspor Excel, serta pembuatan dan pengunduhan backup. Pastikan aktivitas tercatat di Pusat Notifikasi.

### 7.11 Integritas Data

1. Pada menu Produk, coba hapus produk yang sudah memiliki riwayat transaksi, misalnya Kopi Susu.
2. **Hasil yang diharapkan:** penghapusan ditolak dan aplikasi menampilkan pesan bahwa produk tidak dapat dihapus karena memiliki riwayat transaksi.

## 8. Screenshot Aplikasi

Letakkan gambar dokumentasi pada folder `docs/screenshots/` dengan nama berkas sesuai daftar berikut. Jika nama berkas berbeda, sesuaikan tautan gambar di README ini.

### Dashboard

<img width="1396" height="2359" alt="Screenshot_2026-12-01_13-20-41" src="https://github.com/user-attachments/assets/374f2e9e-677e-4cad-8e5a-6b7b9a40ff35" />

*Dashboard: statistik, stok rendah, lima transaksi terakhir, grafik pendapatan, dan Lima Produk Terlaris.*

### Kasir

*Halaman Kasir: filter kategori, kartu produk berlabel pajak, dan panel Order Detail.*

<img width="1396" height="2911" alt="Screenshot_2026-12-01_13-09-07" src="https://github.com/user-attachments/assets/61d368b0-efa7-4bcf-a2e9-9fdf6bec063e" />

*Halaman Kasir: filter kategori, kartu produk berlabel pajak, dan panel Order Detail.*

### Struk Transaksi

<img width="1396" height="1042" alt="Screenshot_2026-12-01_13-11-21" src="https://github.com/user-attachments/assets/34447aed-525c-491b-878e-af6eeafe2cd0" />

*Struk Cash / Dine In.*

<img width="1396" height="1117" alt="Screenshot_2026-12-01_13-12-28" src="https://github.com/user-attachments/assets/f95efe93-3b4b-4bc1-9ad8-2a36ad959140" />

*Struk QRIS / Take Away dengan rincian pajak.*

### Produk dan Kategori

<img width="1396" height="1886" alt="Screenshot_2026-12-01_13-13-10" src="https://github.com/user-attachments/assets/2d6c76f8-7d4f-4d80-9e5d-0701579cfad5" />

*Daftar produk dengan pencarian, filter, pengurutan, dan foto produk.*

<img width="1396" height="725" alt="Screenshot_2026-12-01_13-13-46" src="https://github.com/user-attachments/assets/1c6e855a-c5b7-4313-a122-ed46f6c80012" />

*Form tambah/edit produk dengan fitur upload foto.*

### Riwayat Transaksi dan Backup

<img width="1396" height="2315" alt="Screenshot_2026-12-01_13-14-33" src="https://github.com/user-attachments/assets/406c08b3-1396-49d6-8be6-cf10be8acc75" />

*Riwayat transaksi dengan informasi tipe pesanan, metode pembayaran, pajak, dan tombol Export Excel.*

<img width="1413" height="615" alt="Screenshot_2026-12-01_13-15-04" src="https://github.com/user-attachments/assets/d1587a9d-8d52-47b2-91fc-0a517fe22671" />
*Halaman Backup Database.*

## 9. Kendala dan Solusi

| No. | Kendala | Solusi |
|---:|---|---|
| 1 | Laporan historis dapat berubah ketika nama atau harga produk master diedit. | Nama produk dan harga saat transaksi disimpan sebagai snapshot pada `detail_transaksi`. Produk yang memiliki riwayat transaksi tidak dapat dihapus (`ON DELETE RESTRICT`). |
| 2 | Stok berisiko menjadi negatif jika dua transaksi berjalan bersamaan. | Checkout menggunakan `BEGIN IMMEDIATE` dan `UPDATE ... WHERE stok >= ?`. Jika pembaruan stok gagal, seluruh transaksi di-*rollback*. |
| 3 | File foto dapat tertinggal di disk ketika penyimpanan database gagal. | File baru dihapus jika query gagal; file lama baru dihapus setelah `commit()` berhasil. Penghapusan menggunakan `os.path.basename` untuk membantu menjaga keamanan path. |
| 4 | Upload gambar melebihi 2 MB menghasilkan HTTP 413. | `MAX_CONTENT_LENGTH` dibatasi 2 MB dan error handler 413 menampilkan pesan berbahasa Indonesia. |
| 5 | Nama file upload berisiko berbahaya atau bentrok. | Ekstensi divalidasi menggunakan whitelist dan file disimpan dengan nama acak UUID. |
| 6 | Database lama belum memiliki kolom baru. | Migrasi otomatis memeriksa kolom dengan `PRAGMA table_info` lalu menambahkan kolom yang belum tersedia. Migrasi bersifat idempoten. |
| 7 | Perhitungan pajak di browser dapat berbeda dari data yang tersimpan. | Browser hanya mengirim pasangan ID dan kuantitas. Server mengambil harga dan kategori dari database lalu menghitung ulang pajak. |
| 8 | Jumlah pembayaran QRIS berisiko salah ketik. | Untuk QRIS, jumlah bayar diisi otomatis dari total tagihan dan kolom dikunci. Server tetap memvalidasi pembayaran. |
| 9 | Hasil ekspor Excel harus sesuai dengan filter Riwayat Transaksi. | Filter dipusatkan pada fungsi yang sama untuk halaman riwayat dan ekspor. Rekap menggunakan placeholder dinamis. |
| 10 | Folder `.venv` dari komputer pembuat tidak cocok ketika proyek dipindahkan. | Virtual environment dibuat ulang pada komputer masing-masing. Folder `.venv/` sebaiknya diabaikan oleh Git. |

## 10. Pembagian Tugas Anggota Kelompok

Isi nama anggota sesuai kontribusi masing-masing. Pembagian berikut dikelompokkan berdasarkan area pekerjaan pada kode.

| Anggota | Area Tanggung Jawab | Berkas Utama |
|---|---|---|
| [Nama anggota 1] | Dashboard Lima Produk Terlaris, query agregasi, dan empty state | `app.py` (route dashboard), `templates/dashboard.html` |
| [Nama anggota 2] | Export Excel, worksheet Rekap per Produk, filter transaksi, dan backup | `app.py` (`make_excel`, `export_excel`, `backup_*`), `templates/transaksi.html`, `templates/backup.html` |
| [Nama anggota 3] | Upload foto produk, validasi file, dan migrasi kolom `gambar` | `app.py` (route produk), `templates/produk*.html`, `init_db.py` |
| [Nama anggota 4] | Kasir: pajak 10%, metode pembayaran, tipe pesanan, filter kategori, dan struk | `app.py` (checkout), `static/js/script.js`, `templates/kasir.html`, `templates/transaksi_detail.html` |
| Seluruh anggota | Desain antarmuka Sajiwa, pengujian, dokumentasi, dan integrasi fitur | `static/css/style.css`, `templates/base.html`, `README.md`, `docs/` |

## 11. Catatan dan Keterbatasan

- Pembayaran QRIS masih berupa simulasi dan belum terhubung ke penyedia *payment gateway*.
- Aplikasi belum memiliki fitur login dan pengaturan hak akses pengguna.
- Konfigurasi `debug=True` pada `app.py` ditujukan untuk pengembangan lokal, bukan deployment produksi.
- Lima Produk Terlaris dan Rekap per Produk dikelompokkan berdasarkan nama produk snapshot. Jika nama produk diubah, penjualan sebelum dan sesudah perubahan nama dapat tampil sebagai dua baris berbeda.
- Total Pendapatan pada Rekap per Produk dihitung sebelum pajak. Karena itu nilainya dapat lebih kecil daripada total harga pada Ringkasan Transaksi yang sudah termasuk pajak.
- Sheet Ringkasan Transaksi belum memuat kolom pajak, metode pembayaran, dan tipe pesanan.

---

**SmartPOS — Sajiwa Edition**  
Proyek praktikum Flask dan SQLite.
