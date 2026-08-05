import os
import sys
from pathlib import Path

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import psycopg2
from dotenv import load_dotenv


ENV_PATH = Path(ROOT_DIR) / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)

host = os.getenv("DB_HOST")
port = os.getenv("DB_PORT")
db_name = os.getenv("DB_NAME")
db_user = os.getenv("DB_USER")
db_password = os.getenv("DB_PASSWORD")

BASE_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_"


def get_connection():
    """Crea y retorna una conexión activa a PostgreSQL."""
    return psycopg2.connect(
        host=host,
        port=port,
        dbname=db_name,
        user=db_user,
        password=db_password
    )
    
