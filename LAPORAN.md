# Laporan Singkat Proyek UTS — Aplikasi Manajemen Barang

## 1. Identitas Aplikasi
- **Nama Aplikasi**: Aplikasi Manajemen Barang
- **Subtema**: Manajemen Inventaris dan Stok Barang
- **Teknologi**: Python, Streamlit, MySQL (Laragon), `mysql-connector-python`, `pandas`

## 2. Tujuan Aplikasi
Membangun aplikasi web interaktif berbasis Python dan Streamlit yang terintegrasi dengan database MySQL untuk:
1. Mengamankan akses aplikasi menggunakan sistem **Register** dan **Login** dengan penyimpanan password terenkripsi (hash PBKDF2-HMAC-SHA256).
2. Mengelola sesi pengguna menggunakan `st.session_state` sehingga menu utama hanya dapat diakses setelah login dan tersedia fitur **Logout**.
3. Memungkinkan pengguna menginput data barang baru (`INSERT INTO`) dan menampilkan data barang yang tersimpan secara persisten dari database MySQL (`SELECT`) sesuai akun yang sedang login.

## 3. Struktur File Program
```text
UTS_MELIA_GITA_PUTRI/
|-- login.py           # Program utama: Login, Register, manajemen session, pemanggil menu
|-- menu.py            # Modul menu utama: Dashboard, Tambah Data, Lihat Data, Logout, helper MySQL
|-- requirements.txt   # Daftar pustaka Python yang digunakan
|-- database.sql       # Skrip SQL pembuatan database dan tabel MySQL
|-- LAPORAN.md         # Dokumentasi singkat proyek dan rancangan database
```

## 4. Rancangan Database (`db_manajemen_barang`)

### a. Tabel `users`
Menyimpan data akun pengguna untuk autentikasi.

| Kolom | Tipe Data | Keterangan |
| :--- | :--- | :--- |
| `id` | `INT AUTO_INCREMENT` (PK) | Primary key unik untuk setiap pengguna |
| `nama` | `VARCHAR(100) NOT NULL` | Nama lengkap pengguna |
| `username` | `VARCHAR(50) NOT NULL UNIQUE` | Username unik untuk login |
| `password` | `VARCHAR(255) NOT NULL` | Password yang disimpan dalam bentuk hash (`salt$pbkdf2_sha256`) |
| `created_at` | `TIMESTAMP` | Waktu pembuatan akun |

### b. Tabel `barang`
Menyimpan data inventaris barang milik masing-masing pengguna.

| Kolom | Tipe Data | Keterangan |
| :--- | :--- | :--- |
| `id_barang` | `INT AUTO_INCREMENT` (PK) | Primary key unik untuk setiap data barang |
| `user_id` | `INT NOT NULL` (FK) | Foreign key yang merujuk ke `users(id)` untuk membatasi data per akun |
| `kode_barang` | `VARCHAR(30) NOT NULL` | Kode unik/referensi barang (contoh: `BRG-001`) |
| `nama_barang` | `VARCHAR(120) NOT NULL` | Nama barang |
| `kategori` | `VARCHAR(50) NOT NULL` | Kategori barang (`Elektronik`, `Alat Tulis`, `Furnitur`, `Perlengkapan`, `Lainnya`) |
| `jumlah` | `INT NOT NULL` | Jumlah stok barang |
| `satuan` | `VARCHAR(30) NOT NULL` | Satuan barang (`Unit`, `Pcs`, `Box`, `Lusin`, `Rim`, `Set`) |
| `harga_satuan` | `DECIMAL(15, 2) NOT NULL` | Harga per satuan barang dalam Rupiah |
| `kondisi` | `VARCHAR(30) NOT NULL` | Kondisi barang (`Baik`, `Rusak Ringan`, `Rusak Berat`) |
| `tanggal_masuk` | `DATE NOT NULL` | Tanggal barang dicatat/masuk |
| `keterangan` | `TEXT` | Catatan tambahan (opsional) |
| `created_at` | `TIMESTAMP` | Waktu pencatatan data |

### c. Hubungan Antartabel
Tabel `users` memiliki relasi **One-to-Many (1:N)** terhadap tabel `barang` melalui kolom `barang.user_id` yang mereferensikan `users.id` (`ON DELETE CASCADE`). Dengan relasi ini, setiap pengguna hanya dapat melihat dan menambahkan data barang miliknya sendiri.

## 5. Penjelasan Fitur Aplikasi
1. **Login & Register (`login.py`)**:
   - Halaman awal menampilkan dua tab: **Login** dan **Register**.
   - **Register** memvalidasi input, memeriksa keunikan `username`, melakukan hashing password dengan `hashlib.pbkdf2_hmac`, dan menyimpannya ke tabel `users` menggunakan query berparameter `%s`.
   - **Login** memverifikasi `username` dan `password` terhadap database. Jika berhasil, `st.session_state["logged_in"]` diubah menjadi `True`, halaman Login/Register disembunyikan, dan `show_menu()` dari `menu.py` dipanggil.
2. **Dashboard / Beranda (`menu.py`)**:
   - Menampilkan judul aplikasi, sapaan personal kepada pengguna yang login, ringkasan metrik (total jenis barang, total unit stok, total nilai inventaris), panduan singkat, serta grafik batang distribusi stok per kategori.
3. **Tambah / Input Data & Simpan Data (`menu.py`)**:
   - Menggunakan komponen input Streamlit (`st.text_input`, `st.selectbox`, `st.number_input`, `st.date_input`, `st.text_area`) di dalam `st.form`.
   - Saat tombol **Simpan Data** ditekan, data disimpan ke tabel `barang` menggunakan perintah `INSERT INTO` dengan parameter `%s`.
4. **Lihat Data (`menu.py`)**:
   - Mengambil data barang milik pengguna dari tabel `barang` menggunakan perintah `SELECT ... WHERE user_id = %s`, menampilkannya dalam `st.dataframe` berbasis `pandas.DataFrame`, serta menyediakan fitur pencarian kata kunci dan filter kategori.
5. **Logout (`menu.py`)**:
   - Menghapus status sesi pada `st.session_state` dan menjalankan `st.rerun()` untuk kembali ke halaman Login.

## 6. Cara Menjalankan Aplikasi
Pastikan layanan **MySQL** di **Laragon** sudah aktif, lalu jalankan perintah berikut di terminal:
```bash
C:\laragon\bin\python\python-3.10\python.exe -m streamlit run login.py
```
