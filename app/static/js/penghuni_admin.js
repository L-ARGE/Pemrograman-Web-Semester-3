let aktif = null; // kode kamar pengajuan yang sedang dibuka
const gaya = { Lunas:'white', 'Menunggu Verifikasi':'outline', Terlambat:'acc', Ditolak:'acc', 'Belum Dibayar':'acc' };

function terakhir(d, h) { // pembayaran terbaru milik penghuni ini
  return d.pembayaran.filter(p => p.nama === h.nama && p.kamar === h.kamar).sort((a, b) => b.bulan.localeCompare(a.bulan) || b.id - a.id)[0];
}
const hari = h => new Date(h.mulai).getDate();

function render() {
  const d = getData();
  if (!d.pengajuan.some(p => p.kamar === aktif)) aktif = d.pengajuan[0]?.kamar || null;
  $('#banner').innerHTML = d.pengajuan.length ? `<b>${d.pengajuan.length} pengajuan keluar kos</b>` +
    d.pengajuan.map(p => `<span>${p.nama} (${p.kamar}) mengajukan keluar kos untuk ${tanggal(p.keluar)}.</span>`).join('<br>') : '';
  $('#rows').innerHTML = d.penghuni.map(h => {
    const p = terakhir(d, h);
    return `<tr><td>${h.nama}</td><td>${h.kamar}</td><td>${tanggal(h.mulai)}</td><td>Setiap tgl ${hari(h)}</td>
    <td>${p ? `<span class="btn ${gaya[p.status]}">${p.status}</span>` : '-'}</td><td><button class="btn" data-detail="${h.kamar}">Detail</button></td></tr>`;
  }).join('') || '<tr><td colspan="6">Belum ada penghuni.</td></tr>';

  const p = d.pengajuan.find(x => x.kamar === aktif);
  if (!p) {
    $('#keluar').innerHTML = '<div class="head"><h2>Pengajuan Keluar Kos</h2></div><p class="empty">Tidak ada pengajuan keluar kos.</p>';
    $('#tl').innerHTML = '';
    return;
  }
  const k = d.kamar.find(x => x.kode === p.kamar);
  const lunas = d.pembayaran.filter(x => x.nama === p.nama && x.kamar === p.kamar && x.bulan <= p.keluar.slice(0, 7)).every(x => x.status === 'Lunas');
  const kondisi = p.kondisi !== false;
  $('#keluar').innerHTML = `<div class="head"><h2>Pengajuan Keluar Kos: ${p.nama}</h2></div><div class="info">
    <div><span>Kamar</span><span>${p.kamar} · Tipe ${k?.tipe || '-'}</span></div><div><span>Diajukan</span><span>${tanggal(p.diajukan)}</span></div>
    <div><span>Rencana keluar</span><span>${tanggal(p.keluar)}</span></div><div><span>Alasan</span><span>${p.alasan}</span></div></div>
    <ul class="check"><li class="${lunas ? '' : 'no'}">Pembayaran sampai bulan terakhir sudah lunas.</li>
    <li class="${kondisi ? '' : 'no'}" data-kondisi="1" title="Klik untuk mengubah">Kondisi kamar sudah dicek.</li></ul>
    ${p.ditunda ? '<p class="empty">Pengajuan ditunda, tetap tercatat.</p>' : ''}
    <div class="aksi2"><button class="btn acc" id="hapus">Hapus Akun Penghuni</button><button class="btn" id="tunda">Tunda</button></div>`;
  $('#tl').innerHTML = `<li class="a"><b>Akun ${p.nama} dihapus</b><span>Tidak bisa login lagi</span></li>
    <li class="b"><b>Status kamar ${p.kamar} menjadi kosong</b><span>Otomatis oleh sistem</span></li>
    <li><b>Tampil di halaman publik</b><span>Calon penghuni bisa menghubungi lewat WhatsApp</span></li>`;
  $('#hapus').onclick = () => hapus(p, lunas, kondisi);
  $('#tunda').onclick = () => { updateData(x => Object.assign(x.pengajuan.find(y => y.kamar === p.kamar), { ditunda:true })); render(); sukses('Pengajuan ditunda'); };
}

async function hapus(p, lunas, kondisi) {
  if (!lunas || !kondisi) return swalGelap({ icon:'warning', title:'Syarat belum lengkap', text:'Pastikan pembayaran lunas dan kondisi kamar sudah dicek.' });
  const r = await swalGelap({ title:`Hapus akun ${p.nama}?`, text:`Kamar ${p.kamar} menjadi Kosong. Riwayat pembayaran tetap disimpan.`, showCancelButton:true, cancelButtonText:'Batal' });
  if (!r.isConfirmed) return;
  updateData(d => {
    d.penghuni = d.penghuni.filter(h => h.kamar !== p.kamar);
    d.pengajuan = d.pengajuan.filter(h => h.kamar !== p.kamar);
    d.kamar.find(k => k.kode === p.kamar).status = 'Kosong';
  });
  render(); layout(); sukses(`Akun dihapus, kamar ${p.kamar} kosong`);
}

document.addEventListener('click', e => {
  const kode = e.target.dataset.detail;
  if (kode) {
    const d = getData(), h = d.penghuni.find(x => x.kamar === kode), k = d.kamar.find(x => x.kode === kode), pay = terakhir(d, h);
    const keluar = d.pengajuan.some(x => x.kamar === kode);
    if (keluar) { aktif = kode; render(); }
    swalGelap({ title:h.nama, html:`Kamar ${kode} · Tipe ${k.tipe}<br>Mulai huni: ${tanggal(h.mulai)}<br>Jatuh tempo: setiap tgl ${hari(h)}<br>
      Pembayaran terakhir: ${pay ? pay.status : '-'}<br>Status: ${keluar ? 'Mengajukan keluar' : 'Aktif'}` });
  }
  if (e.target.closest('[data-kondisi]')) {
    updateData(d => { const p = d.pengajuan.find(x => x.kamar === aktif); p.kondisi = p.kondisi === false; });
    render();
  }
});
render();
