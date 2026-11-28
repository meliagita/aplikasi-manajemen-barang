import hashlib
import hmac
import os
import streamlit as st

from menu import DB_ERRORS, get_connection, get_cursor, init_database, show_menu

st.set_page_config(
    page_title="Aplikasi Manajemen Barang",
    page_icon=":material/inventory_2:",
    layout="wide",
)


def hash_password(password: str) -> str:
    """Menghasilkan hash password yang aman menggunakan PBKDF2-HMAC-SHA256 dengan salt acak."""
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Memverifikasi password input terhadap hash yang tersimpan di database."""
    try:
        salt_hex, digest_hex = stored_hash.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except ValueError:
        return False

    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return hmac.compare_digest(actual, expected)


def init_session_state() -> None:
    """Menginisialisasi variabel st.session_state untuk status login."""
    defaults = {
        "logged_in": False,
        "user_id": None,
        "nama": "",
        "username": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def register_user(nama: str, username: str, password: str) -> tuple[bool, str]:
    """Mendaftarkan akun pengguna baru ke tabel users di database."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM users WHERE username = %s",
            (username.strip(),),
        )
        if cursor.fetchone() is not None:
            return False, "Username sudah terdaftar. Silakan gunakan username lain."

        password_hash = hash_password(password)
        cursor.execute(
            "INSERT INTO users (nama, username, password) VALUES (%s, %s, %s)",
            (nama.strip(), username.strip(), password_hash),
        )
        conn.commit()
        return True, "Registrasi berhasil! Silakan login menggunakan akun Anda."
    finally:
        conn.close()


def authenticate_user(username: str, password: str) -> dict | None:
    """Memeriksa kredensial login pengguna terhadap tabel users di database."""
    conn = get_connection()
    try:
        cursor = get_cursor(conn, dictionary=True)
        cursor.execute(
            "SELECT id, nama, username, password FROM users WHERE username = %s",
            (username.strip(),),
        )
        user = cursor.fetchone()
        if user and verify_password(password, user["password"]):
            return dict(user)
        return None
    finally:
        conn.close()


def show_auth_page() -> None:
    """Menampilkan halaman awal Login dan Register."""
    _, center_col, _ = st.columns([1, 2, 1])

    with center_col:
        st.title("Aplikasi Manajemen Barang")
        st.caption("Silakan login atau daftar akun baru untuk mengelola inventaris barang.")

        tab_login, tab_register = st.tabs(["Login", "Register"])

        with tab_login:
            with st.form("form_login"):
                username_login = st.text_input(
                    "Username",
                    placeholder="Masukkan username Anda",
                )
                password_login = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Masukkan password Anda",
                )
                submit_login = st.form_submit_button(
                    "Login",
                    type="primary",
                    icon=":material/login:",
                    width="stretch",
                )

            if submit_login:
                if not username_login.strip() or not password_login:
                    st.warning("Username dan password wajib diisi.")
                else:
                    try:
                        user = authenticate_user(username_login, password_login)
                        if user:
                            st.session_state["logged_in"] = True
                            st.session_state["user_id"] = user["id"]
                            st.session_state["nama"] = user["nama"]
                            st.session_state["username"] = user["username"]
                            st.success(f"Login berhasil! Selamat datang, {user['nama']}.")
                            st.rerun()
                        else:
                            st.error("Login gagal. Username atau password salah.")
                    except DB_ERRORS as exc:
                        st.error(f"Terjadi kesalahan koneksi database: {exc}")

        with tab_register:
            with st.form("form_register"):
                nama_reg = st.text_input(
                    "Nama lengkap",
                    placeholder="Contoh: Melia Gita Putri",
                    max_chars=100,
                )
                username_reg = st.text_input(
                    "Username",
                    placeholder="Contoh: melia123",
                    max_chars=50,
                )
                password_reg = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Minimal 6 karakter",
                )
                konfirmasi_reg = st.text_input(
                    "Konfirmasi password",
                    type="password",
                    placeholder="Ulangi password",
                )
                submit_register = st.form_submit_button(
                    "Register",
                    type="primary",
                    icon=":material/person_add:",
                    width="stretch",
                )

            if submit_register:
                if not nama_reg.strip() or not username_reg.strip() or not password_reg:
                    st.warning("Semua kolom wajib diisi.")
                elif len(password_reg) < 6:
                    st.warning("Password minimal terdiri dari 6 karakter.")
                elif password_reg != konfirmasi_reg:
                    st.error("Konfirmasi password tidak cocok.")
                else:
                    try:
                        ok, msg = register_user(nama_reg, username_reg, password_reg)
                        if ok:
                            st.success(msg)
                        else:
                            st.error(msg)
                    except DB_ERRORS as exc:
                        st.error(f"Terjadi kesalahan koneksi database: {exc}")


def main() -> None:
    """Titik masuk utama aplikasi."""
    init_session_state()

    try:
        init_database()
    except DB_ERRORS as exc:
        st.error(
            f"Tidak dapat terhubung ke database ({exc}). "
            "Pastikan DATABASE_URL Supabase sudah benar atau layanan MySQL Laragon aktif."
        )
        st.stop()

    if st.session_state["logged_in"]:
        show_menu()
    else:
        show_auth_page()


if __name__ == "__main__":
    main()
