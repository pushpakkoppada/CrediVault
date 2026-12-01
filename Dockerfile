FROM node:24-bookworm-slim AS ui
WORKDIR /build/frontend
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
ENV WORKSPACE_RECORDS_PATH=/var/lib/credivault/documents/workspace.sqlite3
WORKDIR /srv/credivault/backend
COPY backend/requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=ui /build/frontend/dist /srv/credivault/frontend/dist
RUN useradd --system --no-create-home credivault && mkdir -p /var/lib/credivault/documents && chown -R credivault:credivault /var/lib/credivault
USER credivault
EXPOSE 8000
CMD ["sh", "-c", "python -m alembic upgrade head && exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"]
