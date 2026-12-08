# Simulación autónoma de flota
La demo genera lecturas reales en MySQL con origen SIMULADA. No es IoT físico. Se usa el servicio register_reading y el motor térmico existente; no se alteran alertas/incidencias manualmente. Cada camión demo posee un perfil independiente y cada sensor una variación reproducible.
- INICIAR.bat --simular: abre Django, React y una tercera consola de simulación.
- SIMULAR.bat: iniciar el worker aparte si Django/React ya están abiertos.
- python manage.py simulate_live --demo --interval 15 --truck CAM-08: seleccionar un camión (repetir --truck para varios).
- python manage.py simulate_live --demo --interval 300: cadencia ordinaria de 5 minutos.
- --cycles N limita la ejecución a N ciclos; por defecto continuo. --move permite cambios locales de posición ficticia solo en camiones en ruta, sin cambiar destino, sede o entregas. Los BAT demo usan --move.
- Ctrl+C para detener. El proceso no inicia MySQL, necesita una instalación existente y correo de consola. Bloqueo MySQL evita dos instancias simultáneas; no se permite producción ni correo real.
- Se seleccionan códigos y patentes de seed_demo (CAM-01 a CAM-35) o simulate_thermal --new-demo (SIM-XXXXXXXX), sensores S-DEMO/SIM activos con asignación vigente. Se omiten sensores con registros físicos y no se crean nuevas rutas ni asignaciones. No usar datos reales incluso si tienen esos códigos.
## Comportamiento
CAM-01 normal; CAM-05 desviación; CAM-08 calor crítico; CAM-11 riesgo de ruptura; CAM-07 desconexión. Los perfiles se repiten en ciclos de 40 minutos, con desfase individual y recuperación normal. El calor se mantiene hasta 20 min por ciclo, la pérdida de señal hasta 12 min. La fase se reinicia al iniciar el proceso; las mediciones ya guardadas no cambian. Se conservan los umbrales estrictos >15 minutos y falta de lecturas >10 minutos. Una desconexión no genera una muestra falsa. La recuperación no resuelve automáticamente una incidencia administrativa.
## Consola
Cada línea muestra hora, fase, camión, sensor, temperatura y confirmación de persistencia; los omitidos y errores se explicitan. ESTADO registra la evaluación térmica del motor y el número de alertas térmicas activas persistidas (la disponibilidad se consulta aparte). GPS_DEMO indica posición simulada; CICLO resume vehículos, lecturas, desconectados, omitidos y errores. Los mensajes de fase indican comportamiento simulado, no alertas confirmadas.
## Web
Dashboard consulta cada 10 s; monitor cada 5 s, con última lectura, estado de cada sensor asignado y origen. Históricos, alertas e incidencias consultan cada 10 s mediante REST y respetan RBAC. No es WebSocket, el retraso depende de las consultas y la duración del ciclo. Si se detiene el proceso, tras el umbral de caducidad aparecerán vehículos sin monitoreo. 
## Validación
Ejecutar python -m pytest -q tests/test_live_simulation.py y python manage.py test monitoring.test_live_simulation --verbosity 2. Con MySQL activo ejecutar SIMULAR.bat --cycles 2, comprobar consola, monitor y registros. La cadencia de 15 s es demo acelerada de muestreo (no del reloj), genera 20 veces más datos que cada 5 min; limitar sesiones largas. No se ha realizado prueba de carga ni de Windows/MySQL en este entorno.

Resultado de laboratorio: 11/11 pruebas pytest aprobadas en 0.05 s. Blobs Git verificados: friotrack/live_simulation.py d769455ce9cd9601c3584638773ca683b36bee36, friotrack/thermal_rules.py 39585e7cd144d07698be63b3ee71c0cbafda3e9c, tests/test_live_simulation.py 315a935cab43893312bf3a65418b7c262854349a. Tres pruebas Django del worker y una del snapshot del monitor pendientes de ejecución; tampoco se probó Vite ni el BAT en Windows. El comando demo no depende de la sesión del navegador y solo debe ejecutarlo el operador local autorizado.

La desconexión se muestra exclusivamente como falta de monitoreo (tarjeta, listado y estado informativo); no genera alerta térmica, correo ni sonido por sí sola. Una alerta térmica previa permanece hasta recuperación comprobada.
