"""Configuración base de Frío-Austral Track. Los secretos se cargan desde el entorno."""
import os
from datetime import timedelta
import sys
from pathlib import Path
from urllib.parse import urlparse

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BASE_DIR.parent
# friotrack contiene funciones compartidas por el cliente offline y Django.
if str(REPO_DIR) not in sys.path:
    sys.path.insert(0, str(REPO_DIR))
try:
    from dotenv import load_dotenv
except ModuleNotFoundError as exc:
    if exc.name != "dotenv" or (BASE_DIR / ".env").exists():
        raise ImproperlyConfigured(
            "Instale python-dotenv para cargar backend/.env o configure las variables de entorno."
        ) from exc
else:
    load_dotenv(BASE_DIR / ".env", override=False)


def required(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise ImproperlyConfigured(f"Configure {name} en backend/.env o en el entorno")
    return value


def flag(name, default=False):
    value = os.environ.get(name, "1" if default else "0").lower()
    if value not in {"0", "1", "true", "false"}:
        raise ImproperlyConfigured(f"{name} debe ser 0, 1, true o false")
    return value in {"1", "true"}


def csv(name, default=""):
    return [value.strip() for value in os.environ.get(name, default).split(",") if value.strip()]


DEBUG = flag("DJANGO_DEBUG")
SECRET_KEY = required("DJANGO_SECRET_KEY")
if len(SECRET_KEY) < 50:
    raise ImproperlyConfigured("DJANGO_SECRET_KEY debe tener al menos 50 caracteres aleatorios")
ALLOWED_HOSTS = csv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
if "*" in ALLOWED_HOSTS:
    raise ImproperlyConfigured("No se permiten hosts comodín")
CORS_ALLOWED_ORIGINS = csv("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_ALL_ORIGINS = False
CORS_URLS_REGEX = r"^/api/.*$"
CORS_ALLOW_CREDENTIALS = True
# Cookie Lax: frontend y API deben compartir sitio (en local, el mismo host).
CSRF_TRUSTED_ORIGINS = csv("CSRF_TRUSTED_ORIGINS")
if DEBUG:
    CSRF_TRUSTED_ORIGINS = list(set(CSRF_TRUSTED_ORIGINS + CORS_ALLOWED_ORIGINS))
CSRF_FAILURE_VIEW = "accounts.views.csrf_failure"
# Limitar cuerpos JSON y formularios antes de su procesamiento.
DATA_UPLOAD_MAX_MEMORY_SIZE = 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 1024 * 1024
DATA_UPLOAD_MAX_NUMBER_FIELDS = 2000
EMAIL_TIMEOUT = 10
INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    "corsheaders", "rest_framework", "rest_framework_simplejwt.token_blacklist",
    "tracker", "api", "fleet", "monitoring", "incidents", "accounts",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "core.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"], "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.debug", "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth", "django.contrib.messages.context_processors.messages",
        "tracker.context_processors.user_flags",
    ]},
}]
WSGI_APPLICATION = "core.wsgi.application"
ASGI_APPLICATION = "core.asgi.application"
DB_ENGINE = os.environ.get("DB_ENGINE", "mysql").lower()
DB_SSL_CA = os.environ.get("DB_SSL_CA", "").strip()
if DB_ENGINE == "mysql":
    mysql_options = {"charset": "utf8mb4", "init_command": "SET sql_mode='STRICT_TRANS_TABLES'"}
    if DB_SSL_CA:
        mysql_options["ssl"] = {"ca": DB_SSL_CA}
        mysql_options["ssl_mode"] = "VERIFY_IDENTITY"
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": required("DB_NAME"),
        "USER": required("DB_USER"),
        "PASSWORD": required("DB_PASSWORD"),
        "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
        "PORT": os.environ.get("DB_PORT", "3306"),
        "OPTIONS": mysql_options,
        "CONN_MAX_AGE": 60,
        "CONN_HEALTH_CHECKS": True,
    }}
elif DB_ENGINE == "sqlite" and DEBUG:
    # Compatibilidad explícita con el prototipo anterior. No es la BD de entrega.
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("SQLITE_PATH") or REPO_DIR / "db.sqlite3",
    }}
else:
    raise ImproperlyConfigured("DB_ENGINE debe ser mysql; sqlite solo se admite con DEBUG=1")

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "accounts.authentication.SessionJWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_RENDERER_CLASSES": ("rest_framework.renderers.JSONRenderer",),
    "DEFAULT_PARSER_CLASSES": ("rest_framework.parsers.JSONParser",),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 10,
    "DEFAULT_THROTTLE_RATES": {"auth_login": "10/min", "auth_refresh": "60/min", "mfa_enroll": "8/min"},
}
REDIS_URL = os.environ.get("REDIS_URL", "").strip()
redis_endpoint = urlparse(REDIS_URL)
if DEBUG:
    CACHES = {"default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "frio-austral-local",
    }}
