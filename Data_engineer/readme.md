# NYC Yellow Taxi - Data Engineering Pipeline (ETL + Data Warehouse)

## Introducción

Este proyecto tiene como objetivo diseñar e implementar un Pipeline de Data Engineering basado en un proceso ETL (Extract, Transform and Load) utilizando datos abiertos de los taxis amarillos de la ciudad de Nueva York (NYC Yellow Taxi). El propósito principal es transformar millones de registros operacionales en un modelo analítico optimizado que permita realizar consultas eficientes, análisis exploratorios y la construcción futura de dashboards y modelos de Business Intelligence.

El proyecto aborda las siguientes etapas:

* Extracción automatizada de los datos desde la fuente oficial.
* Análisis exploratorio de datos (EDA) enfocado en calidad del dato.
* Limpieza y transformación de la información utilizando reglas de negocio.
* Construcción de un entorno Staging en PostgreSQL.
* Diseño e implementación de un Data Warehouse utilizando un modelo dimensional tipo estrella (Star Schema).
* Publicación de la base de datos en Render para su consumo por cualquier usuario registrado en la plataforma.

---

## Objetivos del Proyecto

Los principales objetivos del proyecto son:

1. Construir un Pipeline ETL reproducible y automatizado.
2. Garantizar la calidad del dato mediante procesos de auditoría y limpieza.
3. Preservar información operacional relevante evitando eliminar registros que representan situaciones reales del negocio.
4. Diseñar un modelo dimensional optimizado para consultas analíticas.
5. Facilitar el consumo de la información desde herramientas de Business Intelligence y análisis de datos.
6. Publicar la solución en la nube mediante PostgreSQL alojado en Render.

---

## Fuente de Datos

Los datos fueron obtenidos desde el portal oficial de datos abiertos de la NYC Taxi and Limousine Commission (NYC TLC), organismo encargado de regular el sistema de taxis y vehículos de alquiler de Nueva York.

### Dataset utilizado

* yellow_tripdata_2024-01.parquet

Este dataset contiene millones de viajes realizados durante enero del año 2024 e incluye información relacionada con:

* horarios de los viajes,
* distancias recorridas,
* montos cobrados,
* tipo de tarifa aplicada,
* método de pago utilizado,
* ubicación de origen y destino,
* información técnica del taxímetro.

Además, el catálogo oficial de zonas fue descargado desde NYC TLC para construir la dimensión de ubicaciones del Data Warehouse.

---

## Diccionario de Datos

| Columna               | Descripción                                                                                          |
| --------------------- | ---------------------------------------------------------------------------------------------------- |
| VendorID              | Proveedor del sistema de taxímetro utilizado por el taxi.                                            |
| tpep_pickup_datetime  | Fecha y hora de inicio del viaje.                                                                    |
| tpep_dropoff_datetime | Fecha y hora de finalización del viaje.                                                              |
| passenger_count       | Número de pasajeros registrados.                                                                     |
| trip_distance         | Distancia recorrida en millas.                                                                       |
| RatecodeID            | Tipo de tarifa aplicada al viaje.                                                                    |
| store_and_fwd_flag    | Indica si el viaje fue almacenado temporalmente por falta de conexión antes de enviarse al servidor. |
| PULocationID          | Identificador de la zona de origen del viaje.                                                        |
| DOLocationID          | Identificador de la zona de destino del viaje.                                                       |
| payment_type          | Método de pago utilizado.                                                                            |
| fare_amount           | Tarifa base calculada para el viaje.                                                                 |
| extra                 | Recargos adicionales aplicados.                                                                      |
| mta_tax               | Impuesto correspondiente a la Metropolitan Transportation Authority.                                 |
| tip_amount            | Propina otorgada por el pasajero.                                                                    |
| tolls_amount          | Valor correspondiente a peajes.                                                                      |
| improvement_surcharge | Cargo obligatorio para mejoras del servicio.                                                         |
| total_amount          | Valor total cobrado al pasajero.                                                                     |
| congestion_surcharge  | Cargo por congestión vehicular aplicado en determinadas zonas de Manhattan.                          |
| airport_fee           | Cargo aplicado en determinados viajes relacionados con aeropuertos.                                  |

---

## Proceso ETL

### 1. Extract (Extracción)

La extracción se realizó mediante scripts desarrollados en Python que permiten conectarse directamente a la fuente oficial de NYC TLC.

Durante este proceso se implementó:

* descarga automática del archivo Parquet,
* validación del estado de la respuesta HTTP,
* almacenamiento local del dataset,
* lectura optimizada utilizando Pandas y PyArrow.

El objetivo de esta etapa es garantizar la trazabilidad del origen del dato y mantener la integridad del archivo original.

Adicionalmente, se descargó el catálogo oficial de zonas de NYC TLC para construir la dimensión de ubicaciones.

---

## 2. Data Profiling y EDA

Antes de iniciar cualquier proceso de transformación se realizó un análisis exploratorio orientado a Data Engineering con el propósito de responder las siguientes preguntas:

