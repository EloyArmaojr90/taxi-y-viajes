import os
import urllib.request
import config
import pandas as pd

def extra_dim_ubications():
    # Cargamos variables de entorno desde el archivo .env

    # URL del catálogo oficial de zonas de la NYC TLC
    url_zones = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv"

    print("Descargando catálogo de zonas de NYC...")
    df_zones = pd.read_csv(url_zones)

    # Renombramos columnas para la tabla dw.dim_location
    df_zones = df_zones.rename(columns={
        'LocationID': 'location_id',
        'Borough': 'borough',
        'Zone': 'zone_name',
        'service_zone': 'service_zone'
    })

    return df_zones

def download_parquet(year: int, month: int, conn) -> str:
    # verifica que el mes esté en el rango válido
    if month < 1 or month > 12:
        print(f"⚠️ Mes inválido: {month}. Debe estar entre 1 y 12.")
        return None
    else:
        # Verificamos que esta fecha no esté dentro de la base de datos, para no volver a procesarla y además vemos si el archivo ya existe en el disco local
        schema = os.getenv("SCHEMA_TARGET")
        
        cursor = conn.cursor()
        cursor.execute(f"SELECT EXISTS(SELECT 1 FROM {schema}.processed_periods WHERE year = {year} AND month = {month})")
        date_exists = cursor.fetchone()[0]
        cursor.close()
        
        month_str = f"{month:02d}"
        file_path = f"yellow_tripdata_{year}_{month_str}.parquet"
        
        if os.path.exists(file_path):
            print(f"✅ El archivo para {year}-{month:02d} ya existe localmente.")
            return file_path
        
        elif date_exists:
            print(f"⚠️ Los datos para {year}-{month:02d} ya existen en la base de datos.")
            return None
        
        else:
            """Descarga el Parquet de un mes/año específico y devuelve la ruta local."""
            url = f"{config.BASE_URL}{year}-{month_str}.parquet"
            
            print(f"📥 Descargando: {url}")
            try:
                urllib.request.urlretrieve(url, file_path)
                print(f"✅ Descargado correctamente: {file_path}")
                return file_path
            except Exception as e:
                print(f"⚠️ Error al descargar el archivo {year}-{month_str}: {e}")
                return None

def remove_temp_file(file_path: str):
    """Elimina el archivo Parquet temporal del disco local."""
    if file_path and os.path.exists(file_path):
        os.remove(file_path)
        print(f"🗑️ Archivo temporal eliminado: {file_path}")