# Actividad 4 — Ética y matriz Ley 21.459
Fuente normativa: Biblioteca del Congreso Nacional de Chile, Ley 21.459, publicada el 20-06-2022, texto consultado el 08-12-2026: https://www.bcn.cl/leychile/navegar?i=1177743 . La pauta N°4 asocia acceso/interceptación/sabotaje a artículos 1/2/6; se conserva el tema pedido y se corrige la referencia: acceso art. 2, interceptación art. 3 y ataque a integridad del sistema art. 1. Art. 6 es receptación. Esto es análisis académico, no dictamen jurídico.

Alterar una lectura puede ocultar ruptura de frío, permitir consumo inseguro, inducir decisiones de despacho equivocadas y generar perjuicio a clientes y trabajadores. No deben suprimirse alertas ni inventarse certificados. Aplicar mínimo privilegio, trazabilidad, revisión de incidentes, comunicación responsable de errores, minimización de GPS y acceso solo autorizado; probar únicamente entornos permitidos. Un certificado debe distinguir antecedentes de conformidad sanitaria real.

| Artículo oficial | Riesgo en Frío-Austral | Evidencia implementada | Pendiente / control objetivo |
|---|---|---|---|
| 1 ataque a integridad del sistema | interrupción de ingesta y alertas | 120 solicitudes/min de lecturas y 30/min de alertas por cuenta y endpoint. HTTP 429 y Retry-After de 60 s. SQLite conserva las cuatro lecturas pendientes hasta su ACK | AWS WAF, Redis compartido con TLS, alta disponibilidad y pruebas de carga |
| 2 acceso ilícito | acceso de tercero a ruta o administración | JWT de 5 min, renovación en cookie HttpOnly, CSRF y permisos por ruta. React y Django comprueban TOTP y rechazan su reutilización. El secreto de enrolamiento se almacena cifrado | Identidad federada y auditoría central en producción |
| 3 interceptación ilícita | captura telemetría/credenciales | enlace cliente–Django verificado en TLS 1.3 de laboratorio; AES-GCM GPS; redirecciones bloqueadas | TLS público y de base de datos, BLE autenticado y cifrado extremo a extremo de sensores reales |
| 4 ataque a integridad de datos | modificación/supresión de históricos | ORM, modelos append-only, FK PROTECT, UUID, validación ACK y restricciones | cuentas DB separadas, auditoría append-only externa, reconciliación tardía |
| 5 falsificación informática | PDF o registros manipulados | Manifiesto con SHA-256 y firma Ed25519. Firma PDF embebida sobre la revisión íntegra, incluidos gráficos, metadatos e historial. El verificador exige la clave de confianza y detecta cambios posteriores | Custodia y rotación de claves, identidad certificada del emisor y sellado temporal para un piloto |
| 6 receptación de datos | almacenamiento o transferencia de datos de origen ilícito | acceso restringido y validación de fuente/ruta | política de procedencia, retención, respuesta y revisión de proveedores |

La prueba de campo utilizó TLS 1.3 en el enlace de dispositivo. La sesión web de laboratorio utilizó HTTP en loopback. El certificado de firma del proyecto es autofirmado y su clave pública se comprueba contra la huella del emisor.

[Pruebas de las cuotas, del segundo factor y del certificado](../qa/resultados.md)