* ¿Existen valores nulos?
* ¿Existen registros negativos?
* ¿Los tiempos de los viajes son coherentes?
* ¿Se presentan distancias iguales a cero?
* ¿Existen tarifas especiales?
* ¿Los datos representan errores o eventos reales del negocio?

Los hallazgos encontrados fueron:

### Valores nulos

Las siguientes columnas presentaron valores faltantes:

* passenger_count
* ratecodeid
* store_and_fwd_flag
* congestion_surcharge
* airport_fee

Se identificó que estos registros corresponden a determinados sistemas tecnológicos integrados posteriormente por NYC TLC, por lo que no representan necesariamente errores de captura.

### Valores negativos

Se identificaron montos negativos en:

* fare_amount
* extra
* tip_amount
* total_amount
* tolls_amount
* congestion_surcharge

Estos registros pueden representar:

* reclamos,
* cancelaciones,
* ajustes del taxímetro,
* devoluciones,
* errores operacionales.

Por esta razón NO fueron eliminados del dataset.

### Distancias inconsistentes

Se identificaron viajes con:

* trip_distance = 0
* distancias extremadamente elevadas

En lugar de eliminarlos, fueron marcados mediante banderas de calidad.

### Inconsistencias temporales

Se encontraron viajes con:

* duración negativa,
* duración superior a 24 horas.

Estos registros también fueron preservados para fines de auditoría.

---

## 3. Transform (Transformación)

La etapa de transformación fue diseñada bajo una filosofía de preservación del dato.

En lugar de eliminar información considerada anómala, se decidió identificarla y catalogarla mediante indicadores de calidad.

### Imputación de valores faltantes

| Variable             | Valor asignado |
| -------------------- | -------------- |
| passenger_count      | -1             |
| ratecodeid           | 99             |
| store_and_fwd_flag   | U              |
| congestion_surcharge | 0              |
| airport_fee          | 0              |

#### Justificación

Esta estrategia permite:

* preservar todos los registros originales,
* mantener la integridad del esquema,
* facilitar futuras auditorías,
* evitar la pérdida de información operacional.

---

## Ingeniería de Variables

Se crearon nuevas columnas que permiten enriquecer el análisis del negocio.

### is_negative_amount

Indica si alguno de los valores financieros del viaje presenta un monto negativo.

* 1 = posee montos negativos.
* 0 = no posee montos negativos.

Su objetivo es identificar:

* devoluciones,
* reclamos,
* ajustes financieros.

---

### is_null_passenger

Permite identificar registros cuyo número de pasajeros es desconocido esta esta relacionado con el valor -1 en la columna 'passenger_count'.

* 1 = desconocido.
* 0 = conocido.

---

### is_zero_passenger

Permite identificar viajes registrados con cero pasajeros.

* 1 = posee cero pasajeros.
* 0 = no posee cero pasajeros.

---

### is_invalid_distance

Permite identificar:

* distancias iguales a cero,

* distancias negativas.

* 1 = distancia inválida.

* 0 = distancia válida.

---

### trip_duration_min

Corresponde a la duración total del viaje expresada en minutos.

Fue calculada mediante la diferencia entre:

* tpep_pickup_datetime
* tpep_dropoff_datetime

Esta métrica permite realizar análisis relacionados con:

* tiempos promedio,
* eficiencia operacional,
* identificación de anomalías.

---

### is_invalid_time

Identifica viajes con duración negativa.

* 1 = duración inválida.
* 0 = duración válida.

---

### is_excessive_time

Identifica viajes cuya duración supera las 24 horas.

* 1 = duración excesiva.
* 0 = duración normal.

Su objetivo es detectar posibles errores de captura o eventos operacionales extraordinarios.

---

## Separación de Fechas y Horas

Las columnas originales fueron transformadas en:

### Pickup

* pickup_date
* pickup_time

### Dropoff

* dropoff_date
* dropoff_time

Esta transformación permite:

* optimizar el diseño dimensional,
* facilitar análisis temporales,
* construir dimensiones reutilizables para múltiples consultas.

---

## Carga al entorno Staging

Una vez realizadas las transformaciones, el dataset fue cargado hacia PostgreSQL dentro del esquema Staging.

El objetivo del entorno Staging es:

* preservar los datos transformados,
* desacoplar las etapas ETL del Data Warehouse,
* facilitar procesos de auditoría,
* permitir futuras cargas incrementales.

---

## Diseño del Data Warehouse

El modelo analítico fue construido utilizando una arquitectura tipo Star Schema.

### ¿Por qué utilizar un modelo estrella?

Las principales ventajas son:

* consultas más rápidas,
* reducción de redundancias,
* facilidad para herramientas BI,
* mayor escalabilidad,
* reutilización de dimensiones.

El modelo se compone de:

* tablas dimensionales,
* una tabla de hechos central.

---

## Tabla de Hechos

### fact_taxi_trips

Esta tabla representa el núcleo del Data Warehouse y almacena las métricas del negocio.

Entre las principales medidas se encuentran:

