"""Inicio de Django y Vite en consolas independientes de Windows."""
from pathlib import Path
import os
import shutil
import socket
import subprocess
import sys
import time
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler
import json
import webbrowser
from scripts.local_setup import effective_backend_config, check_frontend
from scripts.local_policy import validate_local

ROOT = Path(__file__).resolve().parents[1]
BACKEND = "http://127.0.0.1:8000/api/v1/health/"
FRONTEND = "http://127.0.0.1:5173/"


def port_available(port):
    with socket.socket() as probe:
        try:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            probe.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def wait_ready(url, process, timeout=45):
    opener = build_opener(ProxyHandler({}), NoRedirect())
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return False
        try:
            with opener.open(url, timeout=1) as response:
                if response.status == 200:
                    if url != BACKEND:
                        return True
                    if json.loads(response.read(4096)) == {"status": "ok", "system": "friotrack"}:
                        return True
        except (OSError, ValueError):
            pass
        time.sleep(.5)
    return False


def serve(service):
    if service == "backend":
        command = [sys.executable, "manage.py", "runserver", "127.0.0.1:8000", "--noreload"]
        directory = ROOT
    elif service == "frontend":
        # Argumentos fijos; el usuario no proporciona comandos de shell.
        command = [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", "npm.cmd run dev"]
        directory = ROOT / "frontend"
    elif service == "simulator":
        command = [sys.executable, "-u", "manage.py", "simulate_live", "--demo", "--interval", "15", "--move"]
        directory = ROOT
    else:
        return 1
    print("Frio-Austral Track - " + service)
    result = subprocess.run(command, cwd=directory).returncode
    if result:
        print("El servicio se detuvo con codigo " + str(result))
        input("Presione Enter para cerrar esta ventana.")
    return result


def launch(service):
    return subprocess.Popen([sys.executable, "-m", "scripts.local_start", "--service", service],
                            cwd=ROOT, creationflags=subprocess.CREATE_NEW_CONSOLE)


def main(simulate=False):
    if os.name != "nt":
        raise RuntimeError("Este lanzador esta disenado para Windows.")
    for path in (ROOT / "backend/.env", ROOT / "frontend/.env", ROOT / "frontend/node_modules/.bin/vite.cmd"):
        if not path.is_file():
            raise RuntimeError("Falta " + str(path.relative_to(ROOT)) + "; ejecute SETUP.bat.")
    validate_local(effective_backend_config())
    check_frontend()
    if not shutil.which("npm.cmd"):
        raise RuntimeError("npm no esta en PATH.")
    for port in (8000, 5173):
        if not port_available(port):
            raise RuntimeError("El puerto " + str(port) + " esta ocupado. Cierre el servicio anterior; no se finalizan procesos ajenos.")
    for args in (["check", "--database", "default"], ["migrate", "--check"]):
        subprocess.run([sys.executable, "manage.py", *args], cwd=ROOT, check=True)
    backend = launch("backend")
    if not wait_ready(BACKEND, backend):
        raise RuntimeError("Django no respondio en /api/v1/health/. Revise su ventana y cierre el servicio antes de reintentar.")
    frontend = launch("frontend")
    if not wait_ready(FRONTEND, frontend):
        raise RuntimeError("Vite no respondio. Revise y cierre las ventanas de Django y React antes de reintentar.")
    if simulate:
        launch("simulator")
        print("Simulador demo en consola independiente; Ctrl+C para detenerlo.")
    print("Django y React disponibles. Cierre las ventanas o use Ctrl+C para detenerlos.")
    print(FRONTEND)
    if not webbrowser.open(FRONTEND):
        print("Abra manualmente " + FRONTEND)


if __name__ == "__main__":
    try:
        if len(sys.argv) == 3 and sys.argv[1] == "--service":
            sys.exit(serve(sys.argv[2]))
        if sys.argv[1:] not in ([], ["--simular"]):
            raise RuntimeError("Uso: INICIAR.bat [--simular]")
        main(simulate="--simular" in sys.argv[1:])
    except (RuntimeError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        print("No se pudo iniciar el proyecto: " + str(exc))
        sys.exit(1)
