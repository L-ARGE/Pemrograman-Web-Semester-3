const rupiah = n => 'Rp ' + n.toLocaleString('id-ID');
const tanggal = s => new Date(s).toLocaleDateString('id-ID', { day:'2-digit', month:'short', year:'numeric' });
const bulan = s => new Date(s + '-01').toLocaleDateString('id-ID', { month:'short', year:'numeric' });
const $ = s => document.querySelector(s);
const swalGelap = (opsi) => Swal.fire({ background:'#151F2D', color:'#F5F5F5', confirmButtonColor:'#E9543F', ...opsi });
const sukses = pesan => swalGelap({ icon:'success', title:pesan });

function layout() {
  const d = getData();
  const aktif = document.body.dataset.page;
  const badge = {
    pembayaran: d.pembayaran.filter(p => p.status === 'Menunggu Verifikasi').length,
    keluhan: d.keluhan.filter(k => k.status !== 'Selesai').length,
    penghuni: d.pengajuan.length
  };
  const menu = [['dashboard','Dashboard'],['kelola-kamar','Kelola Kamar'],['token-registrasi','Token Registrasi'],['pembayaran','Pembayaran'],['keluhan','Keluhan'],['penghuni','Penghuni']];
  $('header').innerHTML = `<button class="btn" id="menuBtn" aria-label="Menu">☰</button>
    <div class="logo"><svg viewBox="0 0 24 24"><path d="M12 2l9 5v10l-9 5-9-5V7z"/><path d="M8.5 16v-5L12 8l3.5 3v5z"/></svg>E-KOS</div>
    <span class="role">ADMIN</span><span class="owner">Pemilik Kos</span><button class="btn" id="logout">Logout</button>`;
  $('aside').innerHTML = menu.map(([f,t]) => `<a href="${f}_admin.html" class="${f === aktif ? 'active' : ''}">${t}${badge[f] ? `<span class="badge">${badge[f]}</span>` : ''}</a>`).join('')
    + '<button class="btn" id="reset">Reset data</button>';
  $('#menuBtn').onclick = () => $('aside').classList.toggle('open');
  $('#logout').onclick = async () => {
    const r = await swalGelap({ title:'Keluar dari admin?', showCancelButton:true });
    if (r.isConfirmed) sukses('Logout berhasil (simulasi)');
  };
  $('#reset').onclick = async () => {
    const r = await swalGelap({ title:'Kembalikan data awal?', showCancelButton:true });
    if (r.isConfirmed) { resetData(); location.reload(); }
  };
}
layout();
window.addEventListener('storage', () => location.reload()); // sinkron antartab
