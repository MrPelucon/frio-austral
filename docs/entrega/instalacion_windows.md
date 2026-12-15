# Iniciar Frío-Austral Track en Windows

Consulte el [manual definitivo de comandos](manual_lanzador.md) y la
[lista de aceptación de compatibilidad](cierre_compatibilidad.md).

## Primer inicio

1. Instale Python 3.12 y Node.js 22.12 o posterior con npm. Elija un servidor MySQL o MariaDB compatible (MySQL 8.0.11+ o MariaDB 10.5+). No es necesario instalar MySQL 8.4: ambos modos usan un servidor SQL compatible ya iniciado.
2. Extraiga el ZIP completo en una carpeta donde pueda escribir. Abra la raíz del proyecto y haga doble clic en **INICIAR.bat**. Se abrirá el menú. La primera instalación necesita conexión para descargar dependencias.
3. Para usar Laragon, XAMPP, WampServer, Docker local o un servidor instalado aparte, inicie su servidor y seleccione **3. Asistente de instalación MySQL/MariaDB**. Siga las confirmaciones para preparar la base, migrar e inicializar las cuentas si la base está vacía. En siguientes ejecuciones use **1. Iniciar sistema con servidor existente**.
4. Para la demostración automática, inicie su servidor y elija **7. Iniciar demo automática MySQL/MariaDB**. Autorice la creación de una base aislada y proporcione la cuenta administrativa SQL la primera vez. La consola mostrará sus tres cuentas y contraseñas cuando esté lista. La web se abre en http://127.0.0.1:5173/.
5. Mantenga la consola abierta. Presione Enter para detener el sistema y regresar al menú; elija 0 para salir. Las bases de datos y configuraciones se conservan.

| Rol | Usuario | Qué puede mostrar |
|---|---|---|
| Administrador | `administrador` | Catálogos, cuentas y permisos |
| Operaciones | `gerencia` | Monitoreo, alertas y gestión de incidencias |
| Conductor | `hernan` | Rutas asignadas y registro de lecturas |

La demo crea un esquema y un usuario SQL exclusivos en el servidor local elegido, aplica las migraciones y carga la flota ficticia en la primera instalación. Las tres cuentas web tienen la clave inicial DemoSegura123!; no se usa como contraseña SQL ni se aplica a bases de trabajo. Windows protege el archivo que contiene los accesos de demostración mediante DPAPI para la cuenta local. Si se cambia una contraseña en la aplicación, la consola indica que debe utilizarse la actualizada. Django usa una cuenta MySQL dedicada.

## Opciones del mismo lanzador

Abra PowerShell en la carpeta del proyecto. Para cambiar de modo, detenga la demo con Enter. El cliente de campo puede ejecutarse en una segunda terminal durante el uso.

| Acción | Comando |
|---|---|
| Abrir el menú interactivo | `.\INICIAR.bat --menu` |
| Iniciar la demo aislada directamente | `.\INICIAR.bat --demo` |
| Inicializar cuentas y roles de una base nueva | `.\INICIAR.bat --inicializar` |
| Preparar configuración y permisos (alias de --preparar) | `.\INICIAR.bat --configurar` |
| Abrir el sistema y simular movimiento y temperatura | `.\INICIAR.bat --simular` |
| Ejecutar las pruebas, compilar React y comprobar los PDF firmados del ZIP | `.\INICIAR.bat --verificar` |
| Revisar el estado del cliente offline | `.\INICIAR.bat --offline estado` |
| Iniciar con los archivos `.env` de una instalación anterior | `.\INICIAR.bat --existente` |
| Iniciar la demo sin abrir una pestaña | `.\INICIAR.bat --sin-navegador` |

El modo `--existente` requiere una base MySQL o MariaDB local ya configurada y migrada, más `backend/.env` y `frontend/.env`. En ese modo se utilizan los usuarios y contraseñas habituales. El doble clic normal abre el menú. Para el comportamiento anterior use --demo.

## Conexión a un servidor existente (fase 1)

El modo --demo crea su propia base en un servidor local compatible ya iniciado. Para
utilizar un servidor MySQL o MariaDB de Laragon, XAMPP, Docker local o una
instalación administrada con Workbench/HeidiSQL/phpMyAdmin:

1. Inicie el servidor y verifique su puerto TCP. Django 5.2 requiere MySQL
   8.0.11+ o MariaDB 10.5+; se recomienda una versión LTS mantenida.
2. Prepare una base dedicada y una cuenta de aplicación con contraseña no vacía
   y permisos sobre esa base. No use root como cuenta de Django.
