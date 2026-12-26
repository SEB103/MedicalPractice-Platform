"""Container health checks.

healthcheck.py            web server: GET /api/v1/health/ with the first allowed host name
healthcheck.py scheduler  the scheduler has reported to the database within the last 5 minutes
"""

import os
import sys
import urllib.request


def web() -> bool:
    host = os.getenv("DJANGO_ALLOWED_HOSTS", "localhost").split(",")[0].strip() or "localhost"
    request = urllib.request.Request("http://127.0.0.1:8000/api/v1/health/", headers={"Host": host})
    with urllib.request.urlopen(request, timeout=4) as response:
        return response.status == 200


def scheduler() -> bool:
    import psycopg

    with psycopg.connect(
        host=os.getenv("POSTGRES_HOST"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD"),
        connect_timeout=5,
    ) as connection:
        row = connection.execute(
            "SELECT 1 FROM operations_jobrun"
            " WHERE name = 'scheduler' AND last_success_at > now() - interval '5 minutes'"
        ).fetchone()
    return row is not None


try:
    healthy = scheduler() if sys.argv[1:] == ["scheduler"] else web()
except Exception:
    healthy = False
sys.exit(0 if healthy else 1)
