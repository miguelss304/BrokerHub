# BrokerHub

Plataforma de corretaje de inversiones desarrollada en Python con FastAPI, MySQL, Finnhub/yfinance y una interfaz web con Streamlit. El proyecto está orientado a acciones de EE. UU. (NYSE/NASDAQ), precios en tiempo real, ejecución automática de órdenes y gestión de clientes, cuentas y portafolio.

## ¿Qué incluye?

- API REST con FastAPI para clientes, cuentas, instrumentos, órdenes y administración
- Conexión y manejo de errores reutilizable con MySQL
- Streaming de mercado en vivo desde Finnhub
- Motor de ejecución de órdenes pendientes
- Portfolio y rentabilidad por cuenta
- Notificaciones al cliente
- Administrador con consultas predefinidas y gestión operativa
- Dashboard de ejemplo con Streamlit

## Stack tecnológico

- Python 3.11+
- FastAPI
- MySQL
- JWT + bcrypt
- Finnhub + yfinance
- Streamlit
- Pandas / Plotly
- Faker

## Estructura del proyecto

```text
BrokerHub/
├── .env                     # variables locales reales (no subir a GitHub)
├── .gitignore
├── Procfile                 # despliegue en Railway
├── README.md
├── requirements.txt
├── runtime.txt
│
├── auth.py                  # JWT + bcrypt
├── conexion_db.py           # singleton de conexión a MySQL y reconexión
├── utils_mercado.py         # lógica del horario del mercado
├── cliente_finnhub.py       # cliente de datos de mercado
├── notificaciones.py        # utilidades de notificaciones
│
├── broker_esquema_mysql.sql # esquema principal de la base de datos
├── trigger_procs_func.sql   # triggers, funciones y procedimientos
├── brokerhub_dump.sql       # dump de respaldo
├── bateria_consultas.sql    # consultas del módulo administrativo
│
├── carga_inicial.py         # carga inicial de mercados, emisores e instrumentos
├── actualizar_historico.py  # actualización del histórico de cotizaciones
├── generador_faker.py       # generación de clientes y datos sintéticos
├── simulador_ordenes.py     # históricos de órdenes y transacciones
├── streaming.py             # WebSocket en vivo con Finnhub
├── ejecutor_ordenes.py      # ejecución automática de órdenes pendientes
├── colocar_orden.py         # utilidad para enviar una orden de prueba
├── crear_admin.py           # crea un usuario administrador
├── reiniciar_todo.py        # resetea y vuelve a poblar la base
│
├── main.py                  # API REST principal
├── streamlit_app.py         # UI ejemplo del sistema
│
├── prueba_websocket_crypto.py
├── .streamlit/
└── __pycache__/
```

## Requisitos previos

1. Python 3.11 o superior
2. MySQL disponible
3. Una cuenta de Finnhub con API key
4. Archivo `.env` local con las variables necesarias

## 1. Instalación

```bash
pip install -r requirements.txt
```

Si usas Windows y `py` está disponible, puedes sustituir `python` por `py` en los ejemplos.

## 2. Variables de entorno

Crea un archivo .env en la raíz del proyecto:

```env
MYSQLHOST=localhost
MYSQLPORT=3306
MYSQLUSER=root
MYSQLPASSWORD=tu_password
MYSQLDATABASE=brokerhub
FINNHUB_API_KEY=tu_api_key
JWT_SECRET_KEY=
BROKERHUB_API_URL=http://127.0.0.1:8000
BROKERHUB_CORS_ORIGINS=http://localhost:8501,http://127.0.0.1:8501
```

### Importante

- `MYSQL*` apunta a la base de datos MySQL de desarrollo o de despliegue.
- `FINNHUB_API_KEY` se obtiene en Finnhub.
- `JWT_SECRET_KEY` se usa para firmar tokens del sistema; debe tener al menos 32 bytes. Genérala con `python -c "import secrets; print(secrets.token_urlsafe(32))"`. La API no iniciará si falta o es demasiado corta.
- `BROKERHUB_CORS_ORIGINS` es una lista separada por comas de orígenes frontend exactos. Por defecto permite Streamlit local; configura el origen de tu frontend en despliegues. No admite `*`.
- `BROKERHUB_API_URL` es la URL base usada por Streamlit para llamar a la API.

## 3. Crear la base de datos

Primero crea la estructura en MySQL ejecutando el script principal:

```bash
mysql -u root -p < broker_esquema_mysql.sql
```

Luego carga procedimientos, funciones y triggers:

```bash
mysql -u root -p < trigger_procs_func.sql
```

> El esquema está pensado para operar con acciones de EE. UU. y soporte de sincronización con el flujo de precios en vivo.

## 4. Carga inicial y poblamiento

Ejecuta estos scripts en el orden recomendado:

```bash
python carga_inicial.py
python actualizar_historico.py
python generador_faker.py
python simulador_ordenes.py
```

### Qué hace cada uno

- carga_inicial.py: crea mercados, emisores, instrumentos, categorías y series históricas iniciales.
- actualizar_historico.py: actualiza cotizaciones históricas para completar o refrescar el dataset.
- generador_faker.py: genera clientes, credenciales, cuentas y datos sintéticos.
- simulador_ordenes.py: genera movimientos y órdenes simuladas para pruebas y demos.