3. Configure los archivos backend/.env y frontend/.env a partir de sus ejemplos,
   conservando las claves existentes de Django, MFA y firma.
   Use DB_ENGINE=mysql o DB_ENGINE=mariadb, DB_HOST=127.0.0.1 y el DB_PORT real.
4. Aplique las migraciones a la base dedicada antes de ejecutar
   `.\INICIAR.bat --existente`. El lanzador comprueba las migraciones pendientes
   en este modo y no carga los datos ficticios automáticamente.

La detección y el aprovisionamiento local también están disponibles mediante los
comandos de las fases 2 y 3 descritos a continuación. Todavía no se certifica
la compatibilidad de todas las migraciones y funciones con cada versión.

## Detección de servidores (fase 2)

Desde PowerShell, en la raíz del proyecto:

```powershell
.\INICIAR.bat --detectar
.\INICIAR.bat --detectar --puerto 3310
.\INICIAR.bat --detectar --comprobar-configuracion
```
El inventario busca ejecutables de servidor y cliente en PATH, servicios
registrados en Windows y rutas habituales de MySQL, MariaDB, Laragon, XAMPP y
WampServer. También consulta 127.0.0.1 en los puertos 3306, 3307 y 3308, y el
puerto configurado si puede leerlo. Para puertos personalizados, repita
--puerto con cada valor. No explora otros equipos ni inicia servicios.

Un puerto TCP abierto no demuestra que sea MySQL: si recibe un saludo válido,
se muestra el motor y la versión anunciada. La comprobación del mínimo
(MySQL 8.0.11 o MariaDB 10.5) no garantiza la compatibilidad de todas las
funciones. No se envían credenciales durante el inventario.

La opción --comprobar-configuracion requiere las dependencias Python
instaladas en el entorno del lanzador y un backend/.env válido. Prueba
exclusivamente la conexión local de la cuenta de aplicación configurada;
no prueba contraseñas alternativas, no crea bases y no aplica migraciones.
Devuelve un código de salida distinto de cero si falla. El inventario solo
requiere Python y puede utilizarse antes de instalar MySQL o Node.js.

Workbench, HeidiSQL y phpMyAdmin son herramientas administrativas: el
detector identifica el servidor real, no presupone su existencia por tener
una interfaz instalada. Un contenedor Docker local se detecta si publica
el puerto clásico en loopback. Las instalaciones personalizadas que no
estén en PATH ni registradas como servicio pueden comprobarse por puerto.

La fase 5 integra el inventario en el menú y el asistente de inicio.

## Preparar MySQL o MariaDB existente (fase 3)

Encienda el servidor desde su instalador, XAMPP, Laragon, WampServer o Docker local.
Desde PowerShell:

```powershell
.\INICIAR.bat --detectar
.\INICIAR.bat --preparar
.\INICIAR.bat --migrar
.\INICIAR.bat --existente
```

--preparar instala las dependencias Python si faltan, pide los parámetros
de aplicación si no existe backend/.env, y conserva los archivos .env
existentes. Si la conexión indica que faltan permisos, cuenta o esquema,
solicita autorización y credenciales administrativas mediante getpass.
En XAMPP/Laragon una cuenta administrativa local puede tener clave vacía;
la cuenta de aplicación debe tener una contraseña no vacía y no puede ser root.

El motor se identifica en el servidor autenticado. Se crean esquemas nuevos
con utf8mb4 y utf8mb4_unicode_ci; no se altera la collation de los esquemas
existentes. Se conceden permisos solo sobre el esquema indicado y, si se
autoriza, sobre el esquema test_ correspondiente. No se otorgan privilegios
globales ni GRANT OPTION, ni se cambian claves de cuentas existentes.
La cuenta SQL debe ser local (localhost o 127.0.0.1). Si existe una cuenta
pero la contraseña es incorrecta, se detiene el aprovisionamiento.
La cuenta administrativa necesita los permisos de creación y GRANT, y
acceso a mysql.user para comprobar si existe una cuenta al fallar el acceso.
Los permisos de prueba no se conceden automáticamente si el esquema ya existe.

--migrar comprueba la conexión, versión y destino, rechaza bases no vacías
sin historial Django y pide confirmación antes de aplicar migraciones.
Realice una copia de seguridad si usa una base existente. No carga datos
demo ni crea cuentas de aplicación de Django. Use el procedimiento habitual
de gestión de usuarios para una instalación nueva. Las operaciones DDL
pueden quedar parcialmente aplicadas si el servidor falla; revise y repita
el proceso tras corregir el error, sin eliminar datos ni restablecer cuentas.

