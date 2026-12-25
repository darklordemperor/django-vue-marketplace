"""Local development settings."""

import os

from config.settings.base import *  # noqa: F403
from config.settings.base import SECRET_KEY as _ENV_SECRET_KEY
from config.settings.base import env_bool

DEBUG = True
SECRET_KEY = _ENV_SECRET_KEY or "insecure-dev-fallback-key-override-via-env-file-for-django-6"

# Emails are printed in the terminal instead of being sent
MAILERS = {"default": {"BACKEND": "django.core.mail.backends.console.EmailBackend"}}
if _MAIL_DIR := os.getenv("EMAIL_FILE_PATH", ""):
    # Or saved to a folder, where the browser tests read them
    MAILERS = {
        "default": {
            "BACKEND": "django.core.mail.backends.filebased.EmailBackend",
            "OPTIONS": {"file_path": _MAIL_DIR},
        }
    }

# Background tasks run inside the web process, so no worker is needed for local work.
# Set CELERY_TASK_ALWAYS_EAGER=false to use a real worker.
CELERY_TASK_ALWAYS_EAGER = env_bool("CELERY_TASK_ALWAYS_EAGER", default=True)
