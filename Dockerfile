FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ /app/src/
RUN cd /app/src \
    && SECRET_KEY=build-time-only DJANGO_SETTINGS_MODULE=config.settings.dev python manage.py collectstatic --noinput
RUN useradd --create-home --uid 10001 appuser && chown -R appuser /app
USER appuser

WORKDIR /app/src
EXPOSE 8000
# Local dev: apply migrations, then serve. (Prod/staging will migrate in the deploy step.)
CMD ["sh", "-c", "python manage.py migrate --noinput && exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 2"]
