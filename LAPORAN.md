# Laporan Singkat Proyek — Aplikasi Pemesanan Makanan

## 1. Identitas Aplikasi
- **Nama Aplikasi:** Aplikasi Pemesanan Makanan
- **Subtema:** Pemesanan menu makanan dan minuman
- **Teknologi:** Python, Streamlit, MySQL (Laragon), Supabase PostgreSQL, `mysql-connector-python`, `psycopg2`, `pandas`

## 2. Tujuan Aplikasi
Aplikasi web ini digunakan untuk:
1. Login dan registrasi pengguna.
2. Membuat pesanan makanan beserta jumlah, metode pembayaran, alamat, dan catatan.
3. Melihat ringkasan pesanan pada dashboard.
4. Melihat riwayat pesanan beserta status, pencarian, dan filter kategori.

## 3. Struktur File
```text
|-- login.py
|-- menu.py
|-- requirements.txt
|-- database.sql
|-- supabase_schema.sql
|-- LAPORAN.md
```

## 4. Struktur Database
### Tabel `users`
Menyimpan akun pengguna untuk autentikasi.

### Tabel `pesanan`
Menyimpan data pesanan pengguna:
- `id_pesanan`, `user_id`, `nama_pemesan`
- `menu_makanan`, `kategori`, `jumlah`
- `harga_satuan`, `total_harga`
- `metode_pembayaran`, `status_pesanan`
- `alamat_pengiriman`, `catatan`, `tanggal_pesanan`

## 5. Cara Menjalankan
```bash
python -m streamlit run login.py
```

Pastikan MySQL Laragon aktif, atau atur variabel lingkungan `DATABASE_URL` untuk menggunakan Supabase PostgreSQL.
