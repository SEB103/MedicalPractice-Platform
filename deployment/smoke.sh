#!/bin/sh
# Smoke test of a running stack:   deployment/smoke.sh https://praxis.example.invalid
# Checks the header for search engines for SITE_PUBLIC (default 0; run with SITE_PUBLIC=1 after go-live).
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
# The scheduler reports every minute; right after a start it needs a few seconds.
for _ in 1 2 3 4 5 6; do ready="$(code /api/v1/health/ready/)"; [ "$ready" = 200 ] && break; sleep 5; done
[ "$ready" = 200 ] && ok "database and scheduler ready" || bad "database and scheduler ready"
curl -s $INSECURE "$BASE/" | grep -qi "<title>" && ok "website index" || bad "website index"
[ "$(code /kontakt)" = 200 ] && curl -s $INSECURE "$BASE/kontakt" | grep -qi "<title>" && ok "website page by its address" || bad "website page by its address"
[ "$(code /cms/login/)" = 200 ] && ok "admin login page" || bad "admin login page"
[ "$(code /django-admin/)" = 404 ] && ok "django-admin hidden" || bad "django-admin hidden"
[ "$(code /media/documents/x.pdf)" = 404 ] && ok "documents not served from media" || bad "documents not served from media"
headers / | grep -qi "^strict-transport-security:" && ok "HSTS on website" || bad "HSTS on website"
headers / | grep -qi "^content-security-policy:.*frame-ancestors 'none'" && ok "CSP on website" || bad "CSP on website"
headers / | grep -qi "^x-content-type-options: nosniff" && ok "nosniff" || bad "nosniff"
headers /api/v1/auth/csrf/ | grep -i "^set-cookie: csrftoken" | grep -qi "secure" && ok "secure CSRF cookie" || bad "secure CSRF cookie"
if [ "${SITE_PUBLIC:-0}" = 1 ]; then
  headers / | grep -qi "^x-robots-tag:" && bad "website may be indexed" || ok "website may be indexed"
  curl -s $INSECURE "$BASE/robots.txt" | grep -q "^Sitemap: https://.*/sitemap.xml" && ok "robots.txt names the sitemap" || bad "robots.txt names the sitemap"
  curl -s $INSECURE "$BASE/sitemap.xml" | grep -q "/kontakt</loc>" && ok "sitemap" || bad "sitemap"
else
  headers / | grep -qi "^x-robots-tag: noindex" && ok "website not indexed yet" || bad "website not indexed yet"
  curl -s $INSECURE "$BASE/robots.txt" | grep -qx "Disallow: /" && ok "robots.txt keeps search engines out" || bad "robots.txt keeps search engines out"
  [ "$(code /sitemap.xml)" = 404 ] && ok "no sitemap yet" || bad "no sitemap yet"
fi
headers /cms/login/ | grep -qi "^x-robots-tag: noindex" && ok "admin never indexed" || bad "admin never indexed"
headers / | grep -qi "^server:" && bad "Server header removed" || ok "Server header removed"
exit $fail
