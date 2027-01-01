FROM python:3.14-slim AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# ---------- Backend: build stage (has compiler, discarded afterwards) ----------
FROM base AS backend-builder
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ---------- Backend: runtime stage (no compiler) ----------
FROM base AS backend
# OpenMP runtime needed by scikit-network's compiled extensions
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=backend-builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY app ./app
COPY data/raw/catalog.json ./data/raw/catalog.json
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

# ---------- Streamlit UI ----------
FROM base AS streamlit
COPY ui/requirements.txt ./ui/requirements.txt
RUN pip install --no-cache-dir -r ui/requirements.txt
COPY ui/streamlit_app.py ./ui/streamlit_app.py
EXPOSE 8501
CMD ["python", "-m", "streamlit", "run", "ui/streamlit_app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]

# ---------- Frontend: build ----------
FROM node:22-alpine AS frontend-build
WORKDIR /app/ui
COPY ui/package*.json ./
RUN npm ci
COPY ui/ ./
RUN npm run build

# ---------- Frontend: serve ----------
FROM nginx:alpine AS frontend
COPY ui/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=frontend-build /app/ui/dist /usr/share/nginx/html
EXPOSE 8502