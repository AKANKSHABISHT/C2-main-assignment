
FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY data ./data
COPY eval ./eval
COPY docs ./docs
COPY README.md .
COPY scripts ./scripts

EXPOSE 8000 8001

CMD ["sh", "-c", "python -m app.store && (uvicorn app.api:app --host 0.0.0.0 --port 8000 & python -m app.mcp_server)"]
