# Plan de pruebas — Fase 6 / Actividad 5

Base: Evaluación Sumativa N° 4, Actividad 5, criterio 3.1.5; Escala Apreciación N° 4, indicador 5 (20 puntos); Evaluación TI2041, criterios 7–10 y Anexo B. Alcance: entorno local aislado, datos ficticios. No ejecutar pruebas destructivas en producción. Los seis casos obligatorios se distinguen de las regresiones adicionales.

| ID caso | Módulo | Tipo | Precondiciones | Pasos de ejecución | Datos de entrada | Resultado esperado | Criterio de aprobación |
|---|---|---|---|---|---|---|---|
| QA-U01 | Motor térmico / certificado demo | Unitaria | Python, pytest, dependencias | Ejecutar test_qa_u01_average; verificar serie válida, única y vacía | -22,-20,-18; -19.5; []; NaN | Media -20; -19.5; vacía y NaN rechazadas | Todas las aserciones pasan |
| QA-U02 | Sintaxis credenciales | Unitaria | Validador compartido | Ejecutar test_qa_u02_credential_syntax; verificar entradas válidas e inválidas | hernan, contraseña con espacios; usuario vacío, con espacio, longitud 151; contraseña vacía, 257 o NUL | Válidas conservadas; inválidas rechazadas | Ninguna entrada inválida aceptada |
| QA-I01 | SQLite → API Django → BD de pruebas | Integración | Base Django de pruebas y fixtures locales; no requiere servicio externo | Ejecutar test_qa_i01_sqlite_to_django_with_ack; desconectar adaptador, registrar, conectar, sincronizar dos veces | UUID de prueba, -20°C, GPS cifrado, asignación válida | Cola pendiente durante caída; persistencia con mismo UUID y sensor; ACK; sin duplicados | Exactamente una fila, cero pendientes |
| QA-I02 | Contrato de respuesta de pasarela | Integración simulada | Mock de gateway, orden ficticia; sin Webpay real | Ejecutar test_qa_i02_payment_response_mock; simular aprobación, monto distinto, otra orden, rechazo, moneda distinta, sin autorización | ORD-DEMO, 15000 CLP, token ficticio, códigos 0/-1 | Solo respuesta coherente y autorizada es aceptada | Mock invocado con token esperado y seis respuestas alteradas rechazadas |
| QA-S01 | JWT, RBAC, propiedad | Seguridad | API y BD de pruebas, cuentas aisladas | Ejecutar test_qa_s01_authentication_bypass; solicitar dashboard sin token, usar token de dispositivo como JWT, usar JWT conductor para dashboard y ruta ajena | Sin token; token opaco; JWT válido de conductor | 401,401,403,403 | No se entregan recursos fuera del alcance |
| QA-S02 | Filtros ORM | Seguridad | API y BD de pruebas | Ejecutar test_qa_s02_injection_filter; enviar un filtro no numérico con sintaxis SQL y comprobar filas | truck=1' OR '1'='1 | HTTP 400, tablas y registros intactos | Consulta rechazada sin alterar datos |

## Ejecución y evidencias
- Ejecución actual: QA-U01, QA-U02 y QA-I02 se incluyen en `python -m pytest -q tests`; QA-I01, QA-S01 y QA-S02 se incluyen en la suite Django. Todas las suites pasaron en `VERIFICAR.bat` con SQLite temporal. QA-I01 usa cliente HTTP de prueba hacia la vista y ORM de Django; no abre una conexión MySQL ni un servicio externo.
- QA-I02 es un contrato ficticio, no certifica integración Webpay. La validación SQLi y control de acceso son pruebas automatizadas locales, no una prueba de penetración independiente.
- Regresiones adicionales: entero de 401 dígitos; booleano como temperatura JSON; JSON no objeto y cuerpo mayor a 16 KiB; recuperación con sensor ausente/desactualizado; ACK incorrecto conserva SQLite; redirección HTTP bloqueada; cinco orígenes inválidos. 
- El perfil productivo (`DJANGO_DEBUG=0`) rechaza configuración incompleta: ejecutar en staging una matriz de arranque con REDIS_URL/DB_SSL_CA/MFA/HTTPS/SMTP omitidos uno a uno y confirmar fallo cerrado; luego `python manage.py check --deploy` con el entorno configurado. No ejecutar esta matriz contra producción.
- Las pruebas de las fases 1–5 permanecen. Ver resultados y limitaciones de ejecución en docs/qa/resultados.md; la aceptación de MySQL 8.4 y navegador sigue pendiente.

Comandos:
```powershell
python -m pytest -q tests/test_qa_phase6.py
python manage.py test api.test_qa_security --verbosity 2
python manage.py test tracker api monitoring incidents accounts --verbosity 2
python -m pytest -q tests
cd frontend
npm test
npm run build
```

## Pruebas de aceptación manual adicionales
1. Login de los tres perfiles, navegación y 403 real; comprobar cookies HttpOnly y ausencia de JWT en almacenamiento local.
2. Alta de camión, sensor y asignación; lectura normal, cinco muestras críticas, recuperación, acción correctiva y cierre; verificar MySQL.
3. Filtros, gráfico, mapa y KPI; comparar con registros de prueba, no con valores hardcodeados.
4. Expiración, rotación, logout y recarga; cerrar sesión en otra pestaña.
5. Detener API y restaurarla; mostrar error sin inventar datos. Revisar teclado, pantallas pequeñas, dashboard y mensajes.
6. Verificar configuración HTTPS real y certificados, backups restaurables, análisis de dependencias y WAF antes de despliegue. No se declaran aprobados en este entorno.
7. Con hardware autorizado, completar `docs/architecture/controles_fisicos_productivos.md`: enrolamiento BLE, rechazo de sensor desconocido, estado de sello, calibración vigente, token revocable y sincronización tras desconexión.
