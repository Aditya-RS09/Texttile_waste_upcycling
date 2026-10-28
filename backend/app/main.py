"""Reweave API, the FastAPI backend for PRJ_53.

Run:   uvicorn app.main:app --reload
Docs:  http://localhost:8000/docs
"""

import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.core.config import DEV_JWT_SECRET, settings
from app.db.session import engine
from app.routers import admin, ai, auth, dashboard, listings, notifications, orders, payments, uploads, users

log = logging.getLogger("reweave")

app = FastAPI(
    title="Reweave API",
    description="Textile Waste Upcycling Network for Small Garment Units (PRJ_53)",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Uploaded fabric photos are served from /uploads/<file> (local disk in dev only)
os.makedirs(settings.upload_dir, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

# ---- routers: add listings, ai, orders, payments, ... here as you build them ----
app.include_router(auth.router, prefix="/api")
app.include_router(uploads.router, prefix="/api")
app.include_router(listings.router, prefix="/api")
app.include_router(ai.router, prefix="/api")
app.include_router(orders.router, prefix="/api")
app.include_router(payments.router, prefix="/api")
app.include_router(notifications.router, prefix="/api")
app.include_router(admin.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")


@app.get("/api/health", tags=["health"])
def health() -> dict:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db = "ok"
    except Exception as exc:  # report it instead of crashing, handy while setting up MySQL
        log.warning("DB health check failed: %s", exc)
        db = "unreachable"
    return {"status": "ok", "db": db}


if settings.jwt_secret == DEV_JWT_SECRET:
    log.warning("JWT_SECRET is the development default. Set a real secret in .env before deploying.")
