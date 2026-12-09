# Frío-Austral Track — fase 8

Prototipo académico interdisciplinario. Entrega documental: separación física del backend Django/DRF, frontend React y cliente offline. Las vistas Django originales siguen disponibles por compatibilidad. React implementa las interfaces operacionales del Anexo B, consumiendo la API JWT y los permisos RBAC.

## Estructura
- backend/: Django 5.2 LTS, tracker (módulo existente), api (base DRF), templates y static heredados.
- frontend/: React independiente con Vite.
- offline_client/: CLI SQLite; friotrack/: lógica compartida de prototipo, cifrado y PDF.
- tests/: pruebas offline; backend/tracker y backend/api: pruebas Django.
- docs/, uml/, sql/: documentación, diseño y scripts.

## Requisitos
Python 3.12 recomendado, Node.js 22.12+ (o 24 LTS), MySQL 8.4. En Linux, mysqlclient puede requerir python3-dev, pkg-config y libmysqlclient-dev o default-libmysqlclient-dev.

## Inicio rápido en Windows (Fase 8)

En un equipo nuevo: instalar Python 3.12, Node.js 22.12+ (o 24 LTS) y MySQL Server 8.4, iniciando su servicio. Tener conexión a Internet para pip/npm. Descargar o descomprimir únicamente el código, sin copiar .venv, node_modules ni secretos.

    .\SETUP.bat
    .\INICIAR.bat

SETUP instala dependencias, configura archivos .env si faltan, ofrece aprovisionamiento MySQL local con autorización, aplica migraciones, permite crear administrador y datos demo solo en una base vacía, instala React y lo compila. En una BD existente no restablece usuarios, roles, contraseñas ni datos demo; respaldar antes de aplicar migraciones. INICIAR abre Django y React en consolas independientes, comprueba ambos servicios y abre http://127.0.0.1:5173/. Cerrar ambas ventanas para detenerlos. VERIFICAR ejecuta pruebas, no levanta servidores. setup_demo.bat es alias de SETUP.bat.

Consultar [guía de instalación externa](docs/entrega/instalacion_windows.md) para las preguntas, credenciales, permisos de pruebas y solución de errores. Los scripts son para desarrollo local (no exponen el sistema a otras máquinas).

