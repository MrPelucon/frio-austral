# Actividades 1 y 2 — arquitectura y despliegue

## Situación actual y objetivo
Anexo B de TI2041: monolito modular Django REST Framework, MySQL 8.4, React/Vite independientes, CLI Python con SQLite. Se conserva portal heredado y certificados PDF demostrativos. El diseño objetivo exigido por TI3043 es distribuido basado en eventos. No se confunde un diseño con un servicio desplegado. No se promete latencia cero.

| Modelo | Ventajas | Desventajas | Decisión |
|---|---|---|---|
| SaaS | SMTP, IdP MFA y pagos gestionados; operación delegada | coste por uso, dependencia proveedor, contratos | Servicios externos; Webpay/SMTP real/IdP todavía propuestos |
| PaaS | API, web, bus, BD gestionados; backups, escalado y parches | coste fijo HA, límites de servicio, dependencia | Preferido para backend, consumidores, almacenamiento y frontend |
| IaaS | Máximo control de OS/red y software | carga de parches, guardias, seguridad y recuperación | Alternativa si políticas o adaptadores requieren control de SO |

## Carga y diseño
Una muestra por camión cada 300 s: 35/300 = 0,117 lecturas/s promedio, 420/h, 10.080/día, 302.400/30 días y 3.679.200/año. Con dos sensores se duplica. Una desconexión de 8 h acumula 96 por vehículo, 3.360 en toda la flota. Recuperarlas en 60 s implica 56 lecturas/s más tráfico ordinario; dimensionar y medir. No es benchmark.
Propuesta: API Gateway/WAF → réplicas de ingesta en dos zonas → escritura idempotente y outbox transaccional → bus duradero particionado por ruta/sensor → consumidores térmicos → servicio de notificaciones; otro consumidor produce PDF bajo demanda desde snapshot y guarda versión/huella. El ACK se devuelve después del commit de la lectura, no del correo. Reintentos con backoff y jitter; los mensajes que agotan los reintentos se derivan a una dead-letter queue (DLQ), aislada del flujo principal y revisada por operación antes de su eventual reproceso auditado. Deduplicación UUID, control de orden/event time y watermark para reconciliar capturas tardías. Evitar compartir colas de PDF y alertas; priorizar alertas. Base central HA con réplica y failover, backups/PITR, acceso privado y TLS; réplica de lectura para dashboard, métricas y alertas de lag. La pauta menciona PostgreSQL/MongoDB para el diseño; PostgreSQL es referencia objetivo relacional, MySQL 8.4 es la implementación obligatoria TI2041; no se requiere migrar la entrega. Una eventual migración necesita pruebas y plan de reversión.
Objetivos propuestos, no medidos: disponibilidad mensual 99,9%, ACK p95 < 2 s bajo 60 lecturas/s, alerta p95 < 30 s después de detección y datos disponibles, RPO <= 5 min, RTO <= 60 min. Ejecutar prueba sostenida y de ráfagas, desconexión de 8 h, caída de réplica y restauración. Medir p95/p99, errores, backlog, CPU, memoria, DB locks y duplicados. Costos: comparar cómputo mínimo en dos zonas, BD HA, almacenamiento GB-mes, eventos, correo, tráfico y backups; sin precios contratados ni estimaciones de facturación no verificadas.
Actual: evaluación síncrona por ruta y SMTP on_commit; bus, escalado automático, WAF, identidad federada y alta disponibilidad corresponden a la propuesta. Usar métricas para justificar evolución incremental; mantener API de negocio y separar workers cuando exista evidencia de carga.

## Arquitectura objetivo concreta — AWS (diseño, no despliegue)

Se fija AWS como proveedor de referencia para que el diseño sea verificable y cotizable; esto no autoriza ni implica crear recursos. La solución existente sigue siendo React/Django y MySQL 8.4 en el entorno local de TI2041. Para la topología TI3043 se propone RDS PostgreSQL Multi-AZ, de acuerdo con la pauta; cambiar el motor requiere adaptar el perfil Django y ejecutar migraciones y pruebas de compatibilidad antes de cualquier despliegue. No se debe presentar MySQL local como servicio Cloud productivo.

