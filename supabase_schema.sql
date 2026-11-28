-- ============================================================================
-- Skrip SQL untuk Supabase (PostgreSQL)
-- Jalankan di Supabase Dashboard -> SQL Editor (opsional, karena aplikasi
-- juga otomatis membuat tabel saat pertama kali dijalankan).
-- ============================================================================

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    nama VARCHAR(100) NOT NULL,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS barang (
    id_barang SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kode_barang VARCHAR(30) NOT NULL,
    nama_barang VARCHAR(120) NOT NULL,
    kategori VARCHAR(50) NOT NULL,
    jumlah INTEGER NOT NULL DEFAULT 0,
    satuan VARCHAR(30) NOT NULL,
    harga_satuan NUMERIC(15, 2) NOT NULL DEFAULT 0.00,
    kondisi VARCHAR(30) NOT NULL,
    tanggal_masuk DATE NOT NULL,
    keterangan TEXT,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
