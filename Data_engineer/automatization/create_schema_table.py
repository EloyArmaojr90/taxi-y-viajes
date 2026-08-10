import os
from config import create_conn, create_conn_render, get_connection_render


def create_schemas(conn, schema, new_schema):
    """Creamos los esquemas si no existen"""
    ddl_query = f"""CREATE SCHEMA IF NOT EXISTS {new_schema};
                    CREATE SCHEMA IF NOT EXISTS {schema};"""
    create_conn(ddl_query, conn)
    
    conn_render = None
    
    try:
        conn_render = get_connection_render()
        ddl_query_render = f"""CREATE SCHEMA IF NOT EXISTS {new_schema};"""
        create_conn_render(ddl_query_render, conn_render)
    finally:
        if conn_render is not None and hasattr(conn_render, 'closed') and not conn_render.closed:
            conn_render.close()
    
    return f"✅ Schemas '{new_schema}' y '{schema}' en local y '{new_schema}' en la nube creado exitosamente."


def create_necesary_table_stag(conn, schema):
    """Crea las tablas receptoras optimizadas en PostgreSQL."""    
    
    ddl_query = f"""
    
    ----- Tabla para almacenar los viajes de taxi procesados ------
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
        dropoff_time_of_day VARCHAR(20),
        is_processed BOOLEAN DEFAULT FALSE,
        processed_at TIMESTAMP
    );   
    
    -- Índice para acelerar la búsqueda de filas no procesadas
    CREATE INDEX IF NOT EXISTS idx_taxi_trips_unprocessed 
    ON {schema}.taxi_trips(is_processed) 
    WHERE is_processed = FALSE;

    ------- Tabla para almacenar los periodos procesados ------------
    CREATE TABLE IF NOT EXISTS {schema}.processed_periods (
        year INT,
        month INT,
        processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (year, month)
    );
    """
    
    create_conn(ddl_query, conn)
    