--preparar y --migrar no necesitan Node.js; el inicio web sí. El modo demo también admite un servidor MySQL/MariaDB local compatible. No se admite el aprovisionamiento
automático remoto ni de versiones inferiores al mínimo de Django 5.2.

## Diagnóstico y errores (fase 4)

Para diagnosticar un fallo de la demo automática MySQL/MariaDB:

```powershell
.\INICIAR.bat --diagnosticar
.\INICIAR.bat --diagnosticar demo
```

Para una instalación local con MySQL o MariaDB previamente configurada:

```powershell
.\INICIAR.bat --diagnosticar existente
```

El diagnóstico no instala dependencias, no inicia ni detiene servicios, no
aplica migraciones y no modifica bases ni contraseñas. Comprueba componentes
Python y localización de Node.js/npm; en el modo existente comprueba la
configuración local, la CA si se configuró, el puerto, la autenticación,
la versión del servidor y el acceso de lectura al historial Django.
No verifica todos los permisos de escritura ni las migraciones pendientes.
En modo demo, detecta los puertos habituales y autentica el perfil guardado; verifica el identificador de la base exclusiva sin migrar ni cambiar datos.

El informe se guarda en %LOCALAPPDATA%\FrioAustralTrack\diagnostico\ultimo.log
y reemplaza el anterior. Solo incluye mensajes predefinidos, no contraseñas,
consultas SQL, nombres de usuario ni líneas originales del registro MySQL.
El diagnóstico devuelve 1 si detecta errores y 0 si no los detecta (los
avisos no son una garantía de funcionamiento).

| Código SQL | Acción |
|---|---|
| 1045 / 1698 | Revise credenciales y host autorizado; no restablezca cuentas automáticamente. |
| 1044 / 1142 | Revise permisos del usuario dedicado. |
| 1049 | Revise DB_NAME o prepare un esquema nuevo con --preparar. |
| 2002 / 2003 | Inicie el servicio y revise el puerto mediante --detectar. |
| 1193 / 1273 | Revise compatibilidad del motor, variables y collation. |
| 2026 / 3159 | Revise certificado, CA y TLS sin desactivar la verificación. |
| 1146 | Revise el esquema y las migraciones, previa copia de seguridad. |

Los errores SQL muestran códigos y recomendaciones, sin volcar el mensaje original del servidor.
Los registros originales de MySQL y de servicios son independientes del
informe y pueden contener información sensible: no los comparta sin revisar.

## Menú interactivo y asistente (fase 5)

El menú es el comportamiento por defecto en una consola interactiva. Para
automatización, use --existente o --demo explícitamente; no se selecciona
ningún servidor implícitamente. Los comandos anteriores siguen disponibles,
incluidos --simular, --verificar, --django y --offline (los primeros tres
siguen operando en la demo aislada).

| Opción | Función |
|---|---|
| 1 | Iniciar con los archivos .env existentes; si faltan, ofrece el asistente. |
| 2 | Detectar instalaciones y puertos. |
| 3 | Asistente: detectar, preparar, migrar, inicializar opcionalmente e iniciar. |
| 4 | Preparar configuración, base y permisos. |
| 5 | Aplicar migraciones previa confirmación. |
| 6 | Diagnosticar servidor existente o demo aislada. |
| 7 | Iniciar demo automática MySQL/MariaDB. |
| 8 | Ejecutar pruebas de la demo aislada. |
| 9 | Inicializar administrador y roles en una base nueva. |
| 10 | Simular flota en la demo aislada. |
| 11 | Administrar perfiles locales de conexión. |
| 0 | Salir. |

El asistente ejecuta cada etapa por separado, se detiene ante un fallo y
devuelve el control al menú. No cambia automáticamente a otra base ni
sobrescribe archivos .env existentes. El usuario elige el motor y puerto
en el configurador; no se inicia un servicio externo automáticamente.

--inicializar utiliza el comando Django bootstrap_local con la configuración
existente. Requiere una base migrada y los archivos .env locales. Solo
inicializa una base vacía según las comprobaciones del comando, pide una
contraseña para el administrador de negocio y ofrece datos de prueba
opcionales. No concede privilegios de superusuario Django ni cambia
cuentas existentes. Si ya hay datos, conserva la instalación.

Para ver ayuda use --ayuda o --help. El modo demo es independiente de la base de trabajo y admite ambos motores.

## Persistencia y seguridad (fase 6)

Las nuevas configuraciones generadas por --preparar en Windows guardan
DB_PASSWORD con el prefijo dpapi:v1: y cifrado DPAPI de alcance de usuario.
Django y el instalador descifran el valor al conectar. Los .env antiguos
siguen funcionando. Para proteger la contraseña SQL de un archivo existente:

