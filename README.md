# SmartPOS — Sajiwa Edition

SmartPOS adalah aplikasi Point of Sale modern berbahasa Indonesia untuk praktikum Flask dan SQLite. Fokus utamanya adalah CRUD, parameterized query, JOIN, transaksi database atomik (ACID), pusat notifikasi stok & aktivitas, analitik pendapatan berdasarkan tanggal, ekspor Excel, dan backup database.

## Pembelajaran dan Teknologi

- **Backend**: Python 3, Flask, Jinja2, SQLite via library bawaan `sqlite3` (`app.py`, `database.py`, `notifications.py`, `init_db.py`).
- **Database**: SQLite tanpa ORM atau SQLAlchemy. Menggunakan direct parameterized query (`?`) dan transaksi ACID (`BEGIN IMMEDIATE`, `commit()`, `rollback()`).
- **Frontend**: Bootstrap 5, Bootstrap Icons, Font Inter, CSS kustom bertema modern "Sajiwa" (`static/css/style.css`), dan JavaScript vanilla (`static/js/script.js`) termasuk grafik SVG interaktif tanpa dependensi library chart eksternal.
- **Laporan & Backup**: OpenPyXL untuk ekspor spreadsheet Excel dan `sqlite3.Connection.backup()` untuk backup fisik konsisten.
- **Upload Berkas**: Modul bawaan Python (`uuid`, `os`, `pathlib`) untuk upload foto produk aman ke `static/uploads/`.

## Fitur Unggulan

### 1. Grafik & Ringkasan Pendapatan Berdasarkan Tanggal
Menampilkan analisis tren pendapatan harian secara visual dan ringkasan angka pada halaman **Dashboard** (`/`) maupun ringkasan terfilter di **Riwayat Transaksi** (`/transaksi`).
- **Preset Periode & Rentang Kustom**: Mendukung pilihan cepat `7 Hari` (`7d`), `14 Hari` (`14d`, default), `30 Hari` (`30d`), `Semua` (`all`), serta filter tanggal kustom (`Dari Tanggal` – `Sampai Tanggal`).
- **Grafik SVG Interaktif**: Mendukung pergantian tampilan **Batang** dan **Tren Garis**, lengkap dengan tooltip detail harian (pendapatan, jumlah transaksi, rincian Cash vs QRIS) serta navigasi klik langsung ke transaksi pada tanggal tersebut.
- **Ringkasan KPI & Tabel Harian**: Menyajikan Total Pendapatan Periode, rincian Cash & QRIS, Jumlah Transaksi & Hari Aktif, Rata-rata per Hari Aktif & per Struk, Pendapatan Tertinggi, serta tabel ringkasan per tanggal (Transaksi, Cash, QRIS, Pajak 10%, Total Pendapatan, Porsi %).
- **Pembaruan Dinamis**: Tersedia endpoint JSON `GET /api/pendapatan` sehingga pergantian periode dan rentang tanggal berjalan mulus tanpa reload penuh, dengan fallback query parameter HTML standar.
- **Ringkasan di Riwayat Transaksi**: Halaman `/transaksi` juga menampilkan ringkasan transaksi terfilter (jumlah transaksi, total pajak, rata-rata per struk, total pendapatan) beserta tautan langsung ke grafik Dashboard.

### 2. Pusat Notifikasi & Peringatan Stok Menipis
Mengaktifkan ikon lonceng notifikasi di navbar pada seluruh halaman (`templates/base.html`) serta halaman khusus **Pusat Notifikasi** (`/notifikasi`).
- **Deteksi Otomatis Stok Menipis & Habis**: Menyelaraskan status produk dengan batas `LOW_STOCK_THRESHOLD = 5` (`stok <= 5` sebagai *Stok Produk Menipis* dan `stok <= 0` sebagai *Stok Produk Habis*). Jika stok kembali berkurang atau habis, notifikasi muncul ulang sebagai belum dibaca; jika di-restock hingga `> 5`, peringatan stok aktif otomatis dibersihkan.
- **Notifikasi Aktivitas Penting**: Mencatat aktivitas operasional secara otomatis ke tabel `notifikasi`:
  - **Kasir / Checkout**: transaksi berhasil, peringatan stok menipis/habis setelah checkout, dan gagal checkout akibat kendala stok.
  - **Produk**: penambahan produk baru, restock, pengurangan stok, pembaruan data, penghapusan produk, serta penolakan upload gambar melebihi 2 MB (HTTP 413).
  - **Kategori**: penambahan, perubahan, dan penghapusan kategori.
  - **Laporan & Backup**: ekspor laporan Excel, pembuatan backup database, pengunduhan file backup, serta pengingat otomatis jika belum ada backup database baru dalam `7` hari (`BACKUP_REMINDER_DAYS = 7`).
