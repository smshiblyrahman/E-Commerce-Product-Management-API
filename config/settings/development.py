# config/settings/development.py

from .base import *  # noqa: F401, F403

DEBUG = True

# Add browsable API renderer in development
REST_FRAMEWORK["DEFAULT_RENDERER_CLASSES"] = [  # noqa: F405
    "rest_framework.renderers.JSONRenderer",
    "rest_framework.renderers.BrowsableAPIRenderer",
]

# More permissive CORS for development
CORS_ALLOW_ALL_ORIGINS = True

# Show SQL queries in console (optional - enable when debugging)
# LOGGING["loggers"]["django.db.backends"]["level"] = "DEBUG"

# Email backend for development
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
