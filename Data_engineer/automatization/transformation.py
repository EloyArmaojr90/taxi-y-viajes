import pandas as pd
import numpy as np

def clean_and_transform(file_path: str) -> pd.DataFrame:
    """Aplica las transformaciones, banderas de calidad y formateo de tipos."""
    print("🧹 Transformando y limpiando datos...")
    df = pd.read_parquet(file_path)
    
    ################################################################################################
    # Nombres de columnas a minúsculas
    ################################################################################################
    
    df.columns = df.columns.str.lower()
    
    ################################################################################################
    # Variables financieras (evitamos inflar ingresos falsos en auditorías)
    ################################################################################################
    
    df['congestion_surcharge'] = df['congestion_surcharge'].fillna(0.0)
    df['airport_fee'] = df['airport_fee'].fillna(0.0)

    ################################################################################################
    # Variables técnicas/categóricas (mapeo transparente para el equipo de ML y BI)
    
    df['passenger_count'] = df['passenger_count'].fillna(-1).astype(int)
    df['ratecodeid'] = df['ratecodeid'].fillna(99).astype(int)
    df['store_and_fwd_flag'] = df['store_and_fwd_flag'].fillna('U')
    
    ################################################################################################
    #Eliminacion de filas duplicadas
    ################################################################################################
    
    df = df.drop_duplicates()
    
    ################################################################################################
    # Flags operacionales clave (Variables no financieras)
    ################################################################################################
    
    # Definimos las columnas financieras
    cols_financieras = [
    'fare_amount', 'extra', 'mta_tax', 'tip_amount', 
    'tolls_amount', 'improvement_surcharge', 'total_amount', 
    'congestion_surcharge', 'airport_fee'
    ]

    # Flag Consolidada (Recomendada para rendimiento)
    # Marca 1 si AL MENOS UNA columna de la fila es negativa
    cols_finan_nega = np.any(df[cols_financieras].values < 0, axis=1)
    df['is_negative_amount'] = np.where(cols_finan_nega, 1, 0)

    
    df['is_null_passenger'] = np.where(df['passenger_count'] < 0, 1, 0)
    df['is_zero_passenger'] = np.where(df['passenger_count'] == 0, 1, 0)
    df['is_invalid_distance'] = np.where(df['trip_distance'] <= 0, 1, 0)

    ################################################################################################
    # Conversión a datetimes y extracción de fechas/tiempos
    ################################################################################################
    
    # Veamos si las columnas de fecha y hora estan bien formateadas, si no lo están, las convertimos a datetime
    if not pd.api.types.is_datetime64_any_dtype(df['tpep_pickup_datetime']):
        df['tpep_pickup_datetime'] = pd.to_datetime(df['tpep_pickup_datetime'])
    if not pd.api.types.is_datetime64_any_dtype(df['tpep_dropoff_datetime']):
        df['tpep_dropoff_datetime'] = pd.to_datetime(df['tpep_dropoff_datetime'])
    
    
    df['pickup_date'] = df['tpep_pickup_datetime'].dt.date
    df['pickup_time'] = df['tpep_pickup_datetime'].dt.time
    df['dropoff_date'] = df['tpep_dropoff_datetime'].dt.date
    df['dropoff_time'] = df['tpep_dropoff_datetime'].dt.time
    
    
    # Cálculo de duración en minutos
    df['trip_duration_min'] = (
            (df['tpep_dropoff_datetime'] - df['tpep_pickup_datetime']).dt.total_seconds() / 60.0
        ).round(2)
    
    # Eliminamos las columnas originales
    df = df.drop(columns=['tpep_pickup_datetime', 'tpep_dropoff_datetime'])
    
    # Banderas de Calidad
    df['is_invalid_time'] = np.where(df['trip_duration_min'] <= 0, 1, 0)
    df['is_excessive_time'] = np.where(df['trip_duration_min'] > 1440, 1, 0)
    
    print("✅ Transformación y limpieza completadas.")
    
    # Extraemos las horas puras (0 a 23) de ambas columnas
    hora_pickup = df['pickup_time'].apply(lambda x: x.hour)
    hora_dropoff = df['dropoff_time'].apply(lambda x: x.hour)

    print("🕒 Clasificando viajes por franjas horarias...")
    # Definimos las etiquetas universales
    options = ['Early Morning', 'Morning', 'Afternoon', 'Night']

    # Condiciones para la SALIDA (Pickup)
    conditions_pickup = [
        (hora_pickup >= 0) & (hora_pickup < 6),
        (hora_pickup >= 6) & (hora_pickup < 12),
        (hora_pickup >= 12) & (hora_pickup < 18),
        (hora_pickup >= 18) & (hora_pickup <= 23)
    ]

    # Condiciones para la LLEGADA (Dropoff)
    conditions_dropoff = [
        (hora_dropoff >= 0) & (hora_dropoff < 6),
        (hora_dropoff >= 6) & (hora_dropoff < 12),
        (hora_dropoff >= 12) & (hora_dropoff < 18),
        (hora_dropoff >= 18) & (hora_dropoff <= 23)
    ]

    # Asignamos con np.select a dos columnas distintas
    df['pickup_time_of_day'] = np.select(conditions_pickup, options, default='Unknown')
    df['dropoff_time_of_day'] = np.select(conditions_dropoff, options, default='Unknown')

    ################################################################################################
    # Re-ordenamos las columnas
    ################################################################################################
    columnas_reordenadas = [
                'vendorid',
                'passenger_count',
                'trip_distance',
                'ratecodeid',
                'store_and_fwd_flag',
                'pulocationid',
                'dolocationid',
                'payment_type',
                'fare_amount',
                'extra',
                'mta_tax',
                'tip_amount',
                'tolls_amount',
                'improvement_surcharge',
                'total_amount',
                'congestion_surcharge',
                'airport_fee',
                'is_negative_amount',
                'is_null_passenger',
                'is_zero_passenger',
                'is_invalid_distance',
                'is_invalid_time',
                'is_excessive_time',
                'trip_duration_min',
                'pickup_date',
                'pickup_time',
                'pickup_time_of_day',
                'dropoff_date',
                'dropoff_time',
                'dropoff_time_of_day'
    ]

    df_clean = df.copy()
    df_clean = df_clean[columnas_reordenadas]
    
    ################################################################################################
    # Por ultimo transformaremos las columnas en su extension especifica
    ################################################################################################
    
    colum_transf = [
                    'vendorid', 'pulocationid', 'dolocationid', 'is_negative_amount', 'is_zero_passenger',
                    'is_invalid_distance', 'is_invalid_time', 'is_excessive_time', 'payment_type'
                    ]
    for i in colum_transf:
        df_clean[i] = df_clean[i].astype(int)
    
    return df_clean