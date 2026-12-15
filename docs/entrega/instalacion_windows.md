# Instalación y configuración en Windows

[Índice general](../../README.md) · [Comandos del lanzador](manual_lanzador.md) · [Solución de problemas](solucion_problemas.md)

## 1. Requisitos

| Componente | Requisito |
|---|---|
| Sistema operativo | Windows con una cuenta de usuario y permisos para escribir en el proyecto y LOCALAPPDATA |
| Python | 3.12 recomendado; el lanzador comprueba 3.10 o posterior |
| Node.js | 22.12 o posterior, con npm |
| Base central | MySQL 8.0.11+ o MariaDB 10.5+ como mínimos reconocidos por el detector |
| Navegador | Navegador moderno con JavaScript y soporte HTML dialog; Edge o Chromium recomendados |
| Red | Internet para descargar dependencias en la primera instalación; los mapas pueden depender de servicios externos |
| Puertos locales | SQL según configuración (habitualmente 3306); API 8000 y web 5173 disponibles |
| Git | Opcional si se descarga el ZIP |

Las versiones mínimas detectadas no garantizan compatibilidad de todas las funciones. Python 3.12 es la referencia del flujo de CI. Consulte [las pruebas y limitaciones](../qa/compatibilidad_bases_datos.md). No se exige MySQL Community Server 8.4. SQLite es una alternativa heredada para desarrollo y el almacenamiento del cliente offline, no un motor admitido por el lanzador local para la base central.

## 2. Obtener el código

Descargue el ZIP de la rama o versión acordada en GitHub y extráigalo completamente, o clone el repositorio privado con una cuenta autorizada:

~~~powershell
git clone https://github.com/MrPelucon/frio-austral.git
cd frio-austral
~~~

Si el código se distribuye en otra rama, cámbiese a esa rama antes de instalar. Compruebe que INICIAR.bat, backend, frontend y scripts estén en la misma raíz. No copie archivos .env, perfiles DPAPI ni claves privadas desde otra cuenta Windows.

Compruebe los ejecutables:

~~~powershell
py -3.12 --version
node --version
npm --version
~~~

El lanzador crea un entorno Python privado en LOCALAPPDATA e instala las dependencias de backend/requirements.txt y frontend/package-lock.json cuando corresponde. No es necesario activar un entorno virtual manualmente para usar INICIAR.bat.

## 3. Preparar el servidor SQL

Elija un servidor local ya instalado. El lanzador no instala, inicia ni detiene MySQL/MariaDB.

| Entorno | Procedimiento previo |
|---|---|
| MySQL Community Server | Iniciar el servicio desde Servicios de Windows; confirmar versión y puerto. |
| MySQL Workbench | Conectarse a un servidor activo. Workbench es un cliente, no un servidor. |
| Laragon | Iniciar MySQL/MariaDB desde el panel; comprobar puerto y versión. |
| XAMPP | Iniciar MySQL desde su panel (puede ser MariaDB). Si incluye MariaDB 10.4, no cumple el mínimo del detector. |
| MariaDB independiente | Iniciar el servicio de Windows y comprobar versión. |
| WampServer | Seleccionar e iniciar el motor compatible. |
| Docker local | Iniciar un contenedor compatible y publicar su puerto SQL exclusivamente en loopback; utilizar el puerto publicado. |

En un cliente SQL autenticado:

~~~sql
SELECT VERSION(), @@port;
~~~

En PowerShell, desde la raíz:

~~~powershell
.\INICIAR.bat --detectar
.\INICIAR.bat --detectar --puerto 3310
~~~

El sondeo de puertos 3306–3308 y los puertos adicionales identifica el saludo del servidor; no confirma la autenticación. Si hay más de un servidor, elija conscientemente el destino. El instalador admite localhost o 127.0.0.1, no servidores remotos. No habilite cuentas root remotas ni desactive la seguridad del motor para facilitar el acceso.

## 4. Instalación automática de demostración

Recomendada para conocer el sistema con información ficticia, sin utilizar la base de trabajo.

1. Inicie el servidor SQL elegido.
2. Abra INICIAR.bat y seleccione la opción 7, o ejecute:

~~~powershell
.\INICIAR.bat --demo
~~~

Para un puerto no habitual:

~~~powershell
.\INICIAR.bat --demo --puerto 3310
~~~

3. En el primer inicio el lanzador muestra los servidores detectados. Autorice la creación de una base y cuenta SQL exclusivas. Indique una CA TLS si el servidor la requiere y una cuenta administrativa autorizada (por defecto root). La contraseña administrativa no se guarda.
4. El flujo está diseñado para crear un esquema friodemo_ seguido de un identificador aleatorio, una cuenta frio_demo_ propia, la identidad de la base, las migraciones, los roles y los datos ficticios.
5. Cuando la web esté disponible, acceda a http://127.0.0.1:5173/ y utilice las credenciales de consola.

| Usuario | Contraseña web inicial | Perfil |
|---|---|---|
| administrador | DemoSegura123! | Administrador |
| gerencia | DemoSegura123! | Operaciones |
| hernan | DemoSegura123! | Conductor |

