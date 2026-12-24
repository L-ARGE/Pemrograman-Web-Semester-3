// Data sementara (nanti bagian backend bisa mengganti ini dengan data dari server)
const NOMOR_WA = "6281200000000";

const tipeKamar = [{ nama: "standar", harga: 800000 }];

const kamar = [
  { kode: "A1", tipe: "standar", harga: 800000, kosong: true },
  { kode: "A2", tipe: "standar", harga: 800000, kosong: true },
  { kode: "A3", tipe: "standar", harga: 800000, kosong: true },
  { kode: "A4", tipe: "standar", harga: 800000, kosong: true },
  { kode: "B1", tipe: "standar", harga: 800000, kosong: true },
  { kode: "B2", tipe: "standar", harga: 800000, kosong: true },
  { kode: "B3", tipe: "standar", harga: 800000, kosong: true },
  { kode: "B4", tipe: "standar", harga: 800000, kosong: true },
];

const fasilitas = [
  {
    ikon: "bi-wifi",
    nama: "Wi-Fi Kencang",
    desk: "Internet cepat untuk kuliah daring dan tugas di semua kamar.",
  },
  {
    ikon: "bi-house-heart",
    nama: "Kamar Bersih",
    desk: "Kasur, lemari, dan meja belajar siap pakai.",
  },
  {
    ikon: "bi-p-circle",
    nama: "Parkir Luas",
    desk: "Parkir motor di dalam area kos dan diawasi.",
  },
  {
    ikon: "bi-shield-check",
    nama: "Aman 24 Jam",
    desk: "CCTV dan pintu gerbang yang dikunci malam hari.",
  },
  {
    ikon: "bi-cup-hot",
    nama: "Dapur Bersama",
    desk: "Kompor, kulkas, dan dispenser untuk semua penghuni.",
  },
  {
    ikon: "bi-geo-alt",
    nama: "Dekat Kampus",
    desk: "Cukup jalan kaki atau naik motor sebentar.",
  },
];

const langkah = [
  { judul: "Lihat Kamar", desk: "Cek kamar berstatus kosong di halaman ini." },
  {
    judul: "Hubungi Pemilik",
    desk: "Chat WhatsApp, lalu sepakati kamar dan pembayaran awal.",
  },
  {
    judul: "Kirim Bukti Bayar",
    desk: "Kirim bukti pembayaran awal ke pemilik lewat WhatsApp.",
  },
  {
    judul: "Terima Token",
    desk: "Pemilik membuat token dan mengirimnya ke emailmu.",
  },
  { judul: "Registrasi", desk: "Isi data diri dan kode token dari pemilik, lalu login." },
];
