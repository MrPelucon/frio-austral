# Fase 8 — Instalación en un equipo externo (Windows)

## Requisitos previos
- CPython estándar x64 3.10–3.14 (3.12 recomendado). El mysqlclient fijado dispone de wheels win_amd64; el instalador evita compilarlo desde código fuente.
- Node.js 22.12+ o 24 LTS, npm accesible desde PATH.
- MySQL Server 8.4 instalado y servicio iniciado. Workbench es opcional; no sustituye MySQL Server.
- Acceso a Internet para pip y npm. La instalación no descarga ni instala MySQL, Python o Node.
- Carpeta de proyecto escribible. No copiar .venv, node_modules, .env de otro equipo, datos locales ni credenciales. No requiere permisos de administrador Windows salvo para instalar los requisitos.

## Primera instalación
Desde la raíz: ` .\SETUP.bat ` (también se puede hacer doble clic).
1. Comprueba Python y Node/npm; crea .venv si falta; instala requirements.
2. Si falta backend/.env, solicita nombre BD (frio_austral), usuario (frio_app), puerto (3306), contraseña de aplicación (mínimo 12; Enter genera una aleatoria). Genera SECRET_KEY. Si existe, no lo sobrescribe. La cuenta MySQL no es la cuenta de acceso a React.
3. Prueba conexión MySQL. Si falla, ofrece crear la BD y cuenta usuario@localhost y conceder permisos solo sobre esa BD. Confirmar únicamente para una instalación local autorizada. Solicita usuario administrativo (root por defecto) y contraseña de MySQL sin eco; no guarda esa contraseña. Si la cuenta de aplicación ya existe y la autenticación falla con 1045, ofrece restablecer únicamente su contraseña con la clave actual de .env, previa confirmación expresa de que es una cuenta dedicada. También puede rechazar el cambio y corregir .env manualmente. No cambia la cuenta root ni desbloquea cuentas. Puede quedar la BD/cuenta creada si falla una etapa posterior: las operaciones administrativas MySQL no son transaccionales. El instalador es reejecutable.
4. Se ofrece conceder permisos sobre test_frio_austral.* (o test_<DB_NAME>) para las pruebas; la BD de pruebas la crea y destruye Django. En una base ya accesible, la opción de pruebas solo concede permisos sobre el esquema test_. Si se omitió, ejecutar SETUP de nuevo y escoger esa opción. No conceder permisos globales.
5. Crea frontend/.env si falta. Valida VITE_API_BASE_URL local, incluyendo overrides de desarrollo/producción y entorno. Conserva configuración existente.
6. npm ci (lockfile existente) o npm install, incluyendo dependencias dev y opcionales, y npm run build, antes de aplicar migraciones.
7. Django check, migrate, bootstrap_local. En BD vacía permite crear usuario administrador normal con permisos RBAC. Introducir contraseña de al menos 10 caracteres, validada por Django, dos veces. Opcionalmente generar 35 camiones, rutas, sensores, lecturas simuladas y cuentas gerencia/hernan con contraseña demo fija y pública DemoSegura123!. La contraseña del administrador debe ser distinta. Al terminar se genera credenciales demo.txt en la raíz, excluido de Git.
8. Si falla, el instalador identifica la etapa. Corrija el primer error y reejecute; no se regeneran cuentas o datos de una BD ya inicializada.

### Respuestas recomendadas para una demo docente nueva
BD / usuario / puerto: Enter (frio_austral / frio_app / 3306). Contraseña de aplicación: Enter si la cuenta no existe; si existe, usar su contraseña real. Aprovisionar BD y permisos: s si hace falta; introducir clave MySQL administrativa real. Permisos de pruebas: s. Inicializar roles y administrador: s. Datos demo: s. Elegir una contraseña propia para administrador, distinta de la clave demo. Las cuentas demo se configuran automáticamente. El TXT solo contiene credenciales ficticias, nunca la clave del administrador o MySQL.

