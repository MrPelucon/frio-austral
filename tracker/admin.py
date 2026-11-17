from django.contrib import admin
from .models import Truck, Route, Delivery, TemperatureReading, ThermalAlert, DeviceToken, AssistanceRequest, AuditEvent
for model in (Truck, Route, Delivery, TemperatureReading, ThermalAlert, DeviceToken, AssistanceRequest, AuditEvent):
    admin.site.register(model)
