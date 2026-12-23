# DAIsuki (E-Kos) — Sistem Manajemen Operasional & Keluhan Rumah Kos

Aplikasi web berbasis **Python Flask** dan **PostgreSQL** untuk mengelola operasional rumah kos secara terpusat dengan dua peran pengguna utama, yaitu **Pemilik Kos (Admin)** dan **Penghuni Kos (User)**.

---

## 1. Ringkasan Proyek

| Aspek | Keterangan |
| :--- | :--- |
| **Nama Sistem** | DAIsuki / E-Kos: Sistem Manajemen Operasional & Keluhan Rumah Kos |
| **Jenis Aplikasi** | Aplikasi web berbasis peran pengguna untuk Admin dan User |
| **Teknologi** | Python Flask, HTML + Bootstrap 5 dengan Jinja2, PostgreSQL |
| **Pengguna** | Pemilik Kos (Admin) dan Penghuni Kos (User) |
| **Studi Kasus** | Tugas Besar Pemrograman Web Praktik |

---

## 2. Latar Belakang Masalah dan Solusi

### Kondisi Saat Ini
Pengelolaan operasional kos secara manual melalui buku catatan atau grup pesan sering menyebabkan data pembayaran sewa sulit ditelusuri, ketersediaan kamar tidak terpusat, serta laporan kerusakan fasilitas terlewat atau lambat ditangani.

### Identifikasi Masalah dan Solusi

| Masalah Operasional | Dampak | Solusi di DAIsuki (E-Kos) |
| :--- | :--- | :--- |
| Keluhan fasilitas dicatat di buku atau grup chat | Keluhan tenggelam dan penanganan lambat | Sistem tiket keluhan disertai foto bukti dan pelacakan status |
| Pembayaran sewa dicatat manual | Rekap sulit, penghuni lupa jatuh tempo, rawan sengketa | Pengingat pembayaran, unggah bukti bayar, dan riwayat tersimpan |
| Ketersediaan kamar tidak terpusat | Calon penghuni bertanya berulang kali kepada pemilik | Halaman publik yang menampilkan status kamar secara langsung |
| Pendaftaran penghuni tidak terkontrol | Pihak yang belum membayar dapat mengaku sebagai penghuni | Registrasi dibatasi menggunakan token dari Admin setelah pembayaran awal |
| Data penghuni keluar tidak sinkron | Akun lama masih aktif dan status kamar tidak diperbarui | Fitur pengajuan keluar kos dan penghapusan akun oleh Admin |

---

## 3. Tujuan dan Ruang Lingkup

### Tujuan
- Mendigitalkan pencatatan status kamar, pembayaran sewa bulanan, dan keluhan fasilitas.
- Memastikan setiap laporan keluhan tercatat rapi, memiliki foto bukti, dan status penanganannya dapat dipantau penghuni.
- Mengurangi keterlambatan pembayaran melalui pengingat sebelum tanggal jatuh tempo.
- Membatasi pembuatan akun penghuni hanya bagi calon penghuni yang telah melunasi pembayaran awal.

### Dalam Lingkup
- Halaman publik informasi dan status ketersediaan kamar.
- Registrasi akun penghuni berbasis token serta autentikasi berbasis peran.
- Pelaporan keluhan fasilitas dengan unggahan foto bukti.
- Pengingat jatuh tempo, unggahan bukti bayar non-tunai, serta pencatatan pembayaran tunai.
- Pengelolaan kamar, pembuatan token registrasi, verifikasi pembayaran, penanganan keluhan, dan penonaktifan akun penghuni keluar oleh Admin.

### Di Luar Lingkup
- Integrasi *payment gateway* otomatis.
- Aplikasi *mobile* native dan fitur obrolan waktu nyata.
- Tanda tangan kontrak digital.
- Dukungan banyak pemilik atau banyak lokasi cabang kos.

---

## 4. Pembagian Hak Akses Pengguna

