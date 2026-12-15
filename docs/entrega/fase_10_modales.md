# Fase 10 — Formularios en modales

Los formularios de creación y edición ya no ocupan una tarjeta al inicio
de los listados. Un componente reutilizable (FormModal.jsx) utiliza el
elemento HTML dialog y un portal React. El fondo permanece visible,
pero no interactivo mientras el modal está abierto. El botón Volver,
en la esquina superior izquierda, cierra el formulario sin guardar
ni cambiar la sección actual. Escape también permite cerrar.
El foco vuelve al control de apertura cuando sigue disponible.
Durante una petición de guardado, se deshabilita el cierre para evitar
operaciones ambiguas. Los formularios largos se desplazan internamente,
manteniendo el encabezado y Volver visibles.

## Secciones

- Camiones, sedes, sensores, rutas y asignaciones: alta y edición donde
  ya existían operaciones de edición.
- Gestión de sensores y flota desde catálogos y monitoreo.
- Pedidos y productos: creación de pedidos.
- Lecturas térmicas: registro individual o de series simuladas.
- Incidencias: detalle, atención, resolución y registro de acciones.
- Usuarios y roles: creación y edición conservando el listado al fondo;
  el enlace desde Choferes continúa abriendo el editor de usuario.

Los filtros, listados, pantalla de inicio de sesión y configuración MFA
no son formularios de registro operacional y mantienen sus vistas.
No se cambian endpoints, modelos, reglas de negocio ni permisos RBAC.
El guardado satisfactorio cierra los formularios de alta/edición,
recarga el listado y muestra confirmación. La gestión de sensores e
incidencias permanece abierta para consultar su estado y registrar
varias operaciones. Los errores se muestran dentro del modal.
Volver descarta campos no guardados.

## Validación

Se comprobó localmente el CSS exacto del modal en Chromium con una
reproducción HTML, a 1920×900, 1366×650, 1280×630, 1024×480, 768×700,
390×500 y 320×400. En las siete resoluciones se verificó el centrado,
el botón superior izquierdo, el cierre y el retorno de foco; los
formularios altos se desplazaron internamente en las vistas estrechas.

El recorrido qa/frontend_modals.py se ejecuta en GitHub Actions contra
el frontend real con respuestas simuladas de la API. Comprueba los
formularios de catálogos, pedidos, lecturas, incidencias, usuarios y
roles, además del rechazo de un guardado, guardado correcto y
adaptación móvil. No utiliza credenciales ni bases reales.
La prueba integral y el build deben consultarse en Actions antes de
dar por validada la rama.
