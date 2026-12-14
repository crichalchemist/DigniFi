"""
Django settings for DigniFi project.

CRITICAL: This platform must respect UPL (Unauthorized Practice of Law) boundaries.
All development must ensure we provide legal INFORMATION, never legal ADVICE.

For more information on this file, see
https://docs.djangoproject.com/en/5.0/topics/settings/
"""

import os
from datetime import timedelta
from pathlib import Path

import environ
from django.core.exceptions import ImproperlyConfigured

# Build paths inside the project
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Create logs directory
LOGS_DIR = BASE_DIR / "logs"
# LOGS_DIR.mkdir(exist_ok=True, parents=True) # Side effect removed

# Environment variables
env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
)

# Read .env file if it exists
environ.Env.read_env(os.path.join(BASE_DIR.parent, ".env"))

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = env("DJANGO_SECRET_KEY", default="")

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = env("DEBUG")

if not SECRET_KEY and not DEBUG:
    raise ImproperlyConfigured("The DJANGO_SECRET_KEY environment variable is not set.")

if not SECRET_KEY and DEBUG:
    SECRET_KEY = "django-insecure-CHANGE-ME-IN-PRODUCTION"

ALLOWED_HOSTS = env("ALLOWED_HOSTS")

# Application definition
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party apps
    "rest_framework",
    "rest_framework_simplejwt",
    "corsheaders",
    "django_filters",
    "encrypted_model_fields",
    # DigniFi apps (in priority order)
    "apps.users",
    "apps.audit",
    "apps.districts",
    "apps.intake",
    "apps.documents",
    "apps.eligibility",
    "apps.forms",
    "apps.content",
    "apps.case_management",
    "apps.credit_counseling",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # Static files (must follow SecurityMiddleware)
    "config.logging.RequestIDMiddleware",  # Request-ID correlation (must be early)
    "corsheaders.middleware.CorsMiddleware",  # Must be before CommonMiddleware
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.audit.middleware.AuditLoggingMiddleware",  # Custom UPL audit logging
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Database
# https://docs.djangoproject.com/en/5.0/ref/settings/#databases
DATABASES = {
    "default": env.db(
        "DATABASE_URL", default="postgres://dignifi:dignifi@localhost:5432/dignifi_dev"
    )
}

# Custom User Model
AUTH_USER_MODEL = "users.User"

# Password validation
# https://docs.djangoproject.com/en/5.0/ref/settings/#auth-password-validators
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 10},  # Stronger password requirement
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "America/Chicago"  # Illinois/Chicago timezone
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

# Media files (user-uploaded content)
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Django REST Framework
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 25,
    "DEFAULT_FILTER_BACKENDS": ("django_filters.rest_framework.DjangoFilterBackend",),
    "EXCEPTION_HANDLER": "apps.audit.exception_handler.upl_aware_exception_handler",
    "DEFAULT_THROTTLE_RATES": {
        "auth": "30/minute",  # Login/register — relaxed for dev, stricter in production
        "reread": "10/minute",  # Try again on a kept upload
        "polish": "10/minute",  # Line 43 AI polish: one press sends the filer's words once
    },
}

# JWT Settings

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),  # Short-lived for security
    "REFRESH_TOKEN_LIFETIME": timedelta(days=1),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "ALGORITHM": "HS256",
    "SIGNING_KEY": SECRET_KEY,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# CORS Settings
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=["http://localhost:3000"])
CORS_ALLOW_CREDENTIALS = True

# Field Encryption (for PII: SSN, income data, etc.)
FIELD_ENCRYPTION_KEY = env("FIELD_ENCRYPTION_KEY", default="")


class MissingEncryptionKeyError(ImproperlyConfigured):
    pass


FIELD_ENCRYPTION_KEY_MISSING = "The FIELD_ENCRYPTION_KEY environment variable is not set."

if not FIELD_ENCRYPTION_KEY:
    if DEBUG:
        FIELD_ENCRYPTION_KEY = "django-insecure-CHANGE-ME-IN-PRODUCTION-KEY-XXXXXXXXXXXXXXXX"
        print("WARNING: Using insecure FIELD_ENCRYPTION_KEY for development.")
    else:
        raise MissingEncryptionKeyError(FIELD_ENCRYPTION_KEY_MISSING)

# DigniFi-Specific Settings

# Default district for MVP
DEFAULT_DISTRICT = env("DEFAULT_DISTRICT", default="ilnd")

# UPL Compliance Settings
UPL_AUDIT_ENABLED = True
UPL_PROHIBITED_PHRASES = [
    "you should file",
    "i recommend",
    "you should choose",
    "my advice is",
    "you need to file",
    "based on your situation, file",
]

# Plain Language Settings
PLAIN_LANGUAGE_TARGET_GRADE_LEVEL = 7  # 6th-8th grade (Flesch-Kincaid)
PLAIN_LANGUAGE_VALIDATION_ENABLED = DEBUG  # Enable in dev for warnings

# Trauma-Informed Design Settings
TRAUMA_INFORMED_MODE = True
TRAUMA_SENSITIVE_TERMS = {
    "debt": "amounts owed",
    "debtor": "filer",
    "failure": "situation",
    "default": "missed payment",
}

# PDF Generation Settings
PDF_GENERATION_BACKEND = "PyPDF2"  # Alternative: 'pdfrw'
PDF_FORMS_DIRECTORY = BASE_DIR.parent / "data" / "forms" / "pdfs"
FORM_SCHEMAS_DIRECTORY = BASE_DIR.parent / "data" / "forms" / "schemas"
FORM_INDEX_DIRECTORY = BASE_DIR.parent / "data" / "forms" / "field_index"
PDF_OUTPUT_DIRECTORY = MEDIA_ROOT / "generated_forms"

