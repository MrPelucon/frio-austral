# Informe técnico — Frío-Austral Track

**Asignatura:** TI3043 — [completar nombre oficial]
**Evaluación:** [completar número y sección]
**Institución:** [completar]
**Integrantes:** [completar nombres reales]
**Docente:** [completar]
**Fecha de revisión técnica:** 9 de diciembre de 2026
**Versión:** prototipo académico en rama de trabajo, sin despliegue productivo

> Completar los campos entre corchetes con información institucional confirmada. Este informe describe evidencia del repositorio y pruebas ejecutadas; no afirma una nota, certificación ni integración que no se haya verificado.

## Resumen ejecutivo

Frío-Austral Track es un prototipo para registrar y consultar la cadena de frío de una flota. La solución integra una API Django REST, frontend React, almacenamiento operacional MySQL como destino y un cliente de captura offline basado en SQLite. El motor térmico calcula estados a partir de lecturas persistidas; la sincronización offline conserva registros pendientes y solo los marca como sincronizados cuando recibe una confirmación correspondiente.

La revisión y ampliación cubrió las cinco actividades de TI3043: arquitectura Cloud, diseño UML y despliegue, prototipo seguro, ética y Ley 21.459, y aseguramiento de calidad. Se incorporaron MFA TOTP, rate limiting compartido mediante Redis en el perfil productivo, validaciones de arranque fail-closed y firma Ed25519 opcional para el manifiesto del certificado. Se concretó una arquitectura AWS de referencia y un protocolo de controles físicos para BLE, calibración, custodia de sensores y teléfonos.

La ejecución local de `VERIFICAR.bat`, contra una base SQLite temporal con datos ficticios, terminó con código 0: 136 pruebas Django, 73 pruebas pytest, 34 pruebas frontend y compilación Vite exitosa. Esta evidencia no sustituye pruebas con MySQL 8.4, navegador real, sensores BLE físicos, infraestructura Cloud o proveedores externos. La arquitectura distribuida, el WAF, la alta disponibilidad y la firma electrónica legal permanecen como propuestas o requisitos de despliegue, no capacidades acreditadas en producción.

## 1. Objetivo, alcance y método

El objetivo es documentar el diseño, los controles implementados y su evidencia para facilitar la evaluación académica. El alcance se limita al código, los documentos y las pruebas locales del repositorio en la fecha indicada. Se emplearon fixtures/datos ficticios y una base temporal aislada. No se usaron credenciales, MySQL del usuario, servicios productivos ni dispositivos físicos.

La revisión examinó la estructura de backend, frontend, cliente offline, reglas térmicas, autenticación, permisos, certificados, scripts Windows, UML y documentación de entrega. Después se ejecutó el script de verificación del proyecto con variables de entorno de proceso que fuerzan `DB_ENGINE=sqlite`, `DJANGO_DEBUG=1` y una ruta SQLite dentro de `%TEMP%`. La clave Django y la clave de cifrado se generaron solo para esa ejecución. No se ejecutó `SETUP.bat`.

Los términos **implementado**, **parcial** y **no verificado** se refieren a evidencia técnica inspeccionable, no a una calificación oficial ni a una certificación. Los servicios descritos como objetivo Cloud no se presentan como desplegados.

## 2. Actividad 1 — Arquitectura de solución Cloud

### Situación actual

El repositorio contiene un monolito modular Django con API REST, frontend React/Vite independiente y CLI Python para operación offline. El destino operacional configurado por defecto es MySQL; SQLite solo se habilita expresamente en modo desarrollo. Se conservan interfaces heredadas y un generador de certificados PDF demostrativos.

### Arquitectura objetivo

La propuesta Cloud documentada selecciona AWS como proveedor de referencia, usando PaaS administrado para API, base de datos, mensajería, almacenamiento y frontend, complementado con SaaS para correo e identidad. El diseño distribuido contempla API Gateway/WAF, ECS Fargate en dos zonas, RDS PostgreSQL Multi-AZ, colas SQS con DLQ, Redis TLS, S3 cifrado, SES, KMS/Secrets Manager y observabilidad. La aplicación móvil opera como gateway BLE y conserva temporalmente lecturas offline cifradas. Esta arquitectura es un diseño objetivo; no se desplegaron recursos AWS ni se afirma una cotización.

### Dimensionamiento inicial

Con 35 vehículos y una muestra cada cinco minutos, el cálculo de referencia es 0,117 lecturas/s promedio, 420/h, 10.080/día y 3.679.200/año para un sensor por vehículo. Una interrupción de ocho horas acumularía 3.360 lecturas y su recuperación en un minuto requeriría aproximadamente 56 lecturas/s, aparte de carga normal. Son estimaciones aritméticas para orientar una prueba de carga, no mediciones ni una cotización.

La documentación propone objetivos SLO de disponibilidad mensual 99,9%, ACK p95 menor a 2 s bajo 60 lecturas/s, alerta p95 menor a 30 s, RPO de hasta 5 min y RTO de hasta 60 min. Ninguno está medido ni garantizado. Sin proveedor, región, retención y precios contratados, no se inventa un costo mensual: la comparación debe incluir cómputo, base HA, bus, almacenamiento, respaldos, egreso, correo, soporte y operación humana.

