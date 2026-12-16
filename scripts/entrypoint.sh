#!/usr/bin/env sh
set -eu

echo "Waiting for database..."
python - <<'PY'
import os
import time

import psycopg2

url = os.environ["DATABASE_URL"].replace("postgresql+psycopg2://", "postgresql://")
deadline = time.time() + 60
last_err = None
while time.time() < deadline:
    try:
        conn = psycopg2.connect(url)
        conn.close()
        print("Database is ready.")
        break
    except Exception as exc:  # noqa: BLE001 — retry until ready
        last_err = exc
        time.sleep(1)
else:
    raise SystemExit(f"Database not ready: {last_err}")
PY

echo "Running migrations..."
alembic upgrade head

if [ "${SEED_ON_START:-1}" = "1" ]; then
  echo "Seeding synthetic data..."
  python -m app.seed
fi

echo "Starting API..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
