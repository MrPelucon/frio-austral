from django.contrib import admin
from common.admin import HistoryAdmin
from .models import AccessSession

# La revocación se realiza por el servicio de autenticación, no por edición manual.
admin.site.register(AccessSession, HistoryAdmin)
