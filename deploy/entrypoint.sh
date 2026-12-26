#!/bin/sh
set -e
mkdir -p "$DJANGO_DATA_DIR/media"
python manage.py migrate --noinput
python manage.py load_site_data
# Creates the first admin account; an existing account is left alone.
if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
  python manage.py createsuperuser --noinput 2>/dev/null || echo "Admin account not created (it may already exist)."
fi
exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 2 --threads 4 --timeout 60 --access-logfile - --worker-tmp-dir /dev/shm
