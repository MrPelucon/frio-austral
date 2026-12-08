# Actividad 4 — Ética y matriz Ley 21.459
Fuente normativa: Biblioteca del Congreso Nacional de Chile, Ley 21.459, publicada el 20-06-2022, texto consultado el 08-12-2026: https://www.bcn.cl/leychile/navegar?i=1177743 . La pauta N°4 asocia acceso/interceptación/sabotaje a artículos 1/2/6; se conserva el tema pedido y se corrige la referencia: acceso art. 2, interceptación art. 3 y ataque a integridad del sistema art. 1. Art. 6 es receptación. Esto es análisis académico, no dictamen jurídico.

Alterar una lectura puede ocultar ruptura de frío, permitir consumo inseguro, inducir decisiones de despacho equivocadas y generar perjuicio a clientes y trabajadores. No deben suprimirse alertas ni inventarse certificados. Aplicar mínimo privilegio, trazabilidad, revisión de incidentes, comunicación responsable de errores, minimización de GPS y acceso solo autorizado; probar únicamente entornos permitidos. Un certificado debe distinguir antecedentes de conformidad sanitaria real.

| Artículo oficial | Riesgo en Frío-Austral | Evidencia implementada | Pendiente / control objetivo |
|---|---|---|---|
| 1 ataque a integridad del sistema | interrupción de ingesta y alertas | límites de cuerpo, throttles login/refresh, cola SQLite, timeout SMTP | WAF/rate limiting distribuido, HA, protección DDoS y pruebas de carga |
| 2 acceso ilícito | acceso de tercero a ruta o administración | JWT 5 min, refresh HttpOnly rotado, CSRF, RBAC, sesión revocable | MFA/IdP, auditoría de acceso productiva; pruebas Django |
| 3 interceptación ilícita | captura telemetría/credenciales | cliente valida TLS 1.3 y hostname; AES-GCM GPS; redirecciones bloqueadas | TLS servidor/DB verificado, BLE autenticado y cifrado extremo a extremo de sensores reales |
| 4 ataque a integridad de datos | modificación/supresión de históricos | ORM, modelos append-only, FK PROTECT, UUID, validación ACK y restricciones | cuentas DB separadas, auditoría append-only externa, reconciliación tardía |
| 5 falsificación informática | PDF o registros manipulados | SHA-256 de serie en certificado demo, registros protegidos | firma electrónica real sobre documento/snapshot, verificación independiente y gestión llaves |
| 6 receptación de datos | almacenamiento o transferencia de datos de origen ilícito | acceso restringido y validación de fuente/ruta | política de procedencia, retención, respuesta y revisión de proveedores |

No se afirma que estas medidas impidan todo delito ni acrediten cumplimiento legal. Hash no es firma digital; contraseña hasheada no equivale a SQLCipher. La API local HTTP se habilita exclusivamente para demostración. Control de acceso por permisos en servidor no reemplaza gestión de identidades, MFA y revisión operativa.
