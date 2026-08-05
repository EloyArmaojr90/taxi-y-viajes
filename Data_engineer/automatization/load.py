import io
import pandas as pd


def bulk_insert_to_staging(df_clean: pd.DataFrame, conn, schema):
    """Realiza la carga masiva incremental a staging.taxi_trips vía COPY FROM."""
    print("🚀 Ejecutando carga masiva con COPY en staging.taxi_trips...")
    cursor = None
    try:
        
        if df_clean.empty:
            print("⚠️ No hay datos para insertar en staging.taxi_trips. Se omite la carga.")
            return
        
        cursor = conn.cursor()
        print("🔒 Conexión segura establecida con PostgreSQL.")

        # Preparamos el buffer en memoria RAM
        output = io.StringIO()
        df_clean.to_csv(output, sep='\t', header=False, index=False)
        output.seek(0)

        # Ingesta masiva (Bulk Insert) usando copy_expert
        print("🚀 Iniciando ingesta masiva en PostgreSQL...")
        table_name = f'"{schema}"."taxi_trips"'
        
        # Usamos COPY desde STDIN con formato CSV separado por tabulaciones
        cursor.copy_expert(
            f"COPY {table_name} FROM STDIN WITH (FORMAT csv, DELIMITER E'\\t', HEADER false, NULL '')", 
            output
        )
        conn.commit()
        print("✅ ¡Ingesta masiva completada exitosamente en segundos!")

    except Exception as e:
        if conn is not None and not conn.closed:
            conn.rollback()
        print(f"❌ Ocurrió un error en el proceso: {e}")
    finally:
        # 6. Cerramos recursos de forma segura
        if cursor is not None:
            cursor.close()

def insert_processed_period(year: int, month: int, conn, schema: str):
    """Inserta un registro en la tabla processed_periods para marcar el mes/año como procesado."""
    print(f"📝 Marcando {year}-{month:02d} como procesado en {schema}.processed_periods...")
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute(
            f"INSERT INTO {schema}.processed_periods (year, month) VALUES (%s, %s)", 
            (year, month)
        )
        conn.commit()
        print(f"✅ Registro insertado exitosamente para {year}-{month:02d}.")
    except Exception as e:
        if conn is not None and not conn.closed:
            conn.rollback()
        print(f"❌ Error al insertar el registro en processed_periods: {e}")
    finally:
        if cursor is not None:
            cursor.close()
    