## 5. Levantar el streaming y el ejecutor

streaming.py y ejecutor_ordenes.py deben ejecutarse en terminales separadas, porque funcionan en paralelo.

### Iniciar el streaming en vivo

```bash
python streaming.py
```

### Iniciar el motor de órdenes

```bash
python ejecutor_ordenes.py
```

### Flujo de ejecución real

1. Una orden llega en estado `PENDIENTE`.
2. El streamer recibe trades de Finnhub y escribe en `Precio_Tiempo_Real`.
3. El ejecutor revisa periódicamente órdenes pendientes.
4. Si el precio actual cumple la condición:
   - `COMPRA` cuando `precio_actual <= precio_limite`
   - `VENTA` cuando `precio_actual >= precio_limite`
5. Se crea la transacción, se actualiza saldo, se ajusta la posición y se marca la orden como `EJECUTADA`.

## 6. Probar una orden

Hay una utilidad para generar una orden simple:

```bash
python colocar_orden.py
```

También puedes usar la API desde Swagger UI o desde un cliente HTTP.

## 7. Levantar la API

```bash
uvicorn main:app --reload
```

Documentación Swagger disponible en:

```text
http://127.0.0.1:8000/docs
```

## 8. API REST principal

La API de FastAPI expone los módulos principales del sistema:

### Monitoreo

- `GET /`
- `GET /health`

### Autenticación

- `POST /auth/registro`
- `POST /auth/login`
- `GET /auth/me`

### Clientes

- `GET /clientes`
- `GET /clientes/{id_cliente}`
- `PUT /clientes/{id_cliente}`
- `GET /clientes/{id_cliente}/cuentas`
- `GET /clientes/{id_cliente}/portafolio`
- `GET /clientes/{id_cliente}/notificaciones`
- `POST /clientes/{id_cliente}/notificaciones`
- `GET /clientes/{id_cliente}/ordenes`
- `GET /clientes/{id_cliente}/perfil-real`

### Cuentas

- `POST /cuentas`
- `GET /cuentas/{id_cuenta}/saldo`
- `POST /cuentas/{id_cuenta}/depositos`
- `POST /cuentas/{id_cuenta}/retiros`
- `GET /cuentas/{id_cuenta}/ordenes`
- `GET /cuentas/{id_cuenta}/posiciones`
- `GET /cuentas/{id_cuenta}/valor-portafolio`
- `GET /cuentas/{id_cuenta}/rentabilidad`
- `GET /cuentas/{id_cuenta}/movimientos`

### Instrumentos y mercado

- `GET /instrumentos`
- `GET /instrumentos/{id_instrumento}`
- `GET /instrumentos/{id_instrumento}/cotizaciones`
- `GET /instrumentos/{id_instrumento}/precios-vivo`
- `GET /instrumentos/{ticker}/precio-actual`
- `GET /instrumentos/{ticker}/historico`

### Órdenes

- `POST /ordenes`
- `GET /ordenes/{id_orden}`
- `DELETE /ordenes/{id_orden}`

### Administración

- `POST /admin/registro`
- `POST /admin/ordenes/{id_orden}/cancelar`
- `PATCH /admin/cuentas/{id_cuenta}/estado`
- `PATCH /admin/cuentas/{id_cuenta}/saldo`
- `PATCH /admin/cuentas/{id_cuenta}`
- `GET /admin/consultas`
- `GET /admin/consultas/{codigo}`

## 9. Streamlit

La UI de ejemplo se ejecuta con:

```bash
streamlit run streamlit_app.py
```

Usa la variable `BROKERHUB_API_URL` para apuntar a la API de desarrollo o deployment. Si no se define, por defecto apunta a Railway.

## 10. Crear administrador

Hay un script particular para crear un usuario con permisos de administración:

```bash
python crear_admin.py
```

## 11. Reinicio completo de la base

Si necesitas partir de cero:

```bash
python reiniciar_todo.py
```

Este script recrea el esquema y vuelve a poblar los datos base. Se recomienda usarlo con cuidado porque elimina la base actual.

## 12. Despliegue

El proyecto incluye Procfile para desplegar la API en Railway.

```text
web: uvicorn main:app --host 0.0.0.0 --port $PORT
```

> Los procesos de streaming y ejecución de órdenes normalmente se tienen que ejecutar localmente o en workers separados, mientras que la API principal es la parte que se despliega en la nube.

## 13. Recomendaciones de uso

- Mantén siempre la base de datos y el flujo de streaming coordinados.
- Ejecuta streaming.py y ejecutor_ordenes.py en paralelo para pruebas reales.
- Usa .env local y no lo subas a control de versiones.
- Si la base se reinicia, vuelve a ejecutar la carga inicial y el poblamiento sintético.
- Para producción o demo, revisa primero los valores de `JWT_SECRET_KEY` y la base MySQL.

## 14. Notas finales

BrokerHub integra varios patrones útiles para proyectos de finanzas con bases de datos:

- procesamiento de datos históricos y en vivo,
- automatización de ejecución de órdenes,
- control de autenticación por JWT,
- separación entre API, streaming y lógica operativa,
- dashboard para visualización del mercado y del portafolio.

Es un proyecto pensado tanto para demo funcional como para ejercicio académico y técnico de bases de datos, APIs y automatización financiera.
