from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from tracker.security import is_driver, mint_device_token
from accounts.permissions import allowed

class Command(BaseCommand):
    help = "Genera token aleatorio para cliente SQLite offline (imprime una sola vez)"
    def add_arguments(self, parser):
        parser.add_argument("--user", default="hernan")
    def handle(self, *args, **opts):
        try: user = get_user_model().objects.get(username=opts["user"])
        except get_user_model().DoesNotExist as ex: raise CommandError("Usuario no existe") from ex
        if not (is_driver(user) and allowed(user, "operate_own_routes") and allowed(user, "register_readings")):
            raise CommandError("Usuario sin permisos de operación y registro")
        token = mint_device_token(user)
        self.stdout.write("TOKEN (copiar en el cliente, no subir a Git):")
        self.stdout.write(token)
