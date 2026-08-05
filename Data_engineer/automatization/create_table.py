# DDL: Creamos el esquema y la tabla receptora optimizada
import os
from config import get_connection
from dotenv import load_dotenv    

load_dotenv() 
conn = get_connection()
schema = os.getenv("SCHEMA_TARGET")

def create_conn(ddl_query: str):
    """Establece la conexión con la base de datos PostgreSQL."""
    try:
        cursor = conn.cursor()
        cursor.execute(ddl_query)
        conn.commit()
        print(f"✅ Tablas en el esquema '{schema}' creadas o verificadas exitosamente.")
    except Exception as e:
        print(f"❌ Error al crear las tablas: {e}")
        conn.rollback()
    finally:
        cursor.close()
        conn.close()

def create_necesary_table():
    """Crea las tablas receptoras optimizada en PostgreSQL."""    
     
    ddl_query = f"""
    CREATE TABLE IF NOT EXISTS {schema}.taxi_trips (
        vendorid INT,
        passenger_count INT,
        trip_distance REAL,
        ratecodeid INT,
        store_and_fwd_flag VARCHAR(1),
        pulocationid INT,
        dolocationid INT,
        payment_type INT,
        fare_amount REAL,
        extra REAL,
        mta_tax REAL,
        tip_amount REAL,
        tolls_amount REAL,
        improvement_surcharge REAL,
        total_amount REAL,
        congestion_surcharge REAL,
        airport_fee REAL,
        is_negative_amount SMALLINT,
        is_null_passenger SMALLINT,
        is_zero_passenger SMALLINT,
        is_invalid_distance SMALLINT,
        is_invalid_time SMALLINT,
        is_excessive_time SMALLINT,
        trip_duration_min REAL,
        pickup_date DATE,
        pickup_time TIME,
        pickup_time_of_day VARCHAR(20),
        dropoff_date DATE,
        dropoff_time TIME,
        dropoff_time_of_day VARCHAR(20)
    );   
    
    CREATE TABLE IF NOT EXISTS {schema}.processed_periods (
            year INT,
            month INT,
            processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (year, month)
        ); 
    """
    
    create_conn(ddl_query)
