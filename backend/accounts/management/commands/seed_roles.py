from django.core.management.base import BaseCommand
from accounts.roles import seed_roles


class Command(BaseCommand):
    help = "Aplica los permisos iniciales de los perfiles (operación aditiva explícita)."

    def handle(self, *args, **options):
        seed_roles()
        self.stdout.write(self.style.SUCCESS("Roles iniciales configurados."))
