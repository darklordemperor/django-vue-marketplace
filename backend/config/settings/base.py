"""Base Django 6.1 settings for the Modular Monolith."""

import os
from datetime import timedelta
from pathlib import Path
from typing import Any

from celery.schedules import crontab
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
REPO_ROOT = BASE_DIR.parent

load_dotenv(REPO_ROOT / ".env")


def env_bool(name: str, *, default: bool) -> bool:
    raw = os.getenv(name, "").strip().lower()
    return raw in {"1", "true", "yes"} if raw else default


def env_list(name: str, default: str = "") -> list[str]:
    return [part.strip() for part in os.getenv(name, default).split(",") if part.strip()]


# No fallback here: Django refuses to start with an empty key, and only local.py and test.py
# supply a development one
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")
DEBUG = env_bool("DJANGO_DEBUG", default=False)

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    # Third-party
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "django_filters",
    "drf_spectacular",
    # Domain modules (Modular Monolith bounded contexts)
    "apps.accounts.apps.AccountsConfig",
    "apps.vendors.apps.VendorsConfig",
    "apps.catalog.apps.CatalogConfig",
    "apps.inventory.apps.InventoryConfig",
    "apps.cart.apps.CartConfig",
    "apps.orders.apps.OrdersConfig",
    "apps.payments.apps.PaymentsConfig",
    "apps.reviews.apps.ReviewsConfig",
    "apps.notifications.apps.NotificationsConfig",
    "apps.payouts.apps.PayoutsConfig",
    "apps.audit.apps.AuditConfig",
]

MIDDLEWARE = [
    "shared_kernel.presentation.observability.ObservabilityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB", "marketplace_db"),
        "USER": os.getenv("POSTGRES_USER", "marketplace_user"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", "local_dev_pg18_marketplace_pwd"),
        "HOST": os.getenv("POSTGRES_HOST", "127.0.0.1"),
        "PORT": os.getenv("POSTGRES_PORT", "5434"),
        "CONN_MAX_AGE": int(os.getenv("DB_CONN_MAX_AGE", "60")),
        # One stuck request must not make everyone else wait forever. 0 switches a limit off.
        "OPTIONS": {
            "options": " ".join(
                f"-c {name}={os.getenv(variable, default)}"
                for name, variable, default in (
                    ("lock_timeout", "DB_LOCK_TIMEOUT_MS", "5000"),
                    ("statement_timeout", "DB_STATEMENT_TIMEOUT_MS", "30000"),
                    ("idle_in_transaction_session_timeout", "DB_IDLE_TIMEOUT_MS", "60000"),
                )
            )
        },
    }
}

AUTH_USER_MODEL = "accounts.UserModel"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

CORS_ALLOWED_ORIGINS = env_list(
    "CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
)
CORS_ALLOW_CREDENTIALS = True

REST_FRAMEWORK: dict[str, Any] = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.OrderingFilter",
        "rest_framework.filters.SearchFilter",
    ),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    # Only views that set throttle_scope are limited
    "DEFAULT_THROTTLE_CLASSES": ("rest_framework.throttling.ScopedRateThrottle",),
    "DEFAULT_THROTTLE_RATES": {
        "auth_login": os.getenv("THROTTLE_AUTH_LOGIN", "20/min"),
        "auth_register": os.getenv("THROTTLE_AUTH_REGISTER", "20/hour"),
        "auth_refresh": os.getenv("THROTTLE_AUTH_REFRESH", "120/min"),
        "auth_password_reset": os.getenv("THROTTLE_AUTH_PASSWORD_RESET", "10/hour"),
        "auth_password_change": os.getenv("THROTTLE_AUTH_PASSWORD_CHANGE", "10/hour"),
        "auth_email": os.getenv("THROTTLE_AUTH_EMAIL", "60/hour"),
        "coupon_preview": os.getenv("THROTTLE_COUPON_PREVIEW", "30/min"),
        "payment": os.getenv("THROTTLE_PAYMENT", "30/min"),
    },
    # How many proxies in front of Django may be trusted to report the caller's IP address.
    # At 0 the X-Forwarded-For header is ignored, so it can't be faked to dodge a limit.
    "NUM_PROXIES": int(os.getenv("DJANGO_NUM_PROXIES", "0")),
    "EXCEPTION_HANDLER": "shared_kernel.presentation.exception_handler.custom_exception_handler",
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
    # Reject tokens issued before the last password change
    "CHECK_REVOKE_TOKEN": True,
}

