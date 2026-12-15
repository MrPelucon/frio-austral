# Frío-Austral Track

Aplicación de monitoreo térmico de flota. Entrega del 9 de diciembre de 2026. En la carpeta informe/ del ZIP se incluyen las versiones PDF y Word del informe institucional.

## Inicio en Windows

1. Tenga instalados **Python 3.12**, **Node.js 22.12 o posterior** con npm y **MySQL 8.0.11+ o MariaDB 10.5+**. Extraiga el ZIP completo.
2. Abra la carpeta `Frio-Austral-Track` y haga doble clic en **INICIAR.bat**. La primera vez necesita Internet para instalar dependencias. Inicie su servidor local y seleccione la opción 7 del menú. Autorice la creación de una base exclusiva con su cuenta administrativa SQL en el primer inicio. El lanzador prepara las tablas y la flota automáticamente. No requiere MySQL 8.4.
3. Cuando se abra la web, copie de la consola el usuario y la contraseña del rol que desee probar. Aparecen tres cuentas: `administrador`, `gerencia` y `hernan` (clave inicial de la demo: `DemoSegura123!`). La web también está disponible en `http://127.0.0.1:5173/`.
4. Presione **Enter** en la consola para cerrar. El siguiente inicio de la demo recupera los datos y las contraseñas de esa misma cuenta de Windows.

Para ver la flota en movimiento, cierre el sistema y ejecute `.\INICIAR.bat --simular` desde PowerShell. Para reproducir las pruebas y comprobar las firmas de los PDF del ZIP, ejecute `.\INICIAR.bat --verificar`.

## Archivos de entrega

- docs/entrega/instalacion_windows.md — instalación completa, permisos de MySQL y solución de errores.
- docs/entrega/aceptacion.md — demostración del recorrido con cuentas de prueba, captura offline y resolución.
- docs/entrega/trazabilidad.md — correspondencia de los ocho requisitos funcionales y las diez reglas con el código.
- docs/qa/resultados.md — pruebas ejecutadas, alcance y capturas reales.
- docs/ai/uso_de_ia.md — recomendaciones incorporadas y mecanismos de verificación.
- sql/ — creación MySQL, DDL exportado, esquema SQLite y propuesta de esquema PostgreSQL.
- uml/ — diagramas editables y vistas de despliegue renderizadas.
- backend/, frontend/, friotrack/ y offline_client/ — código fuente de la solución.

Los ejemplos de configuración están en backend/.env.example y frontend/.env.example. El lanzador gestiona la configuración privada de la demo en el perfil de Windows. Las migraciones Django son el procedimiento de instalación del esquema MySQL.

Para reproducir la comprobación de TLS 1.3 en el equipo local, desde un entorno Python con las dependencias de backend/requirements.txt ejecutar `python -m qa.verificar_tls_local`.

## Verificación de la entrega integrada

Las suites aprobaron 254 pruebas en total. El recorrido en Edge y MySQL cubrió la reconexión, ambas cuotas de ingreso, el segundo factor y la descarga de un certificado de seis lecturas con firma digital embebida. El informe de 17 páginas incluye el UML completo en el anexo y también está firmado. Vea las [evidencias y el verificador Ed25519](../qa/resultados.md). La [guía de instalación](instalacion_windows.md) explica cómo enrolar su cuenta y habilitar la firma en una instalación anterior. El [diseño AWS](../architecture/cloud.md) y el [diagrama completo](../../uml/despliegue.png) acompañan al prototipo local.
