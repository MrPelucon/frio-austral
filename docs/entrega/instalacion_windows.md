# Iniciar Frío-Austral Track en Windows

## Primer inicio

1. Instale Python 3.12, Node.js 22.12 o posterior con npm y MySQL Community Server 8.4. Si instaló MySQL en una carpeta personalizada, agregue la carpeta `bin` que contiene `mysqld.exe` al PATH.
2. Extraiga el ZIP completo en una carpeta donde pueda escribir. Abra la carpeta `Frio-Austral-Track` y haga doble clic en **INICIAR.bat**. La primera vez necesita conexión para instalar las dependencias de Python y React.
3. Espere a que se abra el navegador. La ventana de inicio muestra la dirección `http://127.0.0.1:5173/` y una tabla con los tres usuarios y sus contraseñas. Elija el rol que desea demostrar. Mantenga la consola abierta durante el uso.
4. Para terminar, vuelva a esa consola y presione **Enter**. Para retomar el trabajo, haga doble clic en el mismo archivo. Los datos y las contraseñas se conservan bajo el mismo usuario de Windows.

| Rol | Usuario | Qué puede mostrar |
|---|---|---|
| Administrador | `administrador` | Catálogos, cuentas y permisos |
| Operaciones | `gerencia` | Monitoreo, alertas y gestión de incidencias |
| Conductor | `hernan` | Rutas asignadas y registro de lecturas |

La demo arranca su propia instancia MySQL en un puerto local, aplica las migraciones y carga la flota ficticia en la primera instalación. Las tres contraseñas son distintas. Windows protege el archivo que contiene los accesos de demostración mediante DPAPI para la cuenta local. Si se cambia una contraseña en la aplicación, la consola indica que debe utilizarse la actualizada. Django usa una cuenta MySQL dedicada.

## Opciones del mismo lanzador

Abra PowerShell en la carpeta del proyecto. Para cambiar de modo, detenga la demo con Enter. El cliente de campo puede ejecutarse en una segunda terminal durante el uso.

| Acción | Comando |
|---|---|
| Abrir el sistema y simular movimiento y temperatura | `.\INICIAR.bat --simular` |
| Ejecutar las pruebas, compilar React y comprobar los PDF firmados del ZIP | `.\INICIAR.bat --verificar` |
| Revisar el estado del cliente offline | `.\INICIAR.bat --offline estado` |
| Iniciar con los archivos `.env` de una instalación anterior | `.\INICIAR.bat --existente` |
| Iniciar la demo sin abrir una pestaña | `.\INICIAR.bat --sin-navegador` |

El modo `--existente` requiere una base MySQL o MariaDB local ya configurada y migrada, más `backend/.env` y `frontend/.env`. En ese modo se utilizan los usuarios y contraseñas habituales. El doble clic normal siempre usa la demo.

## Conexión a un servidor existente (fase 1)

El modo normal de demostración conserva su instancia privada MySQL 8.4. Para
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

El aprovisionamiento administrativo automático de MariaDB y la detección de
instalaciones son fases posteriores. En esta fase se admite la conexión a
servidores previamente configurados; no se certifica aún la compatibilidad de
todas las migraciones y funciones con cada versión.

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

El modo normal de inicio no cambia en esta fase.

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
| Falta Python, Node.js, npm o MySQL 8.4 | Instale el requisito indicado. Vuelva a abrir el lanzador para que reciba el PATH actualizado. |
| Falló la descarga de una dependencia | Revise la conexión de la primera instalación y repita el doble clic. |
| El puerto 5173 u 8000 está ocupado | Cierre la sesión anterior o el servicio que utiliza ese puerto y abra la demo otra vez. |
| La web está lista y falta la pestaña | Abra `http://127.0.0.1:5173/` en Edge. El backend escucha en `http://127.0.0.1:8000/`. |
| Un servicio se detiene | Revise `servicios.log` o `mysql.log` en `%LOCALAPPDATA%\FrioAustralTrack\demo-v1`. |

Los datos de la demo y el material de firma están en ese directorio privado. El código extraído y el ZIP se pueden compartir por separado.
