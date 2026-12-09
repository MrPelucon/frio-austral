"""Crea un entorno Python privado con una ruta corta para las dependencias en Windows."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import venv

from scripts.demo_profile import exclusive


def main():
    if sys.version_info < (3, 10):
        raise RuntimeError("Instale Python 3.10 o posterior. Se recomienda Python 3.12.")
    project = Path(__file__).resolve().parents[1]
    identity = f"{os.path.normcase(str(project))}|{sys.version_info.major}.{sys.version_info.minor}"
    key = hashlib.sha256(identity.encode()).hexdigest()[:16]
    folder = Path(os.environ["LOCALAPPDATA"]) / "FrioAustralTrack" / "py" / key
    python = folder / "Scripts" / "python.exe"
    with exclusive(folder):
        marker = folder / ".creado"
        if not (marker.is_file() and python.is_file()):
            print("Preparando el entorno de Python para esta copia…", flush=True)
            venv.EnvBuilder(with_pip=True).create(folder)
            marker.touch()
    child = subprocess.Popen([str(python), "-u", "-m", "scripts.iniciar", *sys.argv[1:]], cwd=project)
    try:
        return child.wait()
    except KeyboardInterrupt:
        # Windows también entrega Ctrl+C al proceso hijo, que cierra su instancia MySQL.
        return child.wait()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
