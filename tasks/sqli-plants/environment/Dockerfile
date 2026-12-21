FROM python:3.12-slim
RUN pip install --no-cache-dir flask==3.1.1 \
 && apt-get update && apt-get install -y --no-install-recommends curl \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY app.py seed.json /app/
