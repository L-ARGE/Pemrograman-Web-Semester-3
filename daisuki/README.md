# DAIsuki (Flask + PostgreSQL)

## Cara menjalankan
1. Buat database `PWP_DB` di PostgreSQL (port 5050).
2. Di pgAdmin (Query Tool), jalankan berurutan:
   1. `schema_pengguna.sql`  (membuat tabel)
   2. `penyesuaian.sql`      (tambah kolom no_hp, password admin jadi TEXT)
   3. `data_contoh.sql`      (opsional: kamar, admin, token contoh)
3. Install: `pip install -r requirements.txt`
4. Jalankan: `python routes.py`
5. Buka http://127.0.0.1:5000

## Akun dan token contoh (dari data_contoh.sql)
- Admin: `admin@daisuki.com` / `admin123`
- Token registrasi: `DAI-7F3A-92B1` (email `budi@email.com`, kamar A2)

## Halaman
- `/` landing page, `/login`, `/register`, `/dashboard`, `/logout`
- `POST /api/login` (JSON: email, password)
