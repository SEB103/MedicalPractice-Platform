#!/bin/sh
# Copies static files into the shared volume served by Caddy before the web server starts.
# Database migrations are a separate, explicit step (deployment/README.md), never automatic.
set -eu
if [ "${1:-}" = "gunicorn" ]; then
    python manage.py collectstatic --noinput --verbosity 0
fi
exec "$@"
