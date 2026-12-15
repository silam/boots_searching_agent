FROM python:3.14-slim AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

FROM base AS backend
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY data/raw ./data/raw
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM base AS streamlit
COPY ui/requirements.txt ./ui/requirements.txt
RUN pip install --no-cache-dir -r ui/requirements.txt
COPY ui/streamlit_app.py ./ui/streamlit_app.py
EXPOSE 8502
CMD ["python", "-m", "streamlit", "run", "ui/streamlit_app.py", "--server.address=0.0.0.0", "--server.port=8502", "--server.headless=true"]

FROM node:22-alpine AS frontend-build
WORKDIR /app/ui
COPY ui/package*.json ./
RUN npm ci
COPY ui/ ./
RUN npm run build

FROM nginx:alpine AS frontend
COPY ui/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=frontend-build /app/ui/dist /usr/share/nginx/html
EXPOSE 8501
