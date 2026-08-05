import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from Data_engineer.extrac_zonas import load_dim_ubications
from extraction import download_parquet, remove_temp_file
from transformation import clean_and_transform
from config import get_connection
from load import bulk_insert_to_staging, insert_processed_period
from dotenv import load_dotenv
from create_table import create_necesary_table

def run_pipeline(year: int):
    """Orquesta la ejecución del pipeline completo para un año dado."""
    print(f"==================================================")
    print(f"🚀 INICIANDO PIPELINE DE TAXI DATA PARA EL AÑO {year}")
    print(f"==================================================")
    
    # Verifiquemos que las tablas necesarias existan antes de iniciar el proceso
    
    ###### Creamos las tablas necesarias si no existen en el schema staging
    load_dotenv()
    conn = get_connection()
    schema = os.getenv("SCHEMA_TARGET")
    new_schema = os.getenv("DB_SCHEMA")
    new_table = os.getenv("NEW_TABLE")
    
    cursor = conn.cursor()
    print("🔒 Conexión segura establecida con PostgreSQL.")
    
    cursor.execute(f"SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = '{schema}' AND table_name = 'taxi_trips' AND table_name = 'processed_periods')")
    table_exists = cursor.fetchone()[0]

    if not table_exists:
        print(f"❌ La tablas '{schema}.taxi_trips' y '{schema}.processed_periods' no existen en la base de datos.")
        # Si la tabla no existe, podemos crearla automáticamente
        create_necesary_table()

    ###### Creamos el schema analytics si no existe y la tabla de dimension de ubicaciones
    cursor.execute(f"SELECT EXISTS (SELECT 1 FROM information_schema.schemata WHERE schema_name = '{new_schema}')")
    schema_exists = cursor.fetchone()[0]   
    if not schema_exists:
        print(f"❌ El schema '{new_schema}' no existe en la base de datos.")
        # Si el schema no existe, podemos crearlo automáticamente
        cursor.execute(f"CREATE SCHEMA IF NOT EXISTS {new_schema};")
        conn.commit()
        print("✅ Schema 'analytics' creado exitosamente.")
    else:    
        ###### verifocamos si la tabla de dimension de ubicaciones existe en el schema analytics
        cursor.execute(f"SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = '{new_schema}' AND table_name = '{new_table}');")
        table_exists = cursor.fetchone()[0]
        if not table_exists:
            load_dim_ubications()
            print(f"✅ Tabla 'analytics.{new_table}' creada y cargada exitosamente.")
    
        
    for month in range(1, 3):
        print(f"\n▶️ Procesando Mes {month:02d}/{year}...")
        file_path = download_parquet(year, month)
        
        if not file_path:
            conn.close()
            continue
            
        try:
            df_clean = clean_and_transform(file_path)
            bulk_insert_to_staging(df_clean, conn, schema)
            insert_processed_period(year, month, conn, schema)
            remove_temp_file(file_path)
        
        except Exception as e:
            print(f"❌ Error en el procesamiento del mes {month:02d}: {e}")
            if conn is not None and hasattr(conn, 'closed') and not conn.closed:
                conn.rollback()
   
    if conn is not None and hasattr(conn, 'closed') and not conn.closed:
        conn.close()
    print(f"\n🎉 PIPELINE FINALIZADO CON ÉXITO PARA EL AÑO {year}")

if __name__ == "__main__":
    # Permite pasar el año como parámetro desde la consola: python main.py 2024
    year = int(sys.argv[1]) if len(sys.argv) > 1 else 2024
    run_pipeline(year)