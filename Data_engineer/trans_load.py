import os
import sys
import io
import urllib.request
import pandas as pd
import psycopg2
from dotenv import load_dotenv

# Cargar variables de entorno (DB Connection)
load_dotenv()

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "taxi_db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")

def get_db_connection():
    """Establece la conexión con la base de datos PostgreSQL."""
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD
    )

def download_parquet(year: int, month: int) -> str:
    """Descarga el archivo Parquet oficial para el año y mes especificados."""
    month_str = f"{month:02d}"
    url = f"https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_{year}-{month_str}.parquet"
    output_path = f"yellow_tripdata_{year}_{month_str}.parquet"
    
    print(f"📥 Descargando {year}-{month_str} desde: {url}")
    try:
        urllib.request.urlretrieve(url, output_path)
        print(f"✅ Descarga completada: {output_path}")
        return output_path
    except Exception as e:
        print(f"⚠️ No se pudo descargar el mes {month_str} del año {year}: {e}")
        return None

def transform_data(file_path: str) -> pd.DataFrame:
    """Aplica todas las limpiezas, formateos y Feature Engineering al DataFrame."""
    print("🧹 Procesando y transformando datos...")
    df = pd.read_parquet(file_path)

    # 1. Columnas a minúsculas
    df.columns = df.columns.str.lower()

    # 2. Conversión a Datetime
    df['tpep_pickup_datetime'] = pd.to_datetime(df['tpep_pickup_datetime'])
    df['tpep_dropoff_datetime'] = pd.to_datetime(df['tpep_dropoff_datetime'])

    # 3. Desglose de fechas y tiempos
    df['pickup_date'] = df['tpep_pickup_datetime'].dt.date
    df['pickup_time'] = df['tpep_pickup_datetime'].dt.time
    df['dropoff_date'] = df['tpep_dropoff_datetime'].dt.date
    df['dropoff_time'] = df['tpep_dropoff_datetime'].dt.time

    # 4. Duración del viaje en minutos
    df['trip_duration_minutes'] = (
        (df['tpep_dropoff_datetime'] - df['tpep_pickup_datetime']).dt.total_seconds() / 60.0
    ).round(2)

    # 5. Banderas de Calidad (Feature Engineering)
    df['is_phantom_trip'] = (df['trip_distance'] <= 0) | (df['trip_duration_minutes'] <= 0)
    df['is_invalid_datetime'] = df['tpep_dropoff_datetime'] < df['tpep_pickup_datetime']

    # 6. Casteo correcto de enteros con soporte para nulos (Int64)
    # Evita que Pandas exporte enteros nulos como flotantes con '.0' que rompen el COPY de Postgres
    int_columns = ['vendorid', 'passenger_count', 'ratecodeid', 'pulocationid', 'dolocationid', 'payment_type']
    for col in int_columns:
        if col in df.columns:
            df[col] = df[col].astype('Int64')

    print(f"✅ Transformación finalizada ({len(df):,} registros procesados).")
    return df

def fast_load_to_staging(df: pd.DataFrame, conn):
    """Realiza la carga masiva e incremental en la tabla staging.taxi_trips mediante copy_expert."""
    print("🚀 Cargando datos en staging.taxi_trips mediante COPY...")
    
    # Crear buffer en memoria CSV
    buffer = io.StringIO()
    df.to_csv(buffer, index=False, header=False, na_rep='\\N')
    buffer.seek(0)

    cursor = conn.cursor()
    
    # Consulta de COPY optimizada
    columns = ", ".join(df.columns)
    copy_sql = f"""
        COPY staging.taxi_trips ({columns})
        FROM STDIN WITH (FORMAT CSV, NULL '\\N', DELIMITER ',');
    """

    cursor.copy_expert(sql=copy_sql, file=buffer)
    conn.commit()
    cursor.close()
    print("✅ Carga masiva completada con éxito en PostgreSQL.")

def clean_temp_file(file_path: str):
    """Elimina el archivo Parquet descargado para optimizar espacio en disco."""
    if file_path and os.path.exists(file_path):
        os.remove(file_path)
        print(f"🗑️ Archivo temporal eliminado: {file_path}")

def run_pipeline_for_year(year: int):
    """Orquesta todo el proceso para un año completo (mes a mes)."""
    print(f"============ INICIANDO PIPELINE PARA EL AÑO {year} ============")
    
    conn = get_db_connection()
    
    for month in range(1, 13):
        print(f"\n--- Procesando Mes {month:02d}/{year} ---")
        parquet_file = download_parquet(year, month)
        
        if parquet_file is None:
            continue
            
        try:
            df_clean = transform_data(parquet_file)
            fast_load_to_staging(df_clean, conn)
        except Exception as e:
            print(f"❌ Error durante el procesamiento de {year}-{month:02d}: {e}")
            conn.rollback()
        finally:
            clean_temp_file(parquet_file)
            
    conn.close()
    print(f"\n🎉 PIPELINE FINALIZADO PARA EL AÑO {year}")

if __name__ == "__main__":
    # Permite pasar el año desde la línea de comandos (ej: python script.py 2024)
    target_year = int(sys.argv[1]) if len(sys.argv) > 1 else 2024
    run_pipeline_for_year(target_year)