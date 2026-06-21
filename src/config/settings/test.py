"""Test settings."""

from .base import *  # noqa: F403

DEBUG = False

ALLOWED_HOSTS = ["*"]

# fast hashing for tests
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# no rate limiting during tests
REST_FRAMEWORK["DEFAULT_THROTTLE_CLASSES"] = []  # noqa: F405

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
