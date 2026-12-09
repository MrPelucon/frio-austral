"""Procesos de la aplicación ligados a la ventana del lanzador de Windows."""
from contextlib import ExitStack
import json
import os
import threading
import socket
import subprocess
import sys
import time
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler
import webbrowser
from pathlib import Path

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


def wait_ready(url, process):
    opener = build_opener(ProxyHandler({}), NoRedirect())
    deadline = time.monotonic() + 60
    while process.poll() is None and time.monotonic() < deadline:
        try:
            with opener.open(url, timeout=1) as response:
                if response.status == 200 and (url == FRONTEND or
                   json.loads(response.read(4096)) == {"status": "ok", "system": "friotrack"}):
                    return
        except (OSError, ValueError):
            pass
        time.sleep(.3)
    raise RuntimeError("El servicio no respondió en " + url)


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def serve(directory, simulate, open_browser, banner):
    for port in (8000, 5173):
        if not port_available(port):
            raise RuntimeError(f"El puerto {port} está ocupado. Cierre la otra instancia y vuelva a iniciar.")
    log_path = directory / "servicios.log"
    with ExitStack() as stack:
        log = stack.enter_context(log_path.open("w", encoding="utf8"))
        processes = []

        def launch(command, cwd):
            process = subprocess.Popen(command, cwd=cwd, stdout=log, stderr=subprocess.STDOUT)
            stack.callback(stop, process)
            processes.append(process)
            return process

        try:
            wait_ready(BACKEND, launch([sys.executable, "manage.py", "runserver", "127.0.0.1:8000", "--noreload"], ROOT))
            wait_ready(FRONTEND, launch(["node", "node_modules/vite/bin/vite.js", "--host", "127.0.0.1",
                                        "--port", "5173", "--strictPort"], ROOT / "frontend"))
            if simulate:
                launch([sys.executable, "-u", "manage.py", "simulate_live", "--demo", "--interval", "15", "--move"], ROOT)
            print(f"\nFrío-Austral Track   |   {FRONTEND}")
            banner()
            print("\nMantén esta ventana abierta. Presiona Enter o Ctrl+C para detener el sistema.", flush=True)
            finished = threading.Event()
            def wait_for_enter():
                try:
                    if os.read(sys.stdin.fileno(), 1) in (b"\r", b"\n"):
                        finished.set()
                except (OSError, ValueError):
                    pass
            threading.Thread(target=wait_for_enter, daemon=True).start()
            if open_browser:
                webbrowser.open(FRONTEND)
            while all(process.poll() is None for process in processes):
                if finished.wait(.4):
                    return
            raise RuntimeError("Uno de los servicios se detuvo.")
        except RuntimeError as exc:
            raise RuntimeError(f"{exc} Detalle en {log_path}") from exc
