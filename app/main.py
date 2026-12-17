"""
Point d'entrée de l'application.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

import app.models  # noqa: F401  (enregistre tous les modèles)
from app.api import analytics, auth, transactions
from app.core.config import settings
from app.core.limiter import limiter
from app.db.session import Base, engine


@asynccontextmanager
async def lifespan(_: FastAPI):
    # DEV uniquement : crée les tables si elles n'existent pas.
    # Sera remplacé par Alembic (migrations versionnées).
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="0.4.0",
    description="API de gestion de finances personnelles (revenus, dépenses, analytics).",
    lifespan=lifespan,
)

# Rate limiting : réponse 429 (Too Many Requests) quand le quota est dépassé
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.include_router(auth.router)
app.include_router(transactions.router)
app.include_router(analytics.router)


@app.get("/health", tags=["health"])
def health_check():
    return {"status": "ok", "environment": settings.ENVIRONMENT}