**Estado:** propuesta AWS detallada y documentada; despliegue, costo real, carga, SLO y recuperación no verificados. El destino RDS PostgreSQL requiere adaptar y probar el backend, que actualmente soporta MySQL para la evaluación TI2041.

## 3. Actividad 2 — UML y despliegue

El proyecto mantiene diagramas PlantUML para topología actual y propuesta (`uml/despliegue_actual.puml`, `uml/despliegue.puml`), además de diagramas de clases, datos y secuencias descritos en el índice UML. La topología actual representa el backend/API, MySQL, aplicación web y cliente offline/SQLite. La propuesta distingue telemetría y notificaciones desacopladas, bus de eventos, persistencia, consumidores y almacenamiento de certificados.

Los roles técnicos y la organización Scrumban están descritos como propuesta: arquitectura Cloud, backend, frontend/móvil, QA, seguridad y operaciones; trabajo por backlog priorizado, límites WIP, revisión de bloqueos y definición de terminado con revisión, pruebas y documentación. No se asignan nombres ni contribuciones sin confirmación individual. El registro `docs/entrega/contribuciones.md` permanece como plantilla para que el equipo consigne trabajo real.

**Estado:** artefactos UML y roles documentados; renderizado y revisión docente de los diagramas, asignación de personas y evidencia de ceremonias no verificados.

## 4. Actividad 3 — Prototipo seguro

### Captura offline y sincronización

El cliente offline usa SQLite y almacenamiento local cifrado para los datos protegidos descritos por el proyecto. El flujo mantiene capturas pendientes cuando el servicio no está disponible y valida la respuesta antes de confirmar sincronización: el ACK debe corresponder al UUID enviado. La suite contiene pruebas de aceptación/regresión para ACK incorrecto, conservación de pendientes y sincronización; la ejecución completa local pasó. No se ha conectado un sensor BLE físico ni verificado cifrado extremo a extremo desde un dispositivo real.

### Reglas térmicas

El rango normal es inclusivo de -22 °C a -18 °C. Temperaturas sobre -15 °C durante **más** de 900 segundos elevan a estado crítico; temperaturas sobre -12 °C durante más de 900 segundos representan riesgo de pérdida. La evaluación distingue duración estrictamente mayor de 15 minutos. La continuidad se interrumpe cuando la brecha supera 10 minutos. Las muestras tardías, sensores faltantes y recuperación deben mantenerse visibles y no convertir ausencia de datos en estado normal. Los estados de prototipo no constituyen una certificación sanitaria ni confirman pérdida física de carga.

### Identidad, autorización y controles añadidos

- La API usa JWT y permisos de negocio comprobados en servidor; el portal conserva sesión/CSRF y el dispositivo usa token opaco.
- MFA TOTP verifica códigos de seis dígitos en una ventana de ±1 período de 30 segundos y rechaza reutilización del contador. Con `DJANGO_DEBUG=0` se exige MFA para roles sensibles y clave AES-GCM independiente; no hay códigos de recuperación y el portal legado no comparte el flujo TOTP.
- Los endpoints de dispositivo limitan el ritmo a 120 lecturas/minuto y 30 alertas/minuto por usuario y operación, con respuesta 429. Debug usa caché local; producción exige Redis TLS compartido y el incremento es atómico. El backend también rechaza producción sin CA TLS de MySQL, orígenes HTTPS explícitos y SMTP autenticado.
- El manifiesto de lecturas del certificado se canoniza, se resume con SHA-256 y puede firmarse/verificarse con Ed25519 si se configura una clave privada protegida fuera del repositorio. La firma de manifiesto no es PAdES ni firma electrónica avanzada.
- El documento `docs/architecture/controles_fisicos_productivos.md` especifica enrolamiento BLE autenticado, inventario/serial, sellos, calibración, control de firmware, MDM, revocación y pruebas de cadena de custodia. AES-GCM aplicado a campos definidos no cifra toda la base.

**Estado:** se implementaron guardas de configuración de producción en el backend. El WAF, red privada, IAM, MDM, sensores BLE físicos, calibración, almacenamiento Cloud, copias, SLO y recuperación requieren provisión y validación externa; no se afirman desplegados.

## 5. Actividad 4 — Ética y Ley 21.459

La matriz de `docs/architecture/cumplimiento_legal.md` relaciona riesgos de acceso indebido, interceptación, alteración, falsificación y receptación con artículos de la Ley 21.459. La documentación aclara la numeración: art. 1 ataque a la integridad del sistema, art. 2 acceso ilícito, art. 3 interceptación ilícita y art. 6 receptación de datos. El análisis es académico, no asesoría legal.

Los riesgos éticos principales son ocultar una ruptura de frío, crear lecturas o certificados engañosos, exponer ubicaciones de conductores y permitir decisiones de despacho inseguras. Los controles propuestos incluyen mínimo privilegio, trazabilidad, minimización de GPS, revisión de incidencias, divulgación responsable y pruebas únicamente autorizadas. Un reporte debe distinguir evidencia técnica de cumplimiento sanitario real.

