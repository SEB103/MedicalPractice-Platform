"""gunicorn settings for the Docker image. Access logs are written by Caddy, not here."""

import os

bind = "0.0.0.0:8000"
workers = int(os.getenv("GUNICORN_WORKERS", "3"))
timeout = 30
graceful_timeout = 30
accesslog = None
errorlog = "-"
loglevel = os.getenv("GUNICORN_LOG_LEVEL", "info")
