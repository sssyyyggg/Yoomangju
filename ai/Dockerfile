FROM python:3.11-slim

RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY ai/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir \
    torch \
    --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir sentence-transformers

COPY ai /app
COPY be/scripts /app/scripts

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
