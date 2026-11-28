-- ============================================================================
-- Database: db_manajemen_barang
-- Aplikasi Web Manajemen Barang (Inventaris & Stok Barang)
-- ============================================================================

CREATE DATABASE IF NOT EXISTS db_manajemen_barang
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE db_manajemen_barang;

-- ----------------------------------------------------------------------------
-- Tabel 1: users
-- Menyimpan data akun pengguna untuk proses Register dan Login.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nama VARCHAR(100) NOT NULL,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ----------------------------------------------------------------------------
-- Tabel 2: barang
-- Menyimpan data barang milik masing-masing pengguna (berelasi dengan users.id).
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS barang (
    id_barang INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    kode_barang VARCHAR(30) NOT NULL,
    nama_barang VARCHAR(120) NOT NULL,
    kategori VARCHAR(50) NOT NULL,
    jumlah INT NOT NULL DEFAULT 0,
    satuan VARCHAR(30) NOT NULL,
    harga_satuan DECIMAL(15, 2) NOT NULL DEFAULT 0.00,
    kondisi VARCHAR(30) NOT NULL,
    tanggal_masuk DATE NOT NULL,
    keterangan TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_barang_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE
);