def create_necesary_table_analy(conn, schema, new_schema):
    """Crea las tablas de dimensiones necesarias en PostgreSQL."""
    
    ddl_query = f"""
    ------- DIMENSIÓN: TIPO DE PAGO -------
    -- crear la tabla de tipo de pago
    CREATE TABLE IF NOT EXISTS {new_schema}.dim_payment_type (
        payment_type_id SMALLINT PRIMARY KEY,
        description VARCHAR(30) NOT NULL
    );
    -- poblar la tabla de tipo de pago
    INSERT INTO {new_schema}.dim_payment_type (payment_type_id, description) VALUES
    (0, 'Flex Fare trip'),
    (1, 'Credit card'),
    (2, 'Cash'),
    (3, 'No charge'),
    (4, 'Dispute'),
    (5, 'Unknown'),
    (6, 'Voided trip')
    ON CONFLICT (payment_type_id) DO NOTHING;

    ------- DIMENSIÓN: TIPO DE TARIFA (RATE CODE) ------

    CREATE TABLE IF NOT EXISTS {new_schema}.dim_rate_code (
        rate_code_id SMALLINT PRIMARY KEY,
        description VARCHAR(30) NOT NULL
    );

    -- poblar la tabla de tipo de tarifa
    INSERT INTO {new_schema}.dim_rate_code (rate_code_id, description) VALUES
    (1, 'Standard rate'),
    (2, 'JFK'),
    (3, 'Newark'),
    (4, 'Nassau or Westchester'),
    (5, 'Negotiated fare'),
    (6, 'Group ride'),
    (99, 'Null/Unknown')
    ON CONFLICT (rate_code_id) DO NOTHING;

    ------- DIMENSIÓN: TIPO DE COMPAÑIA DE TAXI -------
    
    CREATE TABLE IF NOT EXISTS {new_schema}.dim_vendor (
        vendor_id SMALLINT PRIMARY KEY,
        vendor_name VARCHAR(100) NOT NULL
    );

    -- poblar la tabla de tipo de compañia de taxi
    INSERT INTO {new_schema}.dim_vendor (vendor_id, vendor_name) VALUES
    (1, 'Creative Mobile Technologies, LLC'),
    (2, 'Curb Mobility, LLC'),
    (6, 'Myle Technologies Inc'),
    (7, 'Helix')
    ON CONFLICT (vendor_id) DO NOTHING;

    ------- DIMENSIÓN: PERIODOS -------
    
    CREATE TABLE IF NOT EXISTS {new_schema}.dim_period_of_day (
        period_id SERIAL PRIMARY KEY,
        period_name VARCHAR(20) NOT NULL UNIQUE, -- 'Madrugada', 'Mañana', 'Tarde', 'Noche'
        hour_range VARCHAR(30) NOT NULL           -- Descripción opcional del rango de horas
    );

    -- poblar los 4 períodos exactos
    INSERT INTO {new_schema}.dim_period_of_day (period_name, hour_range)
    VALUES
    ('Early Morning', '00:00 - 05:59'),
    ('Morning',       '06:00 - 11:59'),
    ('Afternoon',     '12:00 - 17:59'),
    ('Night',         '18:00 - 23:59')
    ON CONFLICT (period_name) DO NOTHING;

    ------- DIMENSIÓN: FLAGS -------
    CREATE TABLE IF NOT EXISTS {new_schema}.dim_trip_flags (
        flag_id SERIAL PRIMARY KEY,
        is_store_and_fwd SMALLINT NOT NULL,
        is_null_passenger SMALLINT NOT NULL,
        is_negative_amount SMALLINT NOT NULL,
        is_zero_passenger SMALLINT NOT NULL,
        is_invalid_distance SMALLINT NOT NULL,
        is_invalid_time SMALLINT NOT NULL,
        is_excessive_time SMALLINT NOT NULL,
        CONSTRAINT unique_flag_combination UNIQUE (
            is_store_and_fwd,
            is_null_passenger,
            is_negative_amount, 
            is_zero_passenger, 
            is_invalid_distance, 
            is_invalid_time, 
            is_excessive_time
        )
    );

    ------- DIMENSIÓN: TIEMPO / CALENDARIO -------
    CREATE TABLE IF NOT EXISTS {new_schema}.dim_date (
        date_id INT PRIMARY KEY,               -- Formato YYYYMMDD
        full_date DATE NOT NULL,
        year SMALLINT NOT NULL,
        month SMALLINT NOT NULL,
        day SMALLINT NOT NULL,
        quarter SMALLINT NOT NULL,
        month_name VARCHAR(15) NOT NULL,
        day_of_week SMALLINT NOT NULL,         -- 1 (Lunes) a 7 (Domingo)
        day_name VARCHAR(15) NOT NULL,
        is_weekend BOOLEAN NOT NULL
    );

    ------- DIMENSIÓN: UBICACIONES --------
    CREATE TABLE IF NOT EXISTS {new_schema}.dim_location (
        location_id INT PRIMARY KEY,
        borough VARCHAR(50),
        zone_name VARCHAR(100),
        service_zone VARCHAR(50)
    );

    ------- TABLA DE HECHOS --------
    
    CREATE TABLE IF NOT EXISTS {new_schema}.fact_taxi_trips (
    -- Llave primaria única del viaje
    trip_id BIGSERIAL PRIMARY KEY,
    
    -- 🔗 CLAVES FORÁNEAS (Relaciones con Dimensiones)
    vendor_id SMALLINT REFERENCES {new_schema}.dim_vendor(vendor_id),
    rate_code_id SMALLINT REFERENCES {new_schema}.dim_rate_code(rate_code_id),
    payment_type_id SMALLINT REFERENCES {new_schema}.dim_payment_type(payment_type_id),
    store_and_fwd_id SMALLINT,
    
    -- Ubicaciones
    pickup_location_id INT REFERENCES {new_schema}.dim_location(location_id), 
    dropoff_location_id INT REFERENCES {new_schema}.dim_location(location_id),
    
    -- Role-Playing Dimension: Fechas
    pickup_date_id INT REFERENCES {new_schema}.dim_date(date_id),
    dropoff_date_id INT REFERENCES {new_schema}.dim_date(date_id),
    
    -- Role-Playing Dimension: Periodos del Día
    pickup_period_id INT REFERENCES {new_schema}.dim_period_of_day(period_id),
    dropoff_period_id INT REFERENCES {new_schema}.dim_period_of_day(period_id),
    
    -- Junk Dimension: Banderas de Calidad
    flag_id INT REFERENCES {new_schema}.dim_trip_flags(flag_id),

    -- 🕒 TIEMPOS EXACTOS
    pickup_time TIME,
    dropoff_time TIME,
    trip_duration_min REAL,

    -- 📊 MÉTRICAS DEL NEGOCIO (Los Hechos)
    passenger_count SMALLINT,
    trip_distance REAL,
    fare_amount REAL,
    extra REAL,
    mta_tax REAL,
    tip_amount REAL,
    tolls_amount REAL,
    improvement_surcharge REAL,
    total_amount REAL,
    congestion_surcharge REAL,
    airport_fee REAL
    );

    """
    
    create_conn(ddl_query, conn)


