from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError
from accounts.roles import seed_roles


class Command(BaseCommand):
    help = "Otorga explícitamente el rol administrador de negocio a un usuario existente."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--confirm", action="store_true")

    def handle(self, *args, **options):
        if not options["confirm"]:
            raise CommandError("Confirme el otorgamiento de acceso con --confirm.")
        user = get_user_model().objects.filter(username=options["username"], is_active=True).first()
        if not user:
            raise CommandError("Usuario activo no encontrado.")
        if not Group.objects.filter(name="administrador", permissions__codename="manage_access",
                                    permissions__content_type__app_label="accounts").exists():
            raise CommandError("Ejecute seed_roles primero.")
        user.groups.add(Group.objects.get(name="administrador"))
        self.stdout.write(self.style.SUCCESS("Rol administrador otorgado; no se concedió is_staff ni is_superuser."))
