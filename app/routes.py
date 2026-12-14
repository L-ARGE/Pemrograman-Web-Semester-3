import secrets
from datetime import date, datetime, timedelta
from flask import (
    render_template, request, redirect,
    url_for, session, flash, jsonify
)
from werkzeug.security import generate_password_hash, check_password_hash
from psycopg.rows import dict_row
from app import app
from app.decorators import login_required
from app.utils import cek_pengingat_jatuh_tempo
from database import get_db_connection


def password_cocok(tersimpan, input_password):
    """Mendukung password ter-hash maupun password lama (plain text)."""
    if tersimpan.startswith(("scrypt:", "pbkdf2:")):
        return check_password_hash(tersimpan, input_password)
    return tersimpan == input_password


# Halaman depan publik
@app.route("/")
def index():
    return render_template("beranda.html")


# Login Admin dan Penghuni
@app.route("/login", methods=["GET", "POST"])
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
                    # 1. Cek akun di tabel admin terlebih dahulu
                    cur.execute(
                        """
                        SELECT id, username, password
                        FROM admin
                        WHERE username = %s
                        """,
                        (username,),
                    )
                    admin = cur.fetchone()

                    if admin and password_cocok(admin["password"], password):
                        session.clear()
                        session["user_id"] = admin["id"]
                        session["nama_lengkap"] = admin["username"]
                        session["username"] = admin["username"]
                        session["role"] = "admin"
                        return redirect(url_for("dashboard"))

                    # 2. Jika bukan admin, cek akun di tabel pengguna (penghuni)
                    cur.execute(
                        """
                        SELECT id, nama_lengkap, username, password, status_akun
                        FROM pengguna
                        WHERE username = %s
                        """,
                        (username,),
                    )
                    user = cur.fetchone()

            if user and password_cocok(user["password"], password):
                if user["status_akun"] == "nonaktif":
                    flash("Akun penghuni Anda sudah dinonaktifkan.", "danger")
                    return render_template("login.html")

                session.clear()
                session["user_id"] = user["id"]
                session["nama_lengkap"] = user["nama_lengkap"]
                session["username"] = user["username"]
                session["role"] = "user"
                return redirect(url_for("dashboard"))

            flash("Username atau password salah.", "danger")

        except Exception:
            app.logger.exception("Kesalahan saat login")
            flash("Koneksi database gagal.", "danger")

    return render_template("login.html")


