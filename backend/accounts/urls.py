from django.urls import path
from .enrollment import Enrollment
from .views import CSRFView, LoginView, RefreshView, LogoutView, MeView
from .management_views import RoleListView, RoleDetailView, UserListView, UserDetailView, PermissionCatalogView

urlpatterns = [
    path("mfa/", Enrollment.as_view(), name="auth_mfa"),
    path("csrf/", CSRFView.as_view(), name="auth_csrf"),
    path("login/", LoginView.as_view(), name="auth_login"),
    path("refresh/", RefreshView.as_view(), name="auth_refresh"),
    path("logout/", LogoutView.as_view(), name="auth_logout"),
    path("me/", MeView.as_view(), name="auth_me"),
    path("permissions/", PermissionCatalogView.as_view(), name="auth_permissions"),
    path("roles/", RoleListView.as_view(), name="auth_roles"),
    path("roles/<int:pk>/", RoleDetailView.as_view(), name="auth_role_detail"),
    path("users/", UserListView.as_view(), name="auth_users"),
    path("users/<int:pk>/", UserDetailView.as_view(), name="auth_user_detail"),
]
