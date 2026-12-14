"""
Tests des transactions : CRUD, validation, pagination, filtres, isolation.
"""
import uuid

import pytest


def _auth_headers(client, email="ibou@example.com", password="supersecret123"):
    client.post("/api/auth/register", json={"email": email, "password": password})
    token = client.post("/api/auth/login", json={"email": email, "password": password}).json()[
        "access_token"
    ]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def headers(client):
    return _auth_headers(client)


def _tx(**overrides):
    data = {
        "type": "expense",
        "amount": 8500,
        "category": "Food",
        "description": "Restaurant",
        "transaction_date": "2026-09-01",
    }
    data.update(overrides)
    return data


# ---------- Création ----------


def test_create_transaction(client, headers):
    response = client.post("/api/transactions", json=_tx(), headers=headers)
    assert response.status_code == 201
    data = response.json()
    assert data["amount"] == 8500
    assert data["type"] == "expense"
    assert data["category"] == "Food"
    assert "id" in data


def test_create_requires_authentication(client):
    response = client.post("/api/transactions", json=_tx())
    assert response.status_code == 401


@pytest.mark.parametrize("amount", [0, -50])
def test_create_rejects_non_positive_amount(client, headers, amount):
    response = client.post("/api/transactions", json=_tx(amount=amount), headers=headers)
    assert response.status_code == 422


def test_create_rejects_invalid_type(client, headers):
    response = client.post("/api/transactions", json=_tx(type="gift"), headers=headers)
    assert response.status_code == 422


def test_create_rejects_blank_category(client, headers):
    response = client.post("/api/transactions", json=_tx(category="   "), headers=headers)
    assert response.status_code == 422


def test_create_rejects_too_many_decimals(client, headers):
    response = client.post("/api/transactions", json=_tx(amount="10.999"), headers=headers)
    assert response.status_code == 422


def test_category_is_trimmed(client, headers):
    response = client.post("/api/transactions", json=_tx(category="  Food  "), headers=headers)
    assert response.json()["category"] == "Food"


# ---------- Lecture ----------


def test_get_transaction(client, headers):
    created = client.post("/api/transactions", json=_tx(), headers=headers).json()
    response = client.get(f"/api/transactions/{created['id']}", headers=headers)
    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_get_unknown_transaction_returns_404(client, headers):
    response = client.get(f"/api/transactions/{uuid.uuid4()}", headers=headers)
    assert response.status_code == 404


# ---------- Mise à jour ----------


def test_patch_updates_only_sent_fields(client, headers):
    created = client.post("/api/transactions", json=_tx(), headers=headers).json()
    response = client.patch(
        f"/api/transactions/{created['id']}", json={"amount": 9000}, headers=headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["amount"] == 9000
    assert data["category"] == "Food"  # inchangé
    assert data["description"] == "Restaurant"  # inchangé


def test_patch_can_clear_description(client, headers):
    created = client.post("/api/transactions", json=_tx(), headers=headers).json()
    response = client.patch(
        f"/api/transactions/{created['id']}", json={"description": None}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["description"] is None


def test_patch_rejects_invalid_amount(client, headers):
    created = client.post("/api/transactions", json=_tx(), headers=headers).json()
    response = client.patch(
        f"/api/transactions/{created['id']}", json={"amount": -1}, headers=headers
    )
    assert response.status_code == 422


# ---------- Suppression ----------


def test_delete_transaction(client, headers):
    created = client.post("/api/transactions", json=_tx(), headers=headers).json()
    response = client.delete(f"/api/transactions/{created['id']}", headers=headers)
    assert response.status_code == 204
    assert client.get(f"/api/transactions/{created['id']}", headers=headers).status_code == 404


# ---------- Isolation entre utilisateurs (IDOR) ----------


def test_user_cannot_read_update_or_delete_another_users_transaction(client, headers):
    created = client.post("/api/transactions", json=_tx(), headers=headers).json()
    tx_url = f"/api/transactions/{created['id']}"
    intruder = _auth_headers(client, email="intruder@example.com")

    assert client.get(tx_url, headers=intruder).status_code == 404
    assert client.patch(tx_url, json={"amount": 1}, headers=intruder).status_code == 404
    assert client.delete(tx_url, headers=intruder).status_code == 404

    # La transaction est intacte pour son propriétaire
    still_there = client.get(tx_url, headers=headers)
    assert still_there.status_code == 200
    assert still_there.json()["amount"] == 8500


def test_list_only_returns_own_transactions(client, headers):
    client.post("/api/transactions", json=_tx(), headers=headers)
    intruder = _auth_headers(client, email="intruder@example.com")
    client.post("/api/transactions", json=_tx(category="Secret"), headers=intruder)

    data = client.get("/api/transactions", headers=headers).json()
    assert data["total"] == 1
    assert data["items"][0]["category"] == "Food"


# ---------- Liste : pagination et filtres ----------


def _seed(client, headers):
    rows = [
        _tx(type="income", amount=450000, category="Salary", transaction_date="2026-09-02"),
        _tx(type="expense", amount=8500, category="Food", transaction_date="2026-09-01"),
        _tx(type="expense", amount=25000, category="Bills", transaction_date="2026-09-03"),
        _tx(type="expense", amount=3000, category="Food", transaction_date="2026-10-05"),
        _tx(type="expense", amount=1200, category="Transport", transaction_date="2026-10-06"),
    ]
    for row in rows:
        assert client.post("/api/transactions", json=row, headers=headers).status_code == 201


def test_list_is_sorted_by_date_descending(client, headers):
    _seed(client, headers)
    dates = [t["transaction_date"] for t in client.get("/api/transactions", headers=headers).json()["items"]]
    assert dates == sorted(dates, reverse=True)


def test_pagination(client, headers):
    _seed(client, headers)
    page1 = client.get("/api/transactions?page=1&size=2", headers=headers).json()
    page3 = client.get("/api/transactions?page=3&size=2", headers=headers).json()
    assert page1["total"] == 5
    assert page1["pages"] == 3
    assert len(page1["items"]) == 2
    assert len(page3["items"]) == 1  # 5 éléments : 2 + 2 + 1


def test_pagination_rejects_oversized_page(client, headers):
    assert client.get("/api/transactions?size=101", headers=headers).status_code == 422
    assert client.get("/api/transactions?page=0", headers=headers).status_code == 422


def test_filter_by_type(client, headers):
    _seed(client, headers)
    data = client.get("/api/transactions?type=income", headers=headers).json()
    assert data["total"] == 1
    assert data["items"][0]["category"] == "Salary"


def test_filter_by_category(client, headers):
    _seed(client, headers)
    assert client.get("/api/transactions?category=Food", headers=headers).json()["total"] == 2


def test_filter_by_date_range(client, headers):
    _seed(client, headers)
    data = client.get(
        "/api/transactions?date_from=2026-10-01&date_to=2026-10-31", headers=headers
    ).json()
    assert data["total"] == 2


def test_filter_rejects_inverted_date_range(client, headers):
    response = client.get(
        "/api/transactions?date_from=2026-10-31&date_to=2026-10-01", headers=headers
    )
    assert response.status_code == 422


def test_empty_list(client, headers):
    data = client.get("/api/transactions", headers=headers).json()
    assert data == {"items": [], "total": 0, "page": 1, "size": 20, "pages": 0}
