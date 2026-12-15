# Frío-Austral Track

Sistema de monitoreo térmico y trazabilidad de la cadena de frío para la gestión de flota refrigerada. Permite administrar vehículos, rutas, sensores, lecturas, alertas, incidencias, pedidos y permisos de acceso. Incluye un cliente de campo offline y un entorno de demostración con datos ficticios.

## Requisitos de instalación

- Windows para el lanzador INICIAR.bat.
- Python 3.12 recomendado.
- Node.js 22.12 o posterior con npm.
- Servidor MySQL 8.0.11+ o MariaDB 10.5+ reconocido por el detector, previamente iniciado. No es obligatorio MySQL 8.4.
- Puertos locales 8000 (API) y 5173 (web) disponibles, además del puerto SQL configurado.
- Internet para la descarga inicial de dependencias.

Las versiones mínimas no constituyen una certificación de compatibilidad. Consulte la guía y el estado de pruebas antes de instalar.

## Inicio rápido

Desde PowerShell en la raíz del proyecto:

~~~powershell
.\INICIAR.bat --detectar
.\INICIAR.bat
~~~

Seleccione **3** para preparar una instalación de trabajo o **7** para iniciar una demostración aislada. La demo requiere autorización administrativa SQL la primera vez y está diseñada para generar las cuentas administrador, gerencia y hernan con la clave web inicial DemoSegura123!, exclusivamente para datos ficticios. Si la contraseña cambia, utilice la actualizada.

Para iniciar una instalación de trabajo ya preparada:

~~~powershell
.\INICIAR.bat --existente
~~~

Interfaz: http://127.0.0.1:5173/ · API: http://127.0.0.1:8000/api/v1/health/

Mantenga abierta la consola; Enter detiene los servicios web sin detener el servidor SQL. Elija 0 para salir del menú.

## Documentación

| Documento | Contenido |
|---|---|
| [Instalación y configuración](docs/entrega/instalacion_windows.md) | Requisitos, MySQL, MariaDB, Laragon, XAMPP, WampServer, Docker, demo, instalación existente y desarrollo manual |
| [Referencia de comandos](docs/entrega/manual_lanzador.md) | Menú, argumentos, ejemplos y destinos |
| [Manual de usuario](docs/entrega/manual_usuario.md) | Acceso, módulos, registros en modales, monitoreo, notificaciones y cliente offline |
| [Arquitectura técnica](docs/entrega/arquitectura_tecnica.md) | Componentes, módulos, modelo de dominio, API y mantenimiento |
| [Seguridad y operación](docs/entrega/seguridad_operacion.md) | RBAC, JWT, MFA, perfiles DPAPI, respaldos y requisitos productivos |
| [Diagnóstico y solución de problemas](docs/entrega/solucion_problemas.md) | Errores SQL, problemas de instalación y defectos conocidos |
| [Pruebas y compatibilidad](docs/qa/compatibilidad_bases_datos.md) | Matriz CI, pruebas locales y criterios de aceptación |
| [Simulación en vivo](docs/entrega/simulacion_en_vivo.md) | Temperaturas y movimiento ficticios |
| [Recorrido de aceptación](docs/entrega/aceptacion.md) | Escenario funcional y cliente de campo |

## Estado de validación

La revisión documental se basa en el código de la versión de referencia. La ejecución de CI [49437080805](https://github.com/MrPelucon/frio-austral/actions/runs/49437080805) aprobó las pruebas unitarias de Windows y Ubuntu, pero falló en cuatro trabajos SQL y en la prueba de modales. También se identificó una posible ruta incorrecta al cargar el archivo de configuración de la demo. Consulte [incidencias conocidas](docs/entrega/solucion_problemas.md). No se presenta esta versión como completamente validada.

## Estructura general

~~~text
backend/        Aplicaciones Django y API REST
frontend/       Interfaz React/Vite
friotrack/      Reglas térmicas y utilidades compartidas
offline_client/ Cliente de campo
scripts/        Lanzador, instalación y administración SQL
tests/          Pruebas unitarias
qa/             Verificaciones y pruebas de aceptación
docs/           Manuales y evidencias
uml/            Diagramas
sql/            Esquemas de referencia
~~~

Los datos centrales se gestionan mediante migraciones Django. Los ejemplos de configuración son backend/.env.example y frontend/.env.example. No publique archivos .env activos ni claves privadas.

## Evidencias y documentación académica

Se conservan como antecedentes el [plan de pruebas de aceptación](docs/is4/plan_y_resultados.html), [resultados de pedidos](docs/is4/pedidos/), [revisión docente](docs/is4/revision/), [trazabilidad de requisitos](docs/entrega/trazabilidad.md), [resultados históricos](docs/qa/resultados.md), [diagramas UML](uml/) y [uso de IA](docs/ai/uso_de_ia.md). El informe Word/PDF se conserva en la entrega local. Los resultados históricos y los documentos firmados no se alteran ni sustituyen las pruebas de la versión actual.

La [arquitectura AWS](docs/architecture/cloud.md) es una propuesta de diseño, no un despliegue realizado.
