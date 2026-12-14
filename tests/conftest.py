"""
Fixtures partagées par tous les tests.

Principe clé : on ne teste JAMAIS contre la vraie base PostgreSQL.
On utilise SQLite en mémoire, ultra rapide, recréée à zéro à chaque
test → pas d'effets de bord entre tests, pas besoin de nettoyer.

Analogie : c'est comme jouer un match amical sur un terrain
d'entraînement identique en dimensions, plutôt que de risquer
d'abîmer le vrai stade avant chaque match.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  (déclenche l'enregistrement de tous les modèles)
from app.db.session import Base, get_db
from app.main import app

SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture()
def db_session():
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
