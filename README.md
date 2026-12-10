# DAIsuki — Sistem Informasi & Manajemen Kos

Aplikasi web berbasis **Flask** dan **PostgreSQL** untuk mengelola operasional kos putra dan putri, mulai dari pemantauan status ketersediaan kamar secara langsung, registrasi penghuni berbasis token dari pemilik kos, pencatatan pembayaran sewa bulanan, hingga pelaporan keluhan disertai foto bukti.

## Fitur Utama

- **Halaman Publik & Calon Penghuni**
  - Melihat ringkasan jumlah kamar kosong dan kamar terisi secara langsung.
  - Memfilter daftar kamar berdasarkan status (_Semua_, _Kosong_, _Terisi_).
  - Terhubung langsung dengan pemilik kos melalui WhatsApp untuk pemesanan kamar.
  - Registrasi akun penghuni menggunakan token validasi dari pemilik kos.
- **Penghuni Kos**
  - Melakukan pencatatan dan konfirmasi pembayaran sewa kamar.
  - Mengajukan laporan keluhan fasilitas beserta unggahan foto bukti dan memantau status penanganannya.
- **Pemilik / Admin Kos**
  - Mengelola data kamar dan memperbarui status ketersediaan kamar.
  - Membuat token registrasi untuk calon penghuni baru.
  - Memverifikasi pembayaran dan menindaklanjuti keluhan penghuni.

## Teknologi yang Digunakan

- **Backend:** Python 3, Flask
- **Database:** PostgreSQL (`psycopg`)
- **Frontend:** HTML5 (Jinja2), CSS3, JavaScript
- **Konfigurasi Lingkungan:** `python-dotenv`

## Struktur Proyek

```text
Pemrograman-Web-Semester-3/
├── app/
│   ├── static/          # Aset CSS, JavaScript, dan gambar
│   ├── templates/       # Template halaman HTML (Jinja2)
│   ├── __init__.py      # Inisialisasi aplikasi Flask & konfigurasi
│   └── routes.py        # Definisi rute halaman, autentikasi, dan logika aplikasi
├── .env.example         # Contoh variabel lingkungan untuk konfigurasi lokal
├── .gitignore           # Daftar file/folder yang diabaikan oleh Git
├── config.py            # Pembacaan konfigurasi dari file .env
├── database.py          # Fungsi koneksi ke database PostgreSQL
├── requirements.txt     # Daftar library Python yang dibutuhkan
├── run.py               # File utama untuk menjalankan server Flask
└── sql.sql              # Skema tabel dan relasi database PostgreSQL
```
