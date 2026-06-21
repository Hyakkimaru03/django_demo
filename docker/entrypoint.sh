#!/usr/bin/env sh
set -e

# wait for the db
python - <<'PY'
import os
import time

import psycopg

dsn = os.environ["DATABASE_URL"]
for attempt in range(30):
    try:
        with psycopg.connect(dsn, connect_timeout=2):
            break
    except Exception as exc:  # noqa: BLE001
        print(f"Waiting for database ({attempt + 1}/30): {exc}")
        time.sleep(2)
else:
    raise SystemExit("Database did not become available in time")
PY

echo "Applying database migrations..."
python manage.py migrate --noinput

echo "Collecting static files..."
python manage.py collectstatic --noinput

exec "$@"
