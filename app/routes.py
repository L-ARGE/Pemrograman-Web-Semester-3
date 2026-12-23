import os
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
from app.utils import (
    cek_pengingat_jatuh_tempo,
    simpan_gambar_valid,
    hapus_file_upload,
    simpan_gambar_upload,
    hapus_gambar_upload,
    perbarui_status_terlambat,
)
from database import get_db_connection

TRANSISI_STATUS_KELUHAN = {
    "belum_diperbaiki": {"belum_diperbaiki", "proses"},
    "proses": {"proses", "selesai"},
    "selesai": {"selesai"},
}

@app.context_processor
def inject_nomor_wa():
    return {
        "nomor_wa": app.config.get("NOMOR_WA_ADMIN", "6281234567890")
    }


def password_cocok(tersimpan, input_password):
    """Mendukung password ter-hash maupun password lama (plain text)."""
    if tersimpan.startswith(("scrypt:", "pbkdf2:")):
        return check_password_hash(tersimpan, input_password)
    return tersimpan == input_password


# Halaman depan publik
@app.route("/")
def index():
    daftar_kamar = []
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cur:
                cur.execute(
                    """
                    SELECT id, nomor_kamar, harga::int AS harga, fasilitas, status
                    FROM kamar
                    ORDER BY nomor_kamar ASC
                    """
                )
                daftar_kamar = cur.fetchall()
    except Exception:
        app.logger.exception("Kesalahan saat memuat daftar kamar publik")
        flash("Gagal memuat ketersediaan kamar.", "danger")

    return render_template("beranda.html", daftar_kamar=daftar_kamar)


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
                perbarui_status_terlambat(cur)

                if session.get("role") == "admin":
                    cur.execute("SELECT COUNT(*) AS total FROM kamar WHERE status = 'kosong'")
                    total_kosong = cur.fetchone()["total"]

                    cur.execute("SELECT COUNT(*) AS total FROM kamar WHERE status = 'terisi'")
                    total_terisi = cur.fetchone()["total"]

                    cur.execute("SELECT COUNT(*) AS total FROM pembayaran WHERE status = 'menunggu_verifikasi'")
                    bayar_pending = cur.fetchone()["total"]

                    cur.execute("SELECT COUNT(*) AS total FROM keluhan WHERE status = 'belum_diperbaiki'")
                    keluhan_baru = cur.fetchone()["total"]

                    cur.execute(
                        """
                        SELECT COUNT(*) AS total
                        FROM keluhan
                        WHERE status IN ('belum_diperbaiki', 'proses')
                        """
                    )
                    keluhan_aktif = cur.fetchone()["total"]

                    cur.execute(
                        """
                        SELECT COUNT(*) AS total
                        FROM pengguna
                        WHERE status_akun = 'pengajuan_keluar'
                        """
                    )
                    pengajuan_keluar = cur.fetchone()["total"]

                    return render_template(
                        "dashboard.html",
                        total_kosong=total_kosong,
                        total_terisi=total_terisi,
                        bayar_pending=bayar_pending,
                        keluhan_baru=keluhan_baru,
                        keluhan_aktif=keluhan_aktif,
                        pengajuan_keluar=pengajuan_keluar,
                    )

                cur.execute(
                    """
                    SELECT k.nomor_kamar, k.harga, k.fasilitas,
                           p.tanggal_mulai_huni, p.tanggal_jatuh_tempo,
                           p.status_akun, p.alasan_keluar
                    FROM pengguna p
                    JOIN kamar k ON p.kamar_id = k.id
                    WHERE p.id = %s
                    """,
                    (session["user_id"],),
                )
                info_hunian = cur.fetchone()
                pengingat = None
                if info_hunian and info_hunian["tanggal_jatuh_tempo"]:
                    pengingat = cek_pengingat_jatuh_tempo(info_hunian["tanggal_jatuh_tempo"])

                cur.execute(
                    """
                    SELECT id, jumlah, tanggal_pembayaran, metode_pembayaran,
                           status, periode_bulan, alasan_penolakan
                    FROM pembayaran
                    WHERE pengguna_id = %s
                    ORDER BY id DESC
                    LIMIT 5
                    """,
                    (session["user_id"],),
                )
                riwayat_pembayaran = cur.fetchall()
                pembayaran_terakhir = riwayat_pembayaran[0] if riwayat_pembayaran else None

                cur.execute(
                    """
                    SELECT id, judul, kategori, status, catatan_admin, dibuat_pada
                    FROM keluhan
                    WHERE pengguna_id = %s
                    ORDER BY id DESC
                    LIMIT 5
                    """,
                    (session["user_id"],),
                )
                daftar_keluhan = cur.fetchall()

                cur.execute(
                    """
                    SELECT COUNT(*) AS total
                    FROM keluhan
                    WHERE pengguna_id = %s
                      AND status IN ('belum_diperbaiki', 'proses')
                    """,
                    (session["user_id"],),
                )
                keluhan_aktif = cur.fetchone()["total"]

                return render_template(
                    "dashboard_penghuni.html",
                    info_hunian=info_hunian,
                    pengingat=pengingat,
                    pembayaran_terakhir=pembayaran_terakhir,
                    riwayat_pembayaran=riwayat_pembayaran,
                    daftar_keluhan=daftar_keluhan,
                    keluhan_aktif=keluhan_aktif,
                )
    except Exception:
        app.logger.exception("Kesalahan saat memuat dashboard")
        flash("Gagal memuat data dashboard.", "danger")
        template_dashboard = (
            "dashboard.html"
            if session.get("role") == "admin"
            else "dashboard_penghuni.html"
        )
        return render_template(
            template_dashboard,
            total_kosong=0,
            total_terisi=0,
            bayar_pending=0,
            keluhan_baru=0,
            keluhan_aktif=0,
            pengajuan_keluar=0,
            info_hunian=None,
            pengingat=None,
            pembayaran_terakhir=None,
            riwayat_pembayaran=[],
            daftar_keluhan=[],
        )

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
                        ON p.kamar_id = k.id
                        AND p.status_akun IN ('aktif', 'pengajuan_keluar')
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
                        WHERE kamar_id = %s
                        AND status_akun IN ('aktif', 'pengajuan_keluar')
                        """,
                        (kamar_id,),
                    )
                    if cur.fetchone():
                        flash(
                            "Kamar masih ditempati penghuni aktif atau sedang mengajukan keluar. Nonaktifkan akun penghuni terlebih dahulu.",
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
                            (int(kamar_id),),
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
                                    token, email, kamar_id, admin_id, digunakan, berlaku_sampai
                                )
                                VALUES (%s, %s, %s, %s, FALSE, %s)
                                """,
                                (kode_token, email, kamar["id"], session["user_id"], berlaku_sampai),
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