# Links in account emails open the Vue app
FRONTEND_BASE_URL = os.getenv("FRONTEND_BASE_URL", "http://127.0.0.1:5173").rstrip("/")
PASSWORD_RESET_TIMEOUT = 60 * 60  # seconds a reset link stays valid
EMAIL_VERIFICATION_TIMEOUT = 60 * 60 * 24 * 3

DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "DVM Marketplace <no-reply@localhost>")
MAILERS: dict[str, dict[str, Any]] = {
    "default": {
        "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        "OPTIONS": {
            "host": os.getenv("EMAIL_HOST", "localhost"),
            "port": int(os.getenv("EMAIL_PORT", "25")),
            "username": os.getenv("EMAIL_HOST_USER", ""),
            "password": os.getenv("EMAIL_HOST_PASSWORD", ""),
            "use_tls": env_bool("EMAIL_USE_TLS", default=False),
            "timeout": 10,
        },
    }
}

REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6380/0")

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
    }
}

CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
# Every task can safely run twice, so a task is only removed from the queue once it is done
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True
CELERY_TASK_IGNORE_RESULT = True
CELERY_TASK_TIME_LIMIT = 600
# A web request must not hang while Redis is down
CELERY_BROKER_TRANSPORT_OPTIONS = {"socket_connect_timeout": 2, "socket_timeout": 10}
CELERY_TASK_PUBLISH_RETRY_POLICY = {"max_retries": 1, "interval_start": 0.2}
_SWEEP_EVERY_MINUTE: dict[str, Any] = {
    "schedule": 60.0,
    # Runs missed while no worker was up are dropped instead of piling up
    "options": {"expires": 55},
}
_NIGHTLY: dict[str, Any] = {"options": {"expires": 3600}}
CELERY_BEAT_SCHEDULE = {
    "expire-overdue-unpaid-orders-every-60s": {
        "task": "orders.expire_overdue_orders",
        **_SWEEP_EVERY_MINUTE,
    },
    "redeliver-outbox-events-every-60s": {
        "task": "notifications.redeliver_outbox_events",
        **_SWEEP_EVERY_MINUTE,
    },
    "retry-unsent-refunds-every-60s": {
        "task": "payments.retry_unsent_refunds",
        **_SWEEP_EVERY_MINUTE,
    },
    "requeue-stalled-csv-imports-every-60s": {
        "task": "catalog.requeue_stalled_csv_imports",
        **_SWEEP_EVERY_MINUTE,
    },
    "retry-unsent-emails-every-60s": {
        "task": "notifications.retry_unsent_emails",
        **_SWEEP_EVERY_MINUTE,
    },
    "delete-expired-sign-ins-nightly": {
        "task": "accounts.delete_expired_sign_ins",
        "schedule": crontab(hour=20, minute=10),  # 03:10 in Thailand
        **_NIGHTLY,
    },
    "delete-old-outbox-events-nightly": {
        "task": "notifications.delete_old_outbox_events",
        "schedule": crontab(hour=20, minute=20),
        **_NIGHTLY,
    },
}

# "mock_gateway" lets the buyer choose the result; "stripe" uses Stripe's test mode
PAYMENT_PROVIDER = os.getenv("PAYMENT_PROVIDER", "mock_gateway")
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")
STRIPE_API_BASE = os.getenv("STRIPE_API_BASE", "https://api.stripe.com")
if PAYMENT_PROVIDER == "stripe" and not STRIPE_SECRET_KEY.startswith(("sk_test_", "rk_test_")):
    raise ImproperlyConfigured("STRIPE_SECRET_KEY must be a Stripe test key (sk_test_...).")

SPECTACULAR_SETTINGS = {
    "TITLE": "Django + Vue Marketplace API",
    "DESCRIPTION": "Multi-Vendor E-Commerce Modular Monolith (Clean Architecture + PostgreSQL 18)",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "ENUM_NAME_OVERRIDES": {
        "VendorStatusEnum": ["pending", "approved", "suspended"],
        "ProductStatusEnum": ["draft", "active", "archived"],
        "OrderStatusEnum": ["pending_payment", "paid", "cancelled", "refunded"],
        "FulfillmentStatusEnum": [
            "awaiting_payment",
            "processing",
            "packed",
            "shipped",
            "delivered",
            "cancelled",
            "refunded",
        ],
        "PaymentStatusEnum": ["succeeded", "failed", "refunded"],
    },
}
