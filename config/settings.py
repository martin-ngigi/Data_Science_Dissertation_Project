"""Settings for the inclusion API.

The service is stateless on purpose: it has no database and never stores or logs the answers sent to it.
Configuration comes from environment variables (see README.md).
"""
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.utils.csp import CSP

BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("Set DJANGO_SECRET_KEY, or DJANGO_DEBUG=1 for local development.")
    SECRET_KEY = "local-development-only-not-a-secret"
ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]").split(",") if h]

INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "inclusion",
    "dashboard",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
if not DEBUG:  # with DEBUG on, runserver serves the static files itself
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
ROOT_URLCONF = "config.urls"
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True}]
WSGI_APPLICATION = "config.wsgi.application"
DATABASES = {}
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# The dashboard loads nothing from other sites.
SECURE_CSP = {"default-src": [CSP.SELF], "img-src": [CSP.SELF, "data:"], "object-src": [CSP.NONE], "base-uri": [CSP.NONE],
              "form-action": [CSP.SELF], "frame-ancestors": [CSP.NONE]}
LANGUAGE_CODE = "en-gb"
TIME_ZONE = "Africa/Nairobi"
USE_TZ = True

RESEARCH_DIR = BASE_DIR / "research"
RESULTS_DIR = RESEARCH_DIR / "results"
ARTIFACTS_DIR = BASE_DIR / "artifacts"
# The survey ships as FinAccess.zip; extract_data unpacks it into DATA_DIR, which git ignores.
DATA_ZIP = BASE_DIR / "FinAccess.zip"
DATA_DIR = BASE_DIR / "data"
SURVEY_FILE = DATA_DIR / "FinAccess" / "2024_Finaccess_Publicdata.sav"
# If set, prediction requests must send the same value in the X-API-Key header.
PREDICT_API_KEY = os.environ.get("PREDICT_API_KEY", "")

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.ScopedRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {"predict": "60/min"},
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
}
SPECTACULAR_SETTINGS = {
    "TITLE": "Digital and Financial Inclusion API",
    "DESCRIPTION": "Results and research models on digital and financial inclusion among persons with disabilities in Kenya. "
                   "Not suitable for decisions about individuals.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}
