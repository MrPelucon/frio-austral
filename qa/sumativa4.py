"""Aceptación de IS4 sobre MySQL privado y temporal. Ejecutar con python -m qa.sumativa4."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
import sys

from scripts.demo_mysql import find_server, running_mysql
from scripts.demo_profile import configure_django, load_profile

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "docs/is4/evidencias"


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="is4-") as tmp:
        directory = Path(tmp)
        profile = load_profile(directory)
        configure_django(directory, profile)
        os.environ.update(PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
        with running_mysql(find_server(), directory, profile):
            stages = [
                ("esquema", ["manage.py", "makemigrations", "--check", "--dry-run"]),
                ("django-mysql", ["manage.py", "test", "tracker", "api", "monitoring", "incidents", "accounts", "-v", "2", "--noinput"]),
                ("python", ["-m", "pytest", "-v", "-p", "no:cacheprovider", "tests"]),
            ]
            for name, args in stages:
                with (DEST / (name + ".txt")).open("w", encoding="utf-8") as out:
                    print("Windows | Python", sys.version, file=out)
                    print("python", " ".join(args), file=out, flush=True)
                    result = subprocess.run([sys.executable, *args], cwd=ROOT, stdout=out, stderr=subprocess.STDOUT)
                print(name, result.returncode, flush=True)
                if result.returncode:
                    return result.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
