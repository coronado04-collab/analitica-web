FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

## Copy source into an "apps" directory so ADK lists only top-level packages
RUN mkdir -p /app/apps
COPY data_science /app/apps/data_science
# (main.py retained if fallback API ever needed)
COPY main.py /app/main.py

RUN pip install --no-cache-dir -r /app/apps/data_science/requirements.txt && pip cache purge || true

EXPOSE 8080

# Run ADK web from /app/apps so only "data_science" appears (its internal subpackages are not peers)
WORKDIR /app/apps
CMD ["adk", "web", "--host", "0.0.0.0", "--port", "8080"]