| Kemampuan | Pengunjung | User (Penghuni) | Admin (Pemilik) |
| :--- | :---: | :---: | :---: |
| Melihat daftar dan status kamar | ✓ | ✓ | ✓ |
| Menghubungi pemilik via WhatsApp | ✓ | ✓ | – |
| Registrasi akun dengan token | ✓ | – | – |
| Login ke sistem | – | ✓ | ✓ |
| Membuat keluhan dan memantau statusnya | ✗ | ✓ | ✗ |
| Melihat pengingat, mengirim bukti, dan melihat riwayat bayar | ✗ | ✓ | ✗ |
| Mengajukan keluar kos | ✗ | ✓ | ✗ |
| Mengelola data dan status kamar | ✗ | ✗ | ✓ |
| Membuat dan mengirim token registrasi | ✗ | ✗ | ✓ |
| Mengelola semua keluhan dan mengubah statusnya | ✗ | ✗ | ✓ |
| Memverifikasi bukti pembayaran seluruh penghuni | ✗ | ✗ | ✓ |
| Menghapus akun User yang keluar kos | ✗ | ✗ | ✓ |

> **Prinsip Akses:** Penghuni hanya dapat membaca dan mengubah data miliknya sendiri. Akun Admin dibuat langsung melalui pengisian awal basis data dan tidak tersedia pada halaman registrasi publik. Seluruh halaman User dan Admin dilindungi pemeriksaan sesi dan peran di sisi server.

---

## 5. Daftar Fitur Fungsional

### Pengunjung
| ID | Fitur | Keterangan |
| :--- | :--- | :--- |
| `F-PUB-01` | Daftar & Status Kamar | Melihat daftar kamar beserta status kosong atau terisi |
| `F-PUB-02` | Tautan WhatsApp Pemilik | Menghubungi nomor WhatsApp pemilik kos untuk pemesanan kamar |

### User (Penghuni Kos)
| ID | Fitur | Keterangan |
| :--- | :--- | :--- |
| `F-USR-01` | Registrasi | Mengisi nama lengkap, nomor HP, email, password, token dari Admin, dan kamar yang ditempati |
| `F-USR-02` | Login & Logout | Autentikasi pengguna ke dalam sistem |
| `F-USR-03` | Dashboard Penghuni | Ringkasan kamar, tanggal jatuh tempo, status pembayaran terakhir, dan keluhan aktif |
| `F-USR-04` | Membuat Keluhan | Mengirim judul, deskripsi, dan foto bukti kerusakan maksimal 3 foto dengan ukuran maksimal 3 MB |
| `F-USR-05` | Memantau Status Keluhan | Melihat perkembangan status *Belum Diperbaiki*, *Proses*, atau *Selesai* beserta catatan Admin |
| `F-USR-06` | Pengingat Pembayaran | Notifikasi pembayaran mulai 7 hari sebelum tanggal jatuh tempo |
| `F-USR-07` | Mengirim Bukti Bayar | Mengunggah bukti transfer untuk pembayaran non-tunai |
| `F-USR-08` | Pembayaran Tunai | Pembayaran langsung kepada Admin untuk dicatat dan diterbitkan struk |
| `F-USR-09` | Riwayat Pembayaran | Melihat daftar riwayat pembayaran per bulan beserta status verifikasinya |
| `F-USR-10` | Keluar Kos | Mengajukan berhenti menyewa kamar agar Admin dapat menutup akun |

### Admin (Pemilik Kos)
| ID | Fitur | Keterangan |
| :--- | :--- | :--- |
| `F-ADM-01` | Login Admin | Autentikasi khusus pemilik kos |
| `F-ADM-02` | Mengelola Status Kamar | Menambah data kamar serta menandai status kamar kosong atau terisi |
| `F-ADM-03` | Membuat Token Registrasi | Menerbitkan token yang terikat pada email dan kamar tertentu setelah pembayaran awal sah |
| `F-ADM-04` | Mengelola Keluhan | Melihat detail dan foto keluhan, mengubah status penanganan, serta menambahkan catatan |
| `F-ADM-05` | Melihat Bukti Pembayaran | Memeriksa bukti transfer yang diunggah oleh penghuni |
| `F-ADM-06` | Verifikasi Pembayaran | Menyetujui atau menolak bukti bayar serta mencatat pembayaran tunai |
| `F-ADM-07` | Menghapus Akun User | Menutup akun penghuni yang keluar sehingga status kamar kembali kosong |
| `F-ADM-08` | Dashboard Ringkasan | Menampilkan jumlah kamar kosong, pembayaran menunggu verifikasi, dan keluhan aktif |

---

## 6. Alur Kerja Utama Sistem

