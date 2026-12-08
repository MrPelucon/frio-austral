from django.contrib import admin
from common.admin import HistoryAdmin
from .models import Incident, CorrectiveAction

admin.site.register(Incident, HistoryAdmin)
admin.site.register(CorrectiveAction, HistoryAdmin)
