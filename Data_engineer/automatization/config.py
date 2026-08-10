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

#### Para la conexión a la base de datos de NYC Taxi Data
BASE_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_"


def get_connection():
    """Crea y retorna una conexión activa a PostgreSQL."""
    ### Localmente de variables de entorno para la conexión a PostgreSQL
    host = os.getenv("DB_HOST")
    port = os.getenv("DB_PORT")
    db_name = os.getenv("DB_NAME")
    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")
    return psycopg2.connect(
        host=host,
        port=port,
        dbname=db_name,
        user=db_user,
        password=db_password
    )

def get_connection_render():
    """Retorna una conexión activa a la base de datos en Render."""
    render_db_uri = os.getenv("DATABASE_URL")
    if render_db_uri:
        return psycopg2.connect(render_db_uri)

    render_host = os.getenv("RENDER_HOST")
    render_port = os.getenv("RENDER_PORT")
    render_user = os.getenv("RENDER_USER")
    render_db = os.getenv("RENDER_DB")
    render_password = os.getenv("RENDER_PASSWORD")

    return psycopg2.connect(
        host=render_host,
        port=render_port,
        dbname=render_db,
        user=render_user,
        password=render_password
    )

def create_conn(ddl_query: str, conn):
    """Ejecuta un DDL usando la conexión compartida a PostgreSQL."""
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute(ddl_query)
        conn.commit()
    except Exception as e:
        print(f"❌ Error al crear las tablas: {e}")
        if conn is not None and not conn.closed:
            conn.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
            
def create_conn_render(ddl_statements, conn_render):
    cursor = None
    try:
        cursor = conn_render.cursor()
        if isinstance(ddl_statements, str):
            ddl_statements = [ddl_statements]
        for statement in ddl_statements:
            cursor.execute(statement)

        conn_render.commit()
        print("✅ El schema y las tablas para Render quedaron preparados.")

    except Exception as exc:
        if conn_render is not None and not conn_render.closed:
            conn_render.rollback()
        raise RuntimeError(f"❌ Error al crear las tablas en Render: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()