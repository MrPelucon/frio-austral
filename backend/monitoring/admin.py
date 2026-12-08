from django.contrib import admin
from common.admin import HistoryAdmin
from .models import Sensor, SensorAssignment

admin.site.register(Sensor)
admin.site.register(SensorAssignment, HistoryAdmin)
