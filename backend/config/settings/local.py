import secrets

from . import base

globals().update({k: v for k, v in vars(base).items() if k.isupper()})

DEBUG = True
if not base.SECRET_KEY:
    SECRET_KEY = secrets.token_urlsafe(32)
