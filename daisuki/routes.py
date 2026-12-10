from datetime import date
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, jsonify
)
from werkzeug.security import generate_password_hash, check_password_hash
from psycopg.rows import dict_row
from database import get_db_connection


app = Flask(__name__)
app.secret_key = "daisuki-local-secret-key"


def password_cocok(tersimpan, input_password):
    """Mendukung password ter-hash maupun password lama (plain text)."""
    if tersimpan.startswith(("scrypt:", "pbkdf2:")):
        return check_password_hash(tersimpan, input_password)
    return tersimpan == input_password


def sudah_login():
    return "user_id" in session


def cek_akun(email, password):
    """Cek penghuni dulu, kalau tidak ada cek admin. Hasil: dict akun atau None."""
    with get_db_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT id, nama_lengkap, email, password
                FROM pengguna
                WHERE LOWER(email) = LOWER(%s)
                """,
                (email,)
            )
            user = cur.fetchone()
            if user and password_cocok(user["password"], password):
                user["peran"] = "penghuni"
                return user

            cur.execute(
                """
                SELECT id, username, password
                FROM admin
                WHERE LOWER(username) = LOWER(%s)
                """,
                (email,)
            )
            adm = cur.fetchone()
            if adm and password_cocok(adm["password"], password):
                return {
                    "id": adm["id"],
                    "nama_lengkap": adm["username"],
                    "email": adm["username"],
                    "peran": "admin",
                }
    return None


def simpan_sesi(akun):
    session.clear()
    session["user_id"] = akun["id"]
    session["nama_lengkap"] = akun["nama_lengkap"]
    session["email"] = akun["email"]
    session["peran"] = akun["peran"]


def halaman_login(pesan_login=None):
    """Menampilkan halaman login."""
    return render_template("login.html", pesan_login=pesan_login)


def halaman_daftar(pesan_daftar=None, form=None):
    """Menampilkan halaman registrasi."""
    return render_template(
        "register.html",
        pesan_daftar=pesan_daftar,
        form=form or {}
    )


def buat_username(cur, email):
    """Username dibuat otomatis dari email (bagian sebelum @), dibuat unik."""
    dasar = email.split("@")[0][:40]
    username = dasar
    nomor = 1
    while True:
        cur.execute("SELECT 1 FROM pengguna WHERE username = %s", (username,))
        if not cur.fetchone():
            return username
        username = dasar + str(nomor)
        nomor += 1


def proses_registrasi(form, password):
    """Memeriksa token lalu menyimpan penghuni baru. Hasil: (berhasil, pesan)."""
    with get_db_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cur:
            cur.execute(
                "SELECT id, status FROM kamar WHERE nomor_kamar = %s FOR UPDATE",
                (form["kamar"],)
            )
            kamar = cur.fetchone()
            if not kamar:
                return False, "Kamar tidak ada di database. Jalankan data_contoh.sql."
            kamar_id = kamar["id"]

            cur.execute(
                """
                SELECT id, email, kamar_id, digunakan,
                       berlaku_sampai < NOW() AS habis
                FROM token_registrasi
                WHERE token = %s
                FOR UPDATE
                """,
                (form["token"],)
            )
            token = cur.fetchone()

            if not token:
                return False, "Token tidak ditemukan."
            if token["digunakan"]:
                return False, "Token sudah dipakai."
            if token["habis"]:
                return False, "Token sudah kedaluwarsa."
            if token["email"].lower() != form["email"].lower():
                return False, "Token tidak cocok dengan email."
            if token["kamar_id"] != kamar_id:
                return False, "Token tidak cocok dengan kamar."

            if kamar["status"] != "kosong":
                return False, "Kamar sudah terisi."

            username = buat_username(cur, form["email"])

            cur.execute(
                """
                INSERT INTO pengguna
                (nama_lengkap, username, no_hp, email, password, kamar_id,
                 tanggal_mulai_huni, tanggal_jatuh_tempo)
                VALUES (%s, %s, %s, %s, %s, %s, %s, (%s::date + INTERVAL '1 month')::date)
                """,
                (
                    form["nama_lengkap"],
                    username,
                    form["no_hp"],
                    form["email"],
                    generate_password_hash(password),
                    kamar_id,
                    date.today(),
                    date.today()
                )
            )
            cur.execute(
                """
                UPDATE token_registrasi
                SET digunakan = TRUE, digunakan_pada = NOW()
                WHERE id = %s
                """,
                (token["id"],)
            )
            cur.execute(
                "UPDATE kamar SET status = 'Terisi' WHERE id = %s",
                (kamar_id,)
            )

    return True, "Registrasi berhasil. Silakan login."



#halaman utama (landing page DAIsuki)
@app.route("/")
def index():
    return render_template("index.html")



#login
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            return halaman_login(
                pesan_login=("danger", "Email dan password wajib diisi.")
            )

        try:
            akun = cek_akun(email, password)
        except Exception:
            app.logger.exception("Kesalahan saat login")
            return halaman_login(
                pesan_login=("danger", "Koneksi database gagal.")
            )

        if akun:
            simpan_sesi(akun)
            return redirect(url_for("dashboard"))

        return halaman_login(
            pesan_login=("danger", "Email atau password salah.")
        )

    return halaman_login()



#api login
@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({
            "status": False,
            "message": "Data JSON tidak ditemukan."
        }), 400

    email = data.get("email", "").strip()
    password = data.get("password", "")
    if not email or not password:
        return jsonify({
            "status": False,
            "message": "Email dan password wajib diisi."
        }), 400

    try:
        akun = cek_akun(email, password)
        if not akun:
            return jsonify({
                "status": False,
                "message": "Email atau password salah."
            }), 401

        simpan_sesi(akun)
        return jsonify({
            "status": True,
            "message": "Login berhasil.",
            "data": {
                "id": akun["id"],
                "nama_lengkap": akun["nama_lengkap"],
                "email": akun["email"],
                "peran": akun["peran"]
            }
        }), 200
    except Exception:
        app.logger.exception("Kesalahan saat login API")
        return jsonify({
            "status": False,
            "message": "Terjadi kesalahan pada server."
        }), 500



#register
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "GET":
        return halaman_daftar()

    form = {
        "nama_lengkap": request.form.get("nama_lengkap", "").strip(),
        "no_hp": request.form.get("no_hp", "").strip(),
        "email": request.form.get("email", "").strip(),
        "token": request.form.get("token", "").strip().upper(),
        "kamar": request.form.get("kamar", "").strip(),
    }
    password = request.form.get("password", "")

    if not all(form.values()) or not password:
        pesan = "Semua kolom wajib diisi."
    elif len(password) < 8:
        pesan = "Password minimal 8 karakter."
    else:
        try:
            berhasil, pesan = proses_registrasi(form, password)
            if berhasil:
                flash(pesan, "success")
                return redirect(url_for("login"))

        except Exception as e:
            app.logger.exception("Kesalahan saat registrasi")

            kode = getattr(e, "sqlstate", None)

            if kode == "23505":
                pesan = "Email atau kamar sudah terdaftar."
            elif kode == "42P01":
                pesan = "Tabel belum dibuat. Jalankan schema_pengguna.sql di database."
            elif kode == "42703":
                pesan = "Struktur tabel belum diperbarui. Jalankan penyesuaian.sql di database."
            else:
                pesan = "Registrasi gagal. Periksa koneksi database."

    return halaman_daftar(pesan_daftar=("danger", pesan), form=form)



#dashboard (hanya bisa dibuka setelah login)
@app.route("/dashboard")
def dashboard():
    if not sudah_login():
        flash("Silakan login terlebih dahulu.", "warning")
        return redirect(url_for("login"))
    return render_template("dashboard.html")



#logout
@app.route("/logout")
def logout():
    session.clear()
    flash("Anda sudah logout.", "success")
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
