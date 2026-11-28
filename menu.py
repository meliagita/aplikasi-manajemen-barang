import os
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import mysql.connector
from mysql.connector import Error as MySQLError
import pandas as pd
import psycopg2
from psycopg2 import Error as PostgresError
from psycopg2.extras import RealDictCursor
import streamlit as st

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "db_pemesanan_makanan")
DB_ERRORS = (MySQLError, PostgresError)


def get_database_url():
    env_url = os.getenv("DATABASE_URL")
    if env_url and env_url.strip():
        return env_url.strip()
    try:
        if "DATABASE_URL" in st.secrets:
            val = str(st.secrets["DATABASE_URL"]).strip()
            if val:
                return val
        if "supabase" in st.secrets and "db_url" in st.secrets["supabase"]:
            val = str(st.secrets["supabase"]["db_url"]).strip()
            if val:
                return val
    except Exception:
        pass
    return None


def is_postgres():
    return get_database_url() is not None


def get_connection(use_database=True):
    db_url = get_database_url()
    if db_url:
        parsed = urlparse(db_url)
        params = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True) if k.lower() != "pgbouncer"]
        if not any(k.lower() == "sslmode" for k, _ in params):
            params.append(("sslmode", "require"))
        return psycopg2.connect(urlunparse(parsed._replace(query=urlencode(params))))

    config = {"host": DB_HOST, "port": DB_PORT, "user": DB_USER, "password": DB_PASSWORD}
    if use_database:
        config["database"] = DB_NAME
    return mysql.connector.connect(**config)


def get_cursor(conn, dictionary=False):
    if is_postgres():
        return conn.cursor(cursor_factory=RealDictCursor) if dictionary else conn.cursor()
    return conn.cursor(dictionary=dictionary)


