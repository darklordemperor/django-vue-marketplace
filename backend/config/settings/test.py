"""Test runner settings against PostgreSQL 18."""

from config.settings.base import *  # noqa: F403
from config.settings.base import REST_FRAMEWORK

DEBUG = False
PAYMENT_PROVIDER = "mock_gateway"
SECRET_KEY = "insecure-test-key-used-only-by-the-test-suite-0123456789"
# Off by default because the suite signs in far more often than a person; tests that cover
# rate limiting switch on the one they need
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {
    scope: None for scope in REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]
}
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "dvm-test-cache",
    }
}
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