El manejo de certificados limita afirmaciones: la clave privada debe custodiarse externamente, la verificación requiere clave pública confiable y la firma no acredita conformidad sanitaria. También deben evaluarse retención, procedencia de datos, notificación de incidentes y contratos con proveedores antes de operar.

**Estado:** análisis de riesgos y referencias documentados; revisión jurídica, evaluación de impacto, pruebas de intrusión autorizadas y operación legal no verificadas.

## 6. Actividad 5 — QA y evidencia ejecutada

### Resultado de `VERIFICAR.bat`

Entorno: Windows, Python local, Node.js 24.18.0, npm 12.0.1. Se instaló Vite desde las dependencias ya declaradas en `frontend/package.json`; no se modificó el manifiesto y se generó `frontend/package-lock.json`. Django se configuró para SQLite temporal, datos ficticios y secretos efímeros. Resultado final: **código de salida 0**.

| Componente | Evidencia |
|---|---|
| Django system check | Sin problemas |
| Migraciones | `makemigrations --check --dry-run`: no hay cambios pendientes |
| Suite Django | 136 pruebas aprobadas en 153,739 s |
| Pytest offline/compartido | 73 aprobadas en 1,18 s |
| Frontend | 34 aprobadas, 0 fallidas |
| Compilación frontend | Vite 8.3.8, 100 módulos transformados; build exitoso |
| Scripts JS heredados | Ambos pasan `node --check` |

El informe exacto de QA se mantiene en `docs/qa/resultados.md`. El archivo de base de datos de prueba y variables temporales se eliminaron al finalizar.

### Revalidación de endurecimiento productivo

Después de añadir las guardas `DJANGO_DEBUG=0`, se ejecutaron `python -m compileall -q backend\core`, `python manage.py check` con SQLite en memoria y `python manage.py test accounts.tests tracker.test_rate_limit --verbosity 1`: 25 pruebas aprobadas. También se cargó `django.setup()` con valores productivos ficticios y se confirmó que un Redis TLS sin credenciales se rechaza al iniciar. Estas pruebas no conectaron a MySQL, Redis o AWS; solo verifican carga de configuración y fallo cerrado. `git diff --check` no detectó errores de formato.

### Pruebas que faltan para una aceptación integral

1. Repetir Django y migraciones con MySQL 8.4 en una instancia de pruebas aislada, verificando índices, restricciones, locking y exportación DDL; la configuración de MySQL en `SETUP.bat` no reemplaza esta evidencia de suite.
2. Ejecutar recorrido funcional en navegador con roles reales de prueba, verificar cookies, CSRF, MFA y accesibilidad; el build no prueba interacción visual.
3. Medir carga, concurrencia, límites distribuidos y latencias; comprobar backups restaurables y recuperación.
4. Probar captura/sincronización con sensores BLE y conectividad real; no sustituir por el simulador.
5. Validar SMTP, Webpay, proveedor de identidad, TLS del despliegue, WAF y observabilidad solo en ambientes autorizados.
6. Ejecutar el checklist de instalación física BLE, calibración, sellos y custodia con hardware aprobado; no simular su aprobación en el informe.

No se ejecutaron `SETUP.bat`, provisión MySQL, pruebas destructivas, despliegue ni acciones en GitHub. El ZIP de entrega no debe incluir `.env`, claves privadas, bases locales, `.venv` o `node_modules`.

## 7. Conclusiones y pendientes de entrega

La implementación contiene evidencia automatizada para el backend, cliente offline y frontend, y la ejecución integrada local concluyó sin fallos. Las mejoras de MFA, rate limiting y firma de manifiesto responden a riesgos concretos, pero requieren decisiones de configuración, custodia y servicios distribuidos para considerarse controles operativos.

Para cerrar una entrega evaluable, el equipo debe completar institución, integrantes, docente, número de evaluación y registro veraz de contribuciones; verificar la pauta oficial y confirmar la variante/escenario asignado; ejecutar MySQL 8.4 en una base de pruebas; añadir capturas propias solo si se solicitan; y obtener revisión del docente. Este informe no asigna puntos: la rúbrica oficial y el contexto de aceptación presencial no están contenidos en esta evidencia ejecutada.

## Referencias del proyecto

- `docs/architecture/cloud.md`: arquitectura objetivo, dimensión y SLO propuestos.
- `docs/architecture/controles_fisicos_productivos.md`: checklist de sensores, BLE, calibración y perfil productivo.
- `uml/README.md`, `uml/despliegue.puml`, `uml/despliegue_actual.puml`: diagramas y topologías.
- `docs/architecture/autenticacion.md`: JWT, RBAC y MFA.
- `docs/architecture/cumplimiento_legal.md`: matriz ética/legal y límites de las afirmaciones.
- `docs/qa/plan_pruebas.md`, `docs/qa/hallazgos.md`, `docs/qa/resultados.md`: casos, cambios, riesgos y resultados.
- Ley 21.459, Biblioteca del Congreso Nacional de Chile: https://www.bcn.cl/leychile/navegar?i=1177743
