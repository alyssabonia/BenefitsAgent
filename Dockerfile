# Benefits Agent in one container, for Railway (or any host that runs a Dockerfile).
# The app, the web pages and the server all run on one port ($PORT, set by the host).
FROM python:3.12-slim

# Reflex downloads a small JavaScript runtime (bun) to build the pages; it needs these.
RUN apt-get update && apt-get install -y --no-install-recommends curl unzip \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Build the web pages now, so a cold start is quick.
RUN reflex export --frontend-only --no-zip --env prod

# Keep the database on the host's persistent disk (mount a volume at /data).
ENV BENEFITS_DB_PATH=/data/benefits.db
CMD reflex run --env prod --single-port --backend-host 0.0.0.0 --backend-port ${PORT:-8000}
