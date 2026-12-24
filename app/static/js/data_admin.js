// Pusat data. Nanti fungsi load/save bisa diganti dengan fetch ke database.
const KEY = 'ekos-data';
const INFO_KELUHAN = { 1:['Keran','Keran menetes terus sejak Senin dan lantai kamar mandi basah.'], 2:['Listrik','Lampu di koridor depan kamar mati sejak malam kemarin.'],
  3:['Pintu','Kunci pintu macet dan harus ditekan beberapa kali.'], 4:['Internet','Wi-Fi di lantai 2 tidak bisa tersambung.'], 5:['AC','AC mengeluarkan bunyi berisik saat dinyalakan.'] };
function dataAwal() {
  const harga = { Hemat: 700000, Standar: 1000000, Nyaman: 1400000 };
  const tipe = ['Hemat','Standar','Nyaman'];
  const huni = { A1:'Andi Pratama', A3:'Dewi Anggraini', A4:'Citra Lestari', A6:'Fitri Handayani', B1:'Eko Saputra', B2:'Budi Santoso', B5:'Gita Maharani', B6:'Rina Putri' };
  const kode = ['A1','A2','A3','A4','A5','A6','A7','A8','B1','B2','B3','B4','B5','B6','B7'];
  // Tipe mengikuti tabel instruksi
  const urut = [0,1,2,0,1,2,0,1,2,0,1,2,0,2,1];
  const kamar = kode.map((k,i) => ({ kode:k, tipe:tipe[urut[i]], harga:harga[tipe[urut[i]]], status: huni[k] ? 'Terisi' : 'Kosong' }));
  const mulai = { A1:'2026-08-01', A3:'2026-07-05', A4:'2026-09-10', A6:'2026-04-12', B1:'2026-06-20', B2:'2026-05-15', B5:'2026-10-08', B6:'2026-03-03' };
  const penghuni = Object.keys(huni).map((k,i) => ({ id:i+1, nama:huni[k], kamar:k, mulai:mulai[k] }));
  const bayar = (id,k,status,metode='Transfer',bulan='2026-12') => ({ id, nama:huni[k], kamar:k, bulan, jumlah:kamar.find(x=>x.kode===k).harga, metode, status });
  const token = (kode,email,k,dibuat,sampai,status) => ({ kode,email,kamar:k,dibuat,sampai,status });
  const keluhan = (id,k,judul,dibuat,foto,status) => ({ id,kamar:k,judul,dibuat,foto,status,kategori:INFO_KELUHAN[id][0],deskripsi:INFO_KELUHAN[id][1],catatan:'',selesai:null });
  return {
    kamar, penghuni,
    pembayaran: [ bayar(1,'B2','Menunggu Verifikasi'), bayar(2,'A4','Menunggu Verifikasi'), bayar(3,'B5','Menunggu Verifikasi'),
      bayar(4,'A3','Belum Dibayar','Tunai'), bayar(5,'A1','Lunas'), bayar(6,'B1','Terlambat','Transfer','2026-11'),
      bayar(7,'B6','Lunas'), bayar(8,'A6','Lunas','Tunai') ],
    token: [ token('KOS-7F3A-92B1','rina@mail.com','B6','2026-12-01','2026-12-08','Terpakai'),
      token('KOS-K29D-41AC','hadi@mail.com','A2','2026-12-07','2026-12-14','Aktif'),
      token('KOS-91PQ-77XE','sari@mail.com','B4','2026-12-05','2026-12-12','Aktif'),
      token('KOS-B3M8-20ZT','ilham@mail.com','A5','2026-11-20','2026-11-27','Kedaluwarsa'),
      token('KOS-X5C1-66DW','putra@mail.com','B1','2026-11-10','2026-11-17','Terpakai') ],
    keluhan: [ keluhan(1,'B2','Keran kamar mandi bocor','2026-12-08',3,'Proses'), keluhan(2,'A4','Lampu koridor mati','2026-12-09',1,'Belum Diperbaiki'),
      keluhan(3,'A1','Pintu kamar susah dikunci','2026-12-07',2,'Belum Diperbaiki'), keluhan(4,'B5','Wi-Fi lantai 2 mati','2026-12-02',1,'Selesai'),
      keluhan(5,'A6','AC berisik','2026-11-28',1,'Selesai') ],
    pengajuan: [ { nama:'Rina Putri', kamar:'B6', diajukan:'2026-12-08', keluar:'2026-12-31', alasan:'Lulus kuliah dan pindah kota' } ]
  };
}
function saveData(d) { localStorage.setItem(KEY, JSON.stringify(d)); }
function getData() {
  try { const d = JSON.parse(localStorage.getItem(KEY)); if (d) return d; } catch (e) {}
  const d = dataAwal(); saveData(d); return d;
}
// Satu pintu untuk tambah, ubah, hapus: updateData(d => { ... })
function updateData(ubah) { const d = getData(); ubah(d); saveData(d); }
function resetData() { saveData(dataAwal()); }
