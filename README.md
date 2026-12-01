# SmartPOS — Sajiwa Edition

SmartPOS adalah aplikasi Point of Sale modern berbahasa Indonesia untuk praktikum Flask dan SQLite. Fokus utamanya adalah CRUD, parameterized query, JOIN, transaksi database, ekspor Excel, backup database, dan pelaporan analitik penjualan.

## Pembelajaran dan Teknologi

- **Backend**: Python 3, Flask, Jinja2, SQLite via library bawaan `sqlite3`.
- **Database**: SQLite tanpa ORM atau SQLAlchemy. Menggunakan direct parameterized query (`?`) dan transaksi ACID (`BEGIN IMMEDIATE`, `commit()`, `rollback()`).
- **Frontend**: Bootstrap 5, Bootstrap Icons, Font Inter, dan CSS kustom bertema modern "Sajiwa" (latar gradasi hijau gelap, panel putih rounded 32px, navbar horizontal pill, kartu produk modern, dan sticky order detail).
- **Laporan & Backup**: OpenPyXL untuk ekspor spreadsheet Excel dan `sqlite3.Connection.backup()` untuk backup fisik konsisten.
- **Upload Berkas**: Modul bawaan Python (`uuid`, `os`, `pathlib`) untuk upload foto produk aman ke `static/uploads/`.

## Fitur Unggulan

### 1. Lima Produk Terlaris di Dashboard
Menampilkan kartu peringkat 1 s.d. 5 produk dengan akumulasi kuantitas penjualan terbanyak pada halaman utama (Dashboard).
- **Sumber Data Akurat**: Menggunakan snapshot `nama_produk` yang tersimpan langsung pada tabel `detail_transaksi` (bukan dari JOIN nama produk terkini). Hal ini menjaga konsistensi dan akurasi historis laporan penjualan sekalipun produk master di kemudian hari diubah namanya atau dihapus.
- **Statistik Lengkap**: Menyajikan nomor peringkat (#1 s.d. #5), nama produk, kuantitas terjual, dan total omzet pendapatan (terformat mata uang Rupiah).
- **Empty State**: Menampilkan pesan *"Belum ada data penjualan."* jika transaksi kasir belum dilakukan.

### 2. Worksheet Rekap Penjualan per Produk pada Export Excel
Pada file laporan penjualan Excel (`.xlsx`), terdapat worksheet baru bernama **"Rekap per Produk"** di samping sheet "Ringkasan Transaksi" dan "Detail Penjualan" yang sudah ada.
- **Konsistensi Filter**: Rekap otomatis menyaring data sesuai filter aktif pada halaman riwayat transaksi (pencarian kode transaksi, tanggal mulai, dan tanggal sampai).
- **Format Kolom Angka**: Kolom *Total Terjual* dan *Total Pendapatan* diformat sebagai tipe numerik (angka murni dengan number format Excel ribuan `"Rp"#,##0`), bukan string teks, sehingga siap untuk kalkulasi formula.
- **Baris Total & Desain Rapi**: Dilengkapi baris kalkulasi total di baris paling bawah, *header* tebal berwarna navy, *freeze panes*, dan lebar kolom yang otomatis presisi.
- **Empty State**: Jika tidak ada data yang memenuhi kriteria filter, sheet tetap dibuat dengan header dan satu baris *"Tidak ada data"*.

### 3. Pengelolaan Media & Foto Produk
- Foto produk disimpan dengan UUID acak di `static/uploads/` dengan batas ukuran 2 MB (format PNG, JPG, JPEG, WEBP).
- Penanganan error ukuran berlebih (HTTP 413) menghasilkan pesan flash berbahasa Indonesia.
- Transaksi database atomik: file lama hanya dihapus setelah commit database berhasil; jika query database gagal, file baru yang terlanjur terunggah otomatis di-rollback (dihapus).

## Perubahan Skema Database

Penambahan kolom `gambar` (tipe `TEXT`, nullable) pada tabel `produk`:

```sql
ALTER TABLE produk ADD COLUMN gambar TEXT;
```

Struktur tabel produk lengkap pada `schema.sql`:

```sql
CREATE TABLE IF NOT EXISTS produk (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kode_produk TEXT NOT NULL UNIQUE,
    nama_produk TEXT NOT NULL,
    kategori_id INTEGER NOT NULL,
    harga INTEGER NOT NULL CHECK (harga >= 0),
    stok INTEGER NOT NULL CHECK (stok >= 0),
    gambar TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (kategori_id) REFERENCES kategori(id) ON DELETE RESTRICT ON UPDATE CASCADE
);
```

Skrip `init_db.py` dilengkapi deteksi otomatis menggunakan `PRAGMA table_info(produk)` sehingga aman dijalankan berulang kali tanpa memicu duplikasi data atau error skema.

## Query SQL Penting & Penjelasan

### 1. Lima Produk Terlaris (Dashboard)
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

### 2. Rekap Penjualan per Produk (Export Excel dengan Parameterized Query)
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

### 3. Transaksi Checkout Atomik (ACID)
```sql
BEGIN IMMEDIATE;
INSERT INTO transaksi (kode_transaksi, tanggal_transaksi, total_harga, jumlah_bayar, kembalian) VALUES (?, ?, ?, ?, ?);
INSERT INTO detail_transaksi (transaksi_id, produk_id, nama_produk, harga_satuan, jumlah, subtotal) VALUES (?, ?, ?, ?, ?, ?);
UPDATE produk SET stok = stok - ? WHERE id = ? AND stok >= ?;
COMMIT; -- atau ROLLBACK jika validasi stok gagal
```

## Panduan Pengujian

1. **Uji Lima Produk Terlaris**:
   - Lakukan transaksi di halaman Kasir dengan kombinasi produk dan kuantitas berbeda (misal 5 Kopi Susu, 3 Roti Cokelat, 1 Air Mineral).
   - Buka Dashboard dan amati tabel *Lima Produk Terlaris*: verifikasi bahwa peringkat urutan dan total kuantitas terjual cocok dengan data manual.
2. **Uji Empty State Dashboard**:
   - Jika belum ada transaksi sama sekali, Dashboard akan menampilkan keterangan *"Belum ada data penjualan."*.
3. **Uji Export Excel & Worksheet Rekap**:
   - Buka menu *Riwayat Transaksi* -> klik *Export Excel*.
   - Buka file spreadsheet `.xlsx` yang diunduh.
   - Pastikan terdapat 3 sheet: "Ringkasan Transaksi", "Detail Penjualan", dan **"Rekap per Produk"**.
   - Cek sheet "Rekap per Produk": verifikasi total terjual dan total pendapatan di baris Total cocok dengan akumulasi di sheet Ringkasan Transaksi.
4. **Uji Filter Tanggal pada Export Excel**:
   - Terapkan filter tanggal tertentu pada Riwayat Transaksi, lalu klik *Export Excel*.
   - Pastikan sheet "Rekap per Produk" hanya merekap transaksi pada rentang tanggal yang dipilih.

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
