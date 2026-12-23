# Django + gunicorn image. Build from the repository root:
#   docker build -f backend/Dockerfile -t medicalpractice-django .
# No secrets are baked in: configuration comes from environment variables at run time.
FROM python:3.12.16-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DJANGO_STATIC_ROOT=/srv/static \
    DJANGO_MEDIA_ROOT=/srv/media \
    TEXT_CATALOG_DIR=/app/i18n/catalog

WORKDIR /app
COPY backend/requirements.lock /tmp/requirements.lock
RUN pip install --require-hashes --root-user-action=ignore -r /tmp/requirements.lock && rm /tmp/requirements.lock

RUN groupadd --system app \
    && useradd --system --gid app --home-dir /app --shell /usr/sbin/nologin app \
    && mkdir -p /srv/static /srv/media \
    && chown app:app /srv/static /srv/media

COPY --chown=app:app backend/ /app/
# Interface text catalog: migrate syncs it into the database (texts app, ADR 0006).
COPY --chown=app:app i18n/ /app/i18n/
RUN chmod +x /app/docker-entrypoint.sh

USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 CMD ["python", "/app/healthcheck.py"]
ENTRYPOINT ["/app/docker-entrypoint.sh"]
CMD ["gunicorn", "--config", "/app/gunicorn.conf.py", "config.wsgi:application"]
