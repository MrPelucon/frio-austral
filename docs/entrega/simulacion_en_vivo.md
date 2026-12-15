# Simulación autónoma de flota
La demo genera lecturas persistidas en MySQL/MariaDB con origen SIMULADA. No es IoT físico. Se usa el servicio register_reading y el motor térmico existente; no se alteran alertas/incidencias manualmente. Cada camión demo posee un perfil independiente y cada sensor una variación reproducible.

Desde PowerShell, en la carpeta del proyecto, ejecute `.\INICIAR.bat --simular`. Inicie MySQL/MariaDB antes de ejecutar el lanzador. La consola mantiene Django, React y el simulador activos; no detiene el servidor SQL. Presione Enter para cerrar. El registro de simulación está en `%LOCALAPPDATA%\FrioAustralTrack\demo-v2\servicios.log`.

Para simular únicamente un camión con la aplicación detenida, ejecute `.\INICIAR.bat --django simulate_live --demo --interval 15 --truck CAM-08 --cycles 2`. Repita `--truck` para añadir vehículos. Use `--interval 300` para la cadencia de cinco minutos. La opción `--move` genera cambios de posición ficticios en los camiones en ruta. El modo integrado `--simular` activa el movimiento y usa un intervalo de 15 segundos.

- Se seleccionan códigos y patentes de seed_demo (CAM-01 a CAM-35) o simulate_thermal --new-demo (SIM-XXXXXXXX), sensores S-DEMO/SIM activos con asignación vigente. Se omiten sensores con registros físicos y no se crean nuevas rutas ni asignaciones. No usar datos reales incluso si tienen esos códigos.
## Comportamiento
CAM-01 normal; CAM-05 desviación; CAM-08 calor crítico; CAM-11 riesgo de ruptura; CAM-07 desconexión. Los perfiles se repiten en ciclos de 40 minutos, con desfase individual y recuperación normal. El calor se mantiene hasta 20 min por ciclo, la pérdida de señal hasta 12 min. La fase se reinicia al iniciar el proceso; las mediciones ya guardadas no cambian. Se conservan los umbrales estrictos >15 minutos y falta de lecturas >10 minutos. Una desconexión no genera una muestra falsa. La recuperación no resuelve automáticamente una incidencia administrativa.
## Consola
Cada línea muestra hora, fase, camión, sensor, temperatura y confirmación de persistencia; los omitidos y errores se explicitan. ESTADO registra la evaluación térmica del motor y el número de alertas térmicas activas persistidas (la disponibilidad se consulta aparte). GPS_DEMO indica posición simulada; CICLO resume vehículos, lecturas, desconectados, omitidos y errores. Los mensajes de fase indican comportamiento simulado, no alertas confirmadas.
## Web
Dashboard consulta cada 10 s; monitor cada 5 s, con última lectura, estado de cada sensor asignado y origen. Históricos, alertas e incidencias consultan cada 10 s mediante REST y respetan RBAC. No es WebSocket, el retraso depende de las consultas y la duración del ciclo. Si se detiene el proceso, tras el umbral de caducidad aparecerán vehículos sin monitoreo. 
## Validación
La opción `--verificar` incluye las pruebas del simulador. La cadencia de 15 segundos genera veinte veces más datos que el intervalo de cinco minutos.

La verificación final incluye las suites del simulador en [resultados QA](../qa/resultados.md).

La desconexión se muestra exclusivamente como falta de monitoreo (tarjeta, listado y estado informativo); no genera alerta térmica, correo ni sonido por sí sola. Una alerta térmica previa permanece hasta recuperación comprobada.
