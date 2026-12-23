import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key")
    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_PORT = int(os.environ.get("DB_PORT", 5432))
    DB_NAME = os.environ.get("DB_NAME", "db_kost")
    DB_USER = os.environ.get("DB_USER", "postgres")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
    NOMOR_WA_ADMIN = os.environ.get("NOMOR_WA_ADMIN", "6281234567890")
<<<<<<< HEAD
    
=======
    
>>>>>>> 2019ba0c089832d4dd392a24d18c3692b5f37b90
