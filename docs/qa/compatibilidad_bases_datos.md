# Matriz de compatibilidad de bases de datos — fase 7

## Alcance

El flujo GitHub Actions `.github/workflows/database-compatibility.yml` ejecuta siete trabajos independientes: cuatro motores SQL, dos sistemas operativos para las pruebas unitarias y un trabajo de React. Usa Python 3.12 y Node.js 22 en runners hospedados por GitHub.

| Trabajo | Qué comprueba | Estado inicial |
|---|---|---|
| MySQL 8.0 | Conexión, aprovisionamiento, permisos, migraciones y regresión Django | Pendiente de CI |
| MySQL 8.4 | Mismas comprobaciones con MySQL 8.4 | Pendiente de CI |
| MariaDB 10.11 | Mismas comprobaciones con MariaDB 10.11 | Pendiente de CI |
| MariaDB 11.4 | Mismas comprobaciones con MariaDB 11.4 | Pendiente de CI |
| Ubuntu 24.04 | Regresiones de los módulos del instalador | Pendiente de CI |
| Windows Server 2025 | Regresiones del instalador, DPAPI real, bloqueo y comandos del .bat | Pendiente de CI |
| React / Node.js 22 | npm test y npm run build | Pendiente de CI |

Las etiquetas de las imágenes Docker siguen las respectivas series y la versión efectiva se imprime en la ejecución. El resultado de cada trabajo en Actions es la evidencia que determina si pasa o falla. No equivale a certificar Laragon, XAMPP, WampServer ni el arranque completo de la demo privada en Windows.

## Seguridad y aislamiento

El módulo scripts/database/compatibility_ci.py exige un runner hospedado por GitHub, una marca explícita de CI y ausencia de backend/.env. Usa solo 127.0.0.1:33306, nombres de base y usuario aleatorios y una contraseña de aplicación temporal. El usuario administrativo de prueba solo existe en el contenedor desechable; la aplicación no hereda sus credenciales. Se comprueba la repetición del aprovisionamiento, el rechazo de una contraseña incorrecta, la collation y que un esquema con nombre parecido no quede accesible. La cuenta dedicada aplica migraciones y ejecuta las pruebas Django. El contenedor y sus volúmenes se eliminan al terminar, incluso si falla una etapa.

No ejecute este módulo contra una instalación real. Para las bases externas del usuario continúan disponibles --detectar, --diagnosticar existente, --preparar y --migrar con sus confirmaciones habituales.

## Resultados locales de la fase 7

Se ejecutaron en Linux los archivos test_database_compatibility_ci.py, test_database_errors.py, test_database_diagnostic_log.py y test_windows_compatibility.py, con los hashes de los siete módulos y archivos de pruebas contrastados con GitHub.

- 49 aprobadas: 8 nuevas de aislamiento y 41 regresiones de diagnóstico.
- 3 omitidas: requieren Windows real.
- No se ejecutó Docker, un servidor SQL real ni la suite Django/React en este entorno.
- Los resultados de CI se deben consultar en Actions, sin presumir que el flujo pasó.

## Verificación

Para ejecutar las pruebas nuevas de aislamiento sin Docker ni una base de datos:

```powershell
python -m pytest tests/test_database_compatibility_ci.py tests/test_windows_compatibility.py -v
```

Las tres pruebas de Windows no se ejecutan en Linux. En Windows comprueban DPAPI, bloqueo y los comandos de ayuda y detección del lanzador; no inician una demo MySQL ni abren el navegador.

En GitHub, consulte la pestaña Actions y el flujo Compatibilidad MySQL MariaDB y Windows. El workflow se activa en pull requests y en pushes a la rama de fase 7; también permite ejecución manual cuando esté disponible en la rama por defecto. Ante un fallo, revise el trabajo y la etapa concretos, corrija la causa y vuelva a ejecutar. No utilice un resultado de otra versión como sustituto.

## Pruebas manuales pendientes para una instalación real

1. Iniciar el servidor desde Laragon/XAMPP/WampServer o el servicio correspondiente.
2. Ejecutar --detectar y --diagnosticar existente; confirmar motor y puerto.
3. En una base desechable dedicada, ejecutar el asistente de instalación y crear usuarios de prueba.
4. Verificar el inicio web, inicio de sesión, roles, pedidos, sensores, flota y cierre con Enter.
5. Reiniciar, comprobar que conserva los datos y probar restauración de perfiles sin sobrescribir una configuración sin respaldo.
6. Repetir con la demo privada MySQL 8.4 si está instalada.

Registrar versión exacta del servidor, sistema operativo, resultado y evidencia, sin incluir claves.
