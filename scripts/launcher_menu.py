"""Menú del lanzador. Cada acción se ejecuta en un proceso Python independiente."""
from pathlib import Path
import subprocess
import sys

OPTIONS = (
    ("1", "Iniciar sistema con servidor existente"),
    ("2", "Detectar servidores locales"),
    ("3", "Asistente de instalación MySQL/MariaDB"),
    ("4", "Preparar base de datos y permisos"),
    ("5", "Aplicar migraciones"),
    ("6", "Diagnosticar errores"),
    ("7", "Iniciar demo privada MySQL 8.4"),
    ("8", "Ejecutar pruebas de la demo privada"),
    ("9", "Inicializar usuarios y roles de una base nueva"),
    ("10", "Simular flota en la demo privada"),
    ("11", "Administrar perfiles de conexión protegidos"),
    ("0", "Salir"),
)


def has_configuration(root):
    root = Path(root)
    return all((root / folder / ".env").is_file() for folder in ("backend", "frontend"))


def execute(root, args):
    """Sin shell ni secretos en argumentos; comparte la consola del usuario."""
    return subprocess.run([sys.executable, "-u", "-m", "scripts.iniciar", *args],
                          cwd=root, check=False).returncode


def confirmed(read, prompt):
    return read(prompt + " [s/N]: ").strip().lower() in {"s", "si", "sí"}


def guided_setup(root, invoke, read, write):
    write("Inicie MySQL/MariaDB desde su administrador (Laragon, XAMPP, etc.).")
    if invoke(["--detectar"]) != 0:
        return 1
    if not confirmed(read, "¿Preparar el servidor local que usted elija?"):
        return 0
    if invoke(["--preparar"]) != 0:
        return 1
    if invoke(["--migrar"]) != 0:
        return 1
    if confirmed(read, "¿Inicializar administrador y roles en una base nueva?"):
        if invoke(["--inicializar"]) != 0:
            return 1
    if confirmed(read, "¿Iniciar ahora el sistema con esta configuración?"):
        return invoke(["--existente"])
    return 0


def run_menu(root, invoke=None, read=input, write=print):
    if invoke is None:
        invoke = lambda args: execute(root, args)
    while True:
        try:
            write("\nFRÍO AUSTRAL TRACK | Administrador de inicio")
            write("Configuración local: " + ("archivos .env presentes" if has_configuration(root)
                                              else "pendiente o incompleta"))
            for number, label in OPTIONS:
                write(f"  {number:>2}. {label}")
            choice = read("Seleccione una opción: ").strip()
            if choice == "0":
                return 0
            if choice == "1":
                if has_configuration(root):
                    result = invoke(["--existente"])
                elif confirmed(read, "Falta configuración. ¿Abrir el asistente?"):
                    result = guided_setup(root, invoke, read, write)
                else:
                    continue
            elif choice == "2":
                result = invoke(["--detectar"])
            elif choice == "3":
                result = guided_setup(root, invoke, read, write)
            elif choice == "4":
                result = invoke(["--preparar"])
            elif choice == "5":
                result = invoke(["--migrar"])
            elif choice == "6":
                target = read("Diagnosticar [1] servidor existente / [2] demo privada: ").strip()
                if target not in {"1", "2"}:
                    write("Opción de diagnóstico no válida.")
                    continue
                result = invoke(["--diagnosticar", "existente" if target == "1" else "demo"])
            elif choice == "7":
                result = invoke(["--demo"])
            elif choice == "8":
                result = invoke(["--verificar"])
            elif choice == "9":
                result = invoke(["--inicializar"])
            elif choice == "10":
                result = invoke(["--simular"])
            elif choice == "11":
                result = invoke(["--perfiles"])
            else:
                write("Opción no válida.")
                continue
            if result:
                write(f"La operación terminó con código {result}. Revise el mensaje anterior o use el diagnóstico.")
        except (EOFError, KeyboardInterrupt):
            write("\nMenú cerrado.")
            return 0
