# Informe de hallazgos y refactorización

Base de comparación: commit c2e3a8b6ab0757b34deff1c66cf764d163538868 (Fase 5). Se muestran fragmentos reales del código previo y corregido; no son ejemplos inventados.

## H01 — Desbordamiento en validación térmica (alta, disponibilidad)
Archivo friotrack/security.py. Un entero Python arbitrariamente grande podía disparar OverflowError en math.isfinite, antes de la comprobación de rango; la vista solo trataba ValueError.

Antes:
```python
if not math.isfinite(value) or not -100 <= value <= 80:
    raise ValueError("Temperatura fuera de rango plausible")
```
Después:
```python
if not -100 <= value <= 80 or not math.isfinite(value):
    raise ValueError("Temperatura fuera de rango plausible")
```
El rango se valida antes de convertir a float. TemperatureField aplica el mismo validador al JSON REST para no convertir True a 1.0. Prueba test_huge_integer_rejected_without_overflow; Django test_large_temperature_returns_400 y test_web_rejects_boolean_temperature aprobadas en la verificación final. ISO/IEC 25000 (familia SQuaRE): fiabilidad y corrección funcional. ISO/IEC 27001: desarrollo seguro y gestión del riesgo de indisponibilidad.

## H02 — Redirección HTTP con credenciales (alta, confidencialidad)
Archivo friotrack/http_bridge.py. urllib.request.urlopen empleaba el manejador de redirecciones predeterminado. Un origen mal configurado podía provocar una segunda solicitud con cabeceras sensibles o a un destino no previsto. Se bloquea toda redirección, incluso dentro del mismo origen, y se limita la URL a un origen sin credenciales, path, query o fragmento.

Antes:
```python
with urlopen(req, context=self.context, timeout=self.timeout) as response:
    if not (200 <= response.status < 300):
        raise ConnectionError("Servidor rechazó el lote")
    return response.read()
```
Después:
```python
with self.opener.open(req, timeout=self.timeout) as response:
    if not (200 <= response.status < 300):
        raise ConnectionError("Servidor rechazó el lote")
    return response.read()
```
El opener usa RejectRedirects, definido en friotrack/transport_security.py:
```python
class RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ConnectionError("Redirección HTTP rechazada; verifique el endpoint configurado.")
```
Prueba local test_redirect_never_sends_bearer_to_second_endpoint: servidor aislado responde 302, no recibe segunda solicitud. ISO/IEC 25000: seguridad y mantenibilidad; ISO/IEC 27001: protección de información en tránsito, comunicaciones seguras. No prueba configuración TLS del servidor real.

## H03 — Confirmación de sincronización insuficiente en adaptadores (alta, integridad)
Archivo friotrack/sync.py. DjangoTransport ya verificaba ACK, pero SyncManager confiaba en cualquier adaptador que retornara sin excepción.
Antes:
```python
sender(dict(record), self.token)
self.local.mark(table, record["id"]) # ack antes de marcar
```
Después:
```python
answer = sender(dict(record), self.token)
confirmed_ack(answer, record["id"])
self.local.mark(table, record["id"])  # solo después del ACK correspondiente
```
Regresión test_bad_ack_never_marks_sqlite. ISO/IEC 25000: fiabilidad e integridad funcional; ISO/IEC 27001: integridad y trazabilidad.

## H04 — Recuperación con sensores faltantes (alta, seguridad operacional)
Archivo friotrack/thermal_rules.py. La regla previa exigía únicamente que los valores presentes fueran normales, sin verificar sensores obligatorios ni antigüedad relativa.
Antes:
```python
if latest and all(normal(temp) for temp in latest.values()):
```
Después: route_episodes recibe required_streams; exige que todas las series requeridas tengan lectura normal posterior a la última detección y con brecha máxima de 10 minutos respecto al instante de recuperación. La recuperación administrativa exige además acciones correctivas. Si hay asignaciones activas sin lecturas y ninguna crítica, el estado no se presenta como normal. Tests test_missing_sensor_does_not_close_episode y test_replacement_sensor_must_recover_after_detection.
ISO/IEC 25000: corrección funcional y fiabilidad. ISO/IEC 27001: integridad, gestión de riesgos y desarrollo seguro.

## H05–H08 — Cambios adicionales
| ID | Hallazgo | Corrección | Estado de verificación |
|---|---|---|---|
| H05 | Ingesta de cuerpo antes de autenticar y JSON no objeto | Token primero, límite 16 KiB, respuesta 413, objeto JSON obligatorio | Prueba Django aprobada |
| H06 | Asignaciones del catálogo podían incluir camiones de rutas históricas de otro conductor | Filtrado por ruta propia activa del día; las lecturas históricas conservan su alcance por ruta | Aceptado en MySQL. test_assignment_catalog_excludes_yesterdays_truck devolvió solo la asignación de hoy y HTTP 404 al consultar el detalle ajeno a esa ruta. |
| H07 | Dashboard combinaba estado de ruta activa con última lectura de cualquier ruta | Selección de ruta activa y lectura de esa ruta; carga de conductores en lote | Aceptado en MySQL. test_dashboard_ignores_newer_reading_from_closed_route mostró −20 °C y NORMAL para el viaje activo pese a una lectura más reciente de −11 °C en otro viaje cerrado del mismo camión. |
| H08 | Sintaxis de credenciales no compartida; certificado sin promedio explícito | Validador reutilizado y media aritmética de muestras válidas | Aceptado. La API rechazó un usuario con sintaxis inválida (HTTP 400). Edge descargó el certificado de una sesión autorizada y el PDF mostró −15,00 °C, el promedio de cinco lecturas de −14 °C y una de −20 °C. |

[Regresiones H06, H07 y validación de credenciales H08](evidencias/django.txt) · [Comprobación del promedio H08 en Edge y MySQL](evidencias/recorrido.txt)

## Riesgos residuales
- El motor aún recorre las series de una ruta; no hay benchmark de volumen productivo. Con 35 camiones cada 5 minutos: 420 lecturas/h, 10.080/día, 3.679.200/año (supuesto un sensor/camión). Evaluar carga y procesamiento incremental.
- La comprobación de datos tardíos no revisa automáticamente incidencias ya cerradas; la selección de sensores activos usa la configuración actual y no reconstruye una cronología completa de estados de sensores. Se requiere reconciliación auditada.
- El cifrado AES-GCM protege GPS local y las credenciales se hashean; no equivale a cifrar toda la BD ni a E2E desde BLE físico. MFA, WAF, TLS público y gestión productiva de secretos requieren validación.
- El correo se comprobó en un buzón de prueba y el pago mediante un contrato simulado. El prototipo firma el manifiesto y el PDF con una clave de proyecto autofirmada. Una operación con identidad institucional acreditada requiere su propia custodia y política de confianza.
- ISO/IEC 27001 e ISO/IEC 25000 se usan como marcos de referencia, no como certificación de cumplimiento.

## Revisión final

H09. La ingesta de un vehículo sin catálogo podía crear una lectura nueva marcada LEGACY. Se exige asignación válida y se conserva el código del sensor en la cola SQLite. La migración local preserva los UUID pendientes. Las regresiones validaron dos sensores en el mismo vehículo, rechazo sin asignación y continuidad independiente por sensor.

H10. El listado y el detalle de rutas del conductor permitían consultar fechas anteriores. El filtro aplica ahora propietario, fecha local, ruta activa y vehículo habilitado. Se verificaron la inclusión de la ruta vigente y la exclusión de la ruta de ayer. La sincronización diferida sigue validando la fecha original de captura.
