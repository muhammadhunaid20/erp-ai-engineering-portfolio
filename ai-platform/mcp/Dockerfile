FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.lock .
RUN python -m pip install --no-cache-dir --require-hashes -r requirements.lock \
    && addgroup --system app \
    && adduser --system --ingroup app app

COPY --chown=app:app server.py knowledge.py ./

USER app

CMD ["python", "server.py"]
