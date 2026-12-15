# Frío-Austral Track

Aplicación de monitoreo térmico de flota para la Evaluación Sumativa N.º 4. El [plan de pruebas](docs/is4/plan_y_resultados.html) reúne los 20 casos de aceptación. Consulta los [resultados de la última verificación](docs/is4/pedidos/), los [diagramas UML](uml/is4/) y la [guía de demostración](LEEME.txt). El equipo conserva el informe en Word y PDF en la entrega local.

## Pedidos y productos

El menú del panel abre **Pedidos y productos** con la misma sesión. El administrador puede registrar pedidos con varios productos y kilos por producto. El chofer consulta los despachos asignados a sus rutas. Las pruebas de esta integración están en `docs/is4/pedidos`.

## Revisión del docente

El anexo final del informe explica los diez puntos y la carpeta `docs/is4/revision/` conserva los resultados y capturas. En el dashboard, selecciona un estado de la flota para abrir sus camiones. En **Monitoreo → CAM-12**, mira la carga por destinatario. En **Choferes**, consulta el contacto y la ruta. Desde **Sensores** puedes editar el dispositivo y abrir su historial.

En **Seguridad y MFA**, una persona autenticada puede configurar una aplicación compatible con TOTP y confirmar el primer código. En **Olvidé mi contraseña**, el enlace de un solo uso dura 30 minutos. En la demo, los correos de las tres cuentas principales son `administrador@demo.invalid`, `gerencia@demo.invalid` y `hernan@demo.invalid` si no se ha configurado otra dirección. El buzón se encuentra en `%LOCALAPPDATA%\FrioAustralTrack\demo-v2\correo-demo`. Abre el último mensaje como texto y copia el enlace en el navegador. Un despliegue con SMTP configurado envía el mensaje al correo registrado. La recuperación conserva MFA.

La interfaz muestra fechas en hora de Santiago. Las tablas operativas y de lecturas muestran diez filas por página. Una demo de un día anterior agrega, si corresponde, una ruta de muestra para Hernán al iniciar en otro día y conserva los despachos previos.

## Inicio en Windows

1. Instale **Python 3.12**, **Node.js 22.12 o posterior** con npm y un servidor MySQL/MariaDB compatible. La demo utiliza el servidor MySQL/MariaDB local activo; no requiere instalar MySQL 8.4.
2. Clone el repositorio o extraiga el ZIP. Abra la raíz y haga doble clic en **INICIAR.bat** para abrir el menú.
3. Para un servidor existente, inícielo y seleccione la opción 3 (asistente de instalación); en ejecuciones posteriores use la opción 1. Para la demo automática, inicie MySQL/MariaDB y seleccione la opción 7 o ejecute `.\INICIAR.bat --demo`. En el primer inicio autorice la creación de un esquema aislado e introduzca las credenciales administrativas del servidor. Se crean las cuentas `administrador`, `gerencia` y `hernan` con contraseña inicial `DemoSegura123!`, solo para la demo; la consola muestra las credenciales vigentes.
4. Cuando se abra la web en http://127.0.0.1:5173/, use las cuentas de la instalación elegida. Presione Enter para detener el sistema y regresar al menú; elija 0 para salir.

Para ver la flota en movimiento, cierre el sistema y ejecute `.\INICIAR.bat --simular` desde PowerShell. Para ejecutar las pruebas y compilar la interfaz, use `.\INICIAR.bat --verificar`. La comprobación de las firmas de los PDF solo se ejecuta en la entrega local que incluye la carpeta `informe/`.

### Detectar servidores locales

Ejecute `.\INICIAR.bat --detectar` para listar instalaciones y puertos locales
de MySQL/MariaDB antes de iniciar. Use `--puerto 3310` si el servidor escucha
en un puerto personalizado y `--comprobar-configuracion` para probar la
cuenta local configurada en backend/.env (requiere dependencias instaladas).
El inventario no modifica servidores ni datos. Consulte la guía de
instalación para el alcance y los requisitos.

### Preparar un servidor existente

Con MySQL o MariaDB local iniciado y en versión compatible, ejecute:

```powershell
.\INICIAR.bat --preparar
.\INICIAR.bat --migrar
.\INICIAR.bat --inicializar
.\INICIAR.bat --existente
```

El primer comando configura la cuenta SQL y el esquema dedicado previa
autorización; el segundo aplica las migraciones previa confirmación.
El tercero inicializa de forma opcional las cuentas y roles de una base nueva
(y permite solicitar datos ficticios). El último inicia el sistema. No se
cambian contraseñas existentes ni se cargan datos ficticios automáticamente. Consulte la guía de instalación para los permisos administrativos,
la seguridad y los límites del aprovisionamiento.