# API Login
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
                    SELECT id, username, password
                    FROM admin
                    WHERE username = %s
                    """,
                    (username,),
                )
                admin = cur.fetchone()

                if admin and password_cocok(admin["password"], password):
                    session.clear()
                    session["user_id"] = admin["id"]
                    session["nama_lengkap"] = admin["username"]
                    session["username"] = admin["username"]
                    session["role"] = "admin"
                    return jsonify({
                        "status": True,
                        "message": "Login admin berhasil.",
                        "data": {
                            "id": admin["id"],
                            "username": admin["username"],
                            "role": "admin"
                        }
                    }), 200

                cur.execute(
                    """
                    SELECT id, nama_lengkap, username, email, password, status_akun
                    FROM pengguna
                    WHERE username = %s
                    """,
                    (username,),
                )
                user = cur.fetchone()

        if not user or not password_cocok(user["password"], password):
            return jsonify({
                "status": False,
                "message": "Username atau password salah."
            }), 401

        if user["status_akun"] == "nonaktif":
            return jsonify({
                "status": False,
                "message": "Akun penghuni sudah dinonaktifkan."
            }), 403

        session.clear()
        session["user_id"] = user["id"]
        session["nama_lengkap"] = user["nama_lengkap"]
        session["username"] = user["username"]
        session["role"] = "user"
        return jsonify({
            "status": True,
            "message": "Login berhasil.",
            "data": {
                "id": user["id"],
                "nama_lengkap": user["nama_lengkap"],
                "username": user["username"],
                "email": user["email"],
                "role": "user"
            }
        }), 200
    except Exception:
        app.logger.exception("Kesalahan saat login API")
        return jsonify({
            "status": False,
            "message": "Terjadi kesalahan pada server."
        }), 500


# Registrasi Penghuni Baru dengan Token
@app.route("/register", methods=["GET", "POST"])
def register():
    form = {}
    if request.method == "POST":
        form = {
            "token": request.form.get("token", "").strip(),
            "nama_lengkap": request.form.get("nama_lengkap", "").strip(),
            "username": request.form.get("username", "").strip(),
            "email": request.form.get("email", "").strip(),
            "no_hp": request.form.get("no_hp", "").strip(),
        }
        password = request.form.get("password", "")
        konfirmasi = request.form.get("konfirmasi_password", "")

        if not all(form.values()) or not password:
            flash("Semua kolom termasuk kode token dan nomor HP wajib diisi.", "danger")
        elif len(password) < 8:
            flash("Password minimal 8 karakter.", "danger")
        elif password != konfirmasi:
            flash("Konfirmasi password tidak cocok.", "danger")
        else:
            try:
                with get_db_connection() as connection:
                    with connection.cursor(row_factory=dict_row) as cur:
                        cur.execute(
                            """
                            SELECT id, email, kamar_id, digunakan, berlaku_sampai
                            FROM token_registrasi
                            WHERE token = %s
                            """,
                            (form["token"],),
                        )
                        token_data = cur.fetchone()

                        if not token_data:
                            flash("Kode token registrasi tidak ditemukan.", "danger")
                            return render_template("register.html", form=form)

                        if token_data["digunakan"]:
                            flash("Kode token registrasi sudah pernah digunakan.", "danger")
                            return render_template("register.html", form=form)

                        if token_data["berlaku_sampai"] < datetime.now():
                            flash("Kode token registrasi sudah kedaluwarsa.", "danger")
                            return render_template("register.html", form=form)

                        if token_data["email"].lower() != form["email"].lower():
                            flash("Email tidak sesuai dengan email yang terdaftar pada token.", "danger")
                            return render_template("register.html", form=form)

                        cur.execute("SELECT status FROM kamar WHERE id = %s", (token_data["kamar_id"],))
                        kamar_data = cur.fetchone()
                        if not kamar_data or kamar_data["status"] != "kosong":
                            flash("Kamar yang terhubung dengan token ini sudah terisi.", "danger")
                            return render_template("register.html", form=form)

                        tanggal_mulai = date.today()
                        tanggal_jatuh_tempo = tanggal_mulai + timedelta(days=30)

                        cur.execute(
                            """
                            INSERT INTO pengguna (
                                nama_lengkap, username, email, no_hp,
                                password, kamar_id, tanggal_mulai_huni, tanggal_jatuh_tempo
                            )
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                            """,
                            (
                                form["nama_lengkap"],
                                form["username"],
                                form["email"],
                                form["no_hp"],
                                generate_password_hash(password),
                                token_data["kamar_id"],
                                tanggal_mulai,
                                tanggal_jatuh_tempo,
                            ),
                        )

                        cur.execute(
                            """
                            UPDATE token_registrasi
                            SET digunakan = TRUE, digunakan_pada = NOW()
                            WHERE id = %s
                            """,
                            (token_data["id"],),
                        )

                        cur.execute(
                            """
                            UPDATE kamar
                            SET status = 'terisi'
                            WHERE id = %s
                            """,
                            (token_data["kamar_id"],),
                        )

                flash("Registrasi penghuni berhasil. Silakan login.", "success")
                return redirect(url_for("login"))

            except Exception as e:
                app.logger.exception("Kesalahan saat registrasi")
                kode = getattr(e, "sqlstate", None)

                if kode == "23505":
                    flash("Username, email, atau kamar tersebut sudah terpakai.", "danger")
                else:
                    flash("Registrasi gagal. Periksa kembali data dan koneksi database.", "danger")

    return render_template("register.html", form=form)


# Dashboard Utama (Admin & Penghuni)
@app.route("/dashboard")
@login_required
def dashboard():
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cur:
                if session.get("role") == "admin":
                    cur.execute("SELECT COUNT(*) AS total FROM kamar WHERE status = 'kosong'")
                    total_kosong = cur.fetchone()["total"]

                    cur.execute("SELECT COUNT(*) AS total FROM kamar WHERE status = 'terisi'")
                    total_terisi = cur.fetchone()["total"]

                    cur.execute("SELECT COUNT(*) AS total FROM pembayaran WHERE status = 'menunggu_verifikasi'")
                    bayar_pending = cur.fetchone()["total"]

                    cur.execute("SELECT COUNT(*) AS total FROM keluhan WHERE status = 'belum_diperbaiki'")
                    keluhan_baru = cur.fetchone()["total"]

                    return render_template(
                        "dashboard.html",
                        total_kosong=total_kosong,
                        total_terisi=total_terisi,
                        bayar_pending=bayar_pending,
                        keluhan_baru=keluhan_baru,
                    )

                cur.execute(
                    """
                    SELECT k.nomor_kamar, k.harga, p.tanggal_jatuh_tempo, p.status_akun
                    FROM pengguna p
                    JOIN kamar k ON p.kamar_id = k.id
                    WHERE p.id = %s
                    """,
                    (session["user_id"],),
                )
                info_hunian = cur.fetchone()
                pengingat = None
                if info_hunian:
                    pengingat = cek_pengingat_jatuh_tempo(info_hunian["tanggal_jatuh_tempo"])

                return render_template(
                    "dashboard.html",
                    info_hunian=info_hunian,
                    pengingat=pengingat,
                )
    except Exception:
        app.logger.exception("Kesalahan saat memuat dashboard")
        flash("Gagal memuat data dashboard.", "danger")
        return render_template("dashboard.html")

#Admin
def hanya_admin():
    if session.get("role") != "admin":
        flash("Akses ditolak. Halaman ini khusus Admin.", "danger")
        return False
    return True

#Kelola data & Status Kamar
@app.route("/admin/kamar", methods=["GET", "POST"])
@login_required
def admin_kamar():
    if not hanya_admin():
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        nomor_kamar = request.form.get("nomor_kamar", "").strip().upper()
        harga = request.form.get("harga", "").strip()

        if not nomor_kamar or not harga:
            flash("Nomor kamar dan harga sewa wajib diisi.", "danger")
        elif not harga.isdigit() or int(harga) <= 0:
            flash("Harga sewa harus berupa angka positif.", "danger")
        else:
            try:
                with get_db_connection() as connection:
                    with connection.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO kamar (nomor_kamar, harga, status)
                            VALUES (%s, %s, 'kosong')
                            """,
                            (nomor_kamar, int(harga)),
                        )
                flash(f"Kamar {nomor_kamar} berhasil ditambahkan.", "success")
                return redirect(url_for("admin_kamar"))
            except Exception as e:
                app.logger.exception("Kesalahan saat menambahkan kamar")
                if getattr(e, "sqlstate", None) == "23505":
                    flash(f"Kamar {nomor_kamar} sudah ada.", "danger")
                else:
                    flash("Gagal menambahkan kamar.", "danger")

    daftar_kamar = []
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cur:
                cur.execute(
                    """
                    SELECT k.id, k.nomor_kamar, k.harga, k.status,
                        p.nama_lengkap AS nama_penghuni
                    FROM kamar k
                    LEFT JOIN pengguna p
                        ON p.kamar_id = k.id AND p.status_akun = 'aktif'
                    ORDER BY k.nomor_kamar ASC
                    """
                )
                daftar_kamar = cur.fetchall()
    except Exception:
        app.logger.exception("Kesalahan saat memuat daftar kamar")
        flash("Gagal memuat data kamar.", "danger")

    return render_template("admin_kamar.html", daftar_kamar=daftar_kamar)

