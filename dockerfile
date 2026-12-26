FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=huggingface \
    MCP_HOST=0.0.0.0 \
    PORT=7860 \
    EVIDENCE_DB_PATH=/data/evidence.db \
    AUDIT_DB_PATH=/data/audit.db

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

RUN useradd -m -u 1000 user

COPY --chown=user:user . /app

USER user

EXPOSE 7860

CMD ["python", "-m", "server.main"]