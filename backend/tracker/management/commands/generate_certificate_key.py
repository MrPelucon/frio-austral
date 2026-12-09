from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from friotrack.certificate_signing import generate_private_key_file


class Command(BaseCommand):
    help = "Genera una clave privada Ed25519 para firmar manifiestos de certificados."

    def add_arguments(self, parser):
        parser.add_argument("--output", required=True, help="Ruta absoluta fuera del repositorio.")
        parser.add_argument("--confirm", action="store_true")

    def handle(self, *args, **options):
        if not options["confirm"]:
            raise CommandError("Confirme la creación de clave con --confirm.")
        path = Path(options["output"]).expanduser().resolve()
        try:
            path.relative_to(settings.REPO_DIR.resolve())
        except ValueError:
            pass
        else:
            raise CommandError("La clave privada debe guardarse fuera del repositorio.")
        try:
            fingerprint = generate_private_key_file(path)
        except FileExistsError as exc:
            raise CommandError("El archivo ya existe; no se sobrescribió.") from exc
        self.stdout.write(self.style.SUCCESS(
            f"Clave Ed25519 creada fuera del repositorio. Huella pública SHA-256: {fingerprint}. "
            "Proteja el archivo y configure FRIOTRACK_CERTIFICATE_SIGNING_KEY_FILE."
        ))