## Inicio habitual
` .\INICIAR.bat `
Valida archivos, puerto 8000 y 5173, Django check y migrate --check. Arranca Django en consola propia, espera respuesta JSON de /api/v1/health/, inicia Vite en otra consola y abre navegador tras confirmar HTTP 200. React: http://127.0.0.1:5173/; Django: http://127.0.0.1:8000/. Si el navegador no se abre, usar la URL manualmente. No mezcla localhost/127.0.0.1 ni expone servidores a la red. Cerrar ambas ventanas o Ctrl+C para detener. Si falla uno, revisar sus ventanas y cerrar ambos antes de reintentar. No mata procesos ajenos por puertos ocupados. No inicia el servicio MySQL ni simula el cliente offline en segundo plano.

## Usuarios
| Cuenta | Credencial |
|---|---|
| administrador | Contraseña elegida en la instalación nueva |
| gerencia | DemoSegura123!, si se aceptaron datos demo |
| hernan | DemoSegura123!, si se aceptaron datos demo |
Los demás conductores ficticios no poseen contraseña utilizable. SETUP no modifica usuarios en una BD existente. Si las cuentas demo originales tienen claves anteriores, se pueden actualizar expresamente con `.venv\\Scripts\\python.exe manage.py bootstrap_local --actualizar-demo` y confirmar. No se recrean rutas, camiones ni sensores; MFA no se deshabilita. Solo se escribe el TXT si se verifican ambas claves. No ejecutar con datos reales o en producción.
Para una BD con datos donde falte administrador, revisar roles actuales primero; usar `python manage.py seed_roles` solo si corresponde restaurar los perfiles iniciales (es aditivo), crear una cuenta normal con get_user_model().objects.create_user desde shell con getpass, y ejecutar `python manage.py grant_access_admin --username administrador --confirm`. Para recuperar contraseña de una cuenta existente: `python manage.py changepassword administrador`. No utilizar createsuperuser para sustituir el administrador de negocio.

## Verificación
` .\VERIFICAR.bat ` comprueba Django, migraciones, todas las pruebas Django y pytest, sintaxis JS heredada, npm test y build. Con Fase 8 se esperan 101 pruebas Django (94 anteriores + 7 nuevas); ejecutar para confirmar. No es necesario ejecutar SETUP cada vez.
Conservar resultados y el lockfile de npm generado, no subir .env ni secretos.

## Errores frecuentes
| Síntoma | Acción |
|---|---|
| MySQL no disponible / código 2003 | Iniciar el servicio MySQL 8.4, revisar puerto. |
| MySQL 1045 | Revisar usuario/clave de aplicación o clave administrativa. No borrar cuentas. |
| MySQL 1044 / test_* | Revisar permisos del usuario dedicado; activar opción de pruebas. |
| .env incompleto | Completar los campos solicitados sin sobrescribir secretos existentes. |
| Python/mysqlclient o npm falla | Revisar versión, conexión y paquetes; repetir SETUP. |
| Puerto ocupado | Cerrar el servidor anterior o proceso propio; no se finalizan automáticamente. |
| Migraciones pendientes al iniciar | Respaldar BD y ejecutar SETUP, o migrate manualmente. |
| Cookie / login | Usar 127.0.0.1 en ambos servicios; verificar CORS/CSRF y DJANGO_DEBUG=1. |

## Alcance y evidencias
Scripts locales de desarrollo/defensa, no despliegue de producción ni migración de datos entre equipos. Para otro host o HTTPS usar configuración de despliegue manual. 21 pruebas pytest de políticas ejecutadas y aprobadas; siete pruebas Django incorporadas pero aún sin ejecutar en MySQL, y sin prueba integral de Windows. Validar primera instalación y reinstalación en una máquina limpia antes de la entrega.

## Diagnóstico del instalador
SETUP muestra ocho etapas y conserva el código de salida de fallo. Si .venv está incompleto o proviene de otra máquina, cierre los servidores, ejecute deactivate si corresponde y renombre solo .venv (por ejemplo, .venv-respaldo); reejecute SETUP. No renombre ni elimine backend/.env o la base de datos. Con errores MySQL 2002/2003, compruebe el servicio y el puerto; no se solicita root ni se intenta crear una BD si el servidor no responde. 1044/1045/1049 permiten ofrecer aprovisionamiento explícito; si la cuenta ya existe, corrija su clave en .env o confirme expresamente la recuperación de la cuenta dedicada. Los errores TLS se mantienen como bloqueo. No se guarda un registro automático de las entradas interactivas para evitar capturar secretos. Comparta el nombre de la etapa y el primer mensaje de error, ocultando credenciales. La instalación mantiene sus dependencias fijadas y el lockfile. El código se revisó estáticamente; la ejecución integral Windows/MySQL debe verificarse en el equipo de destino.

