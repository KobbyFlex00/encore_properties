import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent

# Precedence: real environment variables > .env.local > .env
# (`neon env pull` writes DATABASE_URL etc. to .env.local; load it first so a
# blank DATABASE_URL copied into .env from .env.example can't shadow it.)
load_dotenv(BASE_DIR / '.env.local')
load_dotenv(BASE_DIR / '.env')

SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-encore-properties-local-dev-key-2026')
DEBUG = os.getenv('DEBUG', 'True').lower() in ('true', '1', 't')

ALLOWED_HOSTS = [h.strip() for h in os.getenv(
    'ALLOWED_HOSTS',
    '127.0.0.1,localhost,.vercel.app,encorepropertieslimited.com,www.encorepropertieslimited.com',
).split(',') if h.strip()]

# Needed for admin login / contact form over HTTPS (Django checks the Origin header)
CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.getenv(
    'CSRF_TRUSTED_ORIGINS',
    'https://*.vercel.app,https://encorepropertieslimited.com,https://www.encorepropertieslimited.com',
).split(',') if o.strip()]

# Vercel terminates TLS in front of the app
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Only send session/CSRF cookies over HTTPS in production
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'django.contrib.humanize',

    'cloudinary_storage',
    'cloudinary',

    'core.apps.CoreConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'encore_project.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'core' / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'encore_project.wsgi.application'

# Neon Postgres.
#   DATABASE_URL          -> pooled (PgBouncer, "-pooler" host): normal app traffic
#   DATABASE_URL_UNPOOLED -> direct: migrations, dumps, anything needing session state
DATABASE_URL = os.getenv('DATABASE_URL')
DATABASE_URL_UNPOOLED = os.getenv('DATABASE_URL_UNPOOLED')

_DIRECT_DB_COMMANDS = {'migrate', 'makemigrations', 'showmigrations', 'sqlmigrate',
                       'dbshell', 'createsuperuser', 'loaddata', 'dumpdata', 'flush'}
_use_direct = (
    DATABASE_URL_UNPOOLED
    and len(sys.argv) > 1
    and sys.argv[0].endswith('manage.py')
    and sys.argv[1] in _DIRECT_DB_COMMANDS
)

if DATABASE_URL:
    DATABASES = {
        # Serverless (Vercel): don't hold connections open between requests.
        'default': dj_database_url.parse(
            DATABASE_URL_UNPOOLED if _use_direct else DATABASE_URL,
            conn_max_age=0,
            conn_health_checks=True,
            ssl_require=True,
        )
    }
    # PgBouncer runs in transaction mode: server-side cursors don't survive it.
    DATABASES['default']['DISABLE_SERVER_SIDE_CURSORS'] = not _use_direct
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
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

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'core' / 'static']

# Serve static files straight from the app/package folders, so no collectstatic
# step is required at build time (works the same locally and on Vercel).
WHITENOISE_USE_FINDERS = True

STORAGES = {
    'default': {'BACKEND': 'cloudinary_storage.storage.MediaCloudinaryStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage'},
}

CLOUDINARY_STORAGE = {
    'CLOUD_NAME': os.getenv('CLOUDINARY_CLOUD_NAME', ''),
    'API_KEY': os.getenv('CLOUDINARY_API_KEY', ''),
    'API_SECRET': os.getenv('CLOUDINARY_API_SECRET', ''),
}

# Email Settings (Gmail SMTP Integration)
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', 'encorepropertiesgrouplimited@gmail.com')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = EMAIL_HOST_USER

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'