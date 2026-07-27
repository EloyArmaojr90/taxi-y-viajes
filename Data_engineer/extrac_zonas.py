import os
import pandas as pd
from sqlalchemy import create_engine
from dotenv import load_dotenv

def cargar_dimension_ubicaciones():
    # Cargamos variables de entorno desde el archivo .env
    load_dotenv(dotenv_path=".env", override=True)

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

    # Construimos la cadena de conexión
    db_user = os.getenv("DB_USER")
    db_pass = os.getenv("DB_PASSWORD")
    db_host = os.getenv("DB_HOST")
    db_port = os.getenv("DB_PORT")
    db_name = os.getenv("DB_NAME")

    engine = create_engine(f"postgresql://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}")

    tabla_destino = os.getenv("DB_SCHEMA")
    try:
        print(f"🚀 Insertando datos en '{tabla_destino}.dim_location'...")
        
        # Con el bloque 'with', la conexión se abre y se cierra automáticamente
        with engine.begin() as connection:
            
            # Cargamos los datos a PostgreSQL
            df_zones.to_sql(
                name='dim_location', 
                con=connection, 
                schema=tabla_destino, 
                if_exists='replace', 
                index=False
            )
            # Definimos la PRIMARY KEY inmediatamente
            connection.exec_driver_sql(
                f"ALTER TABLE {tabla_destino}.dim_location ADD CONSTRAINT pk_dim_location PRIMARY KEY (location_id);"
            )
        print(f"✅ ¡Dimensión {tabla_destino}.dim_location cargada y guardada exitosamente!")

    except Exception as e:
        print(f"❌ Error durante la carga de la dimensión: {e}")

    finally:
        # Liberar el motor de base de datos de la memoria
        engine.dispose()
        print("🔒 Conexiones cerradas correctamente.")

if __name__ == "__main__":
    cargar_dimension_ubicaciones()