#!/bin/bash
# docker/entrypoint.sh

set -e

echo "Waiting for PostgreSQL..."
while ! python -c "
import psycopg2
try:
    conn = psycopg2.connect(
        dbname='${POSTGRES_DB}',
        user='${POSTGRES_USER}',
        password='${POSTGRES_PASSWORD}',
        host='${POSTGRES_HOST}',
        port='${POSTGRES_PORT}'
    )
    conn.close()
    print('PostgreSQL is ready!')
except psycopg2.OperationalError:
    exit(1)
" 2>/dev/null; do
    echo "PostgreSQL not ready, waiting..."
    sleep 2
done

echo "Running migrations..."
python manage.py migrate --noinput

echo "Collecting static files..."
python manage.py collectstatic --noinput 2>/dev/null || true

echo "Creating superuser..."
python manage.py shell -c "
from apps.accounts.models import User
if not User.objects.filter(email='${DJANGO_SUPERUSER_EMAIL}').exists():
    User.objects.create_superuser(
        email='${DJANGO_SUPERUSER_EMAIL}',
        password='${DJANGO_SUPERUSER_PASSWORD}',
        first_name='Admin',
        last_name='User'
    )
    print('Superuser created.')
else:
    print('Superuser already exists.')
" 2>/dev/null || true

echo "Starting server..."
exec "$@"
