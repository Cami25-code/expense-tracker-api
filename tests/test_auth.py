"""
Tests de l'authentification.
Chaque test doit pouvoir s'expliquer en une phrase : c'est ce qui rend
un README crédible aux yeux d'un recruteur qui les lit.
"""


def test_register_creates_user(client):
    response = client.post(
        "/api/auth/register",
        json={"email": "ibou@example.com", "password": "supersecret123"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "ibou@example.com"
    assert "hashed_password" not in data  # jamais exposer le hash


def test_register_rejects_duplicate_email(client):
    payload = {"email": "ibou@example.com", "password": "supersecret123"}
    client.post("/api/auth/register", json=payload)
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 409


def test_register_rejects_short_password(client):
    response = client.post(
        "/api/auth/register",
        json={"email": "ibou@example.com", "password": "short"},
    )
    assert response.status_code == 422  # erreur de validation Pydantic


def test_login_returns_token_for_valid_credentials(client):
    client.post(
        "/api/auth/register",
        json={"email": "ibou@example.com", "password": "supersecret123"},
    )
    response = client.post(
        "/api/auth/login",
        json={"email": "ibou@example.com", "password": "supersecret123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_rejects_wrong_password(client):
    client.post(
        "/api/auth/register",
        json={"email": "ibou@example.com", "password": "supersecret123"},
    )
    response = client.post(
        "/api/auth/login",
        json={"email": "ibou@example.com", "password": "wrongpassword"},
    )
    assert response.status_code == 401


def test_login_rejects_unknown_email(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "ghost@example.com", "password": "whatever123"},
    )
    assert response.status_code == 401


def test_me_requires_authentication(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401


def test_me_returns_current_user_with_valid_token(client):
    client.post(
        "/api/auth/register",
        json={"email": "ibou@example.com", "password": "supersecret123"},
    )
    login_response = client.post(
        "/api/auth/login",
        json={"email": "ibou@example.com", "password": "supersecret123"},
    )
    token = login_response.json()["access_token"]

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["email"] == "ibou@example.com"

def test_token_endpoint_accepts_form_data(client):
    client.post(
        "/api/auth/register",
        json={"email": "ibou@example.com", "password": "supersecret123"},
    )
    response = client.post(
        "/api/auth/token",
        data={"username": "ibou@example.com", "password": "supersecret123"},
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"