```powershell
.\INICIAR.bat --perfiles proteger
```

La operación pide confirmación y sustituye solo DB_PASSWORD, sin cambiar
la contraseña del servidor. No garantiza el borrado forense de copias
anteriores. Si se ha compartido la contraseña, considere rotarla
manualmente en el servidor y actualizar la configuración.

Para guardar, listar y restaurar configuraciones completas del backend:

```powershell
.\INICIAR.bat --perfiles guardar laragon
.\INICIAR.bat --perfiles listar
.\INICIAR.bat --perfiles restaurar laragon
.\INICIAR.bat --diagnosticar existente
.\INICIAR.bat --existente
```

También puede seleccionar la opción 11 del menú. Los perfiles son copias
cifradas de backend/.env, identificadas por la ruta de esta copia del
proyecto. Se guardan en
%LOCALAPPDATA%\FrioAustralTrack\instalaciones\<identificador>\perfiles.
No se sobrescribe un perfil por nombre. La restauración requiere
confirmación, valida el perfil, conserva el archivo anterior en un
respaldo cifrado y reemplaza el archivo de forma atómica. No inicia ni
modifica servidores, ni comprueba credenciales automáticamente: ejecute
el diagnóstico después de restaurar. Para guardar una configuración
distinta, primero respalde la actual, prepare manualmente el archivo
backend/.env de la otra instalación (con sus propias claves Django, MFA
y firma), compruebe la conexión y guárdelo con otro nombre.

La protección de DB_PASSWORD no cifra las otras variables del .env activo
(por ejemplo, DJANGO_SECRET_KEY, MFA_ENCRYPTION_KEY o claves SMTP).
Los perfiles cifrados sí protegen el contenido completo del archivo
respaldado. No son copias de seguridad de la base, de la clave PEM de
firma, de archivos CA, de frontend/.env ni de otros datos referenciados.
Conserve esas copias por separado. No comparta el .env ni use el prefijo
DPAPI en otros sistemas; DPAPI depende de la cuenta y entorno de Windows.
Si restaura un perfil antiguo con DB_PASSWORD en texto plano, use
--perfiles proteger nuevamente. No se guardan las credenciales
administrativas introducidas por getpass.

El lanzador usa un bloqueo por copia del proyecto, además del bloqueo de
la demo, para impedir operaciones simultáneas de preparación, restauración,
migración y arranque desde esta copia. No bloquea herramientas externas
ni otras copias que utilicen el mismo servidor. La demo no inicia ni detiene el servidor SQL. Si el servidor o puerto guardado no responde, se detiene sin cambiar de base automáticamente. Use los diagnósticos de la fase 4 ante un fallo.

## MFA y firma

Para enrolar la cuenta de operaciones, cierre la demo y ejecute en una terminal privada:

~~~powershell
.\INICIAR.bat --django setup_mfa --username gerencia --confirm
~~~

Añada el URI TOTP a su aplicación autenticadora y confirme el código. Vuelva a iniciar la demo. En el acceso de `gerencia`, ingrese la contraseña de consola y el siguiente código del autenticador. Cada instalación dispone de una clave de cifrado MFA y de su propia clave de firma Ed25519. La consola presenta la huella pública cuando se crea la clave de firma.

Para una instalación anterior, configure `MFA_ENCRYPTION_KEY` antes del enrolamiento. Conserve su valor para los dispositivos ya asociados. Configure `FRIOTRACK_CERTIFICATE_SIGNING_KEY_FILE` con la ruta privada de la clave de firma de esa instalación. El informe y el certificado incluidos tienen su propia huella de entrega. Consulte las [instrucciones de verificación](../qa/resultados.md).

## Si el sistema no abre

| Mensaje o síntoma | Qué revisar |
|---|---|
| Falta Python, Node.js, npm o el servidor SQL | Instale el requisito indicado. Vuelva a abrir el lanzador para actualizar el PATH. |
| Falló la descarga de una dependencia | Revise la conexión de la primera instalación y repita el doble clic. |
| El puerto 5173 u 8000 está ocupado | Cierre la sesión anterior o el servicio que utiliza ese puerto y abra la demo otra vez. |
| La web está lista y falta la pestaña | Abra `http://127.0.0.1:5173/` en Edge. El backend escucha en `http://127.0.0.1:8000/`. |
| Un servicio se detiene | Revise `servicios.log` y el registro propio del servidor SQL en `%LOCALAPPDATA%\FrioAustralTrack\demo-v2`. |

El perfil y material de firma están en ese directorio privado; los datos SQL están en el esquema exclusivo del servidor. El código extraído y el ZIP se pueden compartir por separado.
