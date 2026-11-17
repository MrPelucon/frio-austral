# UML de Frío-Austral Track

`despliegue.puml` contiene el diagrama UML de despliegue. Puede renderizarse con PlantUML o mediante una extensión compatible.

Incluye los nodos obligatorios: dispositivo móvil, App móvil, SQLite, BLE, API Gateway, API y servicios Cloud, PostgreSQL de referencia, Dashboard, SMTP y pasarela bancaria. Los enlaces indican HTTPS/REST, TLS, BLE, PostgreSQL/TLS, SMTP/TLS y WSS opcional.

Esta representación distingue componentes implementados localmente de componentes propuestos. El servidor actual usa Django y SQLite; PostgreSQL, API Gateway, WSS y Webpay no están desplegados ni acreditados por estas pruebas.
