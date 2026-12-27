import secrets

from . import base

globals().update({k: v for k, v in vars(base).items() if k.isupper()})

DEBUG = True
WHITENOISE_USE_FINDERS = True
ALLOWED_HOSTS = [".localhost", "127.0.0.1", "backend", "testserver"]
if not base.SECRET_KEY:
    SECRET_KEY = secrets.token_urlsafe(32)
