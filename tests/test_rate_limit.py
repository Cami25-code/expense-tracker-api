"""
Tests du rate limiting : protection contre le brute-force sur l'authentification.
"""
import pytest

from app.core.limiter import limiter

EMAIL = "ibou@example.com"
PASSWORD = "supersecret123"


@pytest.fixture(autouse=True)
def rate_limit_on(_no_rate_limit):
    """Réactive le limiteur (désactivé par défaut dans conftest) avec des compteurs à zéro."""
    limiter.enabled = True
    limiter.reset()
    yield
    limiter.reset()


@pytest.fixture()
def registered(client):
    assert client.post("/api/auth/register", json={"email": EMAIL, "password": PASSWORD}).status_code == 201
    limiter.reset()  # l'inscription ne doit pas consommer le quota de login


def _login(client, password):
    return client.post("/api/auth/login", json={"email": EMAIL, "password": password})


def test_login_is_blocked_after_five_failed_attempts(client, registered):
    for _ in range(5):
        assert _login(client, "wrong-password").status_code == 401
    assert _login(client, "wrong-password").status_code == 429


def test_correct_password_is_also_blocked_once_quota_is_spent(client, registered):
    """C'est le point clé : sinon l'attaquant continuerait à tester des mots de passe."""
    for _ in range(5):
        _login(client, "wrong-password")
    assert _login(client, PASSWORD).status_code == 429


def test_login_and_token_routes_share_the_same_quota(client, registered):
    """Alterner /login et /token ne doit pas doubler le nombre de tentatives."""
    for _ in range(3):
        assert _login(client, "wrong-password").status_code == 401
    for _ in range(2):
        response = client.post("/api/auth/token", data={"username": EMAIL, "password": "wrong-password"})
        assert response.status_code == 401
    assert _login(client, "wrong-password").status_code == 429
    token_response = client.post("/api/auth/token", data={"username": EMAIL, "password": PASSWORD})
    assert token_response.status_code == 429


def test_register_is_limited(client):
    for i in range(5):
        response = client.post(
            "/api/auth/register", json={"email": f"user{i}@example.com", "password": PASSWORD}
        )
        assert response.status_code == 201
    response = client.post("/api/auth/register", json={"email": "user6@example.com", "password": PASSWORD})
    assert response.status_code == 429


def test_quota_is_not_spent_below_the_limit(client, registered):
    for _ in range(4):
        assert _login(client, "wrong-password").status_code == 401
    assert _login(client, PASSWORD).status_code == 200  # 5e tentative : encore autorisée


def test_other_routes_are_not_affected_by_exhausted_login_quota(client, registered):
    for _ in range(6):
        _login(client, "wrong-password")
    assert client.get("/health").status_code == 200