#Membuat dan Pantau Keluhan Penghuni
@app.route("/keluhan", methods=["GET", "POST"])
@login_required
def keluhan_penghuni():
    if session.get("role") != "user":
        flash("Halaman ini khusus penghuni kos.", "danger")
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        judul = request.form.get("judul", "").strip()
        kategori = request.form.get("kategori", "").strip()
        isi_keluhan = request.form.get("isi_keluhan", "").strip()
        daftar_file = request.files.getlist("foto")

        if not judul or not isi_keluhan:
            flash("Judul dan isi keluhan wajib diisi.", "danger")
        elif len(judul) > 100:
            flash("Judul keluhan maksimal 100 karakter.", "danger")
        elif len(isi_keluhan) > 255:
            flash("Isi keluhan maksimal 255 karakter.", "danger")
        else:
            folder_upload = os.path.join(app.root_path, "static", "uploads", "keluhan")
            nama_foto, pesan_error_file = simpan_gambar_valid(daftar_file, folder_upload, max_files=3)

            if pesan_error_file:
                flash(pesan_error_file, "danger")
            else:
                foto1 = nama_foto[0]
                foto2 = nama_foto[1] if len(nama_foto) > 1 else None
                foto3 = nama_foto[2] if len(nama_foto) > 2 else None

                try:
                    with get_db_connection() as connection:
                        with connection.cursor() as cur:
                            cur.execute(
                                """
                                INSERT INTO keluhan (
                                    pengguna_id, judul, kategori, isi_keluhan,
                                    foto1, foto2, foto3, status
                                )
                                VALUES (%s, %s, %s, %s, %s, %s, %s, 'belum_diperbaiki')
                                """,
                                (
                                    session["user_id"],
                                    judul,
                                    kategori or None,
                                    isi_keluhan,
                                    foto1,
                                    foto2,
                                    foto3,
                                ),
                            )

                    flash("Laporan keluhan berhasil dikirim.", "success")
                    return redirect(url_for("keluhan_penghuni"))
                except Exception:
                    hapus_file_upload(nama_foto, folder_upload)
                    app.logger.exception("Kesalahan saat menyimpan keluhan penghuni")
                    flash("Gagal mengirim laporan keluhan.", "danger")

    info_hunian = None
    daftar_keluhan = []
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cur:
                cur.execute(
                    """
                    SELECT k.nomor_kamar
                    FROM pengguna p
                    JOIN kamar k ON p.kamar_id = k.id
                    WHERE p.id = %s
                    """,
                    (session["user_id"],),
                )
                info_hunian = cur.fetchone()

                cur.execute(
                    """
                    SELECT id, judul, kategori, isi_keluhan, status,
                           foto1, foto2, foto3, catatan_admin,
                           dibuat_pada, selesai_pada
                    FROM keluhan
                    WHERE pengguna_id = %s
                    ORDER BY id DESC
                    """,
                    (session["user_id"],),
                )
                daftar_keluhan = cur.fetchall()
    except Exception:
        app.logger.exception("Kesalahan saat memuat daftar keluhan penghuni")
        flash("Gagal memuat riwayat keluhan.", "danger")

    return render_template(
        "keluhan_penghuni.html",
        info_hunian=info_hunian,
        daftar_keluhan=daftar_keluhan,
    )