# ============================================
# OCR & Document Processing Settings
# ============================================

GEMINI_API_KEY = env("GEMINI_API_KEY", default="")
OPENAI_API_KEY = env("OPENAI_API_KEY", default="")

# Hosted OCR slots (build_readers in apps/documents/services/readers.py). Slot 1 is
# OCR_PROVIDER ("openai", "gemini" or "openrouter"); slot 2 is OCR_PROVIDER_2, off when empty.
# OCR_MODEL overrides a provider's own default model, so a model change is a config var
# rather than a deploy. Slot 1's key is OCR_API_KEY, else OPENAI_API_KEY or GEMINI_API_KEY.
# An empty OCR_BASE_URL on an "openai" slot 1 leaves the SDK's own OPENAI_BASE_URL reading.
OCR_PROVIDER = env("OCR_PROVIDER", default="openai")
OCR_API_KEY = env("OCR_API_KEY", default="")
OCR_MODEL = env("OCR_MODEL", default="")
OCR_BASE_URL = env("OCR_BASE_URL", default="")
OCR_PROVIDER_2 = env("OCR_PROVIDER_2", default="")
OCR_API_KEY_2 = env("OCR_API_KEY_2", default="")
OCR_MODEL_2 = env("OCR_MODEL_2", default="")
OCR_BASE_URL_2 = env("OCR_BASE_URL_2", default="")
# "auto" uses the local reader when it is installed; "off" never does. Case is ignored, a blank
# value means "auto" (DIG-629), and any other value is ImproperlyConfigured when the readers are
# built.
OCR_LOCAL = env("OCR_LOCAL", default="auto")
# Seconds from a request's arrival to its last hosted call, and the cap on one call.
OCR_DEADLINE_SECONDS = 25
OCR_CALL_TIMEOUT_SECONDS = 8
# Whether a stored upload outlives a restart, so "Try again" has a file to read. Nothing deletes
# an upload either way; this only says whether the disk keeps it.
UPLOADS_PERSIST = True

# The line 43 polish (3h4 spec §5). Empty by default: the button needs AI_POLISH_PROVIDER=anthropic
# and a key. With no provider or no key the page shows no polish button, and a request raises
# ImproperlyConfigured at use, never at boot.
AI_POLISH_PROVIDER = env("AI_POLISH_PROVIDER", default="")
AI_POLISH_API_KEY = env("AI_POLISH_API_KEY", default="")
AI_POLISH_MODEL = env("AI_POLISH_MODEL", default="")

# Document Storage
DOCUMENT_STORAGE_BACKEND = env("DOCUMENT_STORAGE_BACKEND", default="filesystem")
DOCUMENT_UPLOAD_MAX_SIZE = 10 * 1024 * 1024  # 10MB
DOCUMENT_ALLOWED_TYPES = [
    "application/pdf",
    "image/jpeg",
    "image/png",
]

# Document Retention
DOCUMENT_RETENTION_DAYS = 22
DOCUMENT_DELETION_WARNING_DAYS = 7

# OCR Processing
OCR_CONFIDENCE_THRESHOLD_HIGH = 90
OCR_CONFIDENCE_THRESHOLD_MEDIUM = 70

# Feature Flags
ENABLED_CHAPTERS = {
    "chapter_7": True,
    "chapter_11": env.bool("ENABLE_CHAPTER_11", default=False),
    "chapter_13": env.bool("ENABLE_CHAPTER_13", default=False),
}

# Logging Configuration
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {message}",
            "style": "{",
        },
        "json": {
            "()": "config.logging.JSONFormatter",
        },
    },
    "filters": {
        "require_debug_true": {
            "()": "django.utils.log.RequireDebugTrue",
        },
        "request_id": {
            "()": "config.logging.RequestIDFilter",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose" if DEBUG else "json",
            "filters": ["request_id"],
        },
        "audit_file": {
            "class": (
                "logging.handlers.RotatingFileHandler" if not DEBUG else "logging.FileHandler"
            ),
            "filename": str(LOGS_DIR / "audit.log"),
            "formatter": "json",
            "filters": ["request_id"],
            **({"maxBytes": 1024 * 1024 * 10, "backupCount": 10} if not DEBUG else {}),
        },
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": "INFO",
        },
        "dignifi.audit": {
            "handlers": ["audit_file", "console"],
            "level": "INFO",
            "propagate": False,
        },
        "dignifi.upl": {
            "handlers": ["audit_file", "console"],
            "level": "WARNING",
            "propagate": False,
        },
        # DIG-105, 3h4 spec §9 and R20: ANTHROPIC_LOG=debug would log request bodies, which
        # hold a filer's words. No handler and no propagation, so a record goes nowhere.
        # The SDK sends over httpx2 on httpcore2; httpx stays for the openai SDK.
        "anthropic": {"level": "WARNING", "propagate": False},
        "httpx": {"level": "WARNING", "propagate": False},
        "httpx2": {"level": "WARNING", "propagate": False},
        "httpcore2": {"level": "WARNING", "propagate": False},
    },
}

# Security Settings (will be strengthened in production)
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
CSRF_COOKIE_HTTPONLY = False
SESSION_COOKIE_HTTPONLY = True

# Data Retention Policy (for GDPR/privacy compliance)
DATA_RETENTION_DAYS = 2555  # 7 years (bankruptcy discharge timeline)
AUDIT_LOG_RETENTION_DAYS = 3650  # 10 years (legal compliance)