### Error 1410 al conceder permisos de pruebas
Si aparece Conexion MySQL de aplicacion correcta, la base principal ya es accesible. El permiso para test_<DB_NAME> es opcional para instalar y ejecutar, no para las pruebas Django. Si GRANT falla, SETUP ofrece continuar sin ese permiso; no lo declara concedido. Compruebe en Workbench la cuenta administrativa efectiva (`SELECT CURRENT_USER(); SHOW GRANTS;`), la existencia de la cuenta exacta de aplicacion y su host. MySQL requiere que la cuenta destinataria exista y que el administrador tenga los privilegios que delega con GRANT OPTION. No elimine usuarios ni datos y no conceda privilegios globales a frio_app. Resuelva el permiso del esquema de pruebas antes de ejecutar VERIFICAR.bat. Un fallo de aprovisionamiento de la base principal sigue deteniendo SETUP.

### Error 1045 durante la creación o recuperación de la cuenta
El aprovisionador consulta mysql.user mediante la conexión administrativa al mismo host y puerto, verifica la existencia exacta de usuario@localhost antes de autenticar y conceder permisos, y distingue cuenta ausente, bloqueada o autenticación rechazada. Si la cuenta existe y devuelve 1045, solo la recuperación principal puede ofrecer ALTER USER con la contraseña de backend/.env, previa confirmación del usuario; no se restablecen claves durante permisos de pruebas. Si se crea una cuenta y no aparece en mysql.user, o falla su autenticación, se detiene antes de GRANT. No se eliminan cuentas, bases ni se modifican archivos .env. Los cambios de cuentas MySQL son persistentes; no se revierten automáticamente. No se ha verificado este flujo contra el servidor Windows del usuario.

## Fase 9 — diagnóstico y estabilidad

Rama `feature/09-estabilidad-instalacion`, basada en `anotherrc-maximizar-pauta-ti3043`. `DIAGNOSTICO.bat` consulta en solo lectura la versión MySQL, hostname, puerto, UUID del servidor, cuenta autenticada y base utilizada. No imprime contraseñas. Compare el UUID con `SELECT @@server_uuid, CURRENT_USER(), @@port;` en Workbench ante discrepancias. Si falla 1045, SETUP verifica las cuentas locales existentes y solicita consentimiento antes de cambiar una clave; si existen localhost y 127.0.0.1 y no puede autenticar, no elige una de ellas automáticamente. El GRANT se dirige a la cuenta efectiva comprobada, no a una cuenta supuesta; se exige el mismo UUID del servidor administrativo y del servidor de aplicación y se vuelve a comprobar el acceso principal. Con CA TLS configurada, ambas conexiones verifican identidad. No se conceden permisos globales ni se modifican contraseñas de root.

Si se omitieron los permisos de pruebas, puede solicitarlos aparte sin reinstalar dependencias:

```powershell
.\\.venv\\Scripts\\python.exe -m scripts.local_setup --permisos-pruebas
```

`VERIFICAR.bat` requiere el entorno virtual y configuración local MySQL, comprueba la conexión y rechaza una base `test_<DB_NAME>` preexistente visible. No autorice eliminar una base preexistente si Django la detecta posteriormente; no se usa --noinput ni --keepdb. El diagnóstico no demuestra permisos de CREATE/DROP: Django debe crear su propia base de pruebas y eliminar únicamente la que creó para la ejecución. No use datos reales para las pruebas. El instalador también comprueba las migraciones aplicadas y la ausencia de cambios de modelos sin migrar.

El archivo `credenciales demo.txt` se valida antes de inicializar o restablecer cuentas demo. Si el archivo tiene contenido ajeno, renómbrelo tras revisarlo; no se sobrescribe. Solo se verifican/actualizan cuentas con los permisos originales exactos de la demo; si se modificaron usuarios o roles, no se restablecen. Un TXT antiguo no verificado no acredita que sus credenciales sigan funcionando. La cuenta adicional del encargado de operaciones se trata en la fase de identidad/RBAC.
