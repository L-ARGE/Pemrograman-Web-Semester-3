function render() {
  const d = getData();
  const kosong = d.kamar.filter(k => k.status === 'Kosong');
  const tunggu = d.pembayaran.filter(p => p.status === 'Menunggu Verifikasi');
  const belum = d.keluhan.filter(k => k.status === 'Belum Diperbaiki').length;

  $('#stats').innerHTML = [
    ['Kamar kosong', `${kosong.length} / ${d.kamar.length}`, 'Tampil di halaman publik'],
    ['Menunggu verifikasi', tunggu.length, 'Bukti bayar baru'],
    ['Keluhan belum ditangani', belum, 'Perlu diproses'],
    ['Pengajuan keluar kos', d.pengajuan.length, 'Menunggu penutupan akun']
  ].map(([a,b,c], i) => `<div class="stat"><small>${a}</small><b class="${i === 2 ? 'hot' : ''}">${b}</b>${c}</div>`).join('');

  const tunai = d.pembayaran.filter(p => p.status === 'Belum Dibayar');
  $('#bayar').innerHTML = [...tunggu, ...tunai].map(p => {
    const cash = p.status === 'Belum Dibayar';
    return `<tr><td>${p.nama}</td><td>${p.kamar}</td><td>${bulan(p.bulan)} · ${rupiah(p.jumlah)}</td>
    <td><button class="btn" data-aksi="bukti" data-id="${p.id}">${cash ? 'Tunai' : 'Lihat Bukti'}</button></td>
    <td>${cash ? `<button class="btn acc" data-aksi="tunai" data-id="${p.id}">Catat &amp; Cetak Struk</button>`
      : `<button class="btn white" data-aksi="setuju" data-id="${p.id}">Setujui</button> <button class="btn danger" data-aksi="tolak" data-id="${p.id}">Tolak</button>`}</td></tr>`;
  }).join('') || '<tr><td colspan="5">Tidak ada pembayaran yang perlu diproses.</td></tr>';

  const f = $('#filter').value;
  const gaya = { 'Proses':'outline', 'Belum Diperbaiki':'acc', 'Selesai':'white' };
  $('#keluhan').innerHTML = d.keluhan.filter(k => f ? k.status === f : k.id !== 5).map(k => {
    const next = { 'Belum Diperbaiki':['Proses','acc'], 'Proses':['Selesai','white'] }[k.status];
    return `<tr><td>${k.kamar}</td><td>${k.judul}</td><td>${k.foto} foto</td><td><span class="btn ${gaya[k.status]}">${k.status}</span></td>
    <td><button class="btn ${next ? next[1] : ''}" data-aksi="${next ? 'maju' : 'detail'}" data-id="${k.id}">${next ? next[0] : 'Detail'}</button></td></tr>`;
  }).join('');

  $('#rooms').innerHTML = d.kamar.filter(k => !['A7','A8','B7'].includes(k.kode))
    .map(k => `<div class="room ${k.status.toLowerCase()}">${k.kode}<small>${k.status.toUpperCase()}</small></div>`).join('');
  $('#kamar').innerHTML = '<option value="">Kamar (kosong)</option>' + kosong.map(k => `<option value="${k.kode}">${k.kode} · ${k.tipe}</option>`).join('');
  $('#keluar').innerHTML = d.pengajuan.map(p => `<div class="exit">${p.nama} (${p.kamar}) mengajukan keluar kos<button class="btn danger" data-aksi="hapus" data-id="${p.kamar}">Hapus Akun</button></div>`).join('');
}

function setStatus(id, status, alasan = '') {
  updateData(d => Object.assign(d.pembayaran.find(p => p.id === id), { status, alasan }));
}

