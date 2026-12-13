from werkzeug.security import generate_password_hash
from database import get_db_connection

admin_awal = {
    "username": "dangz",
    "password": "ularkadut69"
}

data_kamar_awal = {
    ("A1", 800000, "kosong", "Kasur, Lemari, Meja belajar, Listrik, Air, dan Wi-Fi termasuk"),
    ("A2", 800000, "kosong", "Kasur, Lemari, Meja belajar, Listrik, Air, dan Wi-Fi termasuk"),
    ("A3", 800000, "kosong", "Kasur, Lemari, Meja belajar, Listrik, Air, dan Wi-Fi termasuk"),
    ("A4", 800000, "kosong", "Kasur, Lemari, Meja belajar, Listrik, Air, dan Wi-Fi termasuk"),
    ("B1", 800000, "kosong", "Kasur, Lemari, Meja belajar, Listrik, Air, dan Wi-Fi termasuk"),
    ("B2", 800000, "kosong", "Kasur, Lemari, Meja belajar, Listrik, Air, dan Wi-Fi termasuk"),
    ("B3", 800000, "kosong", "Kasur, Lemari, Meja belajar, Listrik, Air, dan Wi-Fi termasuk"),
    ("B4", 800000, "kosong", "Kasur, Lemari, Meja belajar, Listrik, Air, dan Wi-Fi termasuk"),    
}

def jalankan_seed():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            password_hash = generate_password_hash(admin_awal["password"])
            cur.execute(
                """
                INSERT INTO admin (username, password)
                VALUES (%s, %s)
                ON CONFLICT (username) DO NOTHING
                """,
                (admin_awal["username"], password_hash),
            )

            for nomor, harga, status, fasilitas in data_kamar_awal:
                cur.execute(
                    """
                    INSERT INTO kamar (nomor_kamar, harga, status, fasilitas)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (nomor_kamar) DO NOTHING
                    """,
                    (nomor, harga, status, fasilitas),
                )

        conn.commit()
        print("sedang berhasil dijalankan.")
        print(f"Ligin Admin -> Username: {admin_awal['username']} | Password: {admin_awal['password']}")
    except Exception as e:
        conn.rollback()
        print(f"Gagal menjalankan seeding: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    jalankan_seed()