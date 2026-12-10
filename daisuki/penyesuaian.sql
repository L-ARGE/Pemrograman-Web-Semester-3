-- Jalankan SETELAH schema_pengguna.sql (2 perubahan kecil yang dibutuhkan aplikasi)

-- 1. Form registrasi punya isian Nomor HP, tapi tabel pengguna belum punya kolomnya
ALTER TABLE pengguna ADD COLUMN IF NOT EXISTS no_hp VARCHAR(20);

-- 2. Password yang di-hash panjangnya +-160 karakter, jadi VARCHAR(100) tidak cukup
ALTER TABLE admin ALTER COLUMN password TYPE TEXT;
