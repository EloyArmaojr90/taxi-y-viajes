import os
import sys
from extraction import download_parquet, remove_temp_file
from transformation import clean_and_transform
from config import get_connection
from load import bulk_insert_to_staging, insert_processed_period, load_fact_table, load_table_ubication
from create_schema_table import create_necesary_table_analy, create_necesary_table_stag, create_schemas, populate_dynamic_dimensions
from migration_render import migrate_incremental_async

def run_pipeline(year: int):
    """Orquesta la ejecución del pipeline completo para un año dado."""
    print(f"==================================================")
    print(f"🚀 INICIANDO PIPELINE DE TAXI DATA PARA EL AÑO {year}")
    print(f"==================================================")
    
    # Verifiquemos que las tablas necesarias existan antes de iniciar el proceso
    
    ###### Creamos las tablas necesarias si no existen en el schema staging
    # Local
    conn = get_connection()
    
    schema = os.getenv("SCHEMA_TARGET")
    new_schema = os.getenv("DB_SCHEMA")
    table = os.getenv("TABLE_FACT")
    
    cursor = conn.cursor()
    print("🔒 Conexión segura establecida con PostgreSQL.")
    
    print("Creando los esquemas en las bases de datos")
    # Si los esquemas no existen, podemos crearla automáticamente
    create_schemas(conn, schema, new_schema)
    print("esquemas creados exitosamente")
    
    # Si las tablas no existen las creamos
    create_necesary_table_stag(conn, schema)
    create_necesary_table_analy(conn, schema, new_schema)
    load_table_ubication(conn, new_schema)
    #print(f"✅ Tablas en el schema '{new_schema}' creadas y cargadas exitosamente.")
    cursor.close()
            
    render_thread = None
    for month in range(1, 3):
        print(f"\n▶️ Procesando Mes {month:02d}/{year}...")
        file_path = download_parquet(year, month, conn)
        
        if not file_path:
            continue
            
        try:
            df_clean = clean_and_transform(file_path)
            
            #### Insertamos los datos limpios en la tabla de postgres
            bulk_insert_to_staging(df_clean, conn, schema)
            insert_processed_period(year, month, conn, schema)
            populate_dynamic_dimensions(conn, schema, new_schema)
            
            ### Removemos el archivo temporal descargado
            remove_temp_file(file_path)

            ### Insertamos los datos en la tabla de hechos
            load_fact_table(conn, schema, new_schema, table)

            # Iniciamos la migración a Render después del primer mes completado.
            render_thread = migrate_incremental_async()
            
        except Exception as e:
            print(f"❌ Error en el procesamiento del mes {month:02d}: {e}")
            if conn is not None and hasattr(conn, 'closed') and not conn.closed:
                conn.rollback()
   
    if conn is not None and hasattr(conn, 'closed') and not conn.closed:
        conn.close()

    # Esperamos a que termine la migración a Render si se inició.
    if render_thread is not None:
        print("⏳ Esperando a que la migración a Render finalice...")
        render_thread.join()
        print("✅ Migración a Render completada.")

    print(f"\n🎉 PIPELINE FINALIZADO CON ÉXITO PARA EL AÑO {year}")

if __name__ == "__main__":
    # Permite pasar el año como parámetro desde la consola: python main.py 2024
    year = int(sys.argv[1]) if len(sys.argv) > 1 else 2024
    run_pipeline(year)