# Django + gunicorn image. Build from the repository root:
#   docker build -f backend/Dockerfile -t medicalpractice-django .
# No secrets are baked in: configuration comes from environment variables at run time.
FROM python:3.15.3-slim@sha256:614f36057c9e5cc2d5e0f537d9e6986170e27bc010d05aefe969ab3e11da9f5f

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DJANGO_STATIC_ROOT=/srv/static \
    DJANGO_MEDIA_ROOT=/srv/media

WORKDIR /app
COPY backend/requirements.lock /tmp/requirements.lock
RUN pip install --require-hashes --root-user-action=ignore -r /tmp/requirements.lock && rm /tmp/requirements.lock

RUN groupadd --system app \
    && useradd --system --gid app --home-dir /app --shell /usr/sbin/nologin app \
    && mkdir -p /srv/static /srv/media \
    && chown app:app /srv/static /srv/media

COPY --chown=app:app backend/ /app/
RUN chmod +x /app/docker-entrypoint.sh

USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 CMD ["python", "/app/healthcheck.py"]
ENTRYPOINT ["/app/docker-entrypoint.sh"]
CMD ["gunicorn", "--config", "/app/gunicorn.conf.py", "config.wsgi:application"]