elif redis_endpoint.scheme == "rediss" and redis_endpoint.hostname and redis_endpoint.password:
    CACHES = {"default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
        "KEY_PREFIX": "frio-austral",
    }}
else:
    raise ImproperlyConfigured(
        "Producción requiere REDIS_URL rediss:// con host y credencial para límites compartidos."
    )
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=5),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "CHECK_REVOKE_TOKEN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "UPDATE_LAST_LOGIN": False,
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LANGUAGE_CODE = "es-cl"
TIME_ZONE = "America/Santiago"
USE_I18N = True
USE_TZ = True
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_ROOT = REPO_DIR / "private_uploads"  # Conservar evidencias locales del prototipo.
MEDIA_URL = "/archivos-privados-no-publicos/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "login"
EMAIL_BACKEND = os.environ.get("DJANGO_EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
PASSWORD_RESET_TIMEOUT = 1800
RECOVERY_DOMAIN = os.environ.get("FRIOTRACK_RECOVERY_DOMAIN") or ("127.0.0.1:8000" if DEBUG else next(iter(ALLOWED_HOSTS), "localhost"))
PANEL_URL = os.environ.get("FRIOTRACK_PANEL_URL") or (CORS_ALLOWED_ORIGINS[0] if CORS_ALLOWED_ORIGINS else "/login/")
EMAIL_FILE_PATH = os.environ.get("FRIOTRACK_MAILBOX")
EMAIL_HOST = os.environ.get("EMAIL_HOST", "localhost")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_USE_TLS = flag("EMAIL_USE_TLS", True)
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "noreply@friotrack.example.invalid")
OPERATIONS_EMAIL = os.environ.get("OPERATIONS_EMAIL", "operaciones@example.invalid")
MFA_REQUIRED_ROLES = csv("MFA_REQUIRED_ROLES")
MFA_ENCRYPTION_KEY = os.environ.get("MFA_ENCRYPTION_KEY") or SECRET_KEY
if len(MFA_ENCRYPTION_KEY) < 32:
    raise ImproperlyConfigured("MFA_ENCRYPTION_KEY debe tener al menos 32 caracteres")
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
SECURE_SSL_REDIRECT = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = flag("DJANGO_HSTS_INCLUDE_SUBDOMAINS")
SECURE_HSTS_PRELOAD = False  # Activar solo tras verificar el dominio y sus subdominios.
if flag("DJANGO_TRUST_PROXY") and not DEBUG:
    # Confiar solo si el servicio acepta tráfico exclusivamente desde el balanceador TLS.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

if not DEBUG:
    required_mfa_roles = {"administrador", "gerente", "encargado_operaciones"}
    if not ALLOWED_HOSTS or set(ALLOWED_HOSTS).issubset({"localhost", "127.0.0.1"}):
        raise ImproperlyConfigured("Producción requiere DJANGO_ALLOWED_HOSTS con el dominio real.")
    if not required_mfa_roles.issubset(set(MFA_REQUIRED_ROLES)):
        raise ImproperlyConfigured(
            "Producción requiere MFA_REQUIRED_ROLES para administrador, gerente y encargado_operaciones."
        )
    if not os.environ.get("MFA_ENCRYPTION_KEY", "").strip():
        raise ImproperlyConfigured("Producción requiere una MFA_ENCRYPTION_KEY independiente.")
    if MFA_ENCRYPTION_KEY == SECRET_KEY:
        raise ImproperlyConfigured("MFA_ENCRYPTION_KEY debe ser distinta de DJANGO_SECRET_KEY.")
    if not DB_SSL_CA or not Path(DB_SSL_CA).is_file():
        raise ImproperlyConfigured("Producción requiere DB_SSL_CA apuntando al certificado TLS de MySQL.")
    if not CORS_ALLOWED_ORIGINS or any(not origin.startswith("https://") for origin in CORS_ALLOWED_ORIGINS):
        raise ImproperlyConfigured("Producción requiere CORS_ALLOWED_ORIGINS explícitos con HTTPS.")
    if not CSRF_TRUSTED_ORIGINS or any(not origin.startswith("https://") for origin in CSRF_TRUSTED_ORIGINS):
        raise ImproperlyConfigured("Producción requiere CSRF_TRUSTED_ORIGINS explícitos con HTTPS.")
    if EMAIL_BACKEND == "django.core.mail.backends.console.EmailBackend":
        raise ImproperlyConfigured("Producción requiere un backend SMTP real para notificaciones.")
    if not EMAIL_HOST or not EMAIL_HOST_USER or not EMAIL_HOST_PASSWORD or not EMAIL_USE_TLS:
        raise ImproperlyConfigured("Producción requiere SMTP autenticado con TLS.")
    if any(".invalid" in value or "example." in value for value in (DEFAULT_FROM_EMAIL, OPERATIONS_EMAIL)):
        raise ImproperlyConfigured("Configure direcciones reales de remitente y operaciones.")
