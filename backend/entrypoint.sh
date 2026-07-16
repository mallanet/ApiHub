#!/bin/bash
set -e

# Get database host from environment or default to 'db'
DB_HOST=${DB_HOST:-db}

# Wait for database to be ready
echo "Waiting for database at $DB_HOST..."
while ! nc -z $DB_HOST 5432; do
  sleep 1
done
echo "Database is up!"

# Always run migrations to keep the database schema up to date
echo "Applying migrations..."
python manage.py migrate

# Sync data only if not skipped
if [ "$SKIP_SYNC" = "true" ]; then
  echo "Skipping data sync as requested (SKIP_SYNC=true)..."
else
  echo "Running data pipeline (Collect -> Sync)..."
  python manage.py sync_data
fi

# Start the server
echo "Starting Gunicorn/Runserver..."
python manage.py runserver 0.0.0.0:8000