# F-ADM-04: Kelola Keluhan Penghuni oleh Admin
@app.route("/admin/keluhan", methods=["GET"])
@login_required
def admin_keluhan():
    if not hanya_admin():
        return redirect(url_for("dashboard"))

    daftar_keluhan = []
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cur:
                cur.execute(
                    """
                    SELECT kl.id, kl.judul, kl.kategori, kl.isi_keluhan, kl.status,
                           kl.foto1, kl.foto2, kl.foto3, kl.catatan_admin,
                           kl.dibuat_pada, kl.selesai_pada,
                           p.nama_lengkap AS nama_penghuni,
                           km.nomor_kamar
                    FROM keluhan kl
                    JOIN pengguna p ON kl.pengguna_id = p.id
                    JOIN kamar km ON p.kamar_id = km.id
                    ORDER BY
                        CASE kl.status
                            WHEN 'belum_diperbaiki' THEN 1
                            WHEN 'proses' THEN 2
                            ELSE 3
                        END,
                        kl.id DESC
                    """
                )
                daftar_keluhan = cur.fetchall()
    except Exception:
        app.logger.exception("Kesalahan saat memuat keluhan admin")
        flash("Gagal memuat data keluhan.", "danger")

    return render_template("admin_keluhan.html", daftar_keluhan=daftar_keluhan)