def init_database():
    if is_postgres():
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY, nama VARCHAR(100) NOT NULL,
                    username VARCHAR(50) NOT NULL UNIQUE,
                    password VARCHAR(255) NOT NULL,
                    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                )""")
            cur.execute("""
                CREATE TABLE IF NOT EXISTS pesanan (
                    id_pesanan SERIAL PRIMARY KEY,
                    user_id INTEGER NOT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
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
                )""")
            conn.commit()
        finally:
            conn.close()
        return

    conn = get_connection(use_database=False)
    try:
        cur = conn.cursor()
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cur.execute(f"USE `{DB_NAME}`")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY, nama VARCHAR(100) NOT NULL,
                username VARCHAR(50) NOT NULL UNIQUE, password VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")
        cur.execute("""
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
            )""")
        conn.commit()
    finally:
        conn.close()


def get_pesanan_by_user(user_id):
    conn = get_connection()
    try:
        cur = get_cursor(conn, dictionary=True)
        cur.execute("""
            SELECT id_pesanan, nama_pemesan, menu_makanan, kategori, jumlah,
                   harga_satuan, total_harga, metode_pembayaran, status_pesanan,
                   alamat_pengiriman, catatan, tanggal_pesanan
            FROM pesanan WHERE user_id = %s ORDER BY id_pesanan DESC
        """, (user_id,))
        rows = cur.fetchall()
        df = pd.DataFrame(rows)
        if not df.empty:
            df["harga_satuan"] = pd.to_numeric(df["harga_satuan"])
            df["total_harga"] = pd.to_numeric(df["total_harga"])
            df["jumlah"] = pd.to_numeric(df["jumlah"])
        return df
    finally:
        conn.close()


def insert_pesanan(user_id, nama_pemesan, menu_makanan, kategori, jumlah,
                   harga_satuan, metode_pembayaran, status_pesanan,
                   alamat_pengiriman, catatan):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO pesanan (
                user_id, nama_pemesan, menu_makanan, kategori, jumlah,
                harga_satuan, total_harga, metode_pembayaran, status_pesanan,
                alamat_pengiriman, catatan
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (user_id, nama_pemesan.strip(), menu_makanan.strip(), kategori,
              int(jumlah), float(harga_satuan), float(harga_satuan) * int(jumlah),
              metode_pembayaran, status_pesanan, alamat_pengiriman.strip(), catatan.strip()))
        conn.commit()
    finally:
        conn.close()


def _logout():
    for key in ("logged_in", "user_id", "nama", "username"):
        st.session_state[key] = False if key == "logged_in" else (None if key == "user_id" else "")
    st.rerun()


def _dashboard(user_id, nama):
    st.title("Aplikasi Pemesanan Makanan")
    st.subheader(f"Selamat datang, {nama}!")
    st.write(f"Kelola pesanan makanan Anda melalui database **{'Supabase (PostgreSQL)' if is_postgres() else 'MySQL (Laragon)' }**.")
    try:
        df = get_pesanan_by_user(user_id)
    except DB_ERRORS as exc:
        st.error(f"Gagal memuat pesanan: {exc}"); return

    total_pesanan = len(df)
    total_item = int(df["jumlah"].sum()) if not df.empty else 0
    total_bayar = float(df["total_harga"].sum()) if not df.empty else 0.0
    c1, c2, c3 = st.columns(3)
    c1.metric("Total pesanan", f"{total_pesanan:,}", border=True)
    c2.metric("Total item", f"{total_item:,}", border=True)
    c3.metric("Total pembayaran", f"Rp {total_bayar:,.0f}", border=True)

    with st.container(border=True):
        st.markdown("**Panduan penggunaan:**")
        st.markdown("- Buat pesanan baru melalui menu **Pesan Makanan**.\n- Pantau pesanan pada menu **Riwayat Pesanan**.\n- Gunakan Logout untuk mengakhiri sesi.")

    if not df.empty:
        st.subheader("Pesanan berdasarkan kategori")
        chart_df = df.groupby("kategori", as_index=False)["jumlah"].sum().rename(columns={"kategori":"Kategori", "jumlah":"Jumlah"})
        st.bar_chart(chart_df, x="Kategori", y="Jumlah")


def _render_pesan(user_id):
    st.header("Pesan Makanan")
    st.caption("Isi formulir untuk membuat pesanan baru.")
    menu_harga = {
        "Nasi Goreng Spesial": 25000,
        "Ayam Geprek": 22000,
        "Mie Goreng": 18000,
        "Sate Ayam": 28000,
        "Soto Ayam": 20000,
        "Es Teh": 7000,
        "Es Jeruk": 9000,
    }
    with st.form("form_pesanan", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            nama = st.text_input("Nama pemesan", max_chars=100)
            menu = st.selectbox("Menu makanan", list(menu_harga.keys()))
            kategori = st.selectbox("Kategori", ["Makanan Utama", "Makanan Ringan", "Minuman", "Paket Hemat"])
            jumlah = st.number_input("Jumlah", min_value=1, step=1, value=1)
        with c2:
            harga = st.number_input("Harga satuan (Rp)", min_value=0.0, value=float(menu_harga[menu]), step=1000.0)
            pembayaran = st.selectbox("Metode pembayaran", ["Tunai", "Transfer Bank", "E-Wallet", "Kartu Debit"])
            status = st.selectbox("Status pesanan", ["Diproses", "Diterima", "Sedang Dikirim", "Selesai"])
            alamat = st.text_area("Alamat pengiriman")
        catatan = st.text_area("Catatan (opsional)")
        submit = st.form_submit_button("Buat Pesanan", type="primary", width="stretch")

    if submit:
        if not nama.strip() or not alamat.strip():
            st.warning("Nama pemesan dan alamat pengiriman wajib diisi.")
            return
        try:
            insert_pesanan(user_id, nama, menu, kategori, jumlah, harga,
                          pembayaran, status, alamat, catatan)
            st.success(f"Pesanan '{menu}' berhasil dibuat. Total Rp {harga * jumlah:,.0f}.")
        except DB_ERRORS as exc:
            st.error(f"Gagal menyimpan pesanan: {exc}")


def _render_riwayat(user_id):
    st.header("Riwayat Pesanan")
    try:
        df = get_pesanan_by_user(user_id)
    except DB_ERRORS as exc:
        st.error(f"Gagal membaca pesanan: {exc}"); return
    if df.empty:
        st.info("Belum ada pesanan. Silakan buat pesanan melalui menu Pesan Makanan.")
        return

    c1, c2 = st.columns([2, 1])
    with c1:
        cari = st.text_input("Cari pesanan", placeholder="Ketik nama atau menu...")
    with c2:
        kategori = st.selectbox("Filter kategori", ["Semua"] + sorted(df["kategori"].unique().tolist()))
    filtered = df.copy()
    if cari.strip():
        filtered = filtered[
            filtered["nama_pemesan"].str.contains(cari, case=False, na=False)
            | filtered["menu_makanan"].str.contains(cari, case=False, na=False)
        ]
    if kategori != "Semua":
        filtered = filtered[filtered["kategori"] == kategori]
    st.write(f"Menampilkan **{len(filtered)}** dari **{len(df)}** pesanan.")
    st.dataframe(filtered, width="stretch", hide_index=True, column_config={
        "id_pesanan": st.column_config.NumberColumn("ID", format="%d"),
        "nama_pemesan": st.column_config.TextColumn("Nama Pemesan"),
        "menu_makanan": st.column_config.TextColumn("Menu"),
        "kategori": st.column_config.TextColumn("Kategori"),
        "jumlah": st.column_config.NumberColumn("Jumlah", format="%d"),
        "harga_satuan": st.column_config.NumberColumn("Harga", format="Rp %,.2f"),
        "total_harga": st.column_config.NumberColumn("Total", format="Rp %,.2f"),
        "metode_pembayaran": st.column_config.TextColumn("Pembayaran"),
        "status_pesanan": st.column_config.TextColumn("Status"),
        "alamat_pengiriman": st.column_config.TextColumn("Alamat"),
        "catatan": st.column_config.TextColumn("Catatan"),
        "tanggal_pesanan": st.column_config.DatetimeColumn("Tanggal", format="YYYY-MM-DD HH:mm"),
    })


def show_menu():
    user_id = st.session_state["user_id"]
    nama = st.session_state["nama"]
    username = st.session_state["username"]
    with st.sidebar:
        st.markdown("### :material/restaurant: Pemesanan Makanan")
        st.caption(f"Masuk sebagai **{nama}** (`@{username}`)")
        st.divider()
        pilihan = st.radio("Navigasi", ["Dashboard / Beranda", "Pesan Makanan", "Riwayat Pesanan"], label_visibility="collapsed")
        st.divider()
        if st.button("Logout", icon=":material/logout:", width="stretch"):
            _logout()

    if pilihan == "Dashboard / Beranda":
        _dashboard(user_id, nama)
    elif pilihan == "Pesan Makanan":
        _render_pesan(user_id)
    else:
        _render_riwayat(user_id)
