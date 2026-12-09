# Autenticación y control de acceso — Fase 3

## Decisiones
Se conserva auth.User para evitar destruir claves foráneas, contraseñas y usuarios de la evaluación anterior. Los grupos son roles configurables y los permisos de negocio pertenecen a accounts.AccessSession. Las decisiones se toman con user.has_perm, no con los nombres de grupos ni con permisos enviados por el cliente. El administrador de negocio no equivale a superusuario del framework.

Permisos iniciales:
- administrador: todos los permisos de negocio; administra roles operacionales y usuarios no privilegiados.
- encargado_operaciones, gerente, operador_logistico: view_fleet, view_all_routes, manage_monitoring, register_readings, manage_incidents, add_incident_action, request_assistance.
- conductor: view_own_routes, operate_own_routes, register_readings, add_incident_action.

Los permisos de negocio de las entidades restantes se aplicarán al exponer sus API en fase 4. La consulta de historial propio admite rutas anteriores; la operación del portal heredado y los dispositivos se limita a rutas activas propias del día. La sincronización de datos de días anteriores requiere una política explícita de ventanas históricas y será tratada al integrar sensores en fase 4; no se elimina la cola SQLite ni se confirma una lectura rechazada.

## Contrato
1. GET /api/auth/csrf/ devuelve csrfToken y cookie CSRF.
2. POST /api/auth/login/ JSON {"username":"usuario","password":"..."} con cookie y X-CSRFToken. Si la cuenta tiene TOTP enrolado, exige además totp_code de seis dígitos; devuelve access, csrfToken renovado y user. Refresh solo en cookie friotrack_refresh HttpOnly, SameSite=Lax, Secure en producción, path /api/.
3. GET /api/auth/me/ y /api/v1/routes/ con Authorization: Bearer ACCESS.
4. POST /api/auth/refresh/ con cookie y X-CSRFToken. El refresh anterior se incluye en blacklist y se emite otro con la misma expiración absoluta. El backend bloquea AccessSession para evitar doble rotación.
5. POST /api/auth/logout/ con cookie, CSRF y access opcional. Revoca AccessSession y refresh; access queda inutilizable en solicitudes siguientes.

401: credenciales/token inválido o expirado; 403: permiso insuficiente, recurso ajeno o CSRF inválido; 429: límite de solicitudes. El middleware CSRF protege endpoints con cookies aunque DRF no use SessionAuthentication. React debe mantener access en memoria y serializar refresh concurrentes. Si una solicitud de refresh falla por otro refresh simultáneo, no borrar cookies de otra solicitud; sincronizar pestañas en fase 5.

## Administración
GET /api/auth/permissions/ lista permisos. GET/POST roles/ y users/, GET/PATCH roles/{id}/ y users/{id}/, paginados. Role JSON: name y permissions (códigos sin prefijo accounts.). User JSON: username, password, first_name, last_name, email y role_ids (ids). PATCH de usuario: is_active y/o role_ids. No hay eliminación física; desactivación revoca sesiones. Password se valida con Django y se hashea. No se permite delegar manage_access ni editar roles/cuentas privilegiados, que se aprovisionan por CLI autorizada. Se registran altas/modificaciones en AuditEvent sin contraseñas o tokens.

## MFA TOTP
TOTP basado en HMAC-SHA1 con ventana de ±1 período de 30 segundos, verificación antes de emitir JWT y rechazo de reutilización del mismo contador. Los secretos se cifran con AES-GCM antes de guardarse; se usa `MFA_ENCRYPTION_KEY` si se define, o `DJANGO_SECRET_KEY` como clave derivada de respaldo. En producción, el arranque exige una clave independiente de al menos 32 caracteres y MFA obligatorio para `administrador`, `gerente` y `encargado_operaciones`. Rotar la clave invalida los enrolamientos existentes: re-enrolar antes de la rotación o mantener un procedimiento de migración seguro.

Para enrolar una cuenta en un entorno local confiable, ejecutar `python manage.py setup_mfa --username USUARIO --confirm`, escanear el URI de aprovisionamiento y confirmar con el primer código. El URI contiene el secreto: no capturarlo ni compartirlo. No hay códigos de recuperación implementados; pérdida del autenticador requiere restablecimiento administrativo verificado. En desarrollo, configurar `MFA_REQUIRED_ROLES=gerente,administrador,encargado_operaciones` para reproducir la política productiva; sin enrolamiento, esas cuentas no reciben sesión web. En modo debug MFA permanece opcional para compatibilidad del prototipo.

## Rate limiting de ingesta
Los endpoints de dispositivo permiten hasta 120 lecturas/minuto y 30 alertas/minuto por usuario y tipo de operación; excederlo devuelve HTTP 429 y `Retry-After`. En debug se usa caché local. Con `DJANGO_DEBUG=0`, el arranque exige `REDIS_URL=rediss://usuario:credencial@host:6379/0` y Django usa Redis compartido para el incremento atómico entre réplicas. Este control de aplicación no sustituye WAF ni protección DDoS; la arquitectura Cloud añade límites en API Gateway/WAF.

## Límites
JWT web no autentica el cliente offline (token de dispositivo opaco, limitado a rutas propias, almacenado como hash en DeviceToken). El portal legado utiliza sesiones y CSRF y los mismos permisos, pero todavía no JWT ni MFA. La aplicación rechaza una configuración productiva sin Redis TLS, CA de MySQL, MFA sensible, HTTPS/CSRF explícitos y SMTP autenticado. WAF, VPC, IAM, MDM, BLE físico, copias, observabilidad, recuperación y configuración TLS del balanceador requieren provisión/validación externa; no se afirman desplegados. Se usa la tabla OutstandingToken estándar de Simple JWT: debe protegerse en BD y no exportarse públicamente. El token original almacenado por Simple JWT no tiene el sid de sesión, por lo que la API personalizada no lo admite. Programar flushexpiredtokens y definir retención de AccessSession.
