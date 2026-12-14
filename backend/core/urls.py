from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from django.views.generic.base import RedirectView
from tracker import views
from tracker.orders import orders
from accounts.recovery import RecoverPassword, ConfirmPassword
from django.views.generic import TemplateView

from accounts.forms import AdminMFAAuthenticationForm, MFAAuthenticationForm

admin.site.login_form = AdminMFAAuthenticationForm
admin.site.login_template = "tracker/login.html"

urlpatterns = [
    path("api/auth/", include(("accounts.urls", "accounts"), namespace="auth")),
    path("api/v1/auth/", include(("accounts.urls", "accounts"), namespace="auth_v1")),
    path("api/v1/", include("api.urls")),
    path("admin/", admin.site.urls),
    path("login/", auth_views.LoginView.as_view(template_name="tracker/login.html", authentication_form=MFAAuthenticationForm), name="login"),
    path("recuperar/", RecoverPassword.as_view(extra_context={"stage": "request"}), name="recovery_request"),
    path("recuperar/enviado/", TemplateView.as_view(template_name="accounts/recovery.html", extra_context={"stage": "sent"}), name="recovery_sent"),
    path("recuperar/listo/", TemplateView.as_view(template_name="accounts/recovery.html", extra_context={"stage": "complete"}), name="recovery_complete"),
    path("recuperar/<uidb64>/<token>/", ConfirmPassword.as_view(), name="recovery_confirm"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", views.home, name="home"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("pedidos/", orders, name="orders"),
    path("conductor/", views.driver_home, name="driver_home"),
    path("conductor/lectura/", views.record_reading, name="record_reading"),
    path("conductor/entrega/<int:pk>/", views.update_delivery, name="update_delivery"),
    path("evidencia/<int:pk>/", views.private_evidence, name="private_evidence"),
    path("certificado/<int:pk>/", views.certificate_pdf, name="certificate_pdf"),
    path("auxilio/<int:pk>/", views.request_assistance, name="request_assistance"),
    path("api/health/", views.health, name="health"),
    path("api/status/", views.status_api, name="status_api"),
    path("api/driver/status/", views.driver_status_api, name="driver_status_api"),
    path("api/ingest/", views.ingest_api, name="ingest_api"),
    path("api/alerts/", views.alert_api, name="alert_api"),
]
