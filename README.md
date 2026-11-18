# Frío-Austral Track

Prototipo académico Django para trazabilidad de una flota refrigerada. Ejecuta dashboard gerencial, portal del conductor, API autenticada por dispositivo, persistencia offline SQLite y evaluación térmica. Los datos geográficos, temperaturas, entregas y sensores son demostrativos; no se afirma operación real de BLE, SMTP externo, pagos ni validación en terreno.

## Requisitos

- Windows o Linux con Python 3.11 o superior compatible con Django 5.2
- Dependencias: `pip install -r requirements.txt`

## Ejecución local

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo --password "DemoSegura123!"
python manage.py runserver
```

Abra `http://127.0.0.1:8000/login/`.

- Gerencia: `gerencia` / contraseña indicada.
- Conductor: `hernan` / contraseña indicada.

## Mapa geográfico interactivo

El dashboard usa Leaflet servido localmente desde `static/vendor/leaflet` y teselas públicas Esri, con respaldo CARTO. No requiere API key. Las coordenadas y movimientos son simulados y están respaldados por `Truck.latitude`/`Truck.longitude`. Si el proveedor principal rechaza una tesela, el JavaScript cambia al proveedor de respaldo.

## Simulación periódica

Ejecute un ciclo:

```powershell
python manage.py simulate_fleet --steps 1 --deliveries 3
```

Ejecute varios ciclos cada 20 segundos:

```powershell
python manage.py simulate_fleet --steps 100 --interval 20 --deliveries 3
```

El comando avanza los camiones sobre coordenadas reales de ciudades de Los Lagos, Aysén y Magallanes, crea nuevas entregas pendientes y cierra o rechaza algunas entregas existentes. Es un proceso demostrativo reproducible, no seguimiento GPS real.

## Sincronización offline

`offline_client.py` mantiene registros locales en SQLite cifrado con AES-GCM. Consulte:

```powershell
python offline_client.py demo-offline
python offline_client.py estado
```

La sincronización exige `FRIOTRACK_DEVICE_TOKEN` y permite HTTP únicamente contra localhost:

```powershell
$env:FRIOTRACK_DEVICE_TOKEN="<token emitido por issue_device_token>"
python offline_client.py sincronizar --url http://127.0.0.1:8000 --dev-http
```

## Controles OWASP implementados

- **A01 - Broken Access Control:** RBAC por grupos `gerente`/`conductor`; las rutas y evidencias se restringen por relación con el usuario.
- **A02 - Cryptographic Failures:** claves locales AES-256-GCM, hashes SHA-256 para tokens de dispositivo y cookies HTTPS configurables en producción. Las credenciales y el token no deben versionarse.
- **A03 - Injection:** acceso Django ORM y parámetros preparados por el conector; SQLite local usa sentencias parametrizadas.

La configuración TLS 1.3, PostgreSQL gestionado, BLE real y secretos de producción deben implementarse en el proveedor Cloud; el prototipo no incluye esas credenciales ni afirma que estén desplegadas.

## DDL y arquitectura

- `sql/01_local_sqlite.sql`: almacenamiento local del módulo offline.
- `sql/02_cloud_postgresql.sql`: DDL de referencia PostgreSQL; no se ejecuta automáticamente sobre SQLite.
- `tracker/models.py`: esquema real desplegado por migraciones Django.
- `uml/despliegue.puml`: diagrama UML de despliegue.

La arquitectura propuesta separa dispositivo móvil/offline, API Django, persistencia y servicios externos. PostgreSQL, API Gateway, microservicios y Webpay son diseño de referencia y no componentes instalados en esta ejecución local.

## Pruebas y verificaciones

Ejecute la verificación mínima:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test tracker
python -m pytest -q tests
node --check static\js\dashboard.js
```

En Windows puede ejecutar `VERIFICAR.bat`.