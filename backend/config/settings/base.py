import os
from pathlib import Path

import dj_database_url
from celery.schedules import crontab

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
DEBUG = False

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,backend").split(",")
    if host.strip()
]

INSTALLED_APPS = [
    "unfold",
    "unfold.contrib.filters",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "apps.schools",
    "apps.rbac",
    "apps.accounts",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "common.tenancy.SchoolTenantMiddleware",
    "common.tenancy.SchoolBillingLockMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

ASGI_APPLICATION = "config.asgi.application"

_database_url = os.environ.get("DATABASE_URL")
DATABASES = {
    "default": dj_database_url.parse(_database_url, conn_max_age=60)
    if _database_url
    else {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

_cache_url = os.environ.get("VALKEY_CACHE_URL")
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": _cache_url,
    }
    if _cache_url
    else {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "pdproject-local",
    }
}

CELERY_BROKER_URL = os.environ.get("VALKEY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = _cache_url or "redis://localhost:6379/1"
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = "UTC"
CELERY_BEAT_SCHEDULE: dict[str, dict[str, object]] = {
    "daily-school-billing-automation": {
        "task": "apps.schools.tasks.run_daily_billing_automation_task",
        "schedule": crontab(hour=6, minute=0),
    },
}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")
GOOGLE_OAUTH_REDIRECT_URI = os.environ.get("GOOGLE_OAUTH_REDIRECT_URI", "")
AUTH_POST_LOGIN_REDIRECT_PATH = os.environ.get("AUTH_POST_LOGIN_REDIRECT_PATH", "/dashboard")

UNFOLD = {
    "SITE_TITLE": "The PD Project Admin",
    "SITE_HEADER": "The PD Project",
    "SITE_SUBHEADER": "School Administration",
    "SITE_SYMBOL": "school",
    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": True,
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": True,
        "navigation": [
            {
                "title": "Schools & Tenancy",
                "separator": True,
                "items": [
                    {"title": "Schools", "icon": "school", "link": "/admin/schools/school/"},
                    {
                        "title": "School Domains",
                        "icon": "language",
                        "link": "/admin/schools/schooldomain/",
                    },
                    {
                        "title": "Divisions",
                        "icon": "account_tree",
                        "link": "/admin/schools/division/",
                    },
                    {
                        "title": "Departments",
                        "icon": "workspaces",
                        "link": "/admin/schools/department/",
                    },
                    {
                        "title": "Academic Terms",
                        "icon": "calendar_month",
                        "link": "/admin/schools/academicterm/",
                    },
                    {
                        "title": "Staff Roster",
                        "icon": "table_view",
                        "link": "/admin/rbac/schoolmember/roster-table/",
                    },
                ],
            },
            {
                "title": "Billing & Subscriptions",
                "separator": True,
                "items": [
                    {
                        "title": "Platform Billing Profile",
                        "icon": "account_balance",
                        "link": "/admin/schools/platformbillingprofile/",
                    },
                    {
                        "title": "School Invoices",
                        "icon": "receipt_long",
                        "link": "/admin/schools/schoolinvoice/",
                    },
                    {
                        "title": "Billing Audit Log",
                        "icon": "history",
                        "link": "/admin/schools/billingauditlog/",
                    },
                ],
            },
            {
                "title": "Data Imports",
                "separator": True,
                "items": [
                    {
                        "title": "Import Staff Roster",
                        "icon": "upload_file",
                        "link": "/admin/rbac/schoolmember/import-roster/",
                    },
                ],
            },
            {
                "title": "Roles & Access Control",
                "separator": True,
                "items": [
                    {
                        "title": "Roles",
                        "icon": "admin_panel_settings",
                        "link": "/admin/rbac/role/",
                    },
                    {
                        "title": "Table & Column Policies",
                        "icon": "table_chart",
                        "link": "/admin/rbac/rolecolumnpolicy/",
                    },
                    {
                        "title": "School Members",
                        "icon": "groups",
                        "link": "/admin/rbac/schoolmember/",
                    },
                ],
            },
            {
                "title": "Platform Auth",
                "separator": True,
                "items": [
                    {
                        "title": "Access Codes",
                        "icon": "key",
                        "link": "/admin/accounts/accesscode/",
                    },
                    {
                        "title": "Generate Access Codes",
                        "icon": "vpn_key",
                        "link": "/admin/accounts/accesscode/generate/",
                    },
                    {"title": "Users", "icon": "person", "link": "/admin/auth/user/"},
                    {"title": "Groups", "icon": "badge", "link": "/admin/auth/group/"},
                ],
            },
        ],
    },
    "COLORS": {
        "primary": {
            "50": "oklch(97% .014 254.604)",
            "100": "oklch(93.2% .032 255.585)",
            "200": "oklch(88.2% .059 254.128)",
            "300": "oklch(80.9% .105 251.813)",
            "400": "oklch(70.7% .165 254.624)",
            "500": "oklch(62.3% .214 259.815)",
            "600": "oklch(54.6% .245 262.881)",
            "700": "oklch(48.8% .243 264.376)",
            "800": "oklch(42.4% .199 265.638)",
            "900": "oklch(37.9% .146 265.522)",
            "950": "oklch(28.2% .091 267.935)",
        },
    },
}
