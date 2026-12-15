"""Reejecuta la aceptación local sobre la demo multimotor aislada.

No sobrescribe las evidencias históricas firmadas de la entrega.
"""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    return subprocess.run([sys.executable, "-m", "scripts.iniciar", "--verificar"],
                          cwd=ROOT, check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
