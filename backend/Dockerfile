# The Reweave API as one container (Railway, Render, Fly, or any Docker host).
#   docker build -t reweave-api backend
#   docker run -p 8000:8000 --env-file backend/.env reweave-api
# On start it applies any new migrations (safe to repeat), then serves on $PORT.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
# uploaded photos live here; mount a persistent volume at /app/uploads on the host,
# otherwise they disappear on every redeploy
RUN mkdir -p uploads

EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
