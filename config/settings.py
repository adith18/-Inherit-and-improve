"""
Django settings for config project.

SECURITY NOTE (this is the whole point of this demo project):
Every value that used to be a hardcoded secret in the legacy codebase
(SECRET_KEY, DB credentials, SMTP password) is read from the environment
here instead. Nothing sensitive is committed to source control -- see
`.env.example` for the variables that must be set, and `.gitignore`,
which excludes the real `.env` file from git entirely.

In a real deployment there is no `.env` file on the box at all -- these
variables are injected by the platform's secrets manager (AWS Secrets
Manager, Doppler, Kubernetes secrets, etc).
"""

from pathlib import Path
import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DJANGO_DEBUG=(bool, False),
)
environ.Env.read_env(BASE_DIR / '.env')

# No fallback default on purpose: the app should refuse to start rather
# than silently run with a known, publicly-visible key.
SECRET_KEY = env('DJANGO_SECRET_KEY')

DEBUG = env('DJANGO_DEBUG')

ALLOWED_HOSTS = env.list('DJANGO_ALLOWED_HOSTS', default=['localhost', '127.0.0.1'])


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'rest_framework',
    'rest_framework.authtoken',

    'products',
    'coupons',
    'orders',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'frontend'],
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

WSGI_APPLICATION = 'config.wsgi.application'


# Database
# Credentials come from the environment. Defaults to sqlite for local/dev
# and for running this demo out of the box; in production DJANGO_DB_ENGINE
# etc. would point at Postgres/MySQL with real, rotated credentials.
DATABASES = {
    'default': {
        'ENGINE': env('DJANGO_DB_ENGINE', default='django.db.backends.sqlite3'),
        'NAME': env('DJANGO_DB_NAME', default=str(BASE_DIR / 'db.sqlite3')),
        'USER': env('DJANGO_DB_USER', default=''),
        'PASSWORD': env('DJANGO_DB_PASSWORD', default=''),
        'HOST': env('DJANGO_DB_HOST', default=''),
        'PORT': env('DJANGO_DB_PORT', default=''),
    }
}


AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'frontend']
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Email (SMTP) -- credentials from environment, never hardcoded.
EMAIL_BACKEND = env(
    'DJANGO_EMAIL_BACKEND', default='django.core.mail.backends.console.EmailBackend'
)
EMAIL_HOST = env('DJANGO_EMAIL_HOST', default='')
EMAIL_PORT = env.int('DJANGO_EMAIL_PORT', default=587)
EMAIL_HOST_USER = env('DJANGO_EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = env('DJANGO_EMAIL_HOST_PASSWORD', default='')
EMAIL_USE_TLS = env.bool('DJANGO_EMAIL_USE_TLS', default=True)
DEFAULT_FROM_EMAIL = env('DJANGO_DEFAULT_FROM_EMAIL', default='orders@example.com')

# Django REST Framework -- this IS the API layer. The frontend talks to
# these endpoints only; it never gets DB credentials or a direct DB
# connection of any kind. Auth is required by default (fixes the "frontend
# makes direct/unauthenticated DB calls" issue from the assessment).
REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.TokenAuthentication',
    ],
}

# Production hardening -- kicks in automatically whenever DEBUG=False,
# so there's no separate "remember to configure this for prod" step.
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
