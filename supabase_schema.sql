-- Skrip PostgreSQL/Supabase untuk Aplikasi Pemesanan Makanan

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    nama VARCHAR(100) NOT NULL,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS pesanan (
    id_pesanan SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    nama_pemesan VARCHAR(100) NOT NULL,
    menu_makanan VARCHAR(150) NOT NULL,
    kategori VARCHAR(50) NOT NULL,
    jumlah INTEGER NOT NULL,
    harga_satuan NUMERIC(15,2) NOT NULL,
    total_harga NUMERIC(15,2) NOT NULL,
    metode_pembayaran VARCHAR(50) NOT NULL,
    status_pesanan VARCHAR(30) NOT NULL,
    alamat_pengiriman TEXT,
    catatan TEXT,
    tanggal_pesanan TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
