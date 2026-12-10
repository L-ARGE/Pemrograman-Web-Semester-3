from datetime import date
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, jsonify
)
from werkzeug.security import generate_password_hash, check_password_hash
from psycopg.rows import dict_row
from app import app
from database import get_db_connection


app = Flask(__name__)
app.secret_key = "perpustakaan-local-secret-key"


def password_cocok(tersimpan, input_password):
    """Mendukung password ter-hash maupun password lama (plain text)."""
    if tersimpan.startswith(("scrypt:", "pbkdf2:")):
        return check_password_hash(tersimpan, input_password)
    return tersimpan == input_password


def sudah_login():
    return "user_id" in session



#login
@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Username dan password wajib diisi.", "danger")
            return render_template("login.html")

        try:
            with get_db_connection() as connection:
                with connection.cursor(row_factory=dict_row) as cur:
                    cur.execute(
                        """
                        SELECT id, nama_lengkap, username, password
                        FROM pengguna
                        WHERE username = %s
                        """,
                        (username,)
                    )
                    user = cur.fetchone()

            if user and password_cocok(user["password"], password):
                session.clear()
                session["user_id"] = user["id"]
                session["nama_lengkap"] = user["nama_lengkap"]
                session["username"] = user["username"]
                return redirect(url_for("dashboard"))

            flash("Username atau password salah.", "danger")

        except Exception:
            app.logger.exception("Kesalahan saat login")
            flash("Koneksi database gagal.", "danger")

    return render_template("login.html")



#api login
@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({
            "status": False,
            "message": "Data JSON tidak ditemukan."
        }), 400
    username = data.get("username", "").strip()
    password = data.get("password", "")
    if not username or not password:
        return jsonify({
            "status": False,
            "message": "Username dan password wajib diisi."
        }), 400

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cur:
                cur.execute(
                    """
                    SELECT id, nama_lengkap, username, email, password
                    FROM pengguna
                    WHERE username = %s
                    """,
                    (username,)
                )
                user = cur.fetchone()
        if not user or not password_cocok(user["password"], password):
            return jsonify({
                "status": False,
                "message": "Username atau password salah."
            }), 401
        session.clear()
        session["user_id"] = user["id"]
        session["nama_lengkap"] = user["nama_lengkap"]
        session["username"] = user["username"]
        return jsonify({
            "status": True,
            "message": "Login berhasil.",
            "data": {
                "id": user["id"],
                "nama_lengkap": user["nama_lengkap"],
                "username": user["username"],
                "email": user["email"]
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
    form = {}
    if request.method == "POST":
        form = {
            "nama_lengkap": request.form.get("nama_lengkap", "").strip(),
            "username": request.form.get("username", "").strip(),
            "email": request.form.get("email", "").strip(),
        }
        password = request.form.get("password", "")
        konfirmasi = request.form.get("konfirmasi_password", "")
        if not all(form.values()) or not password:
            flash("Semua kolom wajib diisi.", "danger")

        elif len(password) < 8:
            flash("Password minimal 8 karakter.", "danger")

        elif password != konfirmasi:
            flash("Konfirmasi password tidak cocok.", "danger")

        else:
            try:
                with get_db_connection() as connection:
                    with connection.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO pengguna
                            (nama_lengkap, username, email, password)
                            VALUES (%s, %s, %s, %s)
                            """,
                            (
                                form["nama_lengkap"],
                                form["username"],
                                form["email"],
                                generate_password_hash(password)
                            )
                        )

                flash("Registrasi user berhasil. Silakan login.", "success")
                return redirect(url_for("login"))

            except Exception as e:
                app.logger.exception("Kesalahan saat registrasi")

                kode = getattr(e, "sqlstate", None)

                if kode == "23505":
                    flash("Username atau email sudah digunakan.", "danger")
                elif kode == "42P01":
                    flash(
                        "Tabel 'pengguna' belum dibuat. "
                        "Jalankan schema_pengguna.sql di database.",
                        "danger"
                    )
                else:
                    flash("Registrasi gagal. Periksa koneksi database.", "danger")

    return render_template("register.html", form=form)