@app.route("/admin/keluhan/<int:keluhan_id>/update", methods=["POST"])
@login_required
def update_keluhan_admin(keluhan_id):
    if not hanya_admin():
        return redirect(url_for("dashboard"))

    status_baru = request.form.get("status", "").strip()
    catatan_admin = request.form.get("catatan_admin", "").strip()

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cur:
                cur.execute(
                    "SELECT status FROM keluhan WHERE id = %s",
                    (keluhan_id,),
                )
                keluhan = cur.fetchone()

                if not keluhan:
                    flash("Data keluhan tidak ditemukan.", "danger")
                    return redirect(url_for("admin_keluhan"))

                status_lama = keluhan["status"]
                if status_lama == "selesai":
                    flash("Keluhan sudah berstatus Selesai dan tidak dapat diubah lagi.", "info")
                    return redirect(url_for("admin_keluhan"))

                status_diizinkan = TRANSISI_STATUS_KELUHAN.get(status_lama, set())

                if status_baru not in status_diizinkan:
                    flash(
                        "Perubahan status tidak valid. Urutan wajib dari Belum Diperbaiki -> Proses -> Selesai.",
                        "warning",
                    )
                    return redirect(url_for("admin_keluhan"))

                cur.execute(
                    """
                    UPDATE keluhan
                    SET status = %s,
                        catatan_admin = %s,
                        admin_id = %s,
                        selesai_pada = CASE
                            WHEN %s = 'selesai' AND selesai_pada IS NULL THEN NOW()
                            ELSE selesai_pada
                        END
                    WHERE id = %s
                    """,
                    (status_baru, catatan_admin or None, session["user_id"], status_baru, keluhan_id),
                )
        flash("Status dan catatan keluhan berhasil diperbarui.", "success")
    except Exception:
        app.logger.exception("Kesalahan saat memperbarui keluhan")
        flash("Gagal memperbarui data keluhan.", "danger")

    return redirect(url_for("admin_keluhan"))

# F-USR-07, F-USR-08, F-USR-09: Pembayaran & Riwayat Penghuni
@app.route("/pembayaran", methods=["GET", "POST"])
@login_required
def pembayaran_penghuni():
    if session.get("role") != "user":
        flash("Halaman ini khusus penghuni kos.", "danger")
        return redirect(url_for("dashboard"))

    folder_bukti = os.path.join(app.root_path, "static", "uploads", "pembayaran")

    if request.method == "POST":
        periode_bulan = request.form.get("periode_bulan", "").strip()
        bukti_file = request.files.get("bukti_pembayaran")

        if not periode_bulan:
            flash("Periode bulan pembayaran wajib dipilih.", "danger")
            return redirect(url_for("pembayaran_penghuni"))

        nama_bukti, error_upload = simpan_gambar_upload(bukti_file, folder_bukti)
        if error_upload:
            flash(error_upload, "danger")
            return redirect(url_for("pembayaran_penghuni"))

        try:
            tanggal_periode = datetime.strptime(periode_bulan + "-01", "%Y-%m-%d").date()

            with get_db_connection() as connection:
                with connection.cursor(row_factory=dict_row) as cur:
                    cur.execute(
                        """
                        SELECT p.id, k.harga
                        FROM pengguna p
                        JOIN kamar k ON p.kamar_id = k.id
                        WHERE p.id = %s
                        """,
                        (session["user_id"],),
                    )
                    data_penghuni = cur.fetchone()
                    if not data_penghuni:
                        hapus_gambar_upload(folder_bukti, nama_bukti)
                        flash("Data hunian tidak ditemukan.", "danger")
                        return redirect(url_for("pembayaran_penghuni"))

                    cur.execute(
                        """
                        SELECT id FROM pembayaran
                        WHERE pengguna_id = %s
                          AND periode_bulan = %s
                          AND status IN ('menunggu_verifikasi', 'lunas')
                        """,
                        (session["user_id"], tanggal_periode),
                    )
                    if cur.fetchone():
                        hapus_gambar_upload(folder_bukti, nama_bukti)
                        flash("Pembayaran untuk periode tersebut sudah diajukan atau lunas.", "warning")
                        return redirect(url_for("pembayaran_penghuni"))

                    cur.execute(
                        """
                        INSERT INTO pembayaran (
                            pengguna_id, jumlah, metode_pembayaran,
                            status, bukti_pembayaran, periode_bulan
                        )
                        VALUES (%s, %s, 'transfer', 'menunggu_verifikasi', %s, %s)
                        """,
                        (
                            session["user_id"],
                            data_penghuni["harga"],
                            nama_bukti,
                            tanggal_periode,
                        ),
                    )

            flash("Bukti pembayaran berhasil diunggah dan menunggu verifikasi Admin.", "success")
            return redirect(url_for("pembayaran_penghuni"))
        except ValueError:
            hapus_gambar_upload(folder_bukti, nama_bukti)
            flash("Format periode bulan tidak valid.", "danger")
        except Exception:
            hapus_gambar_upload(folder_bukti, nama_bukti)
            app.logger.exception("Kesalahan saat mengunggah bukti pembayaran")
            flash("Gagal menyimpan data pembayaran.", "danger")

    info_tagihan = None
    pengingat = None
    jatuh_tempo_berikutnya = None
    riwayat_pembayaran = []
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cur:
                perbarui_status_terlambat(cur)

                cur.execute(
                    """
                    SELECT p.tanggal_jatuh_tempo, k.nomor_kamar, k.harga
                    FROM pengguna p
                    JOIN kamar k ON p.kamar_id = k.id
                    WHERE p.id = %s
                    """,
                    (session["user_id"],),
                )
                info_tagihan = cur.fetchone()
                if info_tagihan and info_tagihan["tanggal_jatuh_tempo"]:
                    pengingat = cek_pengingat_jatuh_tempo(info_tagihan["tanggal_jatuh_tempo"])
                    jatuh_tempo_berikutnya = info_tagihan["tanggal_jatuh_tempo"] + timedelta(days=30)

                cur.execute(
                    """
                    SELECT id, jumlah, tanggal_pembayaran, metode_pembayaran,
                           status, bukti_pembayaran, periode_bulan, alasan_penolakan
                    FROM pembayaran
                    WHERE pengguna_id = %s
                    ORDER BY id DESC
                    """,
                    (session["user_id"],),
                )
                riwayat_pembayaran = cur.fetchall()
    except Exception:
        app.logger.exception("Kesalahan saat memuat riwayat pembayaran")
        flash("Gagal memuat data pembayaran.", "danger")

    return render_template(
        "pembayaran_penghuni.html",
        info_tagihan=info_tagihan,
        pengingat=pengingat,
        jatuh_tempo_berikutnya=jatuh_tempo_berikutnya,
        riwayat_pembayaran=riwayat_pembayaran,
    )


