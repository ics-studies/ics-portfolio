FROM python:3.13-slim@sha256:7249d5587b78209a006dc4a3b5340678f84ea729239193aa559962cd8c1fce50

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DEFAULT_TIMEOUT=120 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_RETRIES=10

WORKDIR /app

ARG PIP_VERSION=26.3
ARG APP_VERSION=0.6.3
RUN python -m pip install --no-cache-dir "pip==${PIP_VERSION}"

COPY container-requirements.lock /tmp/
RUN python -m pip install --no-cache-dir --prefer-binary --timeout 120 --retries 10 \
    -r /tmp/container-requirements.lock

COPY container-dist/esg_commitment_audit-${APP_VERSION}-py3-none-any.whl /tmp/
RUN python -m pip install --no-cache-dir --no-deps \
    "/tmp/esg_commitment_audit-${APP_VERSION}-py3-none-any.whl"

COPY container_api.py /app/container_api.py

RUN useradd --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8080

CMD ["uvicorn", "container_api:app", "--host", "0.0.0.0", "--port", "8080"]
