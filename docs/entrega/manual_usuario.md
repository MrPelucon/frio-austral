# Manual de usuario

[Índice general](../../README.md) · [Instalación](instalacion_windows.md)

## Acceso y permisos

Abra http://127.0.0.1:5173/ cuando el lanzador indique que está listo. Ingrese con su cuenta asignada. En la demo las credenciales iniciales se muestran en la consola. Cierre sesión desde la barra superior al terminar.

| Perfil inicial | Operaciones habituales |
|---|---|
| Administrador | Gestión de acceso, catálogos, flota y monitoreo |
| Gerente, encargado de operaciones u operador logístico | Consulta de flota y rutas, gestión de monitoreo, registro térmico y atención de incidencias |
| Conductor | Consulta y operación de sus rutas, registro de lecturas y acciones de incidencia autorizadas |

Los nombres de los roles no sustituyen los permisos configurados. La API comprueba los permisos independientemente de la interfaz. El administrador de negocio no necesita ser superusuario Django.

## Navegación y formularios

El menú lateral muestra las secciones autorizadas. Use Actualizar para consultar nuevamente, los filtros para acotar registros y Anterior/Siguiente para paginar. La interfaz utiliza la hora de Santiago. Los listados normalmente muestran diez filas por página.

Para registrar o editar:
1. Abra la sección y seleccione Nuevo registro, Registrar o Editar.
2. Complete el formulario en el modal centrado.
3. Seleccione Guardar. Si la API rechaza el registro, corrija el error dentro del formulario.
4. Un alta o edición correcta cierra el formulario y actualiza el listado.
5. Para cancelar, presione Volver en la esquina superior izquierda o Escape. Los cambios no guardados se descartan.

Los modales extensos permiten desplazamiento interno. La gestión de sensores e incidencias conserva el diálogo para consultar el resultado y realizar varias operaciones. El dashboard se compacta según la ventana y permite desplazamiento si falta altura.

## Funciones operacionales

| Sección | Uso |
|---|---|
| Dashboard | Consultar indicadores de flota activa, vehículos sin monitoreo, alertas e incidencias; abrir listados filtrados o seleccionar un camión en mapa/tabla. |
| Monitoreo | Elegir vehículo; revisar condición térmica, conductor, ruta, sensores y carga. Puede habilitar aviso sonoro. |
| Sedes | Crear, editar y desactivar sedes conservando el historial. |
| Camiones | Registrar código, patente, ciudad, sede, estado y coordenadas; editar o desactivar. |
| Choferes | Consultar contactos, vehículo y ruta. Con permiso de acceso se editan los datos desde Usuarios. |
| Rutas | Vincular vehículo y conductor, fecha e intervalo. Las rutas finalizadas conservan su historial. |
| Sensores | Registrar identificador, estado, descripción y asignación inicial opcional; consultar historial térmico. |
| Asignaciones | Vincular sensor y camión; cerrar asignación conservando las lecturas. |
| Lecturas | Consultar historial por vehículo, sensor, sede, fecha, estado y origen; registrar lectura individual o serie de cinco minutos con permiso. |
| Alertas | Consultar eventos térmicos confirmados y recuperación; no se crean manualmente desde la vista. |
| Incidencias | Abrir Gestionar, iniciar atención, registrar observación o acción correctiva y resolver cuando las reglas lo permiten. |
| Pedidos y productos | Registrar pedido con ruta, cliente, dirección y kilos de los productos; consultar carga y despachos asignados. |
| Usuarios | Crear y editar datos, roles y disponibilidad con permiso de acceso. |
| Roles y permisos | Revisar permisos efectivos y gestionar roles editables; los registros protegidos no se editan. |

## Reglas térmicas

- Normal: de −22 a −18 °C, inclusive.
- Fuera del rango normal: precaución mientras no se confirme un evento más grave.
- Alerta crítica: temperatura superior a −15 °C durante más de 15 minutos.
- Ruptura de cadena: temperatura superior a −12 °C durante más de 15 minutos.
- Una separación de más de 10 minutos entre muestras rompe la continuidad de una racha. Las series de sensores no se mezclan.
- Sin monitoreo: ausencia de sensor, asignación, ruta o lectura vigente; no equivale por sí solo a alerta térmica confirmada.
- La recuperación térmica no resuelve automáticamente una incidencia administrativa; se requiere cumplir las reglas de recuperación y acción correctiva.

## Notificaciones y simulación

La campana permite consultar, filtrar y marcar avisos como leídos. Los avisos críticos pueden aparecer de forma emergente. El monitor consulta cada 5 segundos y el dashboard cada 10 segundos mediante REST, no WebSocket.

Con la aplicación detenida:

~~~powershell
.\INICIAR.bat --simular
~~~

Se ejecuta la simulación sobre la base de demo con movimiento y temperaturas a intervalos de 15 segundos. Consulte [simulación en vivo](simulacion_en_vivo.md). Los datos son ficticios; no acreditan conexión a GPS o BLE físico.

## Seguridad de la cuenta

En Seguridad y MFA, confirme su contraseña, registre la clave en una aplicación TOTP y valide el código de seis dígitos. Después deberá iniciar sesión nuevamente. No comparta la clave del autenticador.

En Olvidé mi contraseña, solicite el enlace de un solo uso, válido durante 30 minutos. La demo utiliza %LOCALAPPDATA%\FrioAustralTrack\demo-v2\correo-demo y las direcciones iniciales usuario@demo.invalid. Con SMTP real el mensaje se entrega al correo registrado. La recuperación conserva MFA.

## Cliente de campo offline

El cliente Python captura lecturas sin conexión y conserva datos cifrados en SQLite; no es una aplicación móvil nativa. Verifique que RUTA-12, CAM-12, hernan y S-DEMO-12 correspondan a una asignación vigente en la demo.

~~~powershell
.\INICIAR.bat --offline capturar --ruta RUTA-12 --camion CAM-12 --conductor hernan --sensor S-DEMO-12 --temperatura -20
.\INICIAR.bat --offline estado
~~~

Para sincronizar, detenga la demo y emita un token autorizado mediante .\INICIAR.bat --django issue_device_token --user hernan. Guarde el valor de forma privada en FRIOTRACK_DEVICE_TOKEN en la terminal del cliente. Inicie nuevamente la demo y desde una segunda terminal ejecute:

~~~powershell
.\INICIAR.bat --offline sincronizar --url http://127.0.0.1:8000 --dev-http
.\INICIAR.bat --offline vigilar --url http://127.0.0.1:8000 --dev-http
~~~

Ctrl+C detiene la vigilancia. Los registros sin confirmación del servidor siguen pendientes. --dev-http habilita exclusivamente HTTP local de demostración. Proteja datos_locales/movil.sqlite y su clave privada con permisos del sistema operativo.
