# Arquitectura técnica y mantenimiento

[Índice general](../../README.md) · [Seguridad](seguridad_operacion.md)

## Arquitectura actual

Frío-Austral Track es una aplicación web de monitoreo térmico, flota y trazabilidad. El backend es un monolito modular Django REST Framework; React/Vite se ejecuta de forma separada y consume JSON. MySQL/MariaDB almacenan los datos centrales; el cliente de campo dispone de SQLite local y sincronización mediante HTTP.

~~~mermaid
flowchart LR
  U[Operador / conductor] --> R[React y Vite]
  R -->|REST JSON y JWT| D[Django REST Framework]
  D --> M[(MySQL / MariaDB)]
  C[Cliente Python offline] --> S[(SQLite local cifrado)]
  C -->|Ingesta y confirmación| D
  D --> E[Correo y evidencias PDF]
~~~

La implementación local utiliza 127.0.0.1:5173 y 127.0.0.1:8000. Las consultas periódicas actualizan la interfaz. La propuesta distribuida AWS está documentada en [diseño de nube](../architecture/cloud.md), pero no equivale a infraestructura desplegada ni a resultados medidos.

## Dependencias declaradas

| Componente | Versión o rango declarado |
|---|---|
| Python | 3.12 recomendado |
| Django | 5.2.20 |
| Django REST Framework | 3.16.1 |
| Simple JWT | 5.5.1 |
| mysqlclient | 2.2.8 |
| React / React DOM | 19.3.1 |
| Vite | 8.3.8 |
| Axios | 1.22.0 |
| Leaflet | 1.9.4 |

Las versiones exactas se mantienen en backend/requirements.txt, frontend/package.json y package-lock.json. También se utilizan cryptography, Redis, python-dotenv, ReportLab, pypdf, pyHanko, tzdata y pytest.

## Organización del código

| Directorio o módulo | Responsabilidad |
|---|---|
| backend/core | Ajustes, enrutamiento, WSGI y ASGI |
| backend/accounts | Identidad, JWT, sesiones, roles, permisos, MFA y recuperación |
| backend/fleet | Catálogos de flota, sedes y conductores |
| backend/tracker | Camiones, rutas, despachos, monitoreo heredado y certificados |
| backend/monitoring | Sensores, asignaciones y lecturas |
| backend/incidents | Incidencias y acciones |
| backend/api | API operacional, dashboard, notificaciones y pedidos |
| frontend/src/pages | Vistas y flujos de usuario |
| frontend/src/components | Componentes comunes, formularios, tablas, mapas y modales |
| frontend/src/auth y api | Autorización de navegación y cliente HTTP |
| friotrack | Reglas térmicas, criptografía, persistencia y sincronización compartidas |
| offline_client | Cliente de captura en terreno |
| scripts | Entorno privado, instalación, arranque y menú |
| scripts/database | Configuración, conexión, detección, aprovisionamiento, diagnóstico, perfiles y demo |
| tests, qa y .github/workflows | Pruebas, verificaciones y CI |
| docs, uml y sql | Documentación, diagramas y esquemas de referencia |

## Modelo de dominio

Las sedes agrupan vehículos; una ruta vincula camión y conductor. Los sensores se asignan a vehículos durante intervalos históricos. Las lecturas se asocian a ruta y asignación válida; su evaluación térmica genera alertas e incidencias. Las incidencias registran acciones con autor y fecha. Los despachos pertenecen a rutas y sus líneas registran productos y kilos. Los usuarios pertenecen a grupos con permisos configurables.

El modelo relacional efectivo se obtiene de los modelos Django y sus migraciones. No se debe crear el esquema operativo importando simultáneamente SQL de referencia y migraciones. La desactivación lógica y el cierre de intervalos preservan el historial donde las operaciones están implementadas. Los datos no son necesariamente eliminables vía CRUD genérico.

## API REST

Los endpoints se definen en backend/core/urls.py, backend/api/urls.py y backend/accounts/urls.py. Las operaciones están condicionadas por permisos, estado del recurso y validación del servidor.

| Familia | Uso principal |
|---|---|
| /api/v1/health/ | Estado de servicio |
| /api/v1/dashboard/ | Indicadores y flota |
| /api/v1/notifications/ | Avisos actuales |
| /api/v1/branches/, /trucks/ | Catálogos y detalle |
| /api/v1/drivers/, /routes/ | Conductores y rutas |
| /api/v1/sensors/, /assignments/ | Sensores y asignaciones |
| /api/v1/readings/, /alerts/ | Mediciones e historial de eventos |
| /api/v1/incidents/ | Incidencias y acciones |
| /api/v1/orders/, /orders/routes/ | Pedidos y rutas elegibles |
| /api/auth/csrf/, /login/, /refresh/, /logout/, /me/ | Sesión y perfil |
| /api/auth/mfa/, /permissions/, /roles/, /users/ | Segundo factor y administración de acceso |
| /api/ingest/ | Ingesta de cliente de campo |

En las filas con varias rutas, el prefijo indicado se aplica a todas ellas. Los listados paginados utilizan resultados, count, next y previous; algunos catálogos retornan arreglos. El token de acceso se envía como Bearer; el flujo de autenticación incluye CSRF y cookies de sesión según implementación. No todos los endpoints permiten todas las operaciones HTTP. Consulte vistas y serializers para contratos específicos.

## Lanzador y presentación

INICIAR.bat delega a scripts/arranque_windows.py y scripts/iniciar.py. El menú llama operaciones independientes; la configuración SQL se comparte con Django y el instalador. Los modos de trabajo y demo no deben mezclarse. El componente FormModal utiliza dialog nativo y un portal React; centraliza cierre, foco, validación visible y diseño adaptable. Los listados no se reemplazan por el formulario.

## Mantenimiento

Mantenga reglas de negocio y autorización en backend; utilice componentes compartidos en React. Genere migraciones al modificar modelos, revise el diff y pruebe sobre una base desechable. Preserve compatibilidad de la API. No modifique archivos generados de dependencias; actualice manifiestos y lockfile cuando corresponda. Consulte [verificación](../qa/compatibilidad_bases_datos.md) antes de publicar.
