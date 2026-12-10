import os
import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row
load_dotenv()
def get_db_connection():
    """Membuka koneksi ke database PostgreSQL."""
    return psycopg.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=int(os.environ.get("DB_PORT", "5050")),
        dbname=os.environ.get("DB_NAME", "PWP_DB"),
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ.get("DB_PASSWORD", "115577"),
        connect_timeout=5,  # supaya halaman tidak loading terus kalau database mati
    )
