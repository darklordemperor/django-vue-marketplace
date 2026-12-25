"""Production settings. Refuses to start when a required value is missing or a known default."""

import os

from django.core.exceptions import ImproperlyConfigured

from config.settings.base import *  # noqa: F403
from config.settings.base import DATABASES, env_bool, env_list
from shared_kernel.infrastructure.observability import json_logging_config

_KNOWN_DEFAULTS = {
    "replace-with-random-50-char-secret-in-local-env",
    "insecure-dev-fallback-key-override-via-env-file-for-django-6",
    "change_me_local_dev_only",
    "local_dev_pg18_marketplace_pwd",
}


def _required(name: str, *, min_length: int = 1) -> str:
    value = os.getenv(name, "").strip()
    if len(value) < min_length:
        raise ImproperlyConfigured(
            f"{name} must be set to at least {min_length} character(s) in production."
        )
    if value in _KNOWN_DEFAULTS:
        raise ImproperlyConfigured(f"{name} still has its public example value.")
    return value


DEBUG = False
SECRET_KEY = _required("DJANGO_SECRET_KEY", min_length=50)
_required("DJANGO_ALLOWED_HOSTS")
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")

FRONTEND_BASE_URL = _required("FRONTEND_BASE_URL").rstrip("/")
_required("EMAIL_HOST")
DEFAULT_FROM_EMAIL = _required("DEFAULT_FROM_EMAIL")

if _required("PAYMENT_PROVIDER") == "stripe":
    _required("STRIPE_WEBHOOK_SECRET")
elif not env_bool("ALLOW_SIMULATED_PAYMENTS", default=False):
    raise ImproperlyConfigured(
        "Simulated payments let anyone mark an order as paid. Set PAYMENT_PROVIDER=stripe, or "
        "ALLOW_SIMULATED_PAYMENTS=true for a demo."
    )

DATABASES["default"]["PASSWORD"] = _required("POSTGRES_PASSWORD")
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True

LOGGING = json_logging_config(os.getenv("LOG_LEVEL", "INFO"))
# Celery would otherwise replace this with its own plain text logs
CELERY_WORKER_HIJACK_ROOT_LOGGER = False
CELERY_WORKER_REDIRECT_STDOUTS = False

# Set DJANGO_HTTPS=false only to try the production build on a machine without a certificate
_HTTPS = env_bool("DJANGO_HTTPS", default=True)
SECURE_SSL_REDIRECT = _HTTPS
SECURE_REDIRECT_EXEMPT = [r"^health/$", r"^metrics$"]
SESSION_COOKIE_SECURE = _HTTPS
CSRF_COOKIE_SECURE = _HTTPS
SECURE_HSTS_SECONDS = int(os.getenv("DJANGO_HSTS_SECONDS", "3600")) if _HTTPS else 0
if env_bool("DJANGO_BEHIND_TLS_PROXY", default=False):
    # Only safe when the proxy always overwrites this header
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
