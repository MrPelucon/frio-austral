# Demostración del sistema

Inicie un servidor MySQL/MariaDB compatible, ejecute INICIAR.bat --demo (o la opción 7 del menú) y utilice las credenciales de la consola. Este recorrido se realiza sobre datos ficticios, nunca sobre la base de trabajo. Consulte las [incidencias conocidas](solucion_problemas.md) si el inicio no termina. Para preparar la ruta ficticia del paso 2, cierre la demo con Enter, ejecute el comando simulate_thermal que figura bajo la tabla desde PowerShell y vuelva a abrirla.

| Paso | Operación | Evidencia esperada |
|---|---|---|
| 1 | Entrar como administrador. Crear una sede, camión y sensor desde sus catálogos. | La API devuelve el recurso persistido y la ficha aparece al recargar. |
| 2 | Preparar datos de viaje con el comando de abajo. Abrir el monitor de la ruta SIM creada. | Cinco lecturas de −14 °C, desde hace veinte minutos, con una alerta crítica en el último instante. |
| 3 | Entrar como gerencia. Abrir Incidencias, gestionar la nueva ruta e iniciar atención. Agregar una acción correctiva. | La incidencia está en atención y muestra la acción con su autor. |
| 4 | Entrar como hernan y registrar una lectura individual de −20 °C en esa misma ruta y asignación desde Lecturas. | El histórico incorpora la recuperación. |
| 5 | Volver como gerencia y resolver el caso. | Una incidencia resuelta, fecha de recuperación e historial de acciones. |
| 6 | Revisar los filtros por sede, vehículo, sensor, fecha y estado. | La tabla y los indicadores corresponden a datos persistidos en MySQL/MariaDB. |
| 7 | Comparar la navegación de conductor y administrador. | El conductor consulta sus rutas activas del día. La gestión de usuarios requiere permisos administrativos. |

~~~powershell
.\INICIAR.bat --django simulate_thermal --new-demo --driver hernan --pattern critica --samples 5 --demo
~~~

La ruta de este ejemplo es ficticia y se crea con una ventana histórica válida. Antes de probar como conductor cerca de medianoche, seleccione una ruta activa del día. El registro web y el dispositivo validan el vehículo y la asignación.

## Cliente de campo

En la demostración normal de CAM-12, verifique que RUTA-12 esté asignada a hernan el día de la captura y S-DEMO-12 esté vigente. Ejecute lo siguiente desde la carpeta del lanzador después de completar el primer inicio.

~~~powershell
.\INICIAR.bat --offline capturar --ruta RUTA-12 --camion CAM-12 --conductor hernan --sensor S-DEMO-12 --temperatura -20
.\INICIAR.bat --offline estado
~~~

Con la API detenida la lectura permanece en SQLite. Para reconectar, genere una credencial local con el comando siguiente y asígnela de forma privada a la variable de entorno FRIOTRACK_DEVICE_TOKEN en la terminal del cliente. Después de generar la credencial, vuelva a iniciar la demo. Ejecute vigilar en la terminal del cliente para que reintente automáticamente. El parámetro dev-http habilita exclusivamente el enlace local de demostración.

~~~powershell
.\INICIAR.bat --django issue_device_token --user hernan
.\INICIAR.bat --offline vigilar --url http://127.0.0.1:8000 --dev-http
~~~

El ensayo documentado con TLS 1.3, dos perfiles en Edge y persistencia final está en [resultados](../qa/resultados.md).
