import os
import uuid
from datetime import date
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
MAX_FILES_SIZE = 3 * 1024 * 1024  # 3 MB

def allowed_file(filename) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def get_file_size(file_storage) -> int:
    file_storage.seek(0, os.SEEK_END)
    size = file_storage.tell()
    file_storage.seek(0)
    return size

def simpan_gambar_valid(files, upload_folder: str, max_files: int = 3) -> tuple[list[str], str | None]:
    """
    Memvalidasi format, jumlah, dan ukuran gambar lalu menyimpannya ke upload_folder.
    Mengembalikan tuple (daftar_nama_file, pesan_error).
    """
    valid_files = [f for f in files if f and f.filename and f.filename.strip() != ""]

    if not valid_files:
        return [], "Minimal 1 foto bukti wajib diunggah."

    if len(valid_files) > max_files:
        return [], f"Jumlah foto maksimal {max_files} file."

    os.makedirs(upload_folder, exist_ok=True)
    saved_filenames = []

    for file in valid_files:
        if not allowed_file(file.filename):
            hapus_file_upload(saved_filenames, upload_folder)
            return [], "Format file tidak didukung. Gunakan JPG, JPEG, PNG, atau WEBP."

        if get_file_size(file) > MAX_FILES_SIZE:
            hapus_file_upload(saved_filenames, upload_folder)
            return [], f"Ukuran file '{file.filename}' melebihi batas maksimal 3 MB."
        
        ext = secure_filename(file.filename).rsplit(".", 1)[1].lower()
        unique_name = f"{uuid.uuid4().hex}.{ext}"
        file.save(os.path.join(upload_folder, unique_name))
        saved_filenames.append(unique_name)
    return saved_filenames, None

def hapus_file_upload(filename: list[str], upload_folder: str) -> None:
    """Menghapus daftar file gambar dari folder uploads apabila file tersedia."""
    for name in filename:
        if not name:
            continue
        file_path = os.path.join(upload_folder, name)
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass

def cek_pengingat_jatuh_tempo(tanggal_jatuh_tempo: date | None) -> dict:
    """Menghitung selisih hari jatuh tempo dan status pengingat pembayaran."""
    if not tanggal_jatuh_tempo:
        return {
            "sisa_hari": None,
            "tampilkan_pengingat": False,
            "terlambat": False,
            "pesan": None,
        }

    hari_ini = date.today()
    sisa_hari = (tanggal_jatuh_tempo - hari_ini).days

    if sisa_hari < 0:
        return {
            "sisa_hari": sisa_hari,
            "tampilkan_pengingat": True,
            "terlambat": True,
            "pesan": f"Pembayaran sewa Anda telah melewati jatuh tempo selama {abs(sisa_hari)} hari.",
        }
    if sisa_hari == 0:
        return {
            "sisa_hari": 0,
            "tampilkan_pengingat": True,
            "terlambat": False,
            "pesan": "Hari ini adalah batas jatuh tempo pembayaran sewa kamar Anda.",
        }
    if sisa_hari <= 7:
        return {
            "sisa_hari": sisa_hari,
            "tampilkan_pengingat": True,
            "terlambat": False,
            "pesan": f"Pengingat: jatuh tempo pembayaran sewa kamar Anda dalam {sisa_hari} hari lagi.",
        }
    return {
        "sisa_hari": sisa_hari,
        "tampilkan_pengingat": False,
        "terlambat": False,
        "pesan": None,
    }