FROM python:3.11-slim AS runtime-deps

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/home/app/.cache/huggingface

WORKDIR /app

RUN useradd --create-home --uid 10001 app \
    && mkdir -p /home/app/.cache/huggingface \
    && chown -R app:app /home/app

COPY requirements-docker.txt .
RUN pip install --no-cache-dir --no-compile -r requirements-docker.txt

COPY --chown=app:app app.py auth.py chunking.py embedding.py main.py mongo_db.py retreiver.py schemas.py ./

USER app

FROM runtime-deps AS test
USER root
RUN pip install --no-cache-dir --no-compile pytest httpx
COPY --chown=app:app test_auth.py ./
USER app

FROM runtime-deps AS production

EXPOSE 8000 8001 8501
