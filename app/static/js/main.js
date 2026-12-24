// Mengubah angka jadi format rupiah, contoh: 700000 -> Rp 700.000
function rupiah(angka) {
  return "Rp " + Number(angka).toLocaleString("id-ID");
}

// Mengubah karakter khusus menjadi teks biasa agar aman ditampilkan
function escapeHtml(teks) {
  return String(teks ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

// Ambil data dari backend Flask (PostgreSQL), fallback ke data.js jika dibuka statis
const serverData = window.DATA_SERVER || {};
const nomorWaAktif = serverData.nomorWa || NOMOR_WA;
const dataKamar = Array.isArray(serverData.kamar)
  ? serverData.kamar.map(function (item) {
      return {
        kode: item.nomor_kamar,
        tipe: item.tipe || "Standar",
        fasilitas: item.fasilitas || "",
        harga: Number(item.harga) || 0,
        kosong: item.status === "kosong",
      };
    })
  : kamar;

// ===== 1. Ringkasan jumlah kamar di hero =====
const jumlahKosong = dataKamar.filter(function (k) { return k.kosong; }).length;
document.getElementById("jmlKosong").textContent = String(jumlahKosong).padStart(2, "0");
document.getElementById("jmlTerisi").textContent = String(dataKamar.length - jumlahKosong).padStart(2, "0");
document.getElementById("jmlTotal").textContent = dataKamar.length;

const pesanHero = encodeURIComponent("Halo Admin, saya ingin menanyakan ketersediaan kamar kos.");
document.getElementById("linkWaHero").href = "https://wa.me/" + nomorWaAktif + "?text=" + pesanHero;

// ===== 2. Daftar kamar =====
const daftarKamar = document.getElementById("daftarKamar");
daftarKamar.innerHTML = "";

if (dataKamar.length === 0) {
  daftarKamar.innerHTML =
    '<div class="col-12 text-center text-secondary py-4">Belum ada data kamar di database.</div>';
} else {
  let htmlKamar = "";
  dataKamar.forEach(function (k) {
    const status = k.kosong ? "kosong" : "terisi";
    const pesanKamar = encodeURIComponent(
      "Halo Admin, saya tertarik dengan kamar " + k.kode + ". Apakah masih tersedia?"
    );
    const infoFasilitas = k.fasilitas
      ? '<p class="small text-secondary mb-1 text-truncate" title="' +
        escapeHtml(k.fasilitas) +
        '">' +
        escapeHtml(k.fasilitas) +
        "</p>"
      : "";
    const aksi = k.kosong
      ? '<a class="link-kecil" target="_blank" rel="noopener noreferrer" href="https://wa.me/' +
        encodeURIComponent(nomorWaAktif) +
        "?text=" +
        pesanKamar +
        '">HUBUNGI VIA WHATSAPP</a>'
      : '<span class="link-kecil text-secondary">SUDAH TERISI</span>';

    htmlKamar +=
      '<div class="col-6 col-lg-3 item-kamar" data-status="' + status + '">' +
        '<div class="kartu-kamar">' +
          '<span class="badge-status ' + status + '">' + status.toUpperCase() + "</span>" +
          '<div class="isi">' +
            '<h5 class="fw-bold mb-0">KAMAR ' + escapeHtml(k.kode) + "</h5>" +
            '<p class="small mb-1">Tipe ' + escapeHtml(k.tipe) + " · " + rupiah(k.harga) + " / bulan</p>" +
            infoFasilitas +
            aksi +
          "</div>" +
        "</div>" +
      "</div>";
  });
  daftarKamar.innerHTML = htmlKamar;
}

// ===== 3. Fasilitas =====
const daftarFasilitas = document.getElementById("daftarFasilitas");
fasilitas.forEach(function (f) {
  daftarFasilitas.innerHTML +=
    '<div class="col-md-4 p-4 sel-fasilitas">' +
      '<i class="bi ' + f.ikon + ' fs-3 aksen"></i>' +
      '<h6 class="fw-bold mt-3">' + f.nama.toUpperCase() + "</h6>" +
      '<p class="small text-secondary mb-0">' + f.desk + "</p>" +
    "</div>";
});

// ===== 4. Tipe kamar =====
const daftarTipe = document.getElementById("daftarTipe");
tipeKamar.forEach(function (t) {
  daftarTipe.innerHTML +=
    '<div class="col-md-4"><div class="kartu-tipe">' +
      '<div class="foto"></div><div class="p-3">' +
      '<h5 class="fw-bold">TIPE ' + t.nama.toUpperCase() + "</h5>" +
      '<p class="aksen fw-bold mb-2">' + rupiah(t.harga) + " / bulan</p>" +
      '<p class="small text-secondary">Listrik, air, dan Wi-Fi sudah termasuk.</p>' +
      '<a href="#status" class="link-kecil" data-pilih-tipe="' + t.nama + '">LIHAT KAMAR KOSONG</a>' +
    "</div></div></div>";
});

// ===== 5. Cara menjadi penghuni =====
const daftarLangkah = document.getElementById("daftarLangkah");
langkah.forEach(function (l, i) {
  daftarLangkah.innerHTML +=
    '<div class="col-6 col-md mb-3">' +
      '<div class="nomor">' + String(i + 1).padStart(2, "0") + "</div>" +
      '<h6 class="fw-bold">' + l.judul.toUpperCase() + "</h6>" +
      '<p class="small text-secondary">' + l.desk + "</p>" +
    "</div>";
});

// ===== 6. Filter status kamar =====
const tombolFilter = document.querySelectorAll("#filterKamar button");

function terapkanFilter(status) {
  tombolFilter.forEach(function (t) {
    t.classList.toggle("active", t.dataset.filter === status);
  });
  document.querySelectorAll(".item-kamar").forEach(function (item) {
    const tampil = status === "semua" || item.dataset.status === status;
    item.style.display = tampil ? "" : "none";
  });
}

tombolFilter.forEach(function (tombol) {
  tombol.addEventListener("click", function () { terapkanFilter(tombol.dataset.filter); });
});

document.querySelectorAll("[data-pilih-tipe]").forEach(function (link) {
  link.addEventListener("click", function () { terapkanFilter("kosong"); });
});