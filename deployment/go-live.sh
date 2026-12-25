#!/bin/sh
# Is the practice ready for patients and search engines?   sh deployment/go-live.sh
# Run from the repository root while the stack is up. Changes nothing: it runs Django's deployment
# checks (legal pages reviewed, practice names entered, secure settings) and says what to do next.
set -eu
COMPOSE="${COMPOSE:-docker compose --env-file deployment/.env.prod -f deployment/compose.prod.yml}"

if ! $COMPOSE exec -T django python manage.py check --deploy --fail-level ERROR; then
  echo
  echo "NOT READY: finish the points above and run this script again. Keep SITE_PUBLIC=0."
  exit 1
fi
echo
echo "READY. Set SITE_PUBLIC=1 in the server settings (.env.prod), then run:"
echo "  $COMPOSE up -d"
echo "  SITE_PUBLIC=1 sh deployment/smoke.sh https://<domain>"
