import os
import threading
from config import get_connection, get_connection_render
from psycopg2.extras import execute_values
from Data_engineer.automatization.create_schema_table import ensure_render_schema_and_tables


# Mapeo de tablas de hechos para control incremental
FACT_TABLE_PRIMARY_KEYS = {
    "fact_taxi_trips": "trip_id"
}

# Mapeo de tablas de dimensiones que se cargan una sola vez en Render
DIMENSION_TABLE_PRIMARY_KEYS = {
    "dim_vendor": "vendor_id",
    "dim_rate_code": "rate_code_id",
    "dim_payment_type": "payment_type_id",
    "dim_location": "location_id",
    "dim_date": "date_id",
    "dim_period_of_day": "period_id",
    "dim_trip_flags": "flag_id"
}

_render_migration_thread = None

def migrate_incremental_async():
    """Inicia la migración a Render en segundo plano sin bloquear el pipeline principal."""
    global _render_migration_thread
    
    if _render_migration_thread is not None and _render_migration_thread.is_alive():
        print("🧵 La migración a Render ya está en curso. Continuando con PostgreSQL...")
        return _render_migration_thread

    def run_in_background():
        try:
            migrate_incremental()
        except Exception as exc:
            print(f"❌ Error en la migración en segundo plano: {exc}")

    _render_migration_thread = threading.Thread(target=run_in_background, name="render-migration", daemon=False)
    _render_migration_thread.start()
    print("🧵 Migración a Render iniciada en segundo plano.")
    return _render_migration_thread


def setup_render_dimensions_once():
    """Carga las tablas de dimensión en Render una sola vez."""
    schema_render = os.getenv("DB_SCHEMA")
    print("🔌 Iniciando carga inicial de dimensiones en Render...")

    conn_local = get_connection()
    conn_render = get_connection_render()
    cursor_local = conn_local.cursor()
    cursor_render = conn_render.cursor()

    try:
        ensure_render_schema_and_tables(conn_render)

        for table, pk in DIMENSION_TABLE_PRIMARY_KEYS.items():
            print(f"⏳ Verificando dimensión: {schema_render}.{table}...")
            cursor_render.execute(f"SELECT COUNT(*) FROM {schema_render}.{table};")
            count_render = cursor_render.fetchone()[0]

            if count_render > 0:
                print(f" ℹ️ {table} ya tiene datos en Render. Se omite la carga inicial.")
                continue

            cursor_local.execute(f"SELECT * FROM {schema_render}.{table} ORDER BY {pk} ASC;")
            rows = cursor_local.fetchall()

            if not rows:
                print(f" ⚠️ No hay filas para cargar en {table} desde el origen local.")
                continue

            col_names = [desc[0] for desc in cursor_local.description]
            cols_formatted = ", ".join(col_names)
            insert_query = f"INSERT INTO {schema_render}.{table} ({cols_formatted}) VALUES %s ON CONFLICT ({pk}) DO NOTHING;"
            execute_values(cursor_render, insert_query, rows, page_size=10000)
            conn_render.commit()
            print(f" ✅ {len(rows)} filas iniciales cargadas en {table}.")

        print("✅ Carga inicial de dimensiones en Render completada.")
    except Exception as e:
        print(f"❌ Error durante la carga inicial de dimensiones en Render: {e}")
        conn_render.rollback()
        raise
    finally:
        cursor_local.close()
        cursor_render.close()
        conn_local.close()
        conn_render.close()


def migrate_incremental():
    """Realiza la migración incremental de datos desde PostgreSQL local a Render."""
    schema_render = os.getenv("DB_SCHEMA")
    print("🔌 Conectando a PostgreSQL Local y Render...")
    conn_local = get_connection()
    conn_render = get_connection_render()

    cursor_local = conn_local.cursor()
    cursor_render = conn_render.cursor()

    try:
        ensure_render_schema_and_tables(conn_render)
        setup_render_dimensions_once()

        for table, pk in FACT_TABLE_PRIMARY_KEYS.items():
            print(f"⏳ Verificando carga incremental para: {schema_render}.{table}...")

            # 1. Obtener el valor máximo actual en Render (para saber desde dónde cargar)
            cursor_render.execute(f"SELECT COALESCE(MAX({pk}), 0) FROM {schema_render}.{table};")
            max_id_render = cursor_render.fetchone()[0]

            # 2. Extraer solo los registros nuevos desde el servidor local
            cursor_local.execute(f"""
                SELECT * FROM {schema_render}.{table} 
                WHERE {pk} > %s 
                ORDER BY {pk} ASC;
            """, (max_id_render,))
            
            rows = cursor_local.fetchall()

            if not rows:
                print(f" ℹ️ La tabla {table} ya está al día en Render. (0 filas nuevas)")
                continue

            # Nombres de columnas para el INSERT
            col_names = [desc[0] for desc in cursor_local.description]
            cols_formatted = ", ".join(col_names)

            # 3. Insertar únicamente los registros faltantes en Render
            insert_query = f"""
            INSERT INTO {schema_render}.{table} ({cols_formatted})
            VALUES %s
            ON CONFLICT ({pk}) DO NOTHING;
            """
            
            # Ejecución en bloques (lotes de 10,000 filas)
            execute_values(cursor_render, insert_query, rows, page_size=10000)
            conn_render.commit()
            print(f" ✅ ¡{len(rows)} filas nuevas insertadas en {table}!")

        print("\n🎉 Carga incremental de hechos a Render completada con éxito.")

    except Exception as e:
        print(f"❌ Error durante la migración incremental: {e}")
        conn_render.rollback()
    finally:
        cursor_local.close()
        cursor_render.close()
        conn_local.close()
        conn_render.close()
