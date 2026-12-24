let dipilih = 'KOS-K29D-41AC';
const emailValid = s => /^[^\s@<>"]+@[^\s@<>"]+\.[a-z]{2,}$/i.test(s);
const lewat = t => new Date(t.sampai.slice(0, 10) + 'T23:59:59') < new Date();
function render() {
  updateData(d => d.token.forEach(t => { if (t.status === 'Aktif' && lewat(t)) t.status = 'Kedaluwarsa'; }));
  const d = getData();
  $('#kamar').innerHTML = d.kamar.filter(k => k.status === 'Kosong').map(k => `<option value="${k.kode}">${k.kode} · Tipe ${k.tipe}</option>`).join('');
  const m = d.token.find(t => t.kode === dipilih) || d.token.at(-1);
  $('#mail').innerHTML = m ? `<div><span>Kepada</span><span>${m.email}</span></div><div><span>Subjek</span><span>Token registrasi E-Kos</span></div><hr>
    <p>Halo, pembayaran awal kamu sudah kami terima.</p><p>Gunakan token berikut untuk registrasi kamar ${m.kamar}:</p><strong>${m.kode}</strong>
    <p>Berlaku sampai ${tanggal(m.sampai)}. Token hanya bisa dipakai sekali.</p>` : 'Belum ada token.';
  const gaya = { Aktif:'outline', Terpakai:'white', Kedaluwarsa:'acc' };
  const aksi = { Aktif:['kirim','Kirim Ulang',''], Kedaluwarsa:['baru','Buat Baru','acc'] };
  $('#rows').innerHTML = d.token.map(t => `<tr><td><button class="btn" style="border:0;padding:0" data-aksi="detail" data-kode="${t.kode}">${t.kode}</button></td><td>${t.email}</td><td>${t.kamar}</td>
    <td>${tanggal(t.dibuat)}</td><td>${tanggal(t.sampai)}</td><td><span class="btn ${gaya[t.status]}">${t.status}</span></td>
    <td>${aksi[t.status] ? `<button class="btn ${aksi[t.status][2]}" data-aksi="${aksi[t.status][0]}" data-kode="${t.kode}">${aksi[t.status][1]}</button>` : '-'}</td></tr>`).join('');
}
async function registrasi(t) {
  const r = await swalGelap({ title:'Nama penghuni baru', input:'text', showCancelButton:true,
    inputValidator: v => !/^[a-z .']{3,}$/i.test(v.trim()) && 'Isi nama (minimal 3 huruf)' });
  if (!r.isConfirmed) return;
  const d = getData();
  const x = d.token.find(y => y.kode === t.kode), k = d.kamar.find(y => y.kode === t.kamar);
  if (!x || x.status !== 'Aktif' || lewat(x) || k?.status !== 'Kosong') return swalGelap({ icon:'error', title:'Token atau kamar tidak valid' });
  x.status = 'Terpakai'; k.status = 'Terisi';
  d.penghuni.push({ id:Date.now(), nama:r.value.trim(), kamar:k.kode, mulai:new Date().toISOString() });
  saveData(d); render(); layout(); sukses('Registrasi berhasil');
}
document.addEventListener('click', async e => {
  const { aksi, kode } = e.target.dataset;
  if (!aksi) return;
  const t = getData().token.find(x => x.kode === kode);
  dipilih = kode; render();
  if (aksi === 'kirim') sukses(`Token dikirim ulang ke ${t.email} (simulasi)`);
  if (aksi === 'baru') { $('#email').value = t.email; $('#kamar').value = t.kamar; $('#email').focus(); }
  if (aksi === 'detail') {
    const r = await swalGelap({ title:t.kode, text:`${t.email} · Kamar ${t.kamar} · ${t.status} · s/d ${tanggal(t.sampai)}`,
      showCancelButton: t.status === 'Aktif', cancelButtonText:'Simulasi Registrasi' });
    if (t.status === 'Aktif' && r.dismiss === Swal.DismissReason.cancel) registrasi(t);
  }
});
$('#form').onsubmit = e => {
  e.preventDefault();
  const email = $('#email').value.trim(), kamar = $('#kamar').value;
  const salah = !emailValid(email) ? 'Email tidak valid' : getData().kamar.find(k => k.kode === kamar)?.status !== 'Kosong' ? 'Pilih kamar kosong' : '';
  if (salah) return swalGelap({ icon:'error', title:salah });
  const acak = () => Math.random().toString(36).slice(2,6).toUpperCase().padEnd(4,'X');
  dipilih = `KOS-${acak()}-${acak()}`;
  const sampai = new Date(Date.now() + $('#masa').value * 864e5);
  updateData(d => d.token.push({ kode:dipilih, email, kamar, dibuat:new Date().toISOString(), sampai:sampai.toISOString(), status:'Aktif' }));
  e.target.reset(); render(); sukses('Token dibuat');
};
render();
