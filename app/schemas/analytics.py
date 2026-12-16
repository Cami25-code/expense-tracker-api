"""
Schémas de réponse des endpoints d'analytics.
Tous les montants sont sérialisés en nombres (float, arrondis à 2 décimales).
"""
from pydantic import BaseModel


class Summary(BaseModel):
    total_income: float
    total_expense: float
    balance: float  # revenus - dépenses
    savings_rate: float | None  # (revenus - dépenses) / revenus, en %, None si aucun revenu
    transaction_count: int


class MonthlyPoint(BaseModel):
    month: str  # "2026-09"
    income: float
    expense: float
    net: float


class MonthlyReport(BaseModel):
    year: int
    months: list[MonthlyPoint]  # toujours 12 entrées, mois sans activité = 0


class CategoryShare(BaseModel):
    category: str
    total: float
    percentage: float  # part du total de la période, en %
    count: int


class CategoryReport(BaseModel):
    type: str
    total: float
    categories: list[CategoryShare]