document.addEventListener('click', async e => {
  const b = e.target.closest('[data-aksi]');
  if (!b) return;
  const { aksi, id } = b.dataset, d = getData();
  const p = d.pembayaran.find(x => x.id === +id);
  const tanya = async (title, text) => (await swalGelap({ title, text, showCancelButton:true, cancelButtonText:'Batal' })).isConfirmed;

  if (aksi === 'bukti') await swalGelap({ title:`${p.nama} · ${p.kamar}`, text:`${p.metode}, ${bulan(p.bulan)}, ${rupiah(p.jumlah)} (data simulasi)` });
  if (aksi === 'setuju' && await tanya('Setujui pembayaran?', p.nama)) { setStatus(p.id, 'Lunas'); sukses('Pembayaran lunas'); }
  if (aksi === 'tolak') {
    const r = await swalGelap({ title:'Alasan penolakan', input:'text', showCancelButton:true, inputValidator: v => !v.trim() && 'Alasan wajib diisi' });
    if (r.isConfirmed) { setStatus(p.id, 'Ditolak', r.value); sukses('Pembayaran ditolak'); }
  }
  if (aksi === 'tunai' && await tanya('Catat pembayaran tunai?', `${p.nama}, ${rupiah(p.jumlah)}`)) {
    setStatus(p.id, 'Lunas');
    await swalGelap({ title:'Struk Pembayaran E-KOS', html:`<div id="struk">No. #${String(p.id).padStart(3,'0')}<br>${p.nama} (${p.kamar})<br>${bulan(p.bulan)}<br>${rupiah(p.jumlah)} · Tunai</div>`,
      confirmButtonText:'Cetak', showCancelButton:true, cancelButtonText:'Tutup' }).then(r => {
        if (!r.isConfirmed) return;
        const w = window.open('', '', 'width=360,height=480');
        if (!w) return sukses('Izinkan pop-up untuk mencetak');
        w.document.write(`<h3>STRUK PEMBAYARAN E-KOS</h3><p>No. #${String(p.id).padStart(3,'0')}<br>Penghuni: ${p.nama} (${p.kamar})<br>Periode: ${bulan(p.bulan)}<br>Jumlah: ${rupiah(p.jumlah)}<br>Metode: Tunai</p>`);
        w.print();
      });
  }
  if (aksi === 'maju') {
    const k = d.keluhan.find(x => x.id === +id);
    const baru = k.status === 'Proses' ? 'Selesai' : 'Proses';
    if (await tanya(`Ubah ke ${baru}?`, 'Status tidak bisa dikembalikan.'))
      updateData(x => Object.assign(x.keluhan.find(y => y.id === +id), { status:baru, selesai: baru === 'Selesai' ? new Date().toISOString() : null }));
  }
  if (aksi === 'detail') {
    const k = d.keluhan.find(x => x.id === +id);
    await swalGelap({ title:k.judul, text:`Kamar ${k.kamar}, ${tanggal(k.dibuat)}, ${k.foto} foto, ${k.status}` });
  }
  if (aksi === 'hapus' && await tanya('Hapus akun penghuni?', 'Kamar menjadi Kosong. Riwayat pembayaran tetap disimpan.')) {
    updateData(x => {
      x.penghuni = x.penghuni.filter(h => h.kamar !== id);
      x.pengajuan = x.pengajuan.filter(h => h.kamar !== id);
      x.kamar.find(h => h.kode === id).status = 'Kosong';
    });
    sukses('Akun dihapus');
  }
  render(); layout();
});

$('#filter').onchange = render;
$('#formToken').onsubmit = e => {
  e.preventDefault();
  const email = $('#email').value.trim(), kamar = $('#kamar').value;
  const salah = !/^[^\s@<>"]+@[^\s@<>"]+\.[a-z]{2,}$/i.test(email) ? 'Email tidak valid' : !kamar ? 'Pilih kamar kosong' : '';
  if (salah) return swalGelap({ icon:'error', title:salah });
  const acak = () => Math.random().toString(36).slice(2,6).toUpperCase().padEnd(4,'X');
  const kode = `KOS-${acak()}-${acak()}`;
  const sampai = new Date(Date.now() + $('#masa').value * 864e5);
  updateData(d => d.token.push({ kode, email, kamar, dibuat:new Date().toISOString(), sampai:sampai.toISOString(), status:'Aktif' }));
  e.target.reset();
  sukses(`Token ${kode} dibuat (email disimulasikan)`);
};
render();
