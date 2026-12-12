FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Una sola imagen para dev y producción, diferenciadas por DJANGO_SETTINGS_MODULE
# (mismo criterio que TuClub).
COPY requirements/ requirements/
RUN pip install --upgrade pip && \
    pip install -r requirements/dev.txt -r requirements/prod.txt

COPY docker/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

# Usuario sin privilegios: el contenedor nunca corre como root (lección ADC-23
# de TuClub). staticfiles/ queda con dueño `app` para que collectstatic pueda
# escribir en producción.
RUN useradd --create-home --uid 1000 app
COPY --chown=app:app . .
# media/ (volumen `media`, archivos subidos desde el panel): Docker copia este
# dueño al volumen nuevo, así el usuario `app` puede escribir sin root.
RUN mkdir -p /app/staticfiles /app/media && chown app:app /app/staticfiles /app/media
USER app

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
EXPOSE 8000
