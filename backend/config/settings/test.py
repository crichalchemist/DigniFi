from .base import *

# Test settings
DEBUG = False
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
DATABASES["default"] = {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}

# A developer's repo-root .env must never turn the line 43 polish on in a test.
AI_POLISH_PROVIDER = ""
AI_POLISH_API_KEY = ""
AI_POLISH_MODEL = ""

# A developer's .env must never give a test a key, a second slot or the local reader.
OPENAI_API_KEY = ""
GEMINI_API_KEY = ""
OCR_API_KEY = ""
OCR_API_KEY_2 = ""
OCR_PROVIDER_2 = ""
OCR_BASE_URL = ""
OCR_BASE_URL_2 = ""
OCR_LOCAL = "off"
