# Resultados de verificación · 9 de diciembre de 2026

El recorrido se ejecutó en Windows con MySQL 8.4.13 y Microsoft Edge 158.0.4370.61. Se usaron cuentas ficticias y una base temporal creada para la prueba.

| Comprobación | Resultado |
|---|---|
| Django y MySQL | 143 pruebas aprobadas en los módulos de seguimiento, API, monitoreo, incidencias y cuentas. Se aplicaron las migraciones a una base nueva. |
| Python | 77 pruebas aprobadas del cliente, simulador, certificados e instalación. Una instalación nueva genera material de firma y una clave MFA propia. |
| React | El lockfile se instaló en una copia limpia con la caché local de npm. Se aprobaron 34 pruebas. Vite compiló 100 módulos. |
| Modelos y esquema | Django check sin incidencias. makemigrations --check --dry-run sin cambios. El DDL MySQL incluye accounts_mfadevice. |
| Casos de la pauta | QA-U01, QA-U02, QA-I01, QA-I02, QA-S01 y QA-S02 están descritos en el informe. La integración con pagos utiliza un doble de prueba. |

## Recorrido de extremo a extremo

1. En ausencia de red, SQLite conservó cinco lecturas de −14 °C del sensor S-QA y un aviso. La quinta lectura completó veinte minutos de exposición.
2. Se estableció un enlace local de dispositivo con TLS 1.3 y un certificado de confianza temporal. Para comprobar los límites se precargaron 119 consumos de lectura y 29 de alerta en la caché aislada. Se admitieron una lectura y un aviso. Tanto la lectura 121 como la solicitud de alerta 31 recibieron HTTP 429. El cliente conservó las cuatro lecturas pendientes, esperó la ventana de 60 s y recibió sus cuatro ACK. El siguiente ciclo dejó la cola vacía y el buzón de correo en memoria recibió un único mensaje.
3. Se enroló a operaciones con el comando de alta y se comprobó que el secreto quedara cifrado. Edge solicitó el segundo factor. Operaciones inició la atención y registró una acción correctiva. Desde React, el conductor registró −20 °C. Operaciones volvió a autenticarse y resolvió la incidencia. La consulta final a MySQL devolvió seis lecturas, una alerta y una incidencia resuelta.
4. Desde la sesión del portal Django se descargó el certificado de RUTA-QA. La firma Ed25519 del manifiesto coincidió con la clave pública tomada del emisor. La firma embebida cubrió la revisión completa del PDF. La verificación rechazó datos modificados y contenido añadido al archivo. El promedio impreso fue −15,00 °C. El navegador y la API web se comunicaron por HTTP de loopback.

[Recorrido observado](evidencias/recorrido.txt) · [Segundo factor](evidencias/mfa.png) · [Panel](evidencias/panel.png) · [Incidencia resuelta](evidencias/incidencia.png)

[Suite Django](evidencias/django.txt) · [Suite Python](evidencias/pytest.txt) · [Suite React](evidencias/react.txt) · [Compilación](evidencias/build.txt)

## Verificar el informe y el certificado firmados

Los dos PDF incorporan una firma digital de documento Ed25519 en un campo PDF. El térmico también conserva una firma independiente del manifiesto. Las firmas separadas de entrega permiten cotejar todos los bytes de cada archivo, incluido el contenedor de la firma embebida. El emisor de prueba se identifica con la siguiente huella SHA-256 de su clave pública.

`f03794f344c743be977a89f56ffeefed5ea82b89f025dce72c0b82f02fcf57bb`

Con el entorno del proyecto activo, ejecutar desde la raíz extraída:

~~~powershell
python -m qa.verificar_certificado "informe/Informe Frio-Austral Track.pdf" --huella f03794f344c743be977a89f56ffeefed5ea82b89f025dce72c0b82f02fcf57bb --firma-exacta docs/qa/evidencias/informe-final.pdf.sig
python -m qa.verificar_certificado docs/qa/evidencias/certificado-ruta-qa.pdf docs/qa/evidencias/manifiesto-ruta-qa.json --huella f03794f344c743be977a89f56ffeefed5ea82b89f025dce72c0b82f02fcf57bb --firma-exacta docs/qa/evidencias/certificado-ruta-qa.pdf.sig
~~~

En ambos casos debe aparecer «Firma de documento válida» y la confirmación de la copia exacta. Para el certificado térmico se informa además «Ruta RUTA-QA, 6 lecturas». El verificador usa la huella externa como ancla de confianza. Una instalación nueva dispone de su propia clave y de su propia huella. El certificado autofirmado identifica al prototipo académico.

[Certificado PDF](evidencias/certificado-ruta-qa.pdf) · [Manifiesto de lecturas](evidencias/manifiesto-ruta-qa.json)

## Alcance del entorno

La caché de límites fue local al proceso del ensayo. AWS, Redis compartido con TLS, sensores BLE físicos y recepción de correo en un buzón externo corresponden a un piloto posterior. La propuesta multizona y los objetivos de recuperación se documentan en [la arquitectura AWS](../architecture/cloud.md).

Para reproducir las suites y las dos verificaciones de firma del ZIP, cierre la demo y ejecute `.\INICIAR.bat --verificar` en PowerShell. La demostración del canal TLS se ejecuta con `python -m qa.verificar_tls_local`.

## Arranque desde el ZIP en Windows

Se probó una extracción limpia con el mismo lanzador que recibe el evaluador. En el primer inicio se instalaron las dependencias, se preparó MySQL y se crearon las cuentas. En el segundo inicio, las tres cuentas conservaron su contraseña. Cada cuenta accedió desde un perfil independiente de Edge en ambas rondas. Enter cerró los servicios de la aplicación. El registro recoge también las pruebas, la compilación, la comprobación de firmas y un ciclo del simulador. [Evidencia del arranque](evidencias/inicio-windows.txt)
