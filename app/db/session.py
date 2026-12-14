"""
Gestion de la connexion PostgreSQL.
Analogie : équivalent du DB::connection() de Laravel ou du PrismaClient
de Prisma — un point d'entrée unique vers la base, réutilisé partout.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.core.config import settings

engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """
    Dependency FastAPI : ouvre une session par requête HTTP,
    la ferme automatiquement à la fin (même en cas d'erreur).
    C'est l'équivalent d'un middleware qui gère le cycle de vie
    de la connexion pour toi.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
