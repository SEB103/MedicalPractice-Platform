#!/bin/sh
# Smoke test of a running stack:   deployment/smoke.sh https://praxis.example.invalid
# Local certificate (Caddy's local CA on localhost): deployment/smoke.sh https://localhost:8443 -k
set -u
BASE="${1:?base URL}"
INSECURE="${2:-}"
fail=0

ok() { echo "ok   $1"; }
bad() { echo "FAIL $1"; fail=1; }
code() { curl -s $INSECURE -o /dev/null -w '%{http_code}' "$BASE$1"; }
headers() { curl -s $INSECURE -D - -o /dev/null "$BASE$1"; }

[ "$(code /api/v1/health/)" = 200 ] && ok "health 200" || bad "health 200"
curl -s $INSECURE "$BASE/" | grep -qi "<title>" && ok "website index" || bad "website index"
[ "$(code /cms/login/)" = 200 ] && ok "admin login page" || bad "admin login page"
[ "$(code /django-admin/)" = 404 ] && ok "django-admin hidden" || bad "django-admin hidden"
[ "$(code /media/documents/x.pdf)" = 404 ] && ok "documents not served from media" || bad "documents not served from media"
headers / | grep -qi "^strict-transport-security:" && ok "HSTS on website" || bad "HSTS on website"
headers / | grep -qi "^content-security-policy:.*frame-ancestors 'none'" && ok "CSP on website" || bad "CSP on website"
headers / | grep -qi "^x-content-type-options: nosniff" && ok "nosniff" || bad "nosniff"
headers /api/v1/auth/csrf/ | grep -i "^set-cookie: csrftoken" | grep -qi "secure" && ok "secure CSRF cookie" || bad "secure CSRF cookie"
headers / | grep -qi "^server:" && bad "Server header removed" || ok "Server header removed"
exit $fail
