"""Настройки LUMIÈRE для локального запуска и сервера."""

import os
from pathlib import Path

from django.core.management.utils import get_random_secret_key

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent

# Amvera сама задаёт переменную AMVERA=1.
AMVERA = bool(os.getenv("AMVERA"))
PRODUCTION = AMVERA or os.getenv("MUSEUM_PRODUCTION") == "1"
# /data — постоянное хранилище Amvera: переживает пересборки и перезапуски.
DATA = Path(os.getenv("MUSEUM_DATA") or ("/data" if AMVERA else PROJECT_ROOT / ("production-data" if PRODUCTION else "data")))
DATA.mkdir(exist_ok=True,parents=True)
DEBUG = not PRODUCTION
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY") if PRODUCTION else None
if not SECRET_KEY:
    key = DATA / "secret"
    if not key.exists():
        key.write_text(get_random_secret_key())
    SECRET_KEY = key.read_text()
if PRODUCTION:
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
    # За прокси Amvera перенаправление на HTTPS включаем только вручную, чтобы не получить цикл.
    SECURE_SSL_REDIRECT = os.getenv("MUSEUM_SSL_REDIRECT", "0" if AMVERA else "1") == "1"
    SECURE_HSTS_SECONDS = int(os.getenv("MUSEUM_HSTS_SECONDS", "0"))
default_hosts = ".amvera.io,.amvera.tech" if AMVERA else "localhost,127.0.0.1"
ALLOWED_HOSTS = [h.strip() for h in (os.getenv("MUSEUM_HOSTS") or default_hosts).split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = ["https://" + ("*" + h if h.startswith(".") else h) for h in ALLOWED_HOSTS] if PRODUCTION else []
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "collected"
MEDIA_ROOT = DATA / "uploads"
LOGIN_URL = "/login/"
EMAIL_HOST = os.getenv("SMTP_HOST") or "127.0.0.1"
# Без настроенной почты письма не отправляются, а сохраняются в папку DATA/mail.
if PRODUCTION and not os.getenv("SMTP_HOST"):
    EMAIL_BACKEND = "gallery.mail.Inbox"
EMAIL_PORT = int(os.getenv("SMTP_PORT","1025" if DEBUG else "587"))
EMAIL_USE_SSL = EMAIL_PORT == 465
EMAIL_USE_TLS = EMAIL_PORT == 587
EMAIL_HOST_USER = os.getenv("SMTP_USER","")
EMAIL_HOST_PASSWORD = os.getenv("SMTP_PASSWORD","")
EMAIL_TIMEOUT = 8
DEFAULT_FROM_EMAIL = os.getenv("MUSEUM_FROM","museum@localhost")
MUSEUM_TO = os.getenv("MUSEUM_TO",DEFAULT_FROM_EMAIL)
INSTALLED_APPS = ['gallery',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware', 'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'gallery.security.LimitLoginAttempts',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'museum.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'museum.wsgi.application'


# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': DATA / 'db.sqlite3',
    }
}


# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = 'ru'

TIME_ZONE = 'Europe/Moscow'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/

STATIC_URL = 'static/'

# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

