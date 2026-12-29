FROM python:3.12-slim-trixie
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    krb5-user libkrb5-dev gcc pkg-config ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml ./
COPY ranger_om ./ranger_om
RUN pip install --no-cache-dir . && groupadd -g 10001 sync && useradd -u 10001 -g 10001 -M sync
COPY scripts/run.sh /usr/local/bin/run-sync
RUN chmod 755 /usr/local/bin/run-sync
USER 10001:10001
ENTRYPOINT ["/usr/local/bin/run-sync"]