# F-ADM-05 & F-ADM-06: Verifikasi Pembayaran & Catat Tunai oleh Admin
@app.route("/admin/pembayaran", methods=["GET"])
@login_required
def admin_pembayaran():
    if not hanya_admin():
        return redirect(url_for("dashboard"))

    daftar_pembayaran = []
    penghuni_aktif = []
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cur:
                perbarui_status_terlambat(cur)

                cur.execute(
                    """
                    SELECT pb.id, pb.jumlah, pb.tanggal_pembayaran, pb.metode_pembayaran,
                           pb.status, pb.bukti_pembayaran, pb.periode_bulan, pb.alasan_penolakan,
                           pg.nama_lengkap AS nama_penghuni,
                           km.nomor_kamar
                    FROM pembayaran pb
                    JOIN pengguna pg ON pb.pengguna_id = pg.id
                    JOIN kamar km ON pg.kamar_id = km.id
                    ORDER BY
                        CASE pb.status
                            WHEN 'menunggu_verifikasi' THEN 1
                            WHEN 'terlambat' THEN 2
                            WHEN 'ditolak' THEN 3
                            ELSE 4
                        END,
                        pb.id DESC
                    """
                )
                daftar_pembayaran = cur.fetchall()

                cur.execute(
                    """
                    SELECT pg.id, pg.nama_lengkap, km.nomor_kamar, km.harga
                    FROM pengguna pg
                    JOIN kamar km ON pg.kamar_id = km.id
                    WHERE pg.status_akun IN ('aktif', 'pengajuan_keluar')
                    ORDER BY km.nomor_kamar ASC
                    """
                )
                penghuni_aktif = cur.fetchall()
    except Exception:
        app.logger.exception("Kesalahan saat memuat pembayaran admin")
        flash("Gagal memuat data pembayaran.", "danger")

    return render_template(
        "admin_pembayaran.html",
        daftar_pembayaran=daftar_pembayaran,
        penghuni_aktif=penghuni_aktif,
    )

