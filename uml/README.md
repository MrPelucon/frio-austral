# UML de Frío-Austral Track

`despliegue.puml` contiene el diagrama UML de despliegue. Puede renderizarse con PlantUML o mediante una extensión compatible.

Incluye los nodos obligatorios: dispositivo móvil, App móvil, SQLite, BLE, API Gateway, API y servicios Cloud, PostgreSQL de referencia, Dashboard, SMTP y pasarela bancaria. Los enlaces indican HTTPS/REST, TLS, BLE, PostgreSQL/TLS, SMTP/TLS y WSS opcional.

Esta representación distingue componentes implementados localmente de componentes propuestos. El servidor actual usa Django y SQLite; PostgreSQL, API Gateway, WSS y Webpay no están desplegados ni acreditados por estas pruebas.

## Notación y asignación de roles

- Arquitecto Cloud: decide el modelo híbrido SaaS/PaaS/IaaS, la topología distribuida y el plan de resiliencia.
- Backend Developer: implementa API REST, persistencia ORM, ingesta e idempotencia.
- Desarrollador Mobile: integra BLE, cola SQLite y sincronización de prioridad.
- Analista QA: ejecuta pruebas unitarias, integración, seguridad y regresión.
- Especialista en Ciberseguridad: verifica OWASP A01/A02/A03, secretos y cifrado.
- Gerente de Operaciones: valida alertas, rutas y criterios térmicos.

Ante conectividad deficiente se aplica Scrumban: WIP limitado, el incremento offline tiene prioridad sobre integración bancaria, y las desviaciones se gestionan con una revisión técnica diaria sin retirar seguridad o trazabilidad.

La topología propuesta representa balanceador/API Gateway, replicas de ingesta, bus con dead-letter queue, servicios autoscalados, PostgreSQL HA y Object Storage para certificados. Esta representación soporta el diseño distribuido y de recuperación, pero no acredita infraestructura Cloud ejecutada.