| Capacidad | Servicio objetivo | Configuración/razón |
|---|---|---|
| DNS, frontend y borde | Route 53, CloudFront, S3 privado con Origin Access Control y AWS WAF | HTTPS, WAF administrado, reglas de tasa y bloqueo por reputación; bucket sin acceso público. |
| API | API Gateway REST con AWS WAF, VPC Link y Network Load Balancer interno | Entrada TLS; acceso privado al backend, límites por ruta/cliente y protección adicional al limitador de aplicación. |
| Aplicación | ECS Fargate en subredes privadas y dos zonas | Al menos dos tareas API; escalado por CPU, memoria y latencia; health checks y despliegue gradual. React se sirve como contenido estático. |
| Persistencia | Amazon RDS PostgreSQL Multi-AZ y réplica de lectura | Subred privada, TLS obligatorio, cifrado KMS, copias automáticas/PITR; usuario de aplicación con privilegio mínimo. |
| Eventos | SQS para ingesta y alertas, colas separadas y DLQ | Outbox transaccional, consumidores independientes, deduplicación por UUID, backoff y reproceso auditado. Alertas tienen prioridad sobre PDF. |
| Límite compartido | ElastiCache for Redis con TLS y autenticación | Ventanas atómicas de rate limit compartidas entre réplicas; `REDIS_URL` se inyecta desde Secrets Manager, la aplicación falla de forma visible si el servicio no está disponible. |
| Certificados/evidencia | S3 con SSE-KMS, versionado y política de retención | PDF generado desde snapshot; acceso privado y registro de descargas. Object Lock solo tras definir retención legal. |
| Notificaciones | Amazon SES por SMTP/TLS | Credenciales SMTP guardadas en Secrets Manager; bounce, complaint y entrega monitorizados. |
| Secretos y claves | AWS Secrets Manager y AWS KMS | Secretos fuera de imágenes y Git; rotación, separación de claves y permisos por rol de tarea. |
| Observabilidad/seguridad | CloudWatch, CloudTrail, GuardDuty y AWS Config | Logs estructurados sin tokens ni temperaturas/personas innecesarias; alertas por errores, latencia, cola, cambios IAM y configuración pública. |

Flujo: sensor emparejado por BLE → aplicación móvil Android/iOS como gateway → cola SQLite local cifrada → API Gateway sobre HTTPS/TLS 1.3 → tarea Django valida identidad, permisos, firma/idempotencia y límites → PostgreSQL confirma la lectura y outbox → SQS → consumidor térmico → persistencia de alerta y notificación. La API confirma la captura tras el commit, no tras el envío de correo. El consumidor de PDF lee un snapshot inmutable y escribe el artefacto en S3. La base no tiene IP pública; solo ECS y workers autorizados pueden alcanzarla. La consola de operaciones usa MFA resistente a phishing y acceso administrativo con rol temporal.

### Controles de entrada a producción

El perfil `DJANGO_DEBUG=0` ahora falla al iniciar si falta cualquiera de estas barreras: Redis con `rediss://`, host y credencial; CA TLS de MySQL; dominio real en `DJANGO_ALLOWED_HOSTS`; MFA configurado para `administrador`, `gerente` y `encargado_operaciones`; una clave MFA independiente de `DJANGO_SECRET_KEY`; CORS y CSRF explícitos solo con HTTPS; SMTP autenticado con TLS y destinatarios reales. Las cookies y la redirección HTTPS se fuerzan fuera de debug. `DJANGO_TRUST_PROXY=1` solo se habilita detrás de un balanceador privado que sobrescribe `X-Forwarded-Proto`; no publicar directamente la tarea web. Las reglas WAF, las subredes, IAM, copias y alarmas siguen siendo responsabilidad de infraestructura y no se simulan como código Django.

Para una implementación real, mantener infraestructura en IaC bajo revisión, usar cuentas/cuentas de servicio separadas, secretos gestionados, mínimos privilegios y cambios aprobados. Antes de recibir datos: despliegue en entorno de ensayo, migración ensayada y reversable, prueba de restauración, SAST/DAST autorizadas, prueba de carga/ráfaga, prueba de caída de AZ/Redis/cola, revisión de logs y aprobación operacional. Los objetivos SLO de esta página son criterios de aceptación; no se consideran cumplidos hasta medirlos.

No se estiman precios ni se crean recursos sin región, retención y perfil de carga aprobados. Para cotizar, usar la calculadora AWS y el mismo escenario de 35 camiones, dos sensores cuando aplique, 288 lecturas/día por sensor (10.080 para 35 sensores), dos zonas, almacenamiento retenido, transferencia, SQS, Redis, copias y tráfico de certificados; incluir pruebas, soporte e impuestos. Guardar la cotización fechada y sus supuestos en la entrega, no reemplazarla por una cifra inventada.

## UML y responsabilidades
Ver uml/despliegue.puml (objetivo) y despliegue_actual.puml (real), con BLE, HTTPS/REST, SQS sobre HTTPS, SQL/TLS y SMTP/TLS rotulados. Webpay callback validado en objetivo; no existe pago real.
Roles técnicos propuestos, perfiles por responsabilidad: arquitecto Cloud define SLO, topología y presupuesto; backend desarrolla ORM/API y sincronización; frontend/móvil integra UI/BLE y pruebas de conectividad; QA prepara casos y evidencias; seguridad valida controles y riesgos; operaciones actúa como representante del cliente y acepta criterios. En duplas/tríos una persona puede asumir varios roles; la revisión técnica se organiza por dominio y por módulo.
Scrumban: backlog por RF/RN y riesgo; ciclos de una semana, WIP 2 tareas/persona, revisión diaria de bloqueos y demo con datos ficticios. Ante pérdida de señal, priorizar almacenamiento y reintentos, posponer pagos externos; no omitir autenticación o pruebas. Definition of Done: revisión por compañero, pruebas de aceptación, migraciones reproducibles, docs y secretos fuera de Git.
