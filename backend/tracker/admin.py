from django.contrib import admin
from common.admin import HistoryAdmin
from .models import Truck, Route, Delivery, TemperatureReading, ThermalAlert, DeviceToken, AssistanceRequest, AuditEvent

for model in (Truck, Route, Delivery, DeviceToken):
    admin.site.register(model)
for model in (TemperatureReading, ThermalAlert, AssistanceRequest, AuditEvent):
    admin.site.register(model, HistoryAdmin)
