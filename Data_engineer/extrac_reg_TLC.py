import os
import requests
import pandas as pd

def descargar_datos_taxis(año: str, mes: str):
    """
    Descarga el archivo Parquet oficial de los taxis amarillos de NYC
    para un año y mes específicos.
    """
    # 1. Construimos la URL oficial de NYC
    url = f"https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_{año}-{mes}.parquet"
    nombre_archivo = f"yellow_tripdata_{año}-{mes}.parquet"
    
    print(f"🌐 Conectando al servidor de NYC para descargar el mes {mes}/{año}...")
    
    try:
        # 2. Hacemos la petición a la web de forma segura
        respuesta = requests.get(url, stream=True)
        
        # Validamos si la URL existe (Código 200 significa OK)
        if respuesta.status_code == 200:
            print("📥 Descargando el archivo (esto puede tomar unos segundos)...")
            
            # Guardamos el archivo binario en nuestra carpeta local
            with open(nombre_archivo, "wb") as archivo:
                archivo.write(respuesta.content)
                
            print(f"✅ Archivo guardado con éxito como: {nombre_archivo}")
            return nombre_archivo
        else:
            print(f"❌ Error: No se encontraron datos para la fecha {mes}/{año}. Código: {respuesta.status_code}")
            return None
            
    except Exception as e:
        print(f"❌ Ocurrió un error inesperado durante la descarga: {e}")
        return None

# ==========================================
# EJECUCIÓN PRINCIPAL
# ==========================================
if __name__ == "__main__":
    # Vamos a descargar Enero de 2024 (un mes completo con millones de registros)
    archivo_descargado = descargar_datos_taxis(año="2024", mes="01")
    
    if archivo_descargado:
        print("\n📊 ¡Momento de explorar los datos con Pandas!")
        # Leemos el archivo Parquet de forma veloz gracias a pyarrow
        df = pd.read_parquet(archivo_descargado)
        
        # Mostramos cuántas filas y columnas tiene este mes
        filas, columnas = df.shape
        print(f"Registros totales cargados en memoria: {filas:,} filas y {columnas} columnas.")
        
        # Echamos un vistazo a las primeras 3 filas
        print("\n👀 Primeras filas del dataset:")
        print(df[["tpep_pickup_datetime", "trip_distance", "total_amount"]].head(3))