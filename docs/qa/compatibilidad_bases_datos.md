# Pruebas, compatibilidad y criterios de aceptación

[Índice general](../../README.md) · [Diagnóstico](../entrega/solucion_problemas.md)

## Alcance de CI

El flujo .github/workflows/database-compatibility.yml ejecuta siete trabajos: cuatro motores SQL reales en contenedores desechables, dos sistemas operativos para unitarias y un trabajo de React. Utiliza Python 3.12 y Node.js 22.

| Trabajo | Comprobaciones |
|---|---|
| MySQL 8.0 | Detección, aprovisionamiento, permisos, demo, migraciones y regresiones Django |
| MySQL 8.4 | Mismas comprobaciones |
| MariaDB 10.11 | Mismas comprobaciones |
| MariaDB 11.4 | Mismas comprobaciones |
| Ubuntu 24.04 | Unitarias del instalador |
| Windows Server 2025 | Unitarias, DPAPI real, bloqueo y ayuda/detección del .bat |
| React / Chromium | npm test, compilación y recorrido de modales con API simulada |

El módulo compatibility_ci.py exige un runner hospedado de GitHub y ausencia de backend/.env. Usa credenciales temporales y 127.0.0.1:33306; el contenedor se elimina al finalizar. No ejecute la integración SQL contra una instalación de trabajo. Una prueba del motor no certifica cada combinación de panel, sistema operativo o puerto.

## Estado verificado

Ejecución [49437080805](https://github.com/MrPelucon/frio-austral/actions/runs/49437080805), commit 53857bf14f4c966cbc46fb53a6b821014218f392, consultada el 15 de diciembre de 2026:

| Trabajo | Resultado |
|---|---|
| MySQL 8.0 | Falló en aprovisionamiento, permisos, migraciones y regresiones Django |
| MySQL 8.4 | Falló en la misma etapa |
| MariaDB 10.11 | Falló en la misma etapa |
| MariaDB 11.4 | Falló en la misma etapa |
| Ubuntu | Aprobado |
| Windows | Aprobado |
| React | Falló en el recorrido de modales con API simulada |

Dos de siete trabajos aprobados. La etapa SQL agrupa varias verificaciones; el resultado no permite por sí solo identificar qué aserción falló. El recorrido de modales utiliza respuestas simuladas, no datos reales. Los resultados anteriores de otras revisiones se conservan como evidencia histórica, no como certificación de esta versión. Consulte los logs de Actions antes de liberar. No se ejecutaron nuevamente las suites durante la revisión documental.

## Ejecutar verificaciones locales

Con el sistema detenido, servidor compatible activo y perfil de demo válido:

~~~powershell
.\INICIAR.bat --verificar
.\INICIAR.bat --django check
.\INICIAR.bat --django test accounts -v 2
~~~

El verificador usa la demo, comprueba que no exista su esquema temporal de pruebas y ejecuta las suites Django y pytest, comprobaciones JavaScript, pruebas de Node y compilación. Si existe la carpeta informe, también intenta verificar firmas de evidencia. Revise los resultados individuales; una ejecución que falla al arrancar no prueba las funcionalidades.

Para desarrollo con entorno virtual preparado:

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q tests
cd frontend
npm test
npm run build
~~~

El entorno .venv debe haberse creado manualmente y contener las dependencias. Las pruebas nativas Windows se omiten fuera de Windows.

## Lista de aceptación

- [ ] Los cuatro trabajos SQL finalizan correctamente.
- [ ] Unitarias de Ubuntu y Windows aprobadas.
- [ ] React compila y el recorrido de modales termina correctamente.
- [ ] Instalación desde cero en una base desechable; inicio y cierre web.
- [ ] La demo crea tres accesos, conserva datos y no altera la base de trabajo.
- [ ] Los usuarios acceden solo a operaciones autorizadas.
- [ ] Se registran camiones, sensores, asignaciones, rutas, pedidos y lecturas.
- [ ] Volver y Escape cierran modales sin escribir; errores y guardado son visibles.
- [ ] Los estados térmicos, alertas, recuperación e incidencias siguen las reglas.
- [ ] Reinicio conserva los datos; perfiles restaurables con respaldo.
- [ ] Captura offline, sincronización y confirmación del servidor.
- [ ] Verificación en una pantalla pequeña y en el entorno SQL de entrega.

Registre motor y versión exacta, sistema operativo, commit, evidencia y resultado sin secretos. No utilice una base real para pruebas destructivas. Consulte también [recorrido funcional](../entrega/aceptacion.md) y [trazabilidad](../entrega/trazabilidad.md).
