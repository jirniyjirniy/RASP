#!/usr/bin/env bash
# Wait for the database, apply migrations, seed demo data, then run the CMD.
set -e

if [ -n "$POSTGRES_DB" ]; then
  echo "Waiting for PostgreSQL at ${POSTGRES_HOST:-db}:${POSTGRES_PORT:-5432}..."
  until python -c "import socket,sys,os; s=socket.socket(); s.settimeout(2); s.connect((os.environ.get('POSTGRES_HOST','db'), int(os.environ.get('POSTGRES_PORT','5432')))); s.close()" 2>/dev/null; do
    sleep 1
  done
  echo "PostgreSQL is up."
fi

python manage.py migrate --noinput
python manage.py loaddata initial_products 2>/dev/null || true

# Create a default admin (admin/admin) for the lab if none exists.
python manage.py shell -c "
from django.contrib.auth import get_user_model
U = get_user_model()
U.objects.filter(username='admin').exists() or U.objects.create_superuser('admin','admin@example.com','admin')
print('admin user ready')
"

echo "VULNERABLE mode: ${VULNERABLE:-True}"

exec "$@"