from datetime import date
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
DB_NAME = os.getenv("DB_NAME", "db_manajemen_barang")

DB_ERRORS = (MySQLError, PostgresError)


def get_database_url() -> str | None:
    """Mengambil connection string PostgreSQL/Supabase dari environment atau st.secrets."""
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


def is_postgres() -> bool:
    """Mengembalikan True jika aplikasi dikonfigurasi menggunakan PostgreSQL/Supabase."""
    return get_database_url() is not None


def get_connection(use_database: bool = True):
    """Membuat koneksi ke Supabase (PostgreSQL) jika DATABASE_URL tersedia, atau MySQL Laragon."""
    db_url = get_database_url()
    if db_url:
        parsed = urlparse(db_url)
        query_params = [
            (k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True)
            if k.lower() != "pgbouncer"
        ]
        if not any(k.lower() == "sslmode" for k, _ in query_params):
            query_params.append(("sslmode", "require"))
        clean_url = urlunparse(parsed._replace(query=urlencode(query_params)))
        return psycopg2.connect(clean_url)

    config = {
        "host": DB_HOST,
        "port": DB_PORT,
        "user": DB_USER,
        "password": DB_PASSWORD,
    }
    if use_database:
        config["database"] = DB_NAME
    return mysql.connector.connect(**config)


def get_cursor(conn, dictionary: bool = False):
    """Mengembalikan cursor yang sesuai untuk PostgreSQL atau MySQL."""
    if is_postgres():
        if dictionary:
            return conn.cursor(cursor_factory=RealDictCursor)
        return conn.cursor()
    return conn.cursor(dictionary=dictionary)