La clave es deliberadamente conocida y solo se usa en la demo local. No es la contraseña de MySQL ni se debe usar en producción. Las cuentas adicionales de conductores ficticios no tienen una contraseña de acceso utilizable por defecto. Si una cuenta cambia su clave, el banner indica que debe usarse la actualizada.

En posteriores inicios se reutiliza el perfil cifrado; no se solicita nuevamente la clave administrativa. No se adopta una base desconocida ni se cambia de servidor automáticamente. Si la creación inicial falla a mitad del proceso, conserve el perfil y la base para revisión; no elimine archivos ni esquemas sin identificar y respaldar el destino.

**Nota de revisión:** el flujo completo de creación de demo debe verificarse antes de una entrega. La revisión estática encontró que configure_django en scripts/database/demo_external.py calcula la raíz con parents[1], que apunta a scripts en esa ubicación; esto puede impedir cargar backend/.env.example. La documentación no modifica ese código. Consulte [incidencias conocidas](solucion_problemas.md).

## 5. Instalación con base de trabajo

Seleccione la opción 3 del menú o ejecute estas operaciones por separado, comprobando el resultado antes de continuar:

~~~powershell
.\INICIAR.bat --preparar
.\INICIAR.bat --migrar
.\INICIAR.bat --inicializar
.\INICIAR.bat --existente
~~~

- Preparar: genera backend/.env y frontend/.env si no existen, conserva los existentes, comprueba conexión y ofrece preparar esquema y permisos con autorización. Para una base nueva use un nombre dedicado, por ejemplo frio_austral y una cuenta frio_app. El usuario SQL de la aplicación no puede ser root. Puede solicitar permisos sobre test_frio_austral para pruebas.
- Migrar: aplica las migraciones Django previa confirmación. Respalde una base existente antes de migrarla. No importe también un DDL exportado: las migraciones son la fuente del esquema operativo.
- Inicializar: en una base vacía crea roles y administrador de negocio. Pide una contraseña de al menos 10 caracteres, confirmación y validación Django; permite cargar opcionalmente 35 camiones y cuentas gerencia y hernan con una clave compartida distinta de la del administrador. No restablece cuentas existentes.
- Existente: inicia con los .env vigentes. No aplica migraciones ni crea usuarios automáticamente.

Si la base ya está preparada y migrada, solo ejecute --existente. Para volver a intentar una inicialización cancelada, ejecute --inicializar (opción 9), sin repetir las migraciones.

## 6. Configuración manual y desarrollo

Se recomienda que --preparar genere el archivo y las claves de una instalación local. Para una configuración controlada, utilice backend/.env.example y frontend/.env.example como referencia. No copie los valores vacíos sin completarlos.

| Variable | Uso |
|---|---|
| DJANGO_DEBUG | 1 para el lanzador local; 0 en un despliegue productivo separado |
| DJANGO_SECRET_KEY | Secreto aleatorio de al menos 50 caracteres |
| MFA_ENCRYPTION_KEY | Clave de protección MFA, mínimo 32 caracteres; independiente en producción |
| DB_ENGINE | mysql o mariadb |
| DB_NAME / DB_USER / DB_PASSWORD | Esquema y cuenta SQL dedicada; clave privada o valor DPAPI en Windows |
| DB_HOST / DB_PORT | 127.0.0.1 y puerto real |
| DB_SSL_CA | Ruta a la CA del servidor cuando se configura TLS |
| DJANGO_ALLOWED_HOSTS | Incluir 127.0.0.1 para el inicio local; sin comodines |
| CORS_ALLOWED_ORIGINS | Incluir http://127.0.0.1:5173 |
| CSRF_TRUSTED_ORIGINS | Orígenes autorizados para solicitudes |
| FRIOTRACK_CERTIFICATE_SIGNING_KEY_FILE | Ruta privada a clave PEM de firma |
| VITE_API_BASE_URL | http://127.0.0.1:8000 en frontend/.env |

Si instala dependencias manualmente para desarrollar (no es necesario con el lanzador):

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
cd frontend
npm ci
cd ..
~~~

Después de preparar la configuración y migrar una base dedicada, puede abrir dos terminales: en la raíz ejecutar .\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000; en frontend ejecutar npm run dev. Esta vía manual no incorpora los bloqueos ni la supervisión del lanzador. No ejecute simultáneamente otro inicio en los mismos puertos. Para producción consulte [seguridad y operación](seguridad_operacion.md); runserver y Vite dev no son servidores de producción.

## 7. Comprobar y detener

Abra http://127.0.0.1:8000/api/v1/health/ para comprobar la API y http://127.0.0.1:5173/ para la interfaz. Mantenga abierta la consola. Enter detiene Django, React y el simulador si está activo; Ctrl+C interrumpe la operación. El servidor SQL queda activo y conserva los datos. En el menú seleccione 0 para salir.

Para actualizar el código, detenga la aplicación, respalde base y claves, actualice la rama acordada y vuelva a iniciar. Si hay migraciones pendientes en la instalación de trabajo, ejecute --migrar previa revisión. No borre el perfil para solucionar un error de conexión.
