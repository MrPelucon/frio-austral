# Controles físicos y operación productiva

## Alcance y estado

Este diseño complementa `docs/architecture/cloud.md` y `uml/despliegue.puml`. El repositorio no incluye una aplicación móvil nativa ni sensores BLE físicos; por tanto, el emparejamiento, las verificaciones de instalación y la operación descritas aquí son controles de aceptación para el piloto, no pruebas que se afirme haber ejecutado. No conectar dispositivos o infraestructura real sin autorización, inventario y responsables designados.

## Controles físicos y de borde IoT

| Riesgo | Control obligatorio de diseño/operación | Evidencia para aceptar |
|---|---|---|
| Sensor sustituto o emparejamiento no autorizado | Alta con identificador de activo y número de serie; asignación explícita sensor-camión; emparejamiento BLE iniciado por personal autenticado. Usar LE Secure Connections con protección MITM (passkey/OOB) y desactivar “Just Works” cuando el hardware lo permita. No usar la dirección MAC como identidad durable. | Acta de alta, serial/modelo/firmware, propietario, camión asignado y prueba negativa con sensor no enrolado. |
| Manipulación o traslado del sensor | Montaje con fijación y sello inviolable numerado; registrar ubicación física; inspección visual pre-viaje y al cambiar de conductor; registrar sello roto, cambio o mantenimiento como evento de auditoría. | Checklist firmado con hora, operador, vehículo, sensor y estado del sello; incidencia ante ruptura. |
| Temperatura incorrecta por deriva/calibración | Comprar sensores con calibración trazable, mantener certificados y vencimientos por sensor; comprobarlos en intervalos definidos por el fabricante y antes de reingreso tras reparación. Rechazar lecturas de sensores fuera de calibración vigente. | Certificado con número de serie, patrón, incertidumbre, fecha y próxima calibración; prueba de bloqueo de sensor vencido. |
| Firmware alterado o vulnerado | Preferir hardware con secure boot y firmware firmado; actualización autenticada, registro de versión y procedimiento de reversión. Rotar/revocar credenciales al retirar o reparar un sensor. Si el fabricante no soporta estas garantías, registrar el riesgo y restringir su uso. | Inventario de firmware aprobado, historial de actualización y prueba de revocación del dispositivo. |
| Teléfono perdido o comprometido | Dispositivo administrado por la organización, cifrado completo, bloqueo fuerte, parcheado y con borrado remoto. Mantener el token de dispositivo en almacén seguro del SO; no imprimirlo ni almacenarlo en SQLite. Invalidar token al perder el teléfono. | Política MDM, inventario, prueba de revocación y de recuperación sin recuperar secretos del dispositivo. |
| Datos alterados en el trayecto u offline | App debe verificar el sensor emparejado, asociar UUID, secuencia monotónica, hora UTC y versión de firmware; marcar lecturas fuera de orden, duplicadas o con reloj inválido. Cifrar la cola local y transmitir solo por HTTPS/TLS 1.3. Rechazar el lote offline si el ACK no corresponde exactamente al UUID enviado. | Casos automatizados de replay, sensor desconocido, salto de secuencia, reloj futuro, TLS inválido y ACK incorrecto. |
| Falla que oculta una excursión térmica | Tratar como incidente la pérdida de señal, batería baja, reloj desfasado, calibración vencida o sensor faltante; no inferir condición normal ante ausencia de mediciones. Alertar por el canal disponible y conservar el evento para reconciliación al sincronizar. | Prueba de desconexión y falta de sensor; registro visible de estado degradado y escalamiento al responsable. |

### Protocolo de instalación y cadena de custodia

1. Verificar identidad de técnico, activo, camión, sensor, firmware y calibración antes del emparejamiento.
2. Emparejar en presencia del responsable; confirmar el serial físico contra el enrolamiento y comprobar que otro usuario/sensor no puede registrar para ese camión.
3. Fijar sensor y sello, registrar ubicación y tomar evidencia operacional sin incluir datos personales innecesarios.
4. Ejecutar una lectura de referencia y simular pérdida de enlace; confirmar persistencia cifrada y sincronización con ACK.
5. Registrar entrega del teléfono y credencial al conductor; revocar de inmediato ante pérdida, desvinculación o sospecha de compromiso.
6. Al finalizar ruta, conservar historial append-only; escalar calibración, sello o datos sospechosos antes de emitir certificados.

## Controles de producción de aplicación e infraestructura

### Configuración aplicada al backend

Con `DJANGO_DEBUG=0`, `backend/core/settings.py` ahora exige:

- Redis TLS y autenticado mediante `REDIS_URL=rediss://usuario:credencial@host:6379/0`, inyectado desde Secrets Manager y usado por el limitador compartido entre réplicas; el modo debug conserva caché local.
- MySQL con certificado CA configurado en `DB_SSL_CA`.
- MFA enrolado/exigido para los grupos `administrador`, `gerente` y `encargado_operaciones`, y una clave `MFA_ENCRYPTION_KEY` independiente de `DJANGO_SECRET_KEY`.
- Orígenes CORS y CSRF explícitos con HTTPS; cookies seguras y redirección HTTPS.
- SMTP autenticado con TLS y direcciones operacionales reales; se rechazan consola y dominios de ejemplo.
- Validación de `DJANGO_ALLOWED_HOSTS` sin comodines, SECRET_KEY aleatoria mínima y secretos fuera del repositorio.

En un balanceador TLS, `DJANGO_TRUST_PROXY=1` solo es seguro si la aplicación no tiene ruta pública directa y el proxy elimina/sobrescribe `X-Forwarded-Proto`. Nunca habilitar el parámetro basándose solo en una cabecera enviada por el cliente.

### Controles que debe provisionar el operador Cloud

- WAF administrado con reglas comunes, límites por IP/ruta y protección de capa 7; mantener además cuotas por usuario/dispositivo en la app.
- VPC/subredes privadas y grupos de seguridad mínimos; base de datos, Redis, workers y S3 no públicos.
- IAM por tarea, claves/secretos gestionados y rotación; ninguna clave dentro de la imagen o artefactos frontend.
- Cifrado KMS de base, colas, objetos y copias; TLS en todos los enlaces; acceso administrativo con MFA y roles temporales.
- Copias/PITR, restauración practicada, retención definida, auditoría de cambios y registros sin credenciales/tokens.
- Alertas sobre indisponibilidad, errores 5xx, latencia, tasa de 429, backlog/DLQ, pérdida de sensor, expiración de certificados y fallos de backup.
- Gestión de vulnerabilidades y parcheo con inventario de componentes; revisión de dependencias, SAST/DAST autorizadas y procedimiento de incidentes.

Antes de habilitar tráfico real, ejecutar `python manage.py check --deploy`, pruebas de migración/reversión en staging, restauración, pérdida de una zona/Redis/cola, carga sostenida y ráfaga de reconexión. Aceptar SLO solo después de registrar percentiles y resultados. El perfil productivo del backend está endurecido por configuración; WAF, IAM, MDM, BLE, calibración, respaldos, métricas y recuperación siguen necesitando provisión/validación del operador y no se afirman como desplegados.
