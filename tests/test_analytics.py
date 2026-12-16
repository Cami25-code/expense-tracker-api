"""
Tests des analytics : jeu de données fixe, résultats calculés à la main.

Jeu de données (utilisateur principal) :
  2026-09-01  expense  8 500   Food
  2026-09-02  income   450 000 Salary
  2026-09-03  expense  25 000  Bills
  2026-10-05  expense  3 000   Food
  2026-10-06  expense  1 200   Transport
  2025-12-31  expense  999     Food    (autre année : ne doit pas compter en 2026)

2026 : revenus 450 000 | dépenses 8 500 + 25 000 + 3 000 + 1 200 = 37 700
"""
import pytest


def _auth_headers(client, email="ibou@example.com", password="supersecret123"):
    client.post("/api/auth/register", json={"email": email, "password": password})
    token = client.post("/api/auth/login", json={"email": email, "password": password}).json()[
        "access_token"
    ]
    return {"Authorization": f"Bearer {token}"}


def _post(client, headers, type_, amount, category, day):
    response = client.post(
        "/api/transactions",
        json={"type": type_, "amount": amount, "category": category, "transaction_date": day},
        headers=headers,
    )
    assert response.status_code == 201


@pytest.fixture()
def headers(client):
    return _auth_headers(client)


@pytest.fixture()
def seeded(client, headers):
    _post(client, headers, "expense", 8500, "Food", "2026-09-01")
    _post(client, headers, "income", 450000, "Salary", "2026-09-02")
    _post(client, headers, "expense", 25000, "Bills", "2026-09-03")
    _post(client, headers, "expense", 3000, "Food", "2026-10-05")
    _post(client, headers, "expense", 1200, "Transport", "2026-10-06")
    _post(client, headers, "expense", 999, "Food", "2025-12-31")
    return headers


# ---------- Accès ----------


@pytest.mark.parametrize(
    "url",
    ["/api/analytics/summary", "/api/analytics/monthly", "/api/analytics/by-category"],
)
def test_analytics_require_authentication(client, url):
    assert client.get(url).status_code == 401


# ---------- Summary ----------


def test_summary_on_period(client, seeded):
    data = client.get(
        "/api/analytics/summary?date_from=2026-01-01&date_to=2026-12-31", headers=seeded
    ).json()
    assert data["total_income"] == 450000
    assert data["total_expense"] == 37700
    assert data["balance"] == 412300
    assert data["savings_rate"] == pytest.approx(91.62, abs=0.01)  # 412300 / 450000
    assert data["transaction_count"] == 5


def test_summary_without_dates_covers_everything(client, seeded):
    data = client.get("/api/analytics/summary", headers=seeded).json()
    assert data["total_expense"] == 37700 + 999
    assert data["transaction_count"] == 6


def test_summary_without_income_has_null_savings_rate(client, headers):
    _post(client, headers, "expense", 100, "Food", "2026-09-01")
    data = client.get("/api/analytics/summary", headers=headers).json()
    assert data["total_income"] == 0
    assert data["balance"] == -100
    assert data["savings_rate"] is None


def test_summary_empty_account(client, headers):
    data = client.get("/api/analytics/summary", headers=headers).json()
    assert data == {
        "total_income": 0,
        "total_expense": 0,
        "balance": 0,
        "savings_rate": None,
        "transaction_count": 0,
    }


def test_summary_rejects_inverted_range(client, headers):
    response = client.get(
        "/api/analytics/summary?date_from=2026-10-31&date_to=2026-10-01", headers=headers
    )
    assert response.status_code == 422


# ---------- Monthly ----------


def test_monthly_returns_twelve_months(client, seeded):
    data = client.get("/api/analytics/monthly?year=2026", headers=seeded).json()
    assert data["year"] == 2026
    assert len(data["months"]) == 12
    assert [m["month"] for m in data["months"]][:2] == ["2026-01", "2026-02"]


def test_monthly_values(client, seeded):
    months = {
        m["month"]: m
        for m in client.get("/api/analytics/monthly?year=2026", headers=seeded).json()["months"]
    }
    assert months["2026-09"] == {"month": "2026-09", "income": 450000, "expense": 33500, "net": 416500}
    assert months["2026-10"] == {"month": "2026-10", "income": 0, "expense": 4200, "net": -4200}
    assert months["2026-01"] == {"month": "2026-01", "income": 0, "expense": 0, "net": 0}


def test_monthly_excludes_other_years(client, seeded):
    months = client.get("/api/analytics/monthly?year=2026", headers=seeded).json()["months"]
    assert sum(m["expense"] for m in months) == 37700  # les 999 de 2025 sont exclus
    months_2025 = client.get("/api/analytics/monthly?year=2025", headers=seeded).json()["months"]
    assert months_2025[11]["expense"] == 999  # décembre 2025


def test_monthly_defaults_to_current_year(client, headers):
    from datetime import date

    assert client.get("/api/analytics/monthly", headers=headers).json()["year"] == date.today().year


def test_monthly_rejects_absurd_year(client, headers):
    assert client.get("/api/analytics/monthly?year=1800", headers=headers).status_code == 422


# ---------- Par catégorie ----------


def test_by_category_defaults_to_expenses_sorted_desc(client, seeded):
    data = client.get(
        "/api/analytics/by-category?date_from=2026-01-01&date_to=2026-12-31", headers=seeded
    ).json()
    assert data["type"] == "expense"
    assert data["total"] == 37700
    assert [c["category"] for c in data["categories"]] == ["Bills", "Food", "Transport"]
    bills = data["categories"][0]
    assert bills["total"] == 25000
    assert bills["count"] == 1
    assert bills["percentage"] == pytest.approx(66.31, abs=0.01)  # 25000 / 37700
    food = data["categories"][1]
    assert food["total"] == 11500 and food["count"] == 2


def test_by_category_percentages_add_up_to_100(client, seeded):
    data = client.get("/api/analytics/by-category", headers=seeded).json()
    assert sum(c["percentage"] for c in data["categories"]) == pytest.approx(100, abs=0.05)


def test_by_category_income(client, seeded):
    data = client.get("/api/analytics/by-category?type=income", headers=seeded).json()
    assert data["categories"] == [
        {"category": "Salary", "total": 450000, "percentage": 100.0, "count": 1}
    ]


def test_by_category_empty(client, headers):
    data = client.get("/api/analytics/by-category", headers=headers).json()
    assert data == {"type": "expense", "total": 0, "categories": []}


# ---------- Isolation entre utilisateurs ----------


def test_analytics_never_include_other_users_data(client, seeded):
    intruder = _auth_headers(client, email="intruder@example.com")
    _post(client, intruder, "expense", 777, "Secret", "2026-09-10")

    own = client.get("/api/analytics/summary?date_from=2026-01-01&date_to=2026-12-31", headers=seeded).json()
    assert own["total_expense"] == 37700  # les 777 de l'intrus n'y sont pas

    categories = client.get("/api/analytics/by-category", headers=seeded).json()["categories"]
    assert "Secret" not in [c["category"] for c in categories]

    theirs = client.get("/api/analytics/summary", headers=intruder).json()
    assert theirs["total_expense"] == 777
