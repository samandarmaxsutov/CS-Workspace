from pathlib import Path
from dotenv import load_dotenv
import os

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv("SECRET_KEY", "django-insecure-wazuh-ctf-lab-change-in-production")
DEBUG = os.getenv("DEBUG", "true").lower() == "true"
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "*").split(",")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts",
    "rooms",
    "lab_sessions",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "wazuh_ctf.urls"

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

WSGI_APPLICATION = "wazuh_ctf.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = []

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "/accounts/login/"
LOGIN_REDIRECT_URL = "/rooms/"
LOGOUT_REDIRECT_URL = "/"

# Wazuh lab configuration
WAZUH_VERSION = os.getenv("WAZUH_VERSION", "4.14.4")
WAZUH_CERTS_HOST_PATH = os.getenv(
    "WAZUH_CERTS_HOST_PATH",
    str(BASE_DIR.parent / "wazuh-lab" / "certs"),
)
WAZUH_CONFIGS_HOST_PATH = os.getenv(
    "WAZUH_CONFIGS_HOST_PATH",
    str(BASE_DIR.parent / "wazuh-lab" / "config"),
)
WAZUH_UBUNTU_AGENT_IMAGE = os.getenv("WAZUH_UBUNTU_AGENT_IMAGE", "wazuh-lab-ubuntu-agent")

# Port pools for lab sessions
WAZUH_DASHBOARD_PORT_START = int(os.getenv("WAZUH_DASHBOARD_PORT_START", "44300"))
WAZUH_DASHBOARD_PORT_END = int(os.getenv("WAZUH_DASHBOARD_PORT_END", "44399"))
WAZUH_SSH_PORT_START = int(os.getenv("WAZUH_SSH_PORT_START", "44400"))
WAZUH_SSH_PORT_END = int(os.getenv("WAZUH_SSH_PORT_END", "44499"))

# Session duration in hours
LAB_SESSION_DURATION_HOURS = int(os.getenv("LAB_SESSION_DURATION_HOURS", "2"))
LAB_MAX_CONCURRENT_SESSIONS = int(os.getenv("LAB_MAX_CONCURRENT_SESSIONS", "10"))

WAZUH_ADMIN_PASSWORD = os.getenv("WAZUH_ADMIN_PASSWORD", "admin")
WAZUH_API_PASSWORD = os.getenv("WAZUH_API_PASSWORD", "MyS3cr37P450r.*-")
