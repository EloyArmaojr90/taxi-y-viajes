# End-to-End Taxi Trips Data Pipeline & Data Warehouse

Este repositorio contiene un proyecto de Data Engineering orientado a analizar y preparar datos de taxis amarillos de Nueva York para convertirlos en información útil para análisis y reporting.

## Qué hace el proyecto

El flujo del proyecto incluye:
- extracción de datos desde la fuente oficial de NYC TLC,
- limpieza y transformación de los registros,
- creación de indicadores de calidad de datos,
- carga de información a PostgreSQL en un esquema de staging,
- construcción de un modelo analítico tipo estrella para consultas de negocio.

## Estructura general del repositorio

- Data_engineer/: contiene los scripts, notebooks y la lógica del pipeline ETL.
- Data_engineer/automatization/: carpeta donde se encuentra la automatización del proceso ETL, incluyendo los módulos de extracción, transformación, carga y sincronización con Render.
- images/: recursos visuales del proyecto.
- requirements.txt: dependencias de Python necesarias para ejecutar el proyecto.

## Documentación del proyecto

Este README principal ofrece una visión general del proyecto y su propósito.

Además, existe otro README dentro de la carpeta Data_engineer que describe en detalle el análisis exploratorio de datos (EDA) de ingeniería, incluyendo:
- la exploración de calidad del dato,
- la identificación de valores nulos, negativos y anomalías,
- la lógica de transformación aplicada a los registros,
- y el diseño del modelo dimensional para el Data Warehouse.

## Flujo principal

1. Extracción de los archivos Parquet de la fuente oficial.
2. Transformación y enriquecimiento de los datos.
3. Carga a PostgreSQL en el esquema staging.
4. Preparación de tablas analíticas para consultas y dashboards.

## Recomendación

Para entender mejor la parte técnica del análisis y la ingeniería de datos, se recomienda revisar el README de la carpeta Data_engineer, ya que allí se explica con más profundidad el EDA y las decisiones tomadas durante el proceso.
