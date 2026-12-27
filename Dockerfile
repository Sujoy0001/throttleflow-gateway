FROM node:22-bookworm-slim AS client-build
WORKDIR /workspace/client
COPY client/package.json client/package-lock.json ./
RUN npm ci
COPY client/ ./
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM python:3.12-slim-bookworm AS server-dependencies
WORKDIR /workspace/server
COPY server/requirements.txt ./requirements.txt
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir --upgrade pip \
    && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

FROM python:3.12-slim-bookworm AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NEXT_TELEMETRY_DISABLED=1 \
    HOSTNAME=0.0.0.0 \
    PORT=3000 \
    GATEWAY_API_URL=http://127.0.0.1:8000 \
    PATH=/opt/venv/bin:$PATH

RUN apt-get update \
    && apt-get install --no-install-recommends -y libstdc++6 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system app \
    && useradd --system --gid app --create-home --home-dir /app app

COPY --from=client-build /usr/local/bin/node /usr/local/bin/node
COPY --from=server-dependencies /opt/venv /opt/venv
COPY --chown=app:app server/ /app/server/
COPY --from=client-build --chown=app:app /workspace/client/.next/standalone/ /app/client/
COPY --from=client-build --chown=app:app /workspace/client/.next/static/ /app/client/.next/static/
COPY --from=client-build --chown=app:app /workspace/client/public/ /app/client/public/
COPY --chown=app:app docker/entrypoint.py /app/entrypoint.py

WORKDIR /app
USER app
EXPOSE 3000 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=15s --retries=3 \
    CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health', timeout=2)" || exit 1

CMD ["python", "/app/entrypoint.py"]
