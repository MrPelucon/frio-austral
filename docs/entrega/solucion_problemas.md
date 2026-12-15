# Diagnóstico y solución de problemas

[Índice general](../../README.md) · [Instalación](instalacion_windows.md)

## Comprobaciones iniciales

Desde la raíz del proyecto:

~~~powershell
.\INICIAR.bat --detectar
.\INICIAR.bat --diagnosticar existente
.\INICIAR.bat --diagnosticar demo
Test-NetConnection -ComputerName 127.0.0.1 -Port 3306
Get-Content "$env:LOCALAPPDATA\FrioAustralTrack\diagnostico\ultimo.log"
~~~

Cambie 3306 por el puerto real. El diagnóstico no crea esquemas ni aplica migraciones. El informe contiene mensajes predefinidos; los registros originales del servidor y servicios.log pueden contener datos sensibles y requieren revisión antes de compartirlos.

## Errores SQL frecuentes

| Código o síntoma | Qué revisar |
|---|---|
| 2002 / 2003 | Servicio SQL activo, host y puerto; comprobar con --detectar |
| 1045 / 1698 | Usuario, clave y host autorizado; comprobar backend/.env o perfil de demo |
| 1044 / 1142 | Permisos sobre el esquema dedicado; --preparar con autorización |
| 1049 | Nombre de base y existencia del esquema |
| 1130 | Cuenta y host permitido en el servidor |
| 1193 / 1273 | Versión, opciones SQL y collation compatible |
| 1251 / 2059 / 2061 | Plugin de autenticación y controlador; revisar TLS |
| 2026 / 3159 | CA, certificado y transporte seguro; no desactivar verificación |
| 1146 / historial ausente | Destino correcto, respaldo y migraciones pendientes |
| 2006 / 2013 | Servicio y conexiones interrumpidas; revisar el registro del motor |

## Otros problemas

| Situación | Acción |
|---|---|
| No se detecta servidor | Inicie MySQL/MariaDB y añada --puerto si es personalizado. Workbench no inicia necesariamente el servicio. |
| Se conserva backend/.env | Es intencional: --preparar no sobrescribe una configuración existente. Revise sus parámetros sin exponer secretos. |
| Contraseña del administrador rechazada | --inicializar nuevamente; mínimo 10 caracteres, confirmación y validadores Django. No repita migraciones si terminaron. |
| Contraseñas de demo no funcionan | Compruebe el modo de inicio. La clave conocida corresponde a la demo nueva; el modo existente usa las elegidas por el usuario. |
| Puertos 8000 o 5173 ocupados | Cierre la instancia anterior. Identifique el proceso antes de detenerlo. |
| Perfil DPAPI no descifra | Use la cuenta Windows original o recupere la configuración con las credenciales válidas. |
| Perfil demo existe pero identidad no coincide | No se reutiliza una base desconocida. Revise el servidor, el esquema y los respaldos. |
| Fallo del frontend | Revise Node.js, npm, el registro servicios.log y la URL de la API en frontend/.env. |
| Mapa no carga | Revise conexión de red y disponibilidad del servicio de mapas. |
| No aparece Nuevo registro | Compruebe permisos del usuario; no se debe eludir RBAC. |

## Incidencias conocidas de la versión revisada

La ejecución automatizada [49437080805](https://github.com/MrPelucon/frio-austral/actions/runs/49437080805) terminó con fallo en cuatro trabajos SQL durante aprovisionamiento/permisos/migraciones/regresión y en el recorrido de modales. Los dos trabajos unitarios de Windows y Ubuntu aprobaron. No se dispone aquí de la causa detallada de los cinco trabajos fallidos; revise sus logs antes de liberar.

Además, la lectura de scripts/database/demo_external.py muestra que configure_django utiliza Path(__file__).resolve().parents[1] para localizar backend/.env.example. En la estructura actual ese padre es scripts, no la raíz. Es un posible defecto de ruta del arranque de demo y puede requerir corregir el cálculo antes de ejecutarla. Esta revisión documental no cambia el código ni demuestra que el fallo de CI se origine allí.

Para la aceptación y el estado de pruebas consulte [compatibilidad](../qa/compatibilidad_bases_datos.md).