def init_database() -> None:
    """Memastikan tabel users dan barang tersedia di Supabase (PostgreSQL) atau MySQL."""
    if is_postgres():
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    nama VARCHAR(100) NOT NULL,
                    username VARCHAR(50) NOT NULL UNIQUE,
                    password VARCHAR(255) NOT NULL,
                    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            cursor.execute(
                """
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
                )
                """
            )
            conn.commit()
        finally:
            conn.close()
        return

    conn = get_connection(use_database=False)
    try:
        cursor = conn.cursor()
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        cursor.execute(f"USE `{DB_NAME}`")
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nama VARCHAR(100) NOT NULL,
                username VARCHAR(50) NOT NULL UNIQUE,
                password VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cursor.execute(
            """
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
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def get_barang_by_user(user_id: int) -> pd.DataFrame:
    """Mengambil seluruh data barang milik pengguna yang sedang login dari database."""
    conn = get_connection()
    try:
        cursor = get_cursor(conn, dictionary=True)
        query = """
            SELECT
                id_barang,
                kode_barang,
                nama_barang,
                kategori,
                jumlah,
                satuan,
                harga_satuan,
                kondisi,
                tanggal_masuk,
                keterangan
            FROM barang
            WHERE user_id = %s
            ORDER BY id_barang DESC
        """
        cursor.execute(query, (user_id,))
        rows = cursor.fetchall()
        df = pd.DataFrame(rows)
        if not df.empty:
            df["harga_satuan"] = pd.to_numeric(df["harga_satuan"], errors="coerce").fillna(0.0)
            df["jumlah"] = pd.to_numeric(df["jumlah"], errors="coerce").fillna(0).astype(int)
        return df
    finally:
        conn.close()


def insert_barang(
    user_id: int,
    kode_barang: str,
    nama_barang: str,
    kategori: str,
    jumlah: int,
    satuan: str,
    harga_satuan: float,
    kondisi: str,
    tanggal_masuk: date,
    keterangan: str,
) -> None:
    """Menyimpan satu data barang baru ke tabel barang di database."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        query = """
            INSERT INTO barang (
                user_id,
                kode_barang,
                nama_barang,
                kategori,
                jumlah,
                satuan,
                harga_satuan,
                kondisi,
                tanggal_masuk,
                keterangan
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(
            query,
            (
                user_id,
                kode_barang.strip(),
                nama_barang.strip(),
                kategori,
                int(jumlah),
                satuan,
                float(harga_satuan),
                kondisi,
                tanggal_masuk,
                keterangan.strip(),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def _logout() -> None:
    """Menghapus sesi login pengguna dan kembali ke halaman Login."""
    st.session_state["logged_in"] = False
    st.session_state["user_id"] = None
    st.session_state["nama"] = ""
    st.session_state["username"] = ""
    st.rerun()


def _render_dashboard(user_id: int, nama: str) -> None:
    """Menampilkan halaman Dashboard / Beranda."""
    db_label = "Supabase (PostgreSQL)" if is_postgres() else "MySQL (Laragon)"
    st.title("Aplikasi Manajemen Barang")
    st.subheader(f"Selamat datang, {nama}!")
    st.write(
        f"Aplikasi ini membantu Anda mencatat, menyimpan, dan memantau data "
        f"inventaris barang secara langsung menggunakan database **{db_label}**."
    )

    try:
        df = get_barang_by_user(user_id)
    except DB_ERRORS as exc:
        st.error(f"Gagal memuat ringkasan data dari database: {exc}")
        return

    total_jenis = len(df)
    total_stok = int(df["jumlah"].sum()) if not df.empty else 0
    total_nilai = float((df["jumlah"] * df["harga_satuan"]).sum()) if not df.empty else 0.0

    col1, col2, col3 = st.columns(3)
    col1.metric("Total jenis barang", f"{total_jenis:,}", border=True)
    col2.metric("Total unit stok", f"{total_stok:,}", border=True)
    col3.metric("Total nilai inventaris", f"Rp {total_nilai:,.0f}", border=True)

    with st.container(border=True):
        st.markdown("**Panduan singkat penggunaan menu:**")
        st.markdown(
            "- **Dashboard / Beranda**: Melihat ringkasan inventaris barang Anda.\n"
            "- **Tambah / Input Data**: Mengisi form barang baru dan menyimpannya ke database.\n"
            "- **Lihat Data**: Menampilkan seluruh daftar barang yang tersimpan di database.\n"
            "- **Logout**: Mengakhiri sesi dan kembali ke halaman Login."
        )

    if not df.empty:
        st.subheader("Distribusi stok per kategori")
        kategori_df = (
            df.groupby("kategori", as_index=False)["jumlah"]
            .sum()
            .rename(columns={"kategori": "Kategori", "jumlah": "Jumlah"})
        )
        st.bar_chart(
            kategori_df,
            x="Kategori",
            y="Jumlah",
            alt="Grafik batang jumlah stok barang berdasarkan kategori",
        )


def _render_tambah_data(user_id: int) -> None:
    """Menampilkan form Tambah / Input Data dan menyimpan ke database."""
    st.header("Tambah data barang")
    st.caption("Isi formulir berikut untuk menambahkan barang baru ke database.")

    with st.form("form_tambah_barang", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            kode_barang = st.text_input(
                "Kode barang",
                placeholder="Contoh: BRG-001",
                max_chars=30,
            )
            nama_barang = st.text_input(
                "Nama barang",
                placeholder="Contoh: Laptop ASUS VivoBook",
                max_chars=120,
            )
            kategori = st.selectbox(
                "Kategori",
                options=["Elektronik", "Alat Tulis", "Furnitur", "Perlengkapan", "Lainnya"],
            )
            jumlah = st.number_input(
                "Jumlah",
                min_value=1,
                step=1,
                value=1,
            )
        with col2:
            satuan = st.selectbox(
                "Satuan",
                options=["Unit", "Pcs", "Box", "Lusin", "Rim", "Set"],
            )
            harga_satuan = st.number_input(
                "Harga satuan (Rp)",
                min_value=0.0,
                step=1000.0,
                value=0.0,
                format="%.2f",
            )
            kondisi = st.selectbox(
                "Kondisi",
                options=["Baik", "Rusak Ringan", "Rusak Berat"],
            )
            tanggal_masuk = st.date_input(
                "Tanggal masuk",
                value=date.today(),
            )

        keterangan = st.text_area(
            "Keterangan (opsional)",
            placeholder="Catatan tambahan mengenai barang...",
        )

        simpan = st.form_submit_button(
            "Simpan Data",
            type="primary",
            icon=":material/save:",
            width="stretch",
        )

    if simpan:
        if not kode_barang.strip() or not nama_barang.strip():
            st.warning("Kode barang dan nama barang wajib diisi.")
            return

        try:
            insert_barang(
                user_id=user_id,
                kode_barang=kode_barang,
                nama_barang=nama_barang,
                kategori=kategori,
                jumlah=jumlah,
                satuan=satuan,
                harga_satuan=harga_satuan,
                kondisi=kondisi,
                tanggal_masuk=tanggal_masuk,
                keterangan=keterangan,
            )
            st.success(f"Data barang '{nama_barang.strip()}' berhasil disimpan ke database.")
        except DB_ERRORS as exc:
            st.error(f"Gagal menyimpan data ke database: {exc}")


def _render_lihat_data(user_id: int) -> None:
    """Mengambil dan menampilkan data barang dari database dalam bentuk tabel."""
    st.header("Lihat data barang")
    st.caption("Data berikut diambil langsung dari tabel `barang` pada database.")

    try:
        df = get_barang_by_user(user_id)
    except DB_ERRORS as exc:
        st.error(f"Gagal membaca data dari database: {exc}")
        return

    if df.empty:
        st.info("Belum ada data barang tersimpan. Silakan tambahkan melalui menu Tambah / Input Data.")
        return

    col_cari, col_kat = st.columns([2, 1])
    with col_cari:
        kata_kunci = st.text_input(
            "Cari kode atau nama barang",
            placeholder="Ketik kata kunci pencarian...",
        )
    with col_kat:
        daftar_kategori = ["Semua"] + sorted(df["kategori"].unique().tolist())
        pilih_kategori = st.selectbox("Filter kategori", options=daftar_kategori)

    filtered_df = df.copy()
    if kata_kunci.strip():
        mask = (
            filtered_df["kode_barang"].str.contains(kata_kunci.strip(), case=False, na=False)
            | filtered_df["nama_barang"].str.contains(kata_kunci.strip(), case=False, na=False)
        )
        filtered_df = filtered_df[mask]

    if pilih_kategori != "Semua":
        filtered_df = filtered_df[filtered_df["kategori"] == pilih_kategori]

    st.write(f"Menampilkan **{len(filtered_df)}** dari **{len(df)}** data barang.")

    st.dataframe(
        filtered_df,
        width="stretch",
        hide_index=True,
        alt="Tabel daftar barang milik pengguna dari database",
        column_config={
            "id_barang": st.column_config.NumberColumn("ID", format="%d"),
            "kode_barang": st.column_config.TextColumn("Kode Barang"),
            "nama_barang": st.column_config.TextColumn("Nama Barang"),
            "kategori": st.column_config.TextColumn("Kategori"),
            "jumlah": st.column_config.NumberColumn("Jumlah", format="%d"),
            "satuan": st.column_config.TextColumn("Satuan"),
            "harga_satuan": st.column_config.NumberColumn("Harga Satuan", format="Rp %,.2f"),
            "kondisi": st.column_config.TextColumn("Kondisi"),
            "tanggal_masuk": st.column_config.DateColumn("Tanggal Masuk", format="YYYY-MM-DD"),
            "keterangan": st.column_config.TextColumn("Keterangan"),
        },
    )


def show_menu() -> None:
    """Menampilkan menu utama aplikasi setelah pengguna berhasil login."""
    user_id = st.session_state["user_id"]
    nama = st.session_state["nama"]
    username = st.session_state["username"]

    with st.sidebar:
        st.markdown("### :material/inventory_2: Manajemen Barang")
        st.caption(f"Masuk sebagai **{nama}** (`@{username}`)")
        st.divider()

        pilihan_menu = st.radio(
            "Navigasi menu",
            options=[
                "Dashboard / Beranda",
                "Tambah / Input Data",
                "Lihat Data",
            ],
            label_visibility="collapsed",
        )

        st.divider()
        if st.button(
            "Logout",
            icon=":material/logout:",
            width="stretch",
        ):
            _logout()

    if pilihan_menu == "Dashboard / Beranda":
        _render_dashboard(user_id=user_id, nama=nama)
    elif pilihan_menu == "Tambah / Input Data":
        _render_tambah_data(user_id=user_id)
    elif pilihan_menu == "Lihat Data":
        _render_lihat_data(user_id=user_id)
