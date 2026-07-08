#!/bin/sh
set -e

# Apply schema migrations (Postgres is already healthy via compose depends_on).
python manage.py migrate --noinput

# Seed the demo fixture only on a fresh database so restarts preserve state.
# seed_demo_data WIPES and re-seeds, so we guard it behind an emptiness check.
# Use the process exit code (not stdout) since `shell -c` prints a banner line.
if python manage.py shell -c "import sys; from ticketing.models import Event; sys.exit(0 if Event.objects.exists() else 1)"; then
    echo "Events already present — skipping seed."
else
    echo "No events found — seeding demo data..."
    python manage.py seed_demo_data
fi

exec "$@"
