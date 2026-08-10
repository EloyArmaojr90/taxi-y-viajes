import io
import pandas as pd
import os
from extraction import extra_dim_ubications

def load_table_ubication(conn, new_schema):
    """ """
    try:
        # Creamos la coneccion 
        cursor = conn.cursor()
        
        # Decargamos la tabla de ubicaciones desde la fuente de taxis amarillos
        df_zones = extra_dim_ubications()
        
        # Preparamos el buffer en memoria RAM
        output = io.StringIO()
        df_zones.to_csv(output, sep='\t', header=False, index=False)
        output.seek(0)

        # Ingesta masiva (Bulk Insert) usando copy_expert
        print("🚀 Iniciando ingesta masiva en PostgreSQL...")
        table_name = f'"{new_schema}"."dim_location"'
        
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
        if cursor is not None:
            cursor.close()
    
    
def load_fact_table(conn, target_schema, new_schema, table):
    """Carga la tabla de hechos en PostgreSQL."""
    print("🚀 Iniciando la carga de la tabla de hechos (fact table)...")

    cursor = conn.cursor()
    
    query = f"""
    WITH inserted_rows AS (
        -- Insertar filas no procesadas de {target_schema} a {new_schema}
        INSERT INTO {new_schema}.{table} (
            vendor_id, rate_code_id, payment_type_id, store_and_fwd_id,
            pickup_location_id, dropoff_location_id,
            pickup_date_id, dropoff_date_id,
            pickup_period_id, dropoff_period_id,
            flag_id,
            pickup_time, dropoff_time, trip_duration_min,
            passenger_count, trip_distance, fare_amount, extra, mta_tax, tip_amount,
            tolls_amount, improvement_surcharge, total_amount, congestion_surcharge, airport_fee
        )
        SELECT 
            s.vendorid, 
            COALESCE(s.ratecodeid, 99),
            COALESCE(s.payment_type, 5),
            
            CASE 
                WHEN UPPER(TRIM(s.store_and_fwd_flag)) = 'Y' THEN 1
                WHEN UPPER(TRIM(s.store_and_fwd_flag)) = 'N' THEN 2
                ELSE 99 
            END AS store_and_fwd_id,
            
            lp.location_id,
            ld.location_id,
            
            dp.date_id,
            dd.date_id,
            
            pp.period_id,
            pd.period_id,
            
            f.flag_id,
            
            s.pickup_time, 
            s.dropoff_time, 
            s.trip_duration_min,
            
            s.passenger_count, 
            s.trip_distance, 
            s.fare_amount, 
            s.extra, 
            s.mta_tax, 
            s.tip_amount,
            s.tolls_amount, 
            s.improvement_surcharge, 
            s.total_amount, 
            s.congestion_surcharge, 
            s.airport_fee
        FROM {target_schema}.taxi_trips s
        LEFT JOIN {new_schema}.dim_location lp ON s.pulocationid = lp.location_id
        LEFT JOIN {new_schema}.dim_location ld ON s.dolocationid = ld.location_id
        LEFT JOIN {new_schema}.dim_date dp ON s.pickup_date = dp.full_date
        LEFT JOIN {new_schema}.dim_date dd ON s.dropoff_date = dd.full_date
        LEFT JOIN {new_schema}.dim_period_of_day pp ON s.pickup_time_of_day = pp.period_name
        LEFT JOIN {new_schema}.dim_period_of_day pd ON s.dropoff_time_of_day = pd.period_name
        LEFT JOIN {new_schema}.dim_trip_flags f ON 
            f.is_store_and_fwd = CASE 
                WHEN UPPER(TRIM(s.store_and_fwd_flag)) = 'Y' THEN 1
                WHEN UPPER(TRIM(s.store_and_fwd_flag)) = 'N' THEN 2
                ELSE 0 
            END AND
            f.is_null_passenger = COALESCE(s.is_null_passenger, 0) AND
            f.is_negative_amount = COALESCE(s.is_negative_amount, 0) AND
            f.is_zero_passenger = COALESCE(s.is_zero_passenger, 0) AND
            f.is_invalid_distance = COALESCE(s.is_invalid_distance, 0) AND
            f.is_invalid_time = COALESCE(s.is_invalid_time, 0) AND
            f.is_excessive_time = COALESCE(s.is_excessive_time, 0)
        WHERE s.is_processed = FALSE
        RETURNING 1
    )
    -- 2. Marcar como procesados únicamente los datos cargados en esta transacción
    UPDATE {target_schema}.taxi_trips
    SET is_processed = TRUE,
        processed_at = CURRENT_TIMESTAMP
    WHERE is_processed = FALSE;
    """
    
    try:
        print("⏳ Iniciando transferencia de Staging a Analytics Fact Table...")
        cursor.execute(query)
        processed_count = cursor.rowcount
        conn.commit()
        print(f"✅ ¡Proceso completado con éxito! Se procesaron {processed_count} filas.")
    except Exception as e:
        print(f"❌ Error durante la ejecución del ETL: {e}")
        if conn is not None and not conn.closed:
            conn.rollback()
    finally:
        if cursor is not None:
            cursor.close()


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
        columns = [
            'vendorid', 'passenger_count', 'trip_distance', 'ratecodeid', 'store_and_fwd_flag',
            'pulocationid', 'dolocationid', 'payment_type', 'fare_amount', 'extra', 'mta_tax',
            'tip_amount', 'tolls_amount', 'improvement_surcharge', 'total_amount',
            'congestion_surcharge', 'airport_fee', 'is_negative_amount', 'is_null_passenger',
            'is_zero_passenger', 'is_invalid_distance', 'is_invalid_time', 'is_excessive_time',
            'trip_duration_min', 'pickup_date', 'pickup_time', 'pickup_time_of_day',
            'dropoff_date', 'dropoff_time', 'dropoff_time_of_day'
        ]
        columns_sql = ', '.join(columns)
        
        # Usamos COPY desde STDIN con formato CSV separado por tabulaciones
        cursor.copy_expert(
            f"COPY {table_name} ({columns_sql}) FROM STDIN WITH (FORMAT csv, DELIMITER E'\\t', HEADER false, NULL '')", 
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
    