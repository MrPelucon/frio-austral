from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import health
from .orders import Orders, OrderRoutes
from .dashboard import DashboardView
from .notifications import NotificationView
from accounts.route_views import RouteListView, RouteDetailView
from fleet.drivers import Drivers
from fleet.views import BranchViewSet, TruckViewSet
from monitoring.views import SensorViewSet, AssignmentViewSet, ReadingViewSet, AlertViewSet
from incidents.views import IncidentViewSet

router = DefaultRouter()
router.register("branches", BranchViewSet, basename="branch")
router.register("trucks", TruckViewSet, basename="truck")
router.register("sensors", SensorViewSet, basename="sensor")
router.register("assignments", AssignmentViewSet, basename="assignment")
router.register("readings", ReadingViewSet, basename="reading")
router.register("alerts", AlertViewSet, basename="alert")
router.register("incidents", IncidentViewSet, basename="incident")

urlpatterns = [
    path("health/", health, name="api_v1_health"),
    path("drivers/", Drivers.as_view(), name="drivers"),
    path("orders/", Orders.as_view(), name="api_orders"),
    path("orders/routes/", OrderRoutes.as_view(), name="api_order_routes"),
    path("routes/", RouteListView.as_view(), name="api_routes"),
    path("routes/<int:pk>/", RouteDetailView.as_view(), name="api_route_detail"),
    path("dashboard/", DashboardView.as_view(), name="api_dashboard"),
    path("notifications/", NotificationView.as_view(), name="api_notifications"),
    path("", include(router.urls)),
]