def populate_dim_trip_flags(conn, schema, new_schema):
    """Llena dim_trip_flags a partir de los datos ya cargados en taxi_trips."""
    ddl_query = f"""
    INSERT INTO {new_schema}.dim_trip_flags (
        is_store_and_fwd,
        is_null_passenger,
        is_negative_amount,
        is_zero_passenger,
        is_invalid_distance,
        is_invalid_time,
        is_excessive_time
    )
    SELECT DISTINCT
        CASE WHEN UPPER(TRIM(store_and_fwd_flag)) = 'Y' THEN 1
             WHEN UPPER(TRIM(store_and_fwd_flag)) = 'N' THEN 2
             ELSE 0 END AS is_store_and_fwd,
        COALESCE(is_null_passenger, 0),
        COALESCE(is_negative_amount, 0),
        COALESCE(is_zero_passenger, 0),
        COALESCE(is_invalid_distance, 0),
        COALESCE(is_invalid_time, 0),
        COALESCE(is_excessive_time, 0)
    FROM {schema}.taxi_trips
    WHERE store_and_fwd_flag IS NOT NULL
       OR is_null_passenger IS NOT NULL
       OR is_negative_amount IS NOT NULL
       OR is_zero_passenger IS NOT NULL
       OR is_invalid_distance IS NOT NULL
       OR is_invalid_time IS NOT NULL
       OR is_excessive_time IS NOT NULL
    ON CONFLICT (is_store_and_fwd, is_null_passenger, is_negative_amount, is_zero_passenger, is_invalid_distance, is_invalid_time, is_excessive_time) DO NOTHING;
    """
    create_conn(ddl_query, conn)


def populate_dim_date(conn, schema, new_schema):
    """Llena dim_date a partir de las fechas de taxi_trips."""
    ddl_query = f"""
    INSERT INTO {new_schema}.dim_date (
        date_id, full_date, year, quarter, month, month_name, day, day_of_week, day_name, is_weekend
    )
    SELECT DISTINCT
        CAST(TO_CHAR(d, 'YYYYMMDD') AS INT) AS date_id,
        d AS full_date,
        EXTRACT(YEAR FROM d)::SMALLINT AS year,
        EXTRACT(QUARTER FROM d)::SMALLINT AS quarter,
        EXTRACT(MONTH FROM d)::SMALLINT AS month,
        TO_CHAR(d, 'Month') AS month_name,
        EXTRACT(DAY FROM d)::SMALLINT AS day,
        EXTRACT(ISODOW FROM d)::SMALLINT AS day_of_week,
        TO_CHAR(d, 'Day') AS day_name,
        CASE WHEN EXTRACT(ISODOW FROM d) IN (6, 7) THEN TRUE ELSE FALSE END AS is_weekend
    FROM (
        SELECT DISTINCT pickup_date AS d FROM {schema}.taxi_trips
        UNION
        SELECT DISTINCT dropoff_date AS d FROM {schema}.taxi_trips
    ) dates
    WHERE d IS NOT NULL
    ON CONFLICT (date_id) DO NOTHING;
    """
    create_conn(ddl_query, conn)