- **Kontrol Interaktif & API**: Mendukung filter dropdown (`Semua`, `Stok`, `Aktivitas`), tandai dibaca per item atau sekaligus, toast peringatan real-time, pembersihan notifikasi yang sudah dibaca, serta endpoint JSON (`/api/notifikasi`, `/api/notifikasi/<id>/baca`, `/api/notifikasi/baca-semua`, `/api/notifikasi/<id>/hapus`).

### 3. Kasir POS Modern (Pajak 10%, Cash/QRIS, Dine In/Take Away)
- Filter menu berdasarkan kategori di halaman Kasir (`/kasir`) serta validasi batas stok saat menambahkan produk ke keranjang.
- Perhitungan **Pajak 10%** otomatis khusus untuk produk berkategori *Makanan* dan *Minuman*.
- Dukungan pilihan **Tipe Pesanan** (*Dine In* / *Take Away*) dan **Metode Pembayaran** (*Cash* / *QRIS* otomatis menyesuaikan total tagihan), lengkap dengan tampilan struk cetak di `/transaksi/<id>`.

### 4. Lima Produk Terlaris di Dashboard
Menampilkan kartu peringkat 1 s.d. 5 produk dengan akumulasi kuantitas penjualan terbanyak pada halaman utama (Dashboard).
- **Sumber Data Akurat**: Menggunakan snapshot `nama_produk` yang tersimpan langsung pada tabel `detail_transaksi` (bukan dari JOIN nama produk terkini). Hal ini menjaga konsistensi dan akurasi historis laporan penjualan sekalipun produk master di kemudian hari diubah namanya atau dihapus.
- **Statistik Lengkap**: Menyajikan nomor peringkat (#1 s.d. #5), nama produk, kuantitas terjual, dan total omzet pendapatan (terformat mata uang Rupiah).
- **Empty State**: Menampilkan pesan *"Belum ada data penjualan."* jika transaksi kasir belum dilakukan.

### 5. Worksheet Rekap Penjualan per Produk pada Export Excel
Pada file laporan penjualan Excel (`.xlsx`), terdapat worksheet **"Rekap per Produk"** di samping sheet **"Ringkasan Transaksi"** dan **"Detail Penjualan"**.
- **Konsistensi Filter**: Rekap otomatis menyaring data sesuai filter aktif pada halaman riwayat transaksi (pencarian kode transaksi, tanggal mulai, dan tanggal sampai).
- **Format Kolom Angka**: Kolom *Total Terjual* dan *Total Pendapatan* diformat sebagai tipe numerik (angka murni dengan number format Excel ribuan `"Rp"#,##0`), bukan string teks, sehingga siap untuk kalkulasi formula.
- **Baris Total & Desain Rapi**: Dilengkapi baris kalkulasi total di baris paling bawah, *header* tebal berwarna navy, *freeze panes*, dan lebar kolom yang otomatis presisi.
- **Empty State**: Jika tidak ada data yang memenuhi kriteria filter, sheet tetap dibuat dengan header dan satu baris *"Tidak ada data"*.

### 6. Pengelolaan Media & Foto Produk
- Foto produk disimpan dengan UUID acak di `static/uploads/` dengan batas ukuran 2 MB (format PNG, JPG, JPEG, WEBP).
- Penanganan error ukuran berlebih (HTTP 413) menghasilkan pesan flash berbahasa Indonesia dan catatan notifikasi peringatan.
- Transaksi database atomik: file lama hanya dihapus setelah commit database berhasil; jika query database gagal, file baru yang terlanjur terunggah otomatis di-rollback (dihapus).

## Skema Database & Migrasi

Struktur tabel utama pada `schema.sql`:

- **`kategori`**: master kategori produk (`id`, `nama_kategori`).
- **`produk`**: master produk beserta stok dan foto (`gambar` nullable).
- **`transaksi`**: header transaksi (`kode_transaksi`, `tanggal_transaksi`, `metode_pembayaran`, `tipe_pesanan`, `subtotal`, `pajak`, `total_harga`, `jumlah_bayar`, `kembalian`).
- **`detail_transaksi`**: rincian item terjual dengan snapshot `nama_produk` dan `harga_satuan`.
- **`notifikasi`**: penyimpanan notifikasi stok dan aktivitas sistem:

```sql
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
);
```

Skrip `init_db.py` (dibantu `ensure_notifications_table()` di `database.py`) dilengkapi deteksi kolom otomatis menggunakan `PRAGMA table_info(...)` sehingga aman dijalankan berulang kali terhadap database lama tanpa memicu duplikasi data atau error skema.

## Struktur Berkas Utama

- `app.py`: aplikasi Flask utama, seluruh rute halaman, handler CRUD, checkout, ekspor Excel, backup, dan API JSON (`/api/notifikasi*`, `/api/pendapatan`).
- `database.py`: koneksi SQLite (`get_db_connection`) dan helper skema notifikasi (`ensure_notifications_table`).
- `notifications.py`: modul pencatatan aktivitas, sinkronisasi stok menipis/habis & pengingat backup, filter, dan manajemen status baca notifikasi.
- `init_db.py` & `schema.sql`: inisialisasi skema, migrasi kolom aman, dan data awal.
- `templates/`: template Jinja2 (`base.html`, `dashboard.html`, `kasir.html`, `produk.html`, `produk_form.html`, `kategori.html`, `transaksi.html`, `transaksi_detail.html`, `backup.html`, `notifikasi.html`).
- `static/`: stylesheet Sajiwa (`css/style.css`), skrip interaktif (`js/script.js`), dan folder upload gambar produk (`uploads/`).

## Query SQL Penting & Penjelasan

### 1. Ringkasan Pendapatan Berdasarkan Tanggal (Dashboard & API)
```sql
SELECT date(tanggal_transaksi) AS tanggal,
       COUNT(*) AS jumlah_transaksi,
       COALESCE(SUM(CASE WHEN subtotal > 0 THEN subtotal ELSE total_harga END), 0) AS total_subtotal,
       COALESCE(SUM(pajak), 0) AS total_pajak,
       COALESCE(SUM(total_harga), 0) AS total_pendapatan,
       COALESCE(SUM(CASE WHEN metode_pembayaran = 'Cash' THEN total_harga ELSE 0 END), 0) AS total_cash,
       COALESCE(SUM(CASE WHEN metode_pembayaran = 'QRIS' THEN total_harga ELSE 0 END), 0) AS total_qris
FROM transaksi
WHERE date(tanggal_transaksi) >= ? AND date(tanggal_transaksi) <= ?
GROUP BY date(tanggal_transaksi)
ORDER BY tanggal ASC;
```
- **`date(tanggal_transaksi)` & `GROUP BY`**: Mengelompokkan seluruh transaksi ke dalam agregasi harian berdasarkan tanggal.
- **Conditional Aggregation (`SUM(CASE WHEN ...)`):** Menghitung total pendapatan per metode pembayaran (*Cash* dan *QRIS*) dalam satu query efisien.

### 2. Lima Produk Terlaris (Dashboard)
```sql
SELECT d.nama_produk,
       SUM(d.jumlah) AS total_terjual,
       SUM(d.subtotal) AS total_pendapatan
FROM detail_transaksi d
GROUP BY d.nama_produk
ORDER BY total_terjual DESC, total_pendapatan DESC
LIMIT 5;
```
- **`SUM(d.jumlah)` & `SUM(d.subtotal)`**: Fungsi agregasi untuk menjumlahkan seluruh kuantitas unit yang terbeli dan total nilai rupiah subtotal penjualan masing-masing produk.
- **`GROUP BY d.nama_produk`**: Mengelompokkan baris-baris item transaksi berdasarkan nama produk snapshot.
- **`ORDER BY total_terjual DESC, total_pendapatan DESC`**: Mengurutkan kelompok produk mulai dari yang paling banyak terjual (*descending*). Jika ada jumlah terjual yang sama, diurutkan berdasarkan pendapatan terbesar.
- **`LIMIT 5`**: Membatasi output hasil query hanya mengambil 5 produk teratas.

### 3. Rekap Penjualan per Produk (Export Excel dengan Parameterized Query)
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
- **`INNER JOIN transaksi t`**: Memastikan integritas relasi bahwa detail transaksi terhubung ke transaksi yang valid.
- **`WHERE t.id IN (?, ...)`**: Parameterized query untuk menyaring hanya transaksi yang lolos kriteria filter (kode transaksi dan rentang tanggal).
- **`LEFT JOIN produk p`**: Mengambil `kode_produk` jika produk master masih ada, atau `-` jika sudah terhapus (`COALESCE`).

### 4. Transaksi Checkout Atomik (ACID)
```sql
BEGIN IMMEDIATE;
INSERT INTO transaksi (kode_transaksi, tanggal_transaksi, metode_pembayaran, tipe_pesanan, subtotal, pajak, total_harga, jumlah_bayar, kembalian) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
INSERT INTO detail_transaksi (transaksi_id, produk_id, nama_produk, harga_satuan, jumlah, subtotal) VALUES (?, ?, ?, ?, ?, ?);
UPDATE produk SET stok = stok - ? WHERE id = ? AND stok >= ?;
-- Pencatatan notifikasi transaksi & sinkronisasi notifikasi stok dilakukan dalam transaksi yang sama
COMMIT; -- atau ROLLBACK jika validasi stok gagal
```

## Panduan Pengujian

1. **Uji Grafik & Ringkasan Pendapatan Berdasarkan Tanggal**:
   - Buka **Dashboard** (`/`) dan amati panel *Grafik & Ringkasan Pendapatan*.
   - Uji perpindahan preset periode (`7 Hari`, `14 Hari`, `30 Hari`, `Semua`), filter rentang tanggal kustom, serta pergantian mode grafik **Batang** dan **Tren**.
   - Arahkan kursor ke batang/titik grafik untuk melihat tooltip rincian, lalu klik tanggal aktif untuk memverifikasi navigasi ke daftar transaksi tanggal tersebut (`/transaksi?mulai=...&sampai=...`).
2. **Uji Notifikasi Stok Menipis & Aktivitas Sistem**:
   - Lakukan transaksi di **Kasir** atau ubah stok produk di menu **Produk** hingga tersisa `≤ 5` atau `0`.
   - Verifikasi munculnya badge angka belum dibaca pada ikon lonceng di navbar, isi dropdown tab `Stok` & `Aktivitas`, serta halaman `/notifikasi`.
   - Lakukan restock produk hingga `> 5` dan pastikan peringatan stok menipis terkait otomatis hilang serta muncul notifikasi *Restock Produk*.
   - Uji aktivitas lain (tambah/edit/hapus kategori, tambah/hapus produk, export Excel, buat & unduh backup) untuk memastikan seluruhnya tercatat di Pusat Notifikasi.
3. **Uji Lima Produk Terlaris & Empty State**:
   - Lakukan transaksi di halaman Kasir dengan kombinasi produk dan kuantitas berbeda.
   - Buka Dashboard dan amati tabel *Lima Produk Terlaris*: verifikasi bahwa peringkat urutan dan total kuantitas terjual cocok dengan data manual.
   - Jika belum ada transaksi sama sekali, Dashboard menampilkan *"Belum ada data penjualan."* dan grafik pendapatan menampilkan empty state periode kosong.
4. **Uji Export Excel & Worksheet Rekap**:
   - Buka menu *Riwayat Transaksi* -> terapkan filter tanggal atau kode jika perlu -> klik *Export Excel*.
   - Buka file `.xlsx` yang diunduh dan pastikan terdapat 3 sheet: "Ringkasan Transaksi", "Detail Penjualan", dan **"Rekap per Produk"** dengan data konsisten sesuai filter.

## Instalasi dan Menjalankan

Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python init_db.py
python app.py
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python init_db.py
python app.py
```

Buka `http://127.0.0.1:5000` di peramban web.
