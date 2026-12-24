let filter = 'Semua', pilih = null;
const URUT = ['Belum Diperbaiki', 'Proses', 'Selesai'];
const gaya = { 'Belum Diperbaiki':'acc', Proses:'outline', Selesai:'white' };

function render() {
  const d = getData();
  if (!d.keluhan.some(k => k.id === pilih)) pilih = d.keluhan[0]?.id;
  const hitung = s => d.keluhan.filter(k => k.status === s).length;
  $('#stats').innerHTML = [['Belum diperbaiki', hitung(URUT[0]), 'Perlu diproses'], ['Proses', hitung(URUT[1]), 'Sedang ditangani'],
    ['Selesai', hitung(URUT[2]), 'Bulan ini'], ['Total', d.keluhan.length, 'Semua keluhan']].map(([a,b,c]) => `<div class="stat"><small>${a}</small><b>${b}</b>${c}</div>`).join('');
  $('#filters').innerHTML = ['Semua', ...URUT].map(f => `<button class="btn ${f === filter ? 'on' : ''}" data-f="${f}">${f}</button>`).join('');
  $('#rows').innerHTML = d.keluhan.filter(k => filter === 'Semua' || k.status === filter).map(k =>
    `<tr data-id="${k.id}" class="${k.id === pilih ? 'sel' : ''}"><td>${k.kamar}</td><td>${k.judul}</td><td>${tanggal(k.dibuat)}</td><td>${k.foto}</td><td><span class="btn ${gaya[k.status]}">${k.status}</span></td></tr>`).join('') || '<tr><td colspan="5">Tidak ada data.</td></tr>';

  const k = d.keluhan.find(x => x.id === pilih);
  if (!k) return $('#detail').innerHTML = '';
  const pelapor = d.penghuni.find(h => h.kamar === k.kamar);
  const maju = URUT.slice(URUT.indexOf(k.status)); // hanya status sekarang dan ke depan
  $('#detail').innerHTML = `<div class="head"><h2>Detail: ${k.judul} · ${k.kamar}</h2></div><div class="split"><div class="info">
    <div><span>Pelapor</span><span>${pelapor ? `${pelapor.nama} (${k.kamar})` : `Mantan penghuni (${k.kamar})`}</span></div>
    <div><span>Kategori</span><span>${k.kategori}</span></div><div><span>Deskripsi</span><span>${k.deskripsi}</span></div>
    <div><span>Dibuat</span><span>${tanggal(k.dibuat)}</span></div>
    ${k.selesai ? `<div><span>Selesai</span><span>${new Date(k.selesai).toLocaleString('id-ID')}</span></div>` : ''}
    <div class="fotos">${Array.from({ length:k.foto }, (_, i) => `<div class="foto">FOTO ${i + 1}</div>`).join('')}</div></div>
    <div><label class="label">Ubah status (hanya maju)<select class="field" id="status">${maju.map(s => `<option>${s}</option>`).join('')}</select></label>
    <label class="label">Catatan untuk penghuni<textarea class="field" id="catatan" maxlength="200" placeholder="Keran sudah diganti. Mohon dicek kembali.">${k.catatan}</textarea></label>
    <button class="btn acc big" id="simpan">Simpan Perubahan</button>
    <p class="small">Saat status menjadi Selesai, sistem mencatat waktu selesai otomatis.</p></div></div>`;
  $('#simpan').onclick = async () => {
    const status = $('#status').value, catatan = $('#catatan').value.trim();
    if (status === 'Selesai' && k.status !== 'Selesai' && !(await swalGelap({ title:'Tandai selesai?', text:'Status tidak bisa dikembalikan.', showCancelButton:true })).isConfirmed) return;
    updateData(x => {
      const t = x.keluhan.find(y => y.id === k.id);
      if (status === 'Selesai' && t.status !== 'Selesai') t.selesai = new Date().toISOString();
      Object.assign(t, { status, catatan });
    });
    render(); layout(); sukses('Perubahan disimpan');
  };
}
document.addEventListener('click', e => {
  if (e.target.dataset.f) { filter = e.target.dataset.f; render(); }
  const tr = e.target.closest('tr[data-id]');
  if (tr) { pilih = +tr.dataset.id; render(); }
});
render();