@app.route("/admin/pembayaran/<int:pembayaran_id>/verifikasi", methods=["POST"])
@login_required
def verifikasi_pembayaran(pembayaran_id):
    if not hanya_admin():
        return redirect(url_for("dashboard"))

    aksi = request.form.get("aksi", "").strip()
    alasan_penolakan = request.form.get("alasan_penolakan", "").strip()

    if aksi not in ("setujui", "tolak"):
        flash("Aksi verifikasi tidak valid.", "danger")
        return redirect(url_for("admin_pembayaran"))

    if aksi == "tolak" and not alasan_penolakan:
        flash("Alasan penolakan wajib diisi agar penghuni dapat mengunggah ulang.", "warning")
        return redirect(url_for("admin_pembayaran"))

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cur:
                cur.execute(
                    """
                    SELECT id, pengguna_id, status
                    FROM pembayaran
                    WHERE id = %s
                    """,
                    (pembayaran_id,),
                )
                pembayaran = cur.fetchone()

                if not pembayaran:
                    flash("Data pembayaran tidak ditemukan.", "danger")
                    return redirect(url_for("admin_pembayaran"))

                if pembayaran["status"] == "lunas":
                    flash("Pembayaran ini sudah berstatus lunas.", "info")
                    return redirect(url_for("admin_pembayaran"))

                if aksi == "setujui":
                    cur.execute(
                        """
                        UPDATE pembayaran
                        SET status = 'lunas',
                            alasan_penolakan = NULL,
                            admin_id = %s
                        WHERE id = %s
                        """,
                        (session["user_id"], pembayaran_id),
                    )
                    cur.execute(
                        """
                        UPDATE pengguna
                        SET tanggal_jatuh_tempo = tanggal_jatuh_tempo + INTERVAL '30 days'
                        WHERE id = %s
                        """,
                        (pembayaran["pengguna_id"],),
                    )
                    flash("Pembayaran disetujui menjadi Lunas dan jatuh tempo diperpanjang 30 hari.", "success")
                else:
                    cur.execute(
                        """
                        UPDATE pembayaran
                        SET status = 'ditolak',
                            alasan_penolakan = %s,
                            admin_id = %s
                        WHERE id = %s
                        """,
                        (alasan_penolakan, session["user_id"], pembayaran_id),
                    )
                    flash("Bukti pembayaran ditolak beserta catatan alasan.", "warning")
    except Exception:
        app.logger.exception("Kesalahan saat verifikasi pembayaran")
        flash("Gagal memproses verifikasi pembayaran.", "danger")

    return redirect(url_for("admin_pembayaran"))

