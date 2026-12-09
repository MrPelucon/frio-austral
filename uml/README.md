Los archivos despliegue.png y despliegue_actual.png se renderizaron desde las fuentes PlantUML para la entrega.

# Modelos UML y ER — Fase 7

| Archivo | Alcance |
|---|---|
| despliegue.puml | Diseño objetivo distribuido: móvil BLE, SQLite, gateway, servicios, bus, BD PostgreSQL de referencia, Webpay, SMTP; no desplegado. |
| despliegue_actual.puml | Prototipo local React/Django/MySQL y CLI. |
| clases.puml | Clases del dominio y cardinalidades reales. |
| modelo_er.mmd | Relaciones de tablas de negocio y RBAC; no incluye todas las tablas auxiliares del framework. |
| secuencia_offline.puml | Captura, reintentos y ACK. |
| secuencia_jwt.puml | Login, refresh, permisos y revocación. |
| estados_incidencia.puml | Estados y transiciones. |

Los .puml son fuentes editables PlantUML; renderizar localmente con Java y PlantUML (por ejemplo `java -jar plantuml.jar -tsvg uml/*.puml`). El .mmd puede abrirse en un editor Mermaid. No enviar diagramas privados a servicios públicos sin autorización. Los modelos distinguen el despliegue actual de la propuesta académica; los diagramas son documentación, no infraestructura ejecutable. Ver docs/architecture/cloud.md para responsabilidades y resiliencia.
