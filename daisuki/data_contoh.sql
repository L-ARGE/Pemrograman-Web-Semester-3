-- Data contoh untuk mencoba aplikasi
-- Jalankan setelah schema_pengguna.sql dan penyesuaian.sql

-- Kamar (sama seperti static/js/data.js, semua kosong)
INSERT INTO kamar (nomor_kamar, harga, status) VALUES
 ('A1', 700000, 'kosong'),
 ('A2', 1000000, 'kosong'),
 ('A3', 1400000, 'kosong'),
 ('A4', 700000, 'kosong'),
 ('B1', 1000000, 'kosong'),
 ('B2', 1400000, 'kosong'),
 ('B3', 700000, 'kosong'),
 ('B4', 1000000, 'kosong')
ON CONFLICT (nomor_kamar) DO NOTHING;

-- Akun admin: login dengan  admin@daisuki.com / admin123  (segera ganti!)
INSERT INTO admin (username, password) VALUES
 ('admin@daisuki.com', 'scrypt:32768:8:1$jsmWDrxwknJYQm8r$f6bbc5411ea010c790de6634de4f527545ac79be63745dfc04bbe679ecf3714f013776895e30b646b07c88fc984f37b8bafd954b07ea1ab58a5deab22fd34b7d')
ON CONFLICT (username) DO NOTHING;

-- Token contoh untuk budi@email.com di kamar A2 (berlaku 7 hari)
INSERT INTO token_registrasi (token, email, kamar_id, admin_id, berlaku_sampai)
SELECT 'DAI-7F3A-92B1', 'budi@email.com', k.id, a.id, NOW() + INTERVAL '7 days'
FROM kamar k, admin a
WHERE k.nomor_kamar = 'A2' AND a.username = 'admin@daisuki.com'
ON CONFLICT (token) DO NOTHING;