@app.route("/admin/pembayaran/tunai", methods=["POST"])
@login_required
def catat_pembayaran_tunai():
    if not hanya_admin():
        return redirect(url_for("dashboard"))

    pengguna_id = request.form.get("pengguna_id", "").strip()
    periode_bulan = request.form.get("periode_bulan", "").strip()

    if not pengguna_id.isdigit() or not periode_bulan:
        flash("Penghuni dan periode bulan wajib dipilih.", "danger")
        return redirect(url_for("admin_pembayaran"))

    try:
        tanggal_periode = datetime.strptime(periode_bulan + "-01", "%Y-%m-%d").date()

        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cur:
                cur.execute(
                    """
                    SELECT pg.id, km.harga
                    FROM pengguna pg
                    JOIN kamar km ON pg.kamar_id = km.id
                    WHERE pg.id = %s AND pg.status_akun != 'nonaktif'
                    """,
                    (int(pengguna_id),),
                )
                penghuni = cur.fetchone()
                if not penghuni:
                    flash("Data penghuni aktif tidak ditemukan.", "danger")
                    return redirect(url_for("admin_pembayaran"))

                cur.execute(
                    """
                    SELECT id, status FROM pembayaran
                    WHERE pengguna_id = %s
                    AND periode_bulan = %s
                    AND status IN ('menunggu_verifikasi', 'lunas')
                    """,
                    (int(pengguna_id), tanggal_periode),
                )
                pembayaran_ada = cur.fetchone()
                if pembayaran_ada:
                    if pembayaran_ada["status"] == "lunas":
                        flash("Pembayaran untuk periode tersebut sudah berstatus lunas.", "warning")
                    else:
                        flash(
                            "Ada bukti transfer untuk periode tersebut yang sedang menunggu verifikasi. Verifikasi atau tolak terlebih dahulu.",
                            "warning",
                        )
                    return redirect(url_for("admin_pembayaran"))

                cur.execute(
                    """
                    INSERT INTO pembayaran (
                        pengguna_id, jumlah, metode_pembayaran,
                        status, periode_bulan, admin_id
                    )
                    VALUES (%s, %s, 'tunai', 'lunas', %s, %s)
                    """,
                    (int(pengguna_id), penghuni["harga"], tanggal_periode, session["user_id"]),
                )
                cur.execute(
                    """
                    UPDATE pengguna
                    SET tanggal_jatuh_tempo = tanggal_jatuh_tempo + INTERVAL '30 days'
                    WHERE id = %s
                    """,
                    (int(pengguna_id),),
                )
        flash("Pembayaran tunai berhasil dicatat dan jatuh tempo diperpanjang 30 hari.", "success")
    except ValueError:
        flash("Format periode bulan tidak valid.", "danger")
    except Exception:
        app.logger.exception("Kesalahan saat mencatat pembayaran tunai")
        flash("Gagal mencatat pembayaran tunai.", "danger")

    return redirect(url_for("admin_pembayaran"))