### Diagnosticar errores de conexión

Use `.\INICIAR.bat --diagnosticar demo` para la demo aislada o
`.\INICIAR.bat --diagnosticar existente` para el servidor local configurado.
El informe de solo lectura se guarda en
`%LOCALAPPDATA%\FrioAustralTrack\diagnostico\ultimo.log` sin copiar líneas
originales de MySQL ni credenciales. Consulte la guía de instalación para
interpretar sus resultados.

### Perfiles y credenciales locales

En Windows use la opción 11 del menú o `.\INICIAR.bat --perfiles`.
Puede proteger DB_PASSWORD en un .env existente con
`--perfiles proteger`, guardar un perfil con `--perfiles guardar laragon`,
listar con `--perfiles listar` y restaurar con `--perfiles restaurar laragon`.
La restauración solicita confirmación y conserva un respaldo cifrado.
Las nuevas configuraciones protegen la contraseña SQL con DPAPI.
Los perfiles no sustituyen el respaldo de bases ni de claves de firma;
consulte la guía de instalación para los límites y recuperación.

### Pruebas de compatibilidad

El flujo GitHub Actions comprueba MySQL 8.0/8.4, MariaDB 10.11/11.4, Linux,
Windows y React en entornos desechables. Consulte la
[matriz de compatibilidad](docs/qa/compatibilidad_bases_datos.md) y los
resultados de Actions. La presencia de la matriz no implica que las pruebas
de integración hayan pasado.

### Manual y cierre de la refactorización

- [Manual definitivo del lanzador](docs/entrega/manual_lanzador.md): instalación por entorno, referencia de comandos, diagnóstico y perfiles.
- [Cierre y aceptación de compatibilidad](docs/entrega/cierre_compatibilidad.md): arquitectura de las ocho fases, resultados locales, verificación de CI y consolidación.

La rama fase-9-demo-multimotor reúne las ocho fases y elimina la dependencia obligatoria de MySQL 8.4 en la demo. El resultado de
integración se debe comprobar en GitHub Actions para el commit que se
entregue; las pruebas históricas no certifican los cambios nuevos.

### Fase 10 — Formularios de registro en modales

Los registros y ediciones operacionales utilizan modales centrados, con botón Volver y adaptación a pantallas pequeñas. Consulte [la documentación de fase 10](docs/entrega/fase_10_modales.md).

## Archivos de entrega

- docs/entrega/instalacion_windows.md — instalación completa, permisos de MySQL y solución de errores.
- docs/entrega/aceptacion.md — demostración del recorrido con cuentas de prueba, captura offline y resolución.
- docs/entrega/trazabilidad.md — correspondencia de los ocho requisitos funcionales y las diez reglas con el código.
- docs/qa/resultados.md — pruebas ejecutadas, alcance y capturas reales.
- docs/ai/uso_de_ia.md — recomendaciones incorporadas y mecanismos de verificación.
- sql/ — creación MySQL, DDL exportado, esquema SQLite y propuesta de esquema PostgreSQL.
- uml/ — diagramas editables y vistas de despliegue renderizadas.
- backend/, frontend/, friotrack/ y offline_client/ — código fuente de la solución.

Los ejemplos de configuración están en backend/.env.example y frontend/.env.example. El lanzador gestiona la configuración privada de la demo en el perfil de Windows. Las migraciones Django son el procedimiento de instalación del esquema MySQL/MariaDB.

Para reproducir la comprobación de TLS 1.3 en el equipo local, desde un entorno Python con las dependencias de backend/requirements.txt ejecutar `python -m qa.verificar_tls_local`.

## Antecedente del 9 de diciembre de 2026

Las suites aprobaron 254 pruebas en total. El recorrido en Edge y MySQL cubrió la reconexión, ambas cuotas de ingreso, el segundo factor y la descarga de un certificado de seis lecturas con firma digital embebida. El informe de 17 páginas incluye el UML completo en el anexo y también está firmado. Vea las [evidencias y el verificador Ed25519](docs/qa/resultados.md). La [guía de instalación](docs/entrega/instalacion_windows.md) explica cómo enrolar su cuenta y habilitar la firma en una instalación anterior. El [diseño AWS](docs/architecture/cloud.md) y el [diagrama completo](uml/despliegue.png) acompañan al prototipo local.