* distancia recorrida,
* duración del viaje,
* tarifa cobrada,
* propinas,
* peajes,
* impuestos,
* monto total,
* recargos aeroportuarios,
* cargos por congestión.

Además, contiene las llaves foráneas necesarias para relacionarse con todas las dimensiones.

---

## Dimensiones del Modelo

### dim_vendor

Permite identificar la compañía responsable del sistema tecnológico del taxímetro.

#### ¿Por qué fue creada?

Permite responder preguntas como:

* ¿Qué proveedor registra mayor cantidad de viajes?
* ¿Existen diferencias operacionales entre compañías?
* ¿Cuál genera mayores ingresos?

---

### dim_payment_type

Permite clasificar los viajes según su método de pago.

#### ¿Por qué fue creada?

Facilita análisis relacionados con:

* uso de efectivo,
* pagos electrónicos,
* viajes anulados,
* disputas financieras.

---

### dim_rate_code

Representa los diferentes tipos de tarifas utilizadas por NYC TLC.

#### ¿Por qué fue creada?

Permite analizar:

* viajes hacia aeropuertos,
* tarifas negociadas,
* tarifas grupales,
* tarifas especiales o desconocidas.

---

### dim_date

Permite realizar análisis temporales avanzados.

Incluye:

* año,
* trimestre,
* mes,
* día,
* día de la semana,
* fines de semana.

#### ¿Por qué fue creada?

Facilita responder preguntas como:

* ¿Qué días presentan mayor demanda?
* ¿Cuáles son los meses más rentables?
* ¿Existe comportamiento diferente entre semana y fines de semana?

La dimensión fecha es utilizada dos veces dentro del modelo:

* Pickup Date.
* Dropoff Date.

Este patrón es conocido como Role Playing Dimension.

---

### dim_period_of_day

Clasifica los viajes según el periodo del día:

* Early Morning
* Morning
* Afternoon
* Night

#### ¿Por qué fue creada?

Permite identificar:

* horas pico,
* patrones operacionales,
* comportamiento de la demanda durante el día.

También funciona como una Role Playing Dimension al ser utilizada tanto para:

* Pickup Period.
* Dropoff Period.

---

### dim_trip_flags

Esta dimensión corresponde a una Junk Dimension.

Su función es agrupar todas las banderas relacionadas con calidad del dato.

Incluye:

* is_null_passenger
* is_negative_amount
* is_zero_passenger
* is_invalid_distance
* is_invalid_time
* is_excessive_time

#### ¿Por qué fue creada?

Un diseño tradicional almacenaría todas estas variables dentro de la tabla de hechos.

Sin embargo, esto produciría:

* mayor redundancia,
* incremento del tamaño del Data Warehouse,
* consultas menos eficientes.

Al utilizar una Junk Dimension obtenemos:

* mejor rendimiento,
* menor almacenamiento,
* mayor reutilización del modelo dimensional.

---

### dim_location

Esta dimensión fue construida utilizando el catálogo oficial de zonas publicado por NYC TLC.

Incluye:

* LocationID,
* Borough,
* Zone,
* Service Zone.

#### ¿Por qué fue creada?

Permite realizar análisis geográficos como:

* zonas con mayor demanda,
* principales destinos,
* comportamiento por distrito,
* análisis de movilidad urbana.

---

## ⭐ Star Schema

El Data Warehouse fue diseñado utilizando un modelo dimensional tipo estrella. La tabla de hechos `fact_taxi_trips` almacena las métricas principales del negocio, mientras que las dimensiones proporcionan el contexto necesario para realizar análisis eficientes.

![Star Schema](/images/diag_star.png)

## Publicación en Render

Finalmente, la base de datos PostgreSQL fue desplegada utilizando Render.

Esto permite:

* acceso remoto al Data Warehouse,
* consumo desde herramientas de análisis,
* conexión desde Python,
* integración con plataformas BI.

### URL de conexión pública

> Para las credenciales contartarme por linkedin. GRACIAS

---

## Video Demostrativo

El funcionamiento completo del Pipeline será presentado mediante un video explicativo.

### Enlace del video

> https://www.youtube.com/watch?v=wO81X2vdECk

---

## Tecnologías Utilizadas

* Python
* Pandas
* PostgreSQL
* SQL
* SQLAlchemy
* Psycopg2
* Jupyter Notebook
* Render
* Fastparquet
* Git y GitHub
* Ipykernel

---

## Conclusiones

Este proyecto implementa una solución completa de Data Engineering que integra procesos ETL, auditoría y calidad del dato, modelado dimensional y despliegue en la nube.

Una de las principales decisiones de diseño fue preservar los registros considerados anómalos mediante la utilización de banderas de calidad, evitando eliminar información potencialmente valiosa para análisis posteriores. Asimismo, el uso de un modelo dimensional tipo estrella permite optimizar las consultas analíticas y proporciona una estructura escalable para futuros procesos de Business Intelligence.

El resultado final es un Data Warehouse analítico accesible desde Render, preparado para ser consumido por científicos de datos, analistas y herramientas de visualización.
