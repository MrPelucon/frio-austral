# Anexo de uso de inteligencia artificial

Se emplearon ChatGPT y Codex como apoyo al diseño, depuración, revisión de código y preparación de evidencia del proyecto. Los registros de fases documentan recomendaciones sobre configuración, modelado, autenticación, API, React, QA e instalación. La verificación final se realizó en Windows con datos ficticios.

| Área | Recomendación incorporada | Mecanismo de comprobación |
|---|---|---|
| Diseño | Distinguir arquitectura multizona propuesta del despliegue local Django/MySQL. Separar alertas y tareas de PDF. | Comparación con el código y los archivos UML. Dos diagramas renderizados con PlantUML. |
| Datos y API | Validar propiedad, asignación y temperatura en el servidor; mantener los históricos y aplicar cambios mediante migraciones. | Migraciones en MySQL temporal, pruebas de modelos y API, DDL generado. |
| Autenticación | JWT de acceso en memoria y renovación con cookie HttpOnly, verificación CSRF y permisos por acción. | Pruebas de sesiones y permisos. Inicio y cierre de sesión con dos perfiles en Edge. |
| Cliente de campo | Persistir código de sensor, separar series y comprobar ACK antes de marcar recibido. | Pruebas de migración de SQLite, cola, asignación múltiple y reconexión. Enlace TLS 1.3 local verificado. |
| QA | Probar umbrales estrictos, errores de validación, duplicados y resolución con evidencia. | 143 pruebas Django, 77 del prototipo y 34 del frontend. Recorrido de aceptación contra MySQL. |
| Documentación | Contrastar conclusiones con normas oficiales, pruebas efectivamente ejecutadas y diseño UML. | Comprobación de referencias, revisión de la paginación en Word y exportación a PDF. |

Los resultados del laboratorio son evidencia de ejecución local. Las proyecciones de carga y los objetivos de disponibilidad de la nube son supuestos de diseño. La pasarela se verificó mediante un contrato simulado.
