# Autenticación y control de acceso — Fase 3

## Decisiones
Se conserva auth.User para evitar destruir claves foráneas, contraseñas y usuarios de la evaluación anterior. Los grupos son roles configurables y los permisos de negocio pertenecen a accounts.AccessSession. Las decisiones se toman con user.has_perm, no con los nombres de grupos ni con permisos enviados por el cliente. El administrador de negocio no equivale a superusuario del framework.

Permisos iniciales:
- administrador: todos los permisos de negocio; administra roles operacionales y usuarios no privilegiados.
- encargado_operaciones, gerente, operador_logistico: view_fleet, view_all_routes, manage_monitoring, register_readings, manage_incidents, add_incident_action, request_assistance.
- conductor: view_own_routes, operate_own_routes, register_readings, add_incident_action.

El conductor consulta únicamente sus rutas activas del día en vehículos habilitados. La ingesta de colas anteriores conserva el tiempo original y valida propiedad, identidad y ventana de asignación al capturar.

## Contrato
1. GET /api/auth/csrf/ devuelve csrfToken y cookie CSRF.
2. POST /api/auth/login/ JSON {"username":"usuario","password":"..."} con cookie y X-CSRFToken. Devuelve access, csrfToken renovado y user. Refresh solo en cookie friotrack_refresh HttpOnly, SameSite=Lax, Secure en producción, path /api/.
3. GET /api/auth/me/ y /api/v1/routes/ con Authorization: Bearer ACCESS.
4. POST /api/auth/refresh/ con cookie y X-CSRFToken. El refresh anterior se incluye en blacklist y se emite otro con la misma expiración absoluta. El backend bloquea AccessSession para evitar doble rotación.
5. POST /api/auth/logout/ con cookie, CSRF y access opcional. Revoca AccessSession y refresh; access queda inutilizable en solicitudes siguientes.

401: credenciales/token inválido o expirado; 403: permiso insuficiente, recurso ajeno o CSRF inválido; 429: límite de solicitudes. El middleware CSRF protege endpoints con cookies aunque DRF no use SessionAuthentication. React debe mantener access en memoria y serializar refresh concurrentes. Si una solicitud de refresh falla por otro refresh simultáneo, no borrar cookies de otra solicitud; sincronizar pestañas en fase 5.

## Administración
GET /api/auth/permissions/ lista permisos. GET/POST roles/ y users/, GET/PATCH roles/{id}/ y users/{id}/, paginados. Role JSON: name y permissions (códigos sin prefijo accounts.). User JSON: username, password, first_name, last_name, email y role_ids (ids). PATCH de usuario: is_active y/o role_ids. No hay eliminación física; desactivación revoca sesiones. Password se valida con Django y se hashea. No se permite delegar manage_access ni editar roles/cuentas privilegiados, que se aprovisionan por CLI autorizada. Se registran altas/modificaciones en AuditEvent sin contraseñas o tokens.

## Segundo factor y límites

React, el portal Django y el acceso administrativo comparten la validación TOTP. Una cuenta enrolada introduce la contraseña y un código de seis dígitos. El servidor valida el código bajo un bloqueo de la fila y actualiza el último contador consumido. Los códigos de alta y de acceso se consumen una sola vez. La API responde con mfa_required cuando corresponde el desafío y con mfa_setup_required cuando un rol obligatorio carece de dispositivo. El secreto se cifra con AES-GCM.

Para enrolar una cuenta, siga la guía de instalación. El cliente offline usa una credencial de dispositivo independiente. Los límites de ingesta se aplican por cuenta autenticada y endpoint. El perfil de desarrollo emplea caché local y el de producción requiere Redis compartido con TLS. La terminación TLS pública, WAF y las políticas de identidad de AWS se describen en el diseño de despliegue.

Las tablas OutstandingToken y AccessSession requieren acceso restringido, retención y limpieza de tokens expirados mediante flushexpiredtokens.
