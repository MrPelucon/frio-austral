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
El rango se valida antes de convertir a float. TemperatureField aplica el mismo validador al JSON REST para no convertir True a 1.0. Prueba test_huge_integer_rejected_without_overflow; Django test_large_temperature_returns_400 y test_web_rejects_boolean_temperature pendientes de ejecución. ISO/IEC 25000 (familia SQuaRE): fiabilidad y corrección funcional. ISO/IEC 27001: desarrollo seguro y gestión del riesgo de indisponibilidad.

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
| H05 | Ingesta de cuerpo antes de autenticar y JSON no objeto | Token primero, límite 16 KiB, respuesta 413, objeto JSON obligatorio | Prueba Django pendiente |
| H06 | Asignaciones del catálogo podían incluir camiones de rutas históricas de otro conductor | Filtrado por ruta propia activa del día; las lecturas históricas conservan su alcance por ruta | Revisión estática; aceptación pendiente |
| H07 | Dashboard combinaba estado de ruta activa con última lectura de cualquier ruta | Selección de ruta activa y lectura de esa ruta; carga de conductores en lote | Revisión estática; aceptación pendiente |
| H08 | Sintaxis de credenciales no compartida; certificado sin promedio explícito | Validador reutilizado y media aritmética de muestras válidas | Unitarias de laboratorio; integración pendiente |

## Riesgos residuales
- El motor aún recorre las series de una ruta; no hay benchmark de volumen productivo. Con 35 camiones cada 5 minutos: 420 lecturas/h, 10.080/día, 3.679.200/año (supuesto un sensor/camión). Evaluar carga y procesamiento incremental.
- La comprobación de datos tardíos no revisa automáticamente incidencias ya cerradas; la selección de sensores activos usa la configuración actual y no reconstruye una cronología completa de estados de sensores. Se requiere reconciliación auditada.
- El cifrado AES-GCM protege GPS local y las credenciales se hashean; no equivale a cifrar toda la BD ni a E2E desde BLE físico. MFA, WAF, TLS del despliegue y gestión profesional de secretos/llaves no se verificaron.
- SMTP de demo no acredita entrega real. No se implementa Webpay productivo ni firma digital legal de certificados. La huella SHA-256 de los datos no equivale a firma.
- ISO/IEC 27001 e ISO/IEC 25000 se usan como marcos de referencia, no como certificación de cumplimiento.
