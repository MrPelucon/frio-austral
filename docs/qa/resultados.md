# Resultados de QA

Fecha de ejecucion: 9 de diciembre de 2026. Ejecucion local aislada con SQLite temporal, datos ficticios, Node.js 24.18.0 y npm 12.0.1. No se conecto a MySQL ni a servicios externos. La base temporal y sus variables de entorno se eliminaron al finalizar.

## Evidencia ejecutada

`VERIFICAR.bat` termino con codigo de salida 0 e incluyo:

| Comprobacion | Resultado |
|---|---|
| `python manage.py check` | Correcto; sin problemas del sistema |
| `python manage.py makemigrations --check --dry-run` | Correcto; no se detectaron cambios de migracion |
| `python manage.py test tracker api monitoring incidents accounts` | 136 pruebas aprobadas en 153.739 s |
| `python -m pytest -q tests` | 73 aprobadas en 1.18 s |
| `npm test` en `frontend/` | 34 aprobadas; 0 fallidas |
| `npm run build` en `frontend/` | Correcto con Vite 8.3.8; 100 modulos transformados |
| `node --check` para los dos scripts heredados | Correcto |

El primer intento de `VERIFICAR.bat` se detuvo porque Vite no estaba instalado. Se instalo desde `frontend/package.json`; la segunda ejecucion completa termino sin fallos. El archivo `frontend/package-lock.json` queda versionado para instalaciones reproducibles con `npm ci`.

## Alcance y limitaciones

- Django se probo con SQLite temporal porque este entorno no tenia una instancia MySQL de pruebas disponible. Esto verifica los casos de la suite local, pero no sustituye la comprobacion con MySQL 8.4 exigida para la instalacion objetivo.
- Las pruebas ejercitan MFA, rate limiting, firma de manifiestos, autenticacion, permisos, almacenamiento offline y reglas termicas. No prueban el enrolamiento con un autenticador externo ni la custodia productiva de claves.
- El build de Vite confirma la compilacion del frontend; no equivale a una prueba visual o de aceptacion en navegador.
- No se probaron sensores BLE fisicos, TLS de despliegue, Webpay, SMTP real, WAF, alta disponibilidad, rendimiento bajo carga ni restauracion desde backup.
- No se ejecutaron `SETUP.bat` ni comandos de aprovisionamiento MySQL. No se subieron cambios a GitHub.

La suite anterior de laboratorio Python (13 pruebas de QA fase 6) se conserva como evidencia historica separada; no se presenta como sustituto de la ejecucion actual de suites.

## Validación de perfil productivo y controles — 9 de diciembre de 2026

Después de añadir la arquitectura AWS de referencia y las guardas de configuración productiva:

| Comprobación | Resultado |
|---|---|
| `python -m compileall -q backend\core` | Correcto |
| `python manage.py check` con `DJANGO_DEBUG=1`, SQLite en memoria | Sin problemas |
| `python manage.py test accounts.tests tracker.test_rate_limit --verbosity 1` con SQLite temporal | 25 pruebas aprobadas; la BD de test se creó y destruyó automáticamente |
| Perfil productivo completo con valores ficticios mediante `django.setup()` | Settings cargados y backend Redis reconocido; no se conectó a MySQL ni Redis |
| Configuración productiva sin `REDIS_URL` válido | Inicio rechazado con `ImproperlyConfigured`, como se esperaba |
| `git diff --check` | Sin errores de whitespace |

No se ejecutó `SETUP.bat`, no se conectó a servicios MySQL/Redis/Cloud, no se aprovisionó AWS y no se probó BLE físico. La matriz de perfil productivo usa valores ficticios y confirma validación de configuración, no disponibilidad, TLS real, rendimiento ni despliegue. El diagrama PlantUML se actualizó como fuente, pero no se renderizó en este entorno.
