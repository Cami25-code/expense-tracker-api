"""
Point d'entrée de l'application.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI

import app.models  # noqa: F401  (enregistre tous les modèles)
from app.api import analytics, auth, transactions
from app.core.config import settings
from app.db.session import Base, engine


@asynccontextmanager
async def lifespan(_: FastAPI):
    # DEV uniquement : crée les tables si elles n'existent pas.
    # Sera remplacé par Alembic (migrations versionnées).
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="0.3.0",
    description="API de gestion de finances personnelles (revenus, dépenses, analytics).",
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(transactions.router)
app.include_router(analytics.router)


@app.get("/health", tags=["health"])
def health_check():
    return {"status": "ok", "environment": settings.ENVIRONMENT}
