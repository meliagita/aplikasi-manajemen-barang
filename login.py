import hashlib
import hmac
import os
import streamlit as st

from menu import DB_ERRORS, get_connection, get_cursor, init_database, show_menu

st.set_page_config(page_title="Aplikasi Pemesanan Makanan", page_icon=":material/restaurant:", layout="wide")


def hash_password(password):
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password, stored_hash):
    try:
        salt_hex, digest_hex = stored_hash.split("$", 1)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 100_000)
        return hmac.compare_digest(actual, bytes.fromhex(digest_hex))
    except (ValueError, AttributeError):
        return False


def init_session_state():
    defaults = {"logged_in": False, "user_id": None, "nama": "", "username": ""}
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def register_user(nama, username, password):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE username = %s", (username.strip(),))
        if cursor.fetchone() is not None:
            return False, "Username sudah terdaftar. Silakan gunakan username lain."
        cursor.execute("INSERT INTO users (nama, username, password) VALUES (%s,%s,%s)",
                       (nama.strip(), username.strip(), hash_password(password)))
        conn.commit()
        return True, "Registrasi berhasil! Silakan login menggunakan akun Anda."
    finally:
        conn.close()


def authenticate_user(username, password):
    conn = get_connection()
    try:
        cursor = get_cursor(conn, dictionary=True)
        cursor.execute("SELECT id, nama, username, password FROM users WHERE username = %s", (username.strip(),))
        user = cursor.fetchone()
        if user and verify_password(password, user["password"]):
            return dict(user)
        return None
    finally:
        conn.close()


def show_auth_page():
    _, center, _ = st.columns([1, 2, 1])
    with center:
        st.title("Aplikasi Pemesanan Makanan")
        st.caption("Login atau daftar untuk mulai membuat pesanan makanan.")
        tab_login, tab_register = st.tabs(["Login", "Register"])
        with tab_login:
            with st.form("form_login"):
                username = st.text_input("Username", placeholder="Masukkan username")
                password = st.text_input("Password", type="password", placeholder="Masukkan password")
                submit = st.form_submit_button("Login", type="primary", icon=":material/login:", width="stretch")
            if submit:
                if not username.strip() or not password:
                    st.warning("Username dan password wajib diisi.")
                else:
                    try:
                        user = authenticate_user(username, password)
                        if user:
                            st.session_state.update(logged_in=True, user_id=user["id"], nama=user["nama"], username=user["username"])
                            st.success(f"Login berhasil! Selamat datang, {user['nama']}.")
                            st.rerun()
                        else:
                            st.error("Login gagal. Username atau password salah.")
                    except DB_ERRORS as exc:
                        st.error(f"Terjadi kesalahan database: {exc}")
        with tab_register:
            with st.form("form_register"):
                nama = st.text_input("Nama lengkap", max_chars=100)
                username_reg = st.text_input("Username", max_chars=50)
                password_reg = st.text_input("Password", type="password")
                konfirmasi = st.text_input("Konfirmasi password", type="password")
                submit_reg = st.form_submit_button("Register", type="primary", icon=":material/person_add:", width="stretch")
            if submit_reg:
                if not nama.strip() or not username_reg.strip() or not password_reg:
                    st.warning("Semua kolom wajib diisi.")
                elif len(password_reg) < 6:
                    st.warning("Password minimal 6 karakter.")
                elif password_reg != konfirmasi:
                    st.error("Konfirmasi password tidak cocok.")
                else:
                    try:
                        ok, msg = register_user(nama, username_reg, password_reg)
                        st.success(msg) if ok else st.error(msg)
                    except DB_ERRORS as exc:
                        st.error(f"Terjadi kesalahan database: {exc}")


def main():
    init_session_state()
    try:
        init_database()
    except DB_ERRORS as exc:
        st.error(f"Tidak dapat terhubung ke database ({exc}). Periksa DATABASE_URL atau MySQL Laragon.")
        st.stop()
    show_menu() if st.session_state["logged_in"] else show_auth_page()


if __name__ == "__main__":
    main()
