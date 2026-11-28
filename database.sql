# Database: db_pemesanan_makanan
# Skrip MySQL untuk Aplikasi Pemesanan Makanan

CREATE DATABASE IF NOT EXISTS db_pemesanan_makanan
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE db_pemesanan_makanan;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nama VARCHAR(100) NOT NULL,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS pesanan (
    id_pesanan INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    nama_pemesan VARCHAR(100) NOT NULL,
    menu_makanan VARCHAR(150) NOT NULL,
    kategori VARCHAR(50) NOT NULL,
    jumlah INT NOT NULL,
    harga_satuan DECIMAL(15,2) NOT NULL,
    total_harga DECIMAL(15,2) NOT NULL,
    metode_pembayaran VARCHAR(50) NOT NULL,
    status_pesanan VARCHAR(30) NOT NULL,
    alamat_pengiriman TEXT,
    catatan TEXT,
    tanggal_pesanan TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_pesanan_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
