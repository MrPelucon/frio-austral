import uuid
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="AccessSession",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("refresh_jti", models.CharField(max_length=255, unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("expires_at", models.DateTimeField()),
                ("revoked_at", models.DateTimeField(blank=True, null=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="jwt_sessions", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "permissions": (("manage_access","Administrar usuarios y roles operacionales"),("view_fleet","Consultar panel general de flota"),("view_all_routes","Consultar todas las rutas"),("view_own_routes","Consultar rutas asignadas"),("operate_own_routes","Operar rutas propias del día"),("manage_fleet","Administrar flota y sedes"),("manage_monitoring","Administrar sensores y asignaciones"),("register_readings","Registrar mediciones autorizadas"),("manage_incidents","Atender y resolver incidencias"),("add_incident_action","Registrar acciones y observaciones"),("request_assistance","Solicitar asistencia operativa")),
                "indexes": [models.Index(fields=["user", "expires_at"], name="ix_access_user_exp")],
            },
        ),
    ]
