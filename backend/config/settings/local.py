"""Local development settings."""

from config.settings.base import *  # noqa: F403
from config.settings.base import SECRET_KEY as _ENV_SECRET_KEY

DEBUG = True
SECRET_KEY = _ENV_SECRET_KEY or "insecure-dev-fallback-key-override-via-env-file-for-django-6"
