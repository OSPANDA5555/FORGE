FROM python:3.12-alpine@sha256:3ed2b2d6f92e4b4fce1ae0ea0e6759f05799626387ec288962e947565ab7d3dc AS base
WORKDIR /forge
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
# Keep the signed Alpine packages at or above the reviewed security revisions.
RUN apk add --no-cache --upgrade \
    'busybox>=1.38.0-r13' 'busybox-binsh>=1.38.0-r13' 'ssl_client>=1.38.0-r13' \
    'krb5-libs>=1.22.5-r0' 'sqlite-libs>=3.54.1-r2'
# Use a verified installer during builds and remove it from each final runtime.
RUN echo 'pip==26.3.1 --hash=sha256:5a08f47025d7d2502ca1434017098ba9ad26ab253cbfde8065aa4accc0d22afb' \
    | python -m pip install --no-cache-dir --only-binary=:all: --require-hashes -r /dev/stdin
COPY requirements.txt .
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt && pip check

FROM base AS queuebase
COPY requirements-queue.lock.txt .
RUN pip install --no-cache-dir --only-binary=:all: -r requirements-queue.lock.txt && pip check

FROM queuebase AS instrumented
COPY requirements-monitoring.txt .
RUN pip install --no-cache-dir -r requirements-monitoring.txt && pip check

FROM instrumented AS tests
COPY requirements-dev.txt .
RUN pip install --no-cache-dir --only-binary=:all: -r requirements-dev.txt && pip check
COPY monitoring/*.py monitoring/
COPY backend/tests backend/tests
COPY backend/app backend/app
COPY worker worker
COPY frontend frontend
COPY alembic.ini .
COPY backend/migrations backend/migrations
USER 10001:10001

FROM base AS migrate
RUN python -m pip uninstall --yes pip
COPY alembic.ini .
COPY backend/migrations backend/migrations
COPY backend/app backend/app
USER 10001:10001
CMD ["alembic", "upgrade", "head"]

FROM queuebase AS queue
RUN python -m pip uninstall --yes pip
COPY backend/app/events.py backend/app/events.py
COPY worker worker
USER 10001:10001

FROM nginx:1.30.9-alpine-slim@sha256:2192246648c6f5e77d39051cc572201eca0eb006a4bad0347eeab4768415b682 AS proxy
RUN apk add --no-cache --upgrade busybox busybox-binsh ssl_client zlib
COPY infrastructure/nginx.conf /etc/nginx/nginx.conf
COPY frontend /srv/studio
USER 101:101
ENTRYPOINT ["nginx"]
CMD ["-g", "daemon off;"]

FROM instrumented AS exporter
RUN python -m pip uninstall --yes pip
COPY monitoring/*.py monitoring/
COPY backend/app/events.py backend/app/events.py
USER 10001:10001
CMD ["python", "-m", "monitoring.exporter"]

FROM base AS api
COPY requirements-monitoring.txt .
RUN pip install --no-cache-dir redis==8.2.1 -r requirements-monitoring.txt \
    && pip check && python -m pip uninstall --yes pip
COPY backend/app backend/app
COPY frontend frontend
USER 10001:10001
CMD ["python", "-m", "uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--no-access-log", "--no-proxy-headers", "--no-server-header"]

FROM node:24-alpine@sha256:deb5d6677935319519001805859a80efb24b45a7e9e291f574809f3b938eba6f AS journey
WORKDIR /probe
COPY monitoring/package*.json ./
RUN apk add --no-cache --upgrade chromium busybox busybox-binsh ssl_client \
    && npm ci --no-audit --no-fund --ignore-scripts \
    && npm uninstall -g npm --ignore-scripts --no-audit
ENV HOME=/tmp
COPY monitoring/journey.cjs .
USER node
CMD ["node","journey.cjs"]
