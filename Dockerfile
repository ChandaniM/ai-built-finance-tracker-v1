FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# libmagic1: content-type sniffing for uploads (python-magic, arch s.5)
RUN apt-get update \
    && apt-get install -y --no-install-recommends libmagic1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ /app/src/
RUN cd /app/src \
    && SECRET_KEY=build-time-only DJANGO_SETTINGS_MODULE=config.settings.dev python manage.py collectstatic --noinput
# /app/media is the MEDIA_ROOT Docker volume (private uploads, outside the static/web path);
# created here so the volume inherits appuser ownership.
RUN useradd --create-home --uid 10001 appuser && mkdir -p /app/media && chown -R appuser /app
USER appuser

WORKDIR /app/src
EXPOSE 8000
# Local dev: apply migrations, then serve. (Prod/staging will migrate in the deploy step.)
CMD ["sh", "-c", "python manage.py migrate --noinput && exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 2"]
