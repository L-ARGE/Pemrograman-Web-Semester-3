let filter = 'Semua', pilih = null, simpanan = null;
const nomor = id => '#' + String(id).padStart(3, '0');
const gaya = { 'Menunggu Verifikasi':'outline', 'Belum Dibayar':'acc', Lunas:'white', Ditolak:'acc', Terlambat:'acc' };
const strukHTML = (no, nama, kamar, bln, jml) => `<h4>STRUK PEMBAYARAN E-KOS</h4><div><span>No. struk</span><span>${no}</span></div>
  <div><span>Penghuni</span><span>${nama} (${kamar})</span></div><div><span>Periode</span><span>${bln}</span></div>
  <div><span>Jumlah</span><span>${rupiah(jml)}</span></div><div><span>Metode</span><span>Tunai</span></div>`;

function render() {
  const d = getData();
  if (!pilih || !d.pembayaran.some(p => p.id === pilih)) pilih = (d.pembayaran.find(p => p.status === 'Menunggu Verifikasi') || d.pembayaran[0])?.id;
  const n = d.pembayaran.filter(p => p.status === 'Menunggu Verifikasi').length;
  $('#filters').innerHTML = ['Semua','Menunggu Verifikasi','Lunas','Ditolak','Terlambat']
    .map(f => `<button class="btn ${f === filter ? 'on' : ''}" data-f="${f}">${f}${f === 'Menunggu Verifikasi' ? ` (${n})` : ''}</button>`).join('');
  $('#rows').innerHTML = d.pembayaran.filter(p => filter === 'Semua' || p.status === filter).map(p =>
    `<tr data-id="${p.id}" class="${p.id === pilih ? 'sel' : ''}"><td>${p.nama}</td><td>${p.kamar}</td><td>${bulan(p.bulan)}</td><td>${rupiah(p.jumlah)}</td><td>${p.metode}</td>
    <td><span class="btn ${gaya[p.status]}${p.status === 'Lunas' ? '' : ''}">${p.status}</span></td></tr>`).join('') || '<tr><td colspan="6">Tidak ada data.</td></tr>';

  const p = d.pembayaran.find(x => x.id === pilih), h = d.penghuni.find(x => x.kamar === p?.kamar);
  if (p) {
    const tempo = String(new Date(h?.mulai || p.bulan + '-01').getDate()).padStart(2, '0');
    const buka = p.status === 'Menunggu Verifikasi';
    $('#verif').innerHTML = `<div class="head"><h2>Verifikasi: ${p.nama} · ${p.kamar}</h2></div>
      <div class="bukti"><h3>${p.metode === 'Transfer' ? 'BUKTI TRANSFER' : 'PEMBAYARAN TUNAI'}</h3>${p.metode === 'Transfer'
        ? `<div><span>Tanggal</span><span>${tanggal(p.bulan + '-09')}</span></div><div><span>Ke rekening</span><span>Pemilik Kos</span></div>
           <div><span>Nominal</span><span>${rupiah(p.jumlah)}</span></div><div><span>Status bank</span><span>Berhasil</span></div>` : '<p>Tidak ada bukti transfer.</p>'}</div>
      <div class="info"><div><span>Tagihan</span><span>Sewa ${bulan(p.bulan)}, ${rupiah(p.jumlah)}</span></div><div><span>Jatuh tempo</span><span>${tempo} ${bulan(p.bulan)}</span></div></div>
      <label class="label">Alasan penolakan (wajib jika ditolak)<input class="field" id="alasan" placeholder="Isi alasan di sini" value="${p.alasan || ''}" ${buka ? '' : 'readonly'}></label>
      <div class="aksi2"><button class="btn white" id="setuju" ${buka ? '' : 'disabled'}>Setujui</button><button class="btn acc" id="tolak" ${buka ? '' : 'disabled'}>Tolak</button></div>`;
    $('#setuju').onclick = () => putuskan('Lunas');
    $('#tolak').onclick = () => putuskan('Ditolak');
  }
  $('#penghuni').innerHTML = d.penghuni.map(x => `<option value="${x.kamar}">${x.nama} · ${x.kamar}</option>`).join('');
  isiJumlah(); previewForm();
}
function isiJumlah() { const k = getData().kamar.find(x => x.kode === $('#penghuni').value); $('#jumlah').value = k ? k.harga : ''; }
function previewForm() {
  if (simpanan) return $('#struk').innerHTML = simpanan;
  const d = getData(), h = d.penghuni.find(x => x.kamar === $('#penghuni').value);
  $('#struk').innerHTML = strukHTML(nomor(Math.max(0, ...d.pembayaran.map(p => p.id)) + 1), h?.nama || '-', h?.kamar || '-', $('#bulan').value ? bulan($('#bulan').value) : '-', +$('#jumlah').value || 0);
}
async function putuskan(status) {
  const alasan = $('#alasan').value.trim();
  if (status === 'Ditolak' && !alasan) return swalGelap({ icon:'error', title:'Alasan penolakan wajib diisi' });
  const r = await swalGelap({ title: status === 'Lunas' ? 'Setujui pembayaran?' : 'Tolak pembayaran?', showCancelButton:true });
  if (!r.isConfirmed) return;
  updateData(d => Object.assign(d.pembayaran.find(p => p.id === pilih), { status, alasan: status === 'Ditolak' ? alasan : '' }));
  render(); layout(); sukses(status === 'Lunas' ? 'Pembayaran lunas' : 'Pembayaran ditolak');
}
document.addEventListener('click', e => {
  if (e.target.dataset.f) { filter = e.target.dataset.f; render(); }
  const tr = e.target.closest('tr[data-id]');
  if (tr) { pilih = +tr.dataset.id; render(); }
});
$('#penghuni').onchange = () => { simpanan = null; isiJumlah(); previewForm(); };
$('#bulan').oninput = $('#jumlah').oninput = () => { simpanan = null; previewForm(); };
$('#cetak').onclick = () => window.print();
$('#form').onsubmit = e => {
  e.preventDefault();
  const d = getData(), kamar = $('#penghuni').value, bln = $('#bulan').value, jml = +$('#jumlah').value;
  const h = d.penghuni.find(x => x.kamar === kamar), k = d.kamar.find(x => x.kode === kamar);
  const salah = !h ? 'Pilih penghuni' : !bln ? 'Bulan wajib diisi' : !(jml > 0) ? 'Jumlah wajib diisi' : jml < k.harga ? `Jumlah kurang dari tagihan ${rupiah(k.harga)}` : '';
  if (salah) return swalGelap({ icon:'error', title:salah });
  let p = d.pembayaran.find(x => x.kamar === kamar && x.bulan === bln);
  if (p?.status === 'Lunas') return swalGelap({ icon:'error', title:'Pembayaran bulan itu sudah lunas' });
  if (p) Object.assign(p, { status:'Lunas', metode:'Tunai', jumlah:jml });
  else d.pembayaran.push(p = { id: Math.max(0, ...d.pembayaran.map(x => x.id)) + 1, nama:h.nama, kamar, bulan:bln, jumlah:jml, metode:'Tunai', status:'Lunas' });
  saveData(d); pilih = p.id;
  simpanan = strukHTML(nomor(p.id), h.nama, kamar, bulan(bln), jml);
  render(); layout(); sukses('Pembayaran tersimpan, struk terbit');
};
render();
