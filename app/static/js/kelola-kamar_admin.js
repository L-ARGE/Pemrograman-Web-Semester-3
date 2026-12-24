let halaman = 1, edit = null;
const PER = 12;
function render() {
  const d = getData();
  const kosong = d.kamar.filter(k => k.status === 'Kosong').length;
  $('#stats').innerHTML = [['Total kamar', d.kamar.length, 'Satu lokasi kos'], ['Kosong', kosong, 'Tampil di halaman publik'],
    ['Terisi', d.kamar.length - kosong, 'Dihuni satu akun aktif'], ['Harga tipe', 3, 'Hemat, Standar, Nyaman']]
    .map(([a,b,c]) => `<div class="stat"><small>${a}</small><b>${b}</b>${c}</div>`).join('');
  const total = Math.ceil(d.kamar.length / PER) || 1;
  halaman = Math.min(halaman, total);
  const tampil = d.kamar.slice((halaman - 1) * PER, halaman * PER);
  $('#rows').innerHTML = tampil.map(k => `<tr><td>${k.kode}</td><td>Tipe ${k.tipe}</td><td>${rupiah(k.harga)}</td>
    <td><span class="btn ${k.status === 'Kosong' ? 'white' : 'outline'}">${k.status}</span></td>
    <td>${d.penghuni.find(p => p.kamar === k.kode)?.nama || '-'}</td>
    <td><button class="btn" data-ubah="${k.kode}">Ubah Status</button><button class="btn acc" data-edit="${k.kode}">Edit</button></td></tr>`).join('');
  $('#info').textContent = `Menampilkan ${tampil.length} dari ${d.kamar.length} kamar`;
  $('#pages').innerHTML = Array.from({ length: total }, (_, i) => `<button class="${i + 1 === halaman ? 'on' : ''}" data-hal="${i + 1}">${i + 1}</button>`).join('');
}
const berpenghuni = kode => getData().penghuni.some(p => p.kamar === kode);
const gagal = title => swalGelap({ icon:'error', title });
function batal() { edit = null; $('#form').reset(); $('#kode').readOnly = false; $('#hapus').hidden = true; }

document.addEventListener('click', e => {
  const { ubah, edit: kode, hal } = e.target.dataset;
  if (hal) { halaman = +hal; render(); }
  if (ubah) {
    if (berpenghuni(ubah)) return gagal('Kamar masih dihuni. Hapus akun di menu Penghuni.');
    updateData(d => { const k = d.kamar.find(x => x.kode === ubah); k.status = k.status === 'Kosong' ? 'Terisi' : 'Kosong'; });
    batal(); render(); sukses('Status diperbarui');
  }
  if (kode) {
    const k = getData().kamar.find(x => x.kode === kode);
    edit = kode;
    ['kode','tipe','harga','status'].forEach(n => $('#' + n).value = k[n]);
    $('#kode').readOnly = true; $('#hapus').hidden = false;
    $('#form').scrollIntoView({ behavior:'smooth' });
  }
});
$('#batal').onclick = batal;
$('#hapus').onclick = async () => {
  if (berpenghuni(edit)) return gagal('Kamar berpenghuni tidak bisa dihapus');
  if (getData().token.some(t => t.kamar === edit && t.status === 'Aktif')) return gagal('Kamar masih punya token aktif');
  const r = await swalGelap({ title:`Hapus kamar ${edit}?`, showCancelButton:true });
  if (!r.isConfirmed) return;
  updateData(d => d.kamar = d.kamar.filter(k => k.kode !== edit));
  batal(); render(); sukses('Kamar dihapus');
};
$('#tipe').onchange = e => $('#harga').value = { Hemat:700000, Standar:1000000, Nyaman:1400000 }[e.target.value];
$('#form').onsubmit = e => {
  e.preventDefault();
  const k = { kode: $('#kode').value.trim().toUpperCase(), tipe: $('#tipe').value, harga: +$('#harga').value, status: $('#status').value };
  if (!/^[A-Z]\d{1,2}$/.test(k.kode)) return gagal('Kode kamar harus seperti A9');
  if (!(k.harga > 0)) return gagal('Harga wajib diisi');
  if (!edit && getData().kamar.some(x => x.kode === k.kode)) return gagal('Kode kamar sudah ada');
  if (k.status === 'Kosong' && berpenghuni(k.kode)) return gagal('Kamar berpenghuni tidak bisa dikosongkan');
  updateData(d => {
    if (edit) Object.assign(d.kamar.find(x => x.kode === edit), k); else d.kamar.push(k);
    d.kamar.sort((a, b) => a.kode.localeCompare(b.kode, 'id', { numeric:true }));
  });
  batal(); render(); sukses('Kamar disimpan');
};
render();
