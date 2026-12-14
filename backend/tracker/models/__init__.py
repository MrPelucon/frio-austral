"""Importaciones compatibles con el código y migraciones de la app tracker."""
from .fleet import Truck
from .logistics import Route, Delivery, OrderLine
from .telemetry import TemperatureReading, ThermalAlert
from .security import DeviceToken, AssistanceRequest, AuditEvent

__all__ = ["Truck", "Route", "Delivery", "OrderLine", "TemperatureReading", "ThermalAlert",
           "DeviceToken", "AssistanceRequest", "AuditEvent"]
