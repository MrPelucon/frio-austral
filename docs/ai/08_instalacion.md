# IA-008 — Instalación y arranque reproducibles
Herramienta: ChatGPT. Objetivo: incorporar una fase adicional de distribución local Windows, facilitar reproducibilidad de la entrega y evitar restablecimientos de datos o credenciales. Se reutilizaron los comandos existentes, con aprovisionamiento MySQL opt-in, bootstrap_local solo en base vacía, validación de configuración y arranque conjunto con comprobación de disponibilidad. No se agregaron dependencias ni migraciones.

Evidencia ejecutada: `python -m pytest -q tests/test_local_installation.py` → 21 passed in 0.07s. Copias locales con hashes Git exactos del commit ed07e748fe26f2902b0a52b595aba79e040e718e:
- scripts/local_policy.py: 873e313dbf05fcac2af889b9c2bbc951e2273d0e
- tests/test_local_installation.py: 0069de6491fdb9fb191b455b0c51b1e9dcf1be52

Siete pruebas Django nuevas en accounts/test_bootstrap_local.py, pendientes de ejecución con MySQL. No se ejecutaron los BAT ni el aprovisionamiento administrativo en Windows. El arranque conjunto, permisos de pruebas y reinstalación deben validarse en la máquina de destino. No se promete instalación de Python, Node o MySQL Server ni un despliegue productivo. Responsable humano: completar pruebas de aceptación y registrar evidencia.

Ampliación de Fase 8: worker simulate_live, perfiles por camión y sensor, SIMULAR.bat, INICIAR.bat --simular, monitor individual y actualizaciones REST. 11/11 pruebas puras ejecutadas con hashes coincidentes; cuatro regresiones Django pendientes. Se conserva el reloj real y la evaluación térmica existente. GPS de demostración, no navegación real. Manual: docs/entrega/simulacion_en_vivo.md.