### Alur Penempatan Kamar
1. Calon penghuni membuka halaman publik untuk melihat kamar yang berstatus kosong lalu menghubungi pemilik kos melalui WhatsApp.
2. Kesepakatan dan pembayaran awal dilakukan di luar sistem, kemudian calon penghuni mengirimkan bukti transfer melalui WhatsApp.
3. Admin memeriksa bukti pembayaran dan membuat token registrasi yang terikat pada email serta kamar calon penghuni.
4. Calon penghuni mengisi formulir registrasi beserta kode token yang diterima.
5. Sistem memvalidasi keaktifan token, kecocokan email dan kamar, serta ketersediaan kamar. Jika valid, akun User dibuat dengan password ter-hash, token ditandai terpakai, status kamar berubah menjadi terisi, dan tanggal mulai huni dicatat.

### Siklus Pembayaran Sewa Bulanan
1. Sistem menetapkan tanggal jatuh tempo bulanan berdasarkan tanggal mulai huni dan menampilkan pengingat mulai 7 hari sebelumnya.
2. Penghuni melakukan pembayaran non-tunai dengan mengunggah bukti transfer atau membayar tunai secara langsung kepada Admin.
3. Admin memeriksa bukti pembayaran untuk disetujui menjadi **Lunas** atau ditolak disertai alasan agar penghuni dapat mengunggah ulang.
4. Jika melewati jatuh tempo tanpa pelunasan, status tagihan otomatis berubah menjadi **Terlambat**.

### Alur Pelaporan Keluhan
1. Penghuni mengisi formulir keluhan disertai maksimal 3 foto bukti berformat gambar dengan ukuran maksimal 3 MB.
2. Tiket keluhan tersimpan dengan status awal **Belum Diperbaiki**.
3. Admin meninjau laporan dan mengubah status menjadi **Proses** saat perbaikan berjalan, lalu **Selesai** setelah perbaikan tuntas disertai catatan penanganan.

### Alur Keluar Kos
1. Penghuni mengajukan permohonan keluar kos melalui akun masing-masing.
2. Admin memeriksa kelengkapan kewajiban pembayaran serta kondisi fisik kamar, kemudian menghapus akun penghuni sehingga kamar kembali berstatus kosong di halaman publik.

---

## 7. Aturan Bisnis

| Kode | Aturan Bisnis |
| :--- | :--- |
| `BR-01` | Akun User hanya dapat dibuat menggunakan token valid yang diterbitkan oleh Admin. |
| `BR-02` | Satu token hanya berlaku satu kali pakai, terikat pada satu email dan satu kamar, serta memiliki batas waktu berlaku. |
| `BR-03` | Satu kamar hanya dapat dihuni oleh satu akun User aktif pada waktu bersamaan. |
| `BR-04` | Satu laporan keluhan memuat maksimal 3 foto dengan ukuran maksimal 3 MB. |
| `BR-05` | Pengingat pembayaran mulai ditampilkan 7 hari sebelum tanggal jatuh tempo. |
| `BR-06` | Status keluhan bergerak berurutan dari *Belum Diperbaiki*, *Proses*, hingga *Selesai*. |
| `BR-07` | User hanya dapat mengakses data keluhan dan riwayat pembayaran miliknya sendiri. |
| `BR-08` | Password pengguna wajib disimpan dalam bentuk hash dan tidak pernah dalam bentuk teks asli. |
| `BR-09` | Penghapusan akun User yang keluar kos otomatis mengembalikan status kamar menjadi kosong. |

---

## 8. Struktur Proyek

```text
Pemrograman-Web-Semester-3/
├── app/
│   ├── static/          # Aset CSS, JavaScript, gambar, dan folder unggahan berkas
│   ├── templates/       # Template halaman HTML dengan Jinja2
│   ├── __init__.py      # Inisialisasi aplikasi Flask dan konfigurasi
│   ├── decorators.py    # Decorator pemeriksaan sesi login pengguna
│   ├── routes.py        # Definisi rute halaman, API, autentikasi, dan logika aplikasi
│   └── utils.py         # Fungsi pembantu validasi unggahan, pengingat, dan status tagihan
├── .env.example         # Contoh variabel lingkungan untuk konfigurasi lokal
├── .gitignore           # Daftar berkas dan folder yang diabaikan oleh Git
├── README.md            # Dokumentasi proyek dan spesifikasi sistem
├── config.py            # Pembacaan konfigurasi dari berkas .env
├── database.py          # Fungsi koneksi ke database PostgreSQL
├── db_kost.sql          # Skema tabel dan relasi database PostgreSQL
├── requirements.txt     # Daftar pustaka Python yang dibutuhkan
├── run.py               # Berkas utama untuk menjalankan server Flask
└── seed.py              # Skrip pengisian data awal akun Admin dan kamar contoh
