from . import base

globals().update({k: v for k, v in vars(base).items() if k.isupper()})

DEBUG = False
if not base.SECRET_KEY:
    raise ValueError("DJANGO_SECRET_KEY must be set in production.")

SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