## Backend (PowerShell desde la raíz)

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r backend/requirements.txt
    if (-not (Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
    python -c "import secrets; print(secrets.token_urlsafe(64))"

No sobrescribir backend/.env existente al actualizar. Copiar el secreto generado en DJANGO_SECRET_KEY dentro de backend/.env. Crear la base de datos en MySQL con sql/00_mysql_database.sql, crear un usuario dedicado (por ejemplo frio_app) con contraseña propia y concederle permisos sobre frio_austral.* necesarios para migrar y operar. Completar DB_USER y DB_PASSWORD; no usar root ni subir el .env. MySQL es el motor predeterminado. Por ejemplo, en MySQL Workbench, conectado como administrador, ejecutar CREATE USER 'frio_app'@'localhost' IDENTIFIED BY '<contraseña propia>'; y GRANT ALL PRIVILEGES ON frio_austral.* TO 'frio_app'@'localhost'; (adaptar el host a la conexión real). No utilizar literalmente el marcador de contraseña. Para ejecutar pruebas MySQL en local, conceder además permisos sobre test_frio_austral.* al usuario de pruebas, nunca en producción. Para una demo heredada exclusivamente local se puede optar por DB_ENGINE=sqlite y DJANGO_DEBUG=1; no valida la rúbrica MySQL. El archivo SQLite anterior y el directorio private_uploads/ permanecen en la raíz si existen; migrar datos existentes a MySQL requiere un procedimiento de exportación/importación validado y no se realiza automáticamente.

    python manage.py check
    python manage.py migrate
    python manage.py makemigrations --check --dry-run
    python manage.py runserver

Abrir http://127.0.0.1:8000/api/v1/health/ para comprobar DRF y la base de datos. El portal original permanece en http://127.0.0.1:8000/login/.

Para datos ficticios, ejecutar el comando seed_demo con una contraseña de demostración elegida por el usuario, no una contraseña real:

    python manage.py seed_demo --password "<contraseña de prueba>"

Usuarios: gerencia y hernan, con la contraseña indicada. Usar solo localmente. Para el mapa y las entregas simuladas:

    python manage.py simulate_fleet --steps 1 --deliveries 3

El mapa Leaflet usa teselas de terceros; las coordenadas son demostrativas.

## Frontend (otra terminal)

    cd frontend
    if (-not (Test-Path .env)) { Copy-Item .env.example .env }
    npm ci
    npm run dev

Abrir http://127.0.0.1:5173/ e iniciar sesión con una cuenta existente. Los datos provienen de la API y MySQL. No introducir secretos en variables VITE_. Para compilar: npm run build. `frontend/package-lock.json` está versionado para instalaciones reproducibles con npm ci.

## Cliente offline y compatibilidad

    python -m offline_client demo-offline
    python -m offline_client estado
    python manage.py issue_device_token --help

La sincronización usa FRIOTRACK_DEVICE_TOKEN en el entorno y la API de ingesta original. HTTP solo se permite en localhost con --dev-http.

    python -m offline_client sincronizar --url http://127.0.0.1:8000 --dev-http
    python -m offline_client vigilar --url http://127.0.0.1:8000 --dev-http

El token se emite mediante issue_device_token, cuya ayuda indica los argumentos. La clave local AES y los datos locales están excluidos de Git.

## Pruebas y seguridad

    python manage.py test tracker api
    python -m pytest -q tests

La base de datos de pruebas es independiente de los datos de operación. DRF utiliza JSON y JWT por defecto con permisos autenticados; /api/v1/health/ es pública. MFA TOTP cifra el secreto almacenado y rechaza la reutilización del código. En debug es configurable; con `DJANGO_DEBUG=0` la aplicación exige MFA para roles sensibles, clave MFA separada, Redis TLS compartido, CA TLS de MySQL, orígenes HTTPS explícitos y SMTP autenticado. El limitador usa caché local solo en debug; controles WAF/gateway siguen siendo parte de infraestructura Cloud. Los certificados pueden incluir un manifiesto Ed25519 verificable cuando se configura su clave privada; no es PAdES ni firma electrónica avanzada. El portal original conserva sesiones/CSRF y token de dispositivo, ahora con comprobaciones de permisos de negocio. La validación productiva de TLS del balanceador, hardware BLE, red privada y WAF requiere infraestructura real; no se declara desplegada. Consultar `docs/architecture/cloud.md`, `docs/architecture/controles_fisicos_productivos.md`, `docs/ai/01_configuracion.md` y `docs/qa/resultados.md`.

### Preflight de producción

Antes de arrancar con `DJANGO_DEBUG=0`, definir secretos fuera del repositorio y configurar `MFA_REQUIRED_ROLES=administrador,gerente,encargado_operaciones`, `MFA_ENCRYPTION_KEY` independiente, `REDIS_URL=rediss://usuario:credencial@host:6379/0`, `DB_SSL_CA` existente, dominio real en `DJANGO_ALLOWED_HOSTS`, CORS/CSRF con orígenes HTTPS, `DJANGO_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`, credenciales SMTP con TLS y direcciones reales. El proceso de Django rechaza el arranque si falta alguno de esos controles. Si se termina TLS en un balanceador, habilitar `DJANGO_TRUST_PROXY=1` solo con tráfico al backend restringido al balanceador, que debe sobrescribir `X-Forwarded-Proto`. Ejecutar `python manage.py check --deploy` en staging antes del despliegue. Esta validación no aprovisiona WAF, VPC, IAM, MDM, BLE, copias ni observabilidad: seguir el diseño y checklist de `docs/architecture/cloud.md` y `docs/architecture/controles_fisicos_productivos.md`.

## Fase 2 — Modelos y ORM

Desde la raíz, con el mismo backend/.env de fase 1 y un respaldo de MySQL:

    python manage.py migrate --plan
    python manage.py migrate
    python manage.py makemigrations --check --dry-run
    python manage.py test tracker api monitoring incidents

Para la flota demostrativa, luego de seed_demo:

    python manage.py seed_monitoring --demo

Se crean tres sedes de ejemplo y sensores ficticios para camiones CAM-01 a CAM-35 sin modificar lecturas existentes. Las lecturas previas quedan marcadas LEGACY sin atribución a sensores. Los servicios de monitoring e incidents están disponibles mediante /api/v1/ con permisos de fase 3. Consultar docs/architecture/modelado.md para relaciones, restricciones y límites.

## Fase 3 — JWT y RBAC

Con el mismo backend/.env y después del respaldo de MySQL:

    python manage.py migrate
    python manage.py seed_roles
    python manage.py check
    python manage.py makemigrations --check --dry-run
    python manage.py test tracker api monitoring incidents accounts

seed_roles añade los permisos iniciales a los grupos administrador, encargado_operaciones, conductor, gerente y operador_logistico; no cambia contraseñas ni miembros. Es una operación explícita de aprovisionamiento: repetirla restaura permisos iniciales que se hayan revocado. No ejecutarla automáticamente después de personalizar roles. Si ya tienes una cuenta ordinaria dedicada a administración, otórgale el rol de negocio:

    python manage.py grant_access_admin --username NOMBRE_EXISTENTE --confirm

No concede acceso de superusuario ni staff. Alternativamente, crea un superusuario con createsuperuser para tareas de mantenimiento. Las API de administración no permiten editar cuentas privilegiadas ni delegar manage_access.

### Endpoints de autenticación
Base /api/auth/ (también /api/v1/auth/). GET csrf/, POST login/, POST refresh/, POST logout/, GET me/. Login recibe username y password; responde con access, csrfToken y user. Refresh permanece exclusivamente en cookie HttpOnly. Access de 5 minutos; sesión absoluta de 7 días; rotación y blacklist. Logout revoca la sesión y el access aún vigente.

En desarrollo usar el mismo host para ambos servicios: http://127.0.0.1:5173 y http://127.0.0.1:8000. Las llamadas de cookie necesitan credentials: include (fetch) o withCredentials: true (Axios), GET csrf/ y cabecera X-CSRFToken devuelta. Login devuelve un nuevo csrfToken; usar ese token en refresh/logout. Los endpoints de negocio reciben Authorization: Bearer ACCESS. No persistir access ni refresh en localStorage. En producción HTTPS y CSRF_TRUSTED_ORIGINS explícitos, frontend y API del mismo sitio. Consultar docs/architecture/autenticacion.md.

GET /api/v1/routes/ y GET /api/v1/routes/{id}/ comprueban permisos y propiedad. Administración de roles y usuarios: GET/POST /api/auth/roles/ y /api/auth/users/; GET/PATCH con id; GET /api/auth/permissions/. La interfaz React se encuentra en frontend/.

Ejecutar periódicamente `python manage.py flushexpiredtokens` para limpiar el blacklist de Simple JWT. En debug el rate limit usa caché local; en producción el backend exige Redis TLS compartido. La política de limpieza de sesiones y el WAF siguen pendientes de operación Cloud.

## Fase 4 — API REST y reglas térmicas

    python manage.py migrate
    python manage.py check
    python manage.py makemigrations --check --dry-run
    python manage.py test tracker api monitoring incidents accounts
    python -m pytest -q tests

No hay dependencias nuevas. Se conserva backend/.env y los roles ya configurados.
Consultar docs/architecture/api.md para el contrato JSON y los permisos. La API usa JWT; el portal anterior y el cliente de dispositivo conservan sus protocolos. Los nuevos endpoints de lectura web solo permiten origen SIMULADA. El CLI offline anterior también simula, no autentica un sensor BLE físico.
Ejemplo de simulación instantánea con escenario aislado (solo datos ficticios):

    python manage.py simulate_thermal --new-demo --driver hernan --pattern critica --samples 5 --demo

Para una ruta existente con ventana libre de 20 minutos desde el inicio de la asignación:

    python manage.py simulate_thermal --route RUTA-12 --pattern critica --samples 5 --demo

Para recuperación, usar --pattern recuperacion --samples 1 después de la última lectura. No se inventan timestamps futuros ni se modifican datos anteriores. Si la asignación acaba de crearse, usar --samples 1 o esperar que haya ventana suficiente.

## Fase 5 — Interfaz React integrada

No hay nuevas migraciones. Conservar backend/.env, la base MySQL y los usuarios/roles de la fase 3. Desde la raíz, terminal 1:

    python manage.py check
    python manage.py migrate
    python manage.py runserver 127.0.0.1:8000

Terminal 2:

    cd frontend
    if (-not (Test-Path .env)) { Copy-Item .env.example .env }
    npm ci
    npm test
    npm run build
    npm run dev

Abrir http://127.0.0.1:5173/ (no mezclar localhost y 127.0.0.1 para las cookies). Verificar VITE_API_BASE_URL=http://127.0.0.1:8000 y que backend/.env tenga DJANGO_DEBUG=1 y CORS_ALLOWED_ORIGINS=http://127.0.0.1:5173 en desarrollo. CSRF_TRUSTED_ORIGINS debe permitir ese origen. No sobreescribir .env con los ejemplos.

React: login, dashboard, mapa, monitor de vehículo, sedes/camiones/rutas/sensores/asignaciones, lecturas/series simuladas, alertas, incidencias y acciones, usuarios/roles. Los botones dependen de permisos; Django verifica el acceso en cada solicitud. Los usuarios sin permisos administrativos no necesitan Django Admin. El mapa usa OpenStreetMap en línea (si no hay teselas, queda la tabla). No se representa GPS/BLE en vivo. Access JWT en memoria, refresh HttpOnly, CSRF en autenticación; Axios reintenta una vez ante 401 con renovación serializada. No almacena tokens en localStorage ni sessionStorage.

Si faltan datos demo, configurar seed_roles una sola vez, seed_demo --password con una contraseña local y seed_monitoring --demo. No repetir seed_demo si desea preservar contraseñas o asignaciones anteriores. Para mostrar una crítica inmediatamente, el comando simulate_thermal --new-demo --driver hernan --pattern critica --samples 5 --demo genera un escenario aislado. Para comprobar la recuperación use una lectura normal posterior desde React. La interfaz respeta las ventanas históricas del backend.

Ver docs/architecture/frontend.md para las pantallas, pruebas manuales y límites.

## Fase 6 — QA y seguridad

No hay nuevas migraciones ni dependencias obligatorias. Conservar backend/.env, MySQL y frontend/.env. Desde la raíz:

    python manage.py check
    python manage.py makemigrations --check --dry-run
    python manage.py test tracker api monitoring incidents accounts --verbosity 2
    python -m pytest -q tests
    cd frontend
    npm ci
    npm test
    npm run build

VERIFICAR.bat verifica backend, cliente offline y frontend; requiere Node y dependencias npm instaladas. Consultar docs/qa/plan_pruebas.md (seis casos de la pauta), docs/qa/hallazgos.md (código antes/después y riesgos), docs/qa/resultados.md (136 Django, 73 pytest, 34 frontend y build aprobados con SQLite temporal) y docs/ai/06_qa_seguridad.md. La prueba de pagos es solo un contrato simulado, no un servicio integrado a la aplicación del Anexo B.

## Fase 7 — Documentación y entrega
Consultar [índice de entrega](docs/entrega/indice.md), [trazabilidad](docs/entrega/trazabilidad.md), [aceptación](docs/entrega/aceptacion.md), [contribuciones](docs/entrega/contribuciones.md), [UML](uml/README.md) y [DDL](sql/README.md).
La rama usa Anexo B como escenario adoptado, no como asignación docente confirmada. El comando `export_mysql_schema` permite obtener SQL de referencia de migraciones MySQL; generar con BD de pruebas, sin datos. El informe técnico está en `docs/entrega/informe_tecnico_TI3043.pdf` y su fuente Markdown es regenerable con `python scripts/render_ti3043_report.py`. MFA TOTP, limitación Redis en perfil productivo y firma Ed25519 de manifiestos están implementadas en código/configuración; Cloud distribuido, WAF, sensores BLE físicos y firma electrónica legal requieren infraestructura, hardware o servicios externos y siguen sin desplegarse. No hay nota garantizada. Completar contribuciones y mantener en el informe la evidencia real de las pruebas.

## Fase 8 — Instalación reproducible
Rama feature/08-instalacion. Nuevos SETUP.bat, INICIAR.bat actualizado, scripts/local_setup.py, local_policy.py, local_start.py y comando bootstrap_local. Redis es dependencia de ejecución únicamente para el perfil productivo; el modo debug conserva caché local. Las 21 pruebas puras de configuración se ejecutaron en laboratorio con hashes Git verificados; las siete pruebas Django nuevas y el arranque Windows/MySQL completo están pendientes de comprobar según `docs/ai/08_instalacion.md`.

### Simulación autónoma de flota (Fase 8)
Para iniciar Django, React y el simulador en consolas separadas: ` .\\INICIAR.bat --simular `. Si los servidores ya están abiertos, ejecutar ` .\\SIMULAR.bat `. Solo datos ficticios, DEBUG=1 y correo de consola. Ctrl+C detiene el worker sin eliminar lecturas. Ver [manual de simulación](docs/entrega/simulacion_en_vivo.md).

### Credenciales demo locales
Al aceptar los datos demo en SETUP, gerencia y hernan reciben automáticamente la contraseña ficticia DemoSegura123!. El archivo `credenciales demo.txt` se genera en la raíz del proyecto y está excluido de Git. No contiene contraseñas de administrador ni MySQL. Para una instalación demo existente, `python manage.py bootstrap_local --actualizar-demo` permite actualizar solo esas dos cuentas, previa confirmación y verificación de la identidad demo. No se recrean datos ni se cambia MFA. Nunca usar estas claves en producción.

### Fase 9: diagnóstico de instalación
`DIAGNOSTICO.bat` identifica la instancia MySQL y la cuenta efectiva sin mostrar secretos. Si se omitieron permisos de pruebas, ejecute `.venv\\Scripts\\python.exe -m scripts.local_setup --permisos-pruebas`. `VERIFICAR.bat` utiliza MySQL local y rechaza una base de pruebas preexistente visible; consulte `docs/entrega/instalacion_windows.md` y `docs/qa/fase09_instalacion.md`. Los resultados locales de guardas no acreditan la instalación completa en Windows/MySQL.

### Fase 10 — reglas térmicas
La ingesta nueva requiere una asignación válida en la fecha de captura y un sensor activo. Los UUID históricos LEGACY existentes conservan ACK idempotente, sin crear otra lectura. seed_demo crea flota, rutas, usuarios y entregas, pero no lecturas LEGACY; bootstrap_local prepara sensores y 35 lecturas normales iniciales. El dashboard distingue monitoreo vigente y ausencia de monitoreo; la suma coincide con flota activa. El aviso preventivo > -15 °C con muestra vigente se muestra en Monitoreo y campana (sin alerta persistida ni correo). La confirmación crítica conserva los umbrales estrictos >15 min y recuperación administrativa exige lecturas normales vigentes de todos los sensores activos asignados. Consultar docs/qa/fase10_termica.md. No hay migraciones nuevas. La evaluación en escritura sigue reconstruyendo la ventana histórica abierta: procesamiento incremental completo y reconciliación de periodos cerrados permanecen pendientes.