@app.route("/admin/kamar/<int:kamar_id>/status", methods=["POST"])
@login_required
def ubah_status_kamar(kamar_id):
    if not hanya_admin():
        return redirect(url_for("dashboard"))

    status_baru = request.form.get("status", "").strip()
    if status_baru not in ("kosong", "terisi"):
        flash("Status kamar tidak valid.", "danger")
        return redirect(url_for("admin_kamar"))

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cur:
                if status_baru == "kosong":
                    cur.execute(
                        """
                        SELECT id FROM pengguna
                        WHERE kamar_id = %s AND status_akun = 'aktif'
                        """,
                        (kamar_id,),
                    )
                    if cur.fetchone():
                        flash(
                            "Kamar masih ditempati penghuni aktif. Nonaktifkan akun penghuni terlebih dahulu.",
                            "warning",
                        )
                        return redirect(url_for("admin_kamar"))

                cur.execute(
                    "UPDATE kamar SET status = %s WHERE id = %s",
                    (status_baru, kamar_id),
                )
        flash("Status kamar berhasil diperbarui.", "success")
    except Exception:
        app.logger.exception("Kesalahan saat mengubah status kamar")
        flash("Gagal memperbarui status kamar.", "danger")

    return redirect(url_for("admin_kamar"))

#Membuat & Kelola Token Registrasi
@app.route("/admin/token", methods=["GET", "POST"])
@login_required
def admin_token():
    if not hanya_admin():
        return redirect(url_for("dashboard"))

    token_baru = None

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        kamar_id = request.form.get("kamar_id", "").strip()
        durasi_jam = request.form.get("durasi_jam", "24").strip()

        if not email or not kamar_id or not kamar_id.isdigit():
            flash("Email calon penghuni dan pilihan kamar kosong wajib diisi.", "danger")
        else:
            try:
                jam = max(1, int(durasi_jam)) if durasi_jam.isdigit() else 24
                kode_token = f"KOS-{secrets.token_hex(4).upper()}"
                berlaku_sampai = datetime.now() + timedelta(hours=jam)

                with get_db_connection() as connection:
                    with connection.cursor(row_factory=dict_row) as cur:
                        cur.execute(
                            "SELECT id, nomor_kamar, status FROM kamar WHERE id = %s",
                            (int(kamar_id),)
                        )
                        kamar = cur.fetchone()

                        cur.execute(
                            """
                            SELECT id FROM token_registrasi
                            WHERE kamar_id = %s AND digunakan = FALSE AND berlaku_sampai > NOW()
                            """,
                            (int(kamar_id),),
                        )
                        token_aktif = cur.fetchone()

                        if not kamar or kamar["status"] != "kosong":
                            flash("Kamar tidak ditemukan atau sudah terisi.", "danger")
                        elif token_aktif:
                            flash(f"Kamar {kamar['nomor_kamar']} masih memiliki token aktif yang belum digunakan.", "warning")
                        else:
                            cur.execute(
                                """
                                INSERT INTO token_registrasi (
                                    token, email, kamar_id, digunakan, berlaku_sampai
                                )
                                VALUES (%s, %s, %s, FALSE, %s)
                                """,
                                (kode_token, email, kamar["id"], berlaku_sampai),
                            )
                            token_baru = {
                                "kode": kode_token,
                                "email": email,
                                "nomor_kamar": kamar["nomor_kamar"],
                                "berlaku_sampai": berlaku_sampai.strftime("%d-%m-%Y %H:%M"),
                            }
                            flash("Token registrasi berhasil dibuat.", "success")
            except Exception:
                app.logger.exception("Kesalahan saat membuat token")
                flash("Gagal menerbitkan token registrasi.", "danger")

    kamar_kosong = []
    riwayat_token = []
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cur:
                cur.execute(
                    """
                    SELECT id, nomor_kamar, harga
                    FROM kamar
                    WHERE status = 'kosong'
                    ORDER BY nomor_kamar ASC
                    """
                )
                kamar_kosong = cur.fetchall()

                cur.execute(
                    """
                    SELECT t.id, t.token, t.email, t.digunakan, t.berlaku_sampai,
                        k.nomor_kamar
                    FROM token_registrasi t
                    JOIN kamar k ON t.kamar_id = k.id
                    ORDER BY t.id DESC
                    LIMIT 20
                    """
                )
                riwayat_token = cur.fetchall()
    except Exception:
        app.logger.exception("Kesalahan saat memuat data token")
        flash("Gagal memuat data token dan kamar.", "danger")

    return render_template(
        "admin_token.html",
        kamar_kosong=kamar_kosong,
        riwayat_token=riwayat_token,
        token_baru=token_baru,
        waktu_sekarang=datetime.now(),
    )

# Logout
@app.route("/logout")
def logout():
    session.clear()
    flash("Anda telah keluar dari sistem.", "info")
    return redirect(url_for("login"))