FROM python:3.12-slim

ARG REQUIREMENTS_FILE=requirements/dev.txt

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY backend/requirements/ /app/requirements/
RUN pip install --upgrade pip && pip install -r "/app/${REQUIREMENTS_FILE}"

COPY backend/ /app/

RUN adduser --disabled-password --gecos "" appuser \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

CMD ["uvicorn", "config.asgi:application", "--host", "0.0.0.0", "--port", "8000"]