# F-USR-10: Pengajuan Keluar Kos oleh Penghuni
@app.route("/keluar-kos", methods=["GET", "POST"])
@login_required
def ajukan_keluar_kos():
    if session.get("role") != "user":
        flash("Halaman ini khusus penghuni kos.", "danger")
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        alasan_keluar = request.form.get("alasan_keluar", "").strip()
        if not alasan_keluar:
            flash("Alasan keluar kos wajib diisi.", "danger")
            return redirect(url_for("ajukan_keluar_kos"))
        elif len(alasan_keluar) > 255:
            flash("Alasan keluar kos maksimal 255 karakter.", "danger")
            return redirect(url_for("ajukan_keluar_kos"))

        try:
            with get_db_connection() as connection:
                with connection.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE pengguna
                        SET status_akun = 'pengajuan_keluar',
                            alasan_keluar = %s
                        WHERE id = %s AND status_akun = 'aktif'
                        """,
                        (alasan_keluar, session["user_id"]),
                    )
                    berhasil_update = cur.rowcount > 0

            if berhasil_update:
                flash("Pengajuan keluar kos berhasil dikirim dan menunggu konfirmasi Admin.", "success")
            else:
                flash("Pengajuan keluar kos sudah dikirim sebelumnya atau akun tidak aktif.", "warning")
        except Exception:
            app.logger.exception("Kesalahan saat mengajukan keluar kos")
            flash("Gagal mengirim pengajuan keluar kos.", "danger")

        return redirect(url_for("ajukan_keluar_kos"))

    info_hunian = None
    pengingat = None
    bayar_pending = 0
    bayar_terlambat = 0
    keluhan_aktif = 0
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cur:
                perbarui_status_terlambat(cur)

                cur.execute(
                    """
                    SELECT k.nomor_kamar, k.harga, k.fasilitas,
                           p.tanggal_mulai_huni, p.tanggal_jatuh_tempo,
                           p.status_akun, p.alasan_keluar
                    FROM pengguna p
                    JOIN kamar k ON p.kamar_id = k.id
                    WHERE p.id = %s
                    """,
                    (session["user_id"],),
                )
                info_hunian = cur.fetchone()
                if info_hunian and info_hunian["tanggal_jatuh_tempo"]:
                    pengingat = cek_pengingat_jatuh_tempo(info_hunian["tanggal_jatuh_tempo"])

                cur.execute(
                    """
                    SELECT COUNT(*) AS total
                    FROM pembayaran
                    WHERE pengguna_id = %s AND status = 'menunggu_verifikasi'
                    """,
                    (session["user_id"],),
                )
                bayar_pending = cur.fetchone()["total"]

                cur.execute(
                    """
                    SELECT COUNT(*) AS total
                    FROM pembayaran
                    WHERE pengguna_id = %s AND status = 'terlambat'
                    """,
                    (session["user_id"],),
                )
                bayar_terlambat = cur.fetchone()["total"]

                cur.execute(
                    """
                    SELECT COUNT(*) AS total
                    FROM keluhan
                    WHERE pengguna_id = %s AND status IN ('belum_diperbaiki', 'proses')
                    """,
                    (session["user_id"],),
                )
                keluhan_aktif = cur.fetchone()["total"]
    except Exception:
        app.logger.exception("Kesalahan saat memuat halaman keluar kos")
        flash("Gagal memuat informasi hunian.", "danger")

    return render_template(
        "keluar_kos_penghuni.html",
        info_hunian=info_hunian,
        pengingat=pengingat,
        bayar_pending=bayar_pending,
        bayar_terlambat=bayar_terlambat,
        keluhan_aktif=keluhan_aktif,
    )


# F-ADM-07 & BR-09: Kelola Penghuni & Tutup Akun Penghuni Keluar
@app.route("/admin/penghuni", methods=["GET"])
@login_required
def admin_penghuni():
    if not hanya_admin():
        return redirect(url_for("dashboard"))

    daftar_penghuni = []
    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cur:
                cur.execute(
                    """
                    SELECT pg.id, pg.nama_lengkap, pg.username, pg.email, pg.no_hp,
                           pg.tanggal_mulai_huni, pg.tanggal_jatuh_tempo,
                           pg.status_akun, pg.alasan_keluar,
                           km.nomor_kamar
                    FROM pengguna pg
                    JOIN kamar km ON pg.kamar_id = km.id
                    ORDER BY
                        CASE pg.status_akun
                            WHEN 'pengajuan_keluar' THEN 1
                            WHEN 'aktif' THEN 2
                            ELSE 3
                        END,
                        km.nomor_kamar ASC
                    """
                )
                daftar_penghuni = cur.fetchall()
    except Exception:
        app.logger.exception("Kesalahan saat memuat daftar penghuni")
        flash("Gagal memuat data penghuni.", "danger")

    return render_template("admin_penghuni.html", daftar_penghuni=daftar_penghuni)


@app.route("/admin/penghuni/<int:pengguna_id>/nonaktifkan", methods=["POST"])
@login_required
def nonaktifkan_penghuni(pengguna_id):
    if not hanya_admin():
        return redirect(url_for("dashboard"))

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cur:
                cur.execute(
                    """
                    SELECT id, kamar_id, status_akun
                    FROM pengguna
                    WHERE id = %s
                    """,
                    (pengguna_id,),
                )
                penghuni = cur.fetchone()

                if not penghuni:
                    flash("Data penghuni tidak ditemukan.", "danger")
                    return redirect(url_for("admin_penghuni"))

                if penghuni["status_akun"] == "nonaktif":
                    flash("Akun penghuni sudah berstatus nonaktif.", "info")
                    return redirect(url_for("admin_penghuni"))

                cur.execute(
                    """
                    UPDATE pengguna
                    SET status_akun = 'nonaktif'
                    WHERE id = %s
                    """,
                    (pengguna_id,),
                )
                cur.execute(
                    """
                    UPDATE kamar
                    SET status = 'kosong'
                    WHERE id = %s
                    """,
                    (penghuni["kamar_id"],),
                )
        flash("Akun penghuni berhasil ditutup dan status kamar kembali kosong.", "success")
    except Exception:
        app.logger.exception("Kesalahan saat menonaktifkan penghuni")
        flash("Gagal menutup akun penghuni.", "danger")

    return redirect(url_for("admin_penghuni"))

# Logout
@app.route("/logout")
def logout():
    session.clear()
    flash("Anda telah keluar dari sistem.", "info")
    return redirect(url_for("login"))