from pathlib import Path
import os
BASE_DIR=Path(__file__).resolve().parent.parent
DEBUG=os.getenv('DJANGO_DEBUG','1')=='1'
SECRET_KEY=os.getenv('DJANGO_SECRET_KEY','dev-only-change-before-release')
if not DEBUG and SECRET_KEY.startswith('dev-only'):
    raise RuntimeError('Set DJANGO_SECRET_KEY for production')
def env_list(name,default=''):return [x.strip() for x in os.getenv(name,default).split(',') if x.strip()]
# Local addresses stay allowed so the container health check works.
SITE_HOSTS=env_list('DJANGO_ALLOWED_HOSTS')
ALLOWED_HOSTS=[*SITE_HOSTS,'localhost','127.0.0.1']+(['testserver'] if DEBUG else [])
CSRF_TRUSTED_ORIGINS=env_list('DJANGO_CSRF_TRUSTED_ORIGINS') or ['https://'+('*'+h if h.startswith('.') else h) for h in SITE_HOSTS if h not in ('*','localhost','127.0.0.1')]
# In production this is a persistent volume holding the database and uploads.
DATA_DIR=Path(os.getenv('DJANGO_DATA_DIR') or BASE_DIR)
INSTALLED_APPS=['django.contrib.admin','django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','django.contrib.messages','django.contrib.staticfiles','website']
MIDDLEWARE=['django.middleware.security.SecurityMiddleware','django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','django.contrib.messages.middleware.MessageMiddleware','django.middleware.clickjacking.XFrameOptionsMiddleware']
ROOT_URLCONF='config.urls'
TEMPLATES=[{'BACKEND':'django.template.backends.django.DjangoTemplates','DIRS':[BASE_DIR/'templates'],'APP_DIRS':True,'OPTIONS':{'context_processors':['django.template.context_processors.request','django.contrib.auth.context_processors.auth','django.contrib.messages.context_processors.messages']}}]
WSGI_APPLICATION='config.wsgi.application'
if os.getenv('POSTGRES_DB'):
    DATABASES={'default':{'ENGINE':'django.db.backends.postgresql','NAME':os.environ['POSTGRES_DB'],'USER':os.getenv('POSTGRES_USER','hpgt'),'PASSWORD':os.environ['POSTGRES_PASSWORD'],'HOST':os.getenv('POSTGRES_HOST','db'),'PORT':os.getenv('POSTGRES_PORT','5432')}}
else: DATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':DATA_DIR/'db.sqlite3','OPTIONS':{'timeout':20,'transaction_mode':'IMMEDIATE'}}}
LANGUAGE_CODE='en'
TIME_ZONE='Africa/Kigali'
USE_I18N=True
USE_TZ=True
STATIC_URL='/static/'
STATICFILES_DIRS=[BASE_DIR/'static']
STATIC_ROOT=BASE_DIR/'staticfiles'
MEDIA_URL='/media/'
MEDIA_ROOT=DATA_DIR/'media'
if not DEBUG:
    MIDDLEWARE.insert(1,'whitenoise.middleware.WhiteNoiseMiddleware')
    STORAGES={'default':{'BACKEND':'django.core.files.storage.FileSystemStorage'},'staticfiles':{'BACKEND':'whitenoise.storage.CompressedStaticFilesStorage'}}
WHITENOISE_MAX_AGE=600
DEFAULT_AUTO_FIELD='django.db.models.BigAutoField'
SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO','https')
CSRF_COOKIE_SECURE=not DEBUG
SESSION_COOKIE_SECURE=not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF=True
X_FRAME_OPTIONS='DENY'
LOGGING={'version':1,'disable_existing_loggers':False,'handlers':{'console':{'class':'logging.StreamHandler'}},'root':{'handlers':['console'],'level':'WARNING'}}