def populate_dynamic_dimensions(conn, schema, new_schema):
    """Puebla las dimensiones dinámicas que dependen de los datos de taxi_trips."""
    populate_dim_date(conn, schema, new_schema)
    populate_dim_trip_flags(conn, schema, new_schema)


def ensure_render_schema_and_tables(conn_render):
    """Crea el schema y las tablas necesarias en Render antes de sincronizar datos."""
    schema_render = os.getenv("DB_SCHEMA")

    ddl_statements = [
        f"CREATE SCHEMA IF NOT EXISTS {schema_render};",
        f"""
        CREATE TABLE IF NOT EXISTS {schema_render}.dim_vendor (
            vendor_id SMALLINT PRIMARY KEY,
            vendor_name VARCHAR(100)
        );
        CREATE TABLE IF NOT EXISTS {schema_render}.dim_rate_code (
            rate_code_id SMALLINT PRIMARY KEY,
            description VARCHAR(30)
        );
        CREATE TABLE IF NOT EXISTS {schema_render}.dim_payment_type (
            payment_type_id SMALLINT PRIMARY KEY,
            description VARCHAR(30)
        );
        CREATE TABLE IF NOT EXISTS {schema_render}.dim_location (
            location_id INT PRIMARY KEY,
            borough VARCHAR(50),
            zone_name VARCHAR(100),
            service_zone VARCHAR(50)
        );
        CREATE TABLE IF NOT EXISTS {schema_render}.dim_date (
            date_id INT PRIMARY KEY,
            full_date DATE,
            year SMALLINT,
            month SMALLINT,
            day SMALLINT,
            quarter SMALLINT,
            month_name VARCHAR(15),
            day_of_week SMALLINT,
            day_name VARCHAR(15),
            is_weekend BOOLEAN
        );
        CREATE TABLE IF NOT EXISTS {schema_render}.dim_period_of_day (
            period_id SERIAL PRIMARY KEY,
            period_name VARCHAR(20) UNIQUE,
            hour_range VARCHAR(30)
        );
        CREATE TABLE IF NOT EXISTS {schema_render}.dim_trip_flags (
            flag_id SERIAL PRIMARY KEY,
            is_store_and_fwd SMALLINT,
            is_null_passenger SMALLINT,
            is_negative_amount SMALLINT,
            is_zero_passenger SMALLINT,
            is_invalid_distance SMALLINT,
            is_invalid_time SMALLINT,
            is_excessive_time SMALLINT
        );
        CREATE TABLE IF NOT EXISTS {schema_render}.fact_taxi_trips (
            trip_id BIGSERIAL PRIMARY KEY,    
            vendor_id SMALLINT,
            rate_code_id SMALLINT,
            payment_type_id SMALLINT,
            store_and_fwd_id SMALLINT,
            pickup_location_id INT, 
            dropoff_location_id INT,
            pickup_date_id INT,
            dropoff_date_id INT,
            pickup_period_id INT,
            dropoff_period_id INT,
            flag_id INT,
            pickup_time TIME,
            dropoff_time TIME,
            trip_duration_min REAL,
            passenger_count SMALLINT,
            trip_distance REAL,
            fare_amount REAL,
            extra REAL,
            mta_tax REAL,
            tip_amount REAL,
            tolls_amount REAL,
            improvement_surcharge REAL,
            total_amount REAL,
            congestion_surcharge REAL,
            airport_fee REAL
        );
        """
    ]

    try:
        create_conn_render(ddl_statements, conn_render)
        print("✅ Schema y tablas en Render preparados correctamente.")
    except Exception:
        if conn_render is not None and not conn_render.closed:
            try:
                conn_render.rollback()
            except Exception:
                pass
        raise

        