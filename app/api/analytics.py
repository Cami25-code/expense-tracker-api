"""
Analytics : les calculs sont faits en SQL (SUM / GROUP BY), pas en Python.

Pourquoi : la base est faite pour agréger. Renvoyer 100 000 lignes à Python
pour les additionner serait lent et gourmand en mémoire ; un GROUP BY ne
renvoie que quelques lignes.

Comme pour les transactions, TOUTES les requêtes sont filtrées par
l'utilisateur connecté : on n'agrège jamais les données d'un autre.
"""
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import extract, func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.transaction import Transaction, TransactionType
from app.models.user import User
from app.schemas.analytics import (
    CategoryReport,
    CategoryShare,
    MonthlyPoint,
    MonthlyReport,
    Summary,
)

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


def _money(value) -> float:
    """Convertit un résultat SQL (Decimal, float ou None) en float arrondi."""
    return round(float(value or 0), 2)


def _check_range(date_from: date | None, date_to: date | None) -> None:
    if date_from and date_to and date_from > date_to:
        raise HTTPException(
            status_code=422,
            detail="date_from doit être antérieure ou égale à date_to",
        )


def _base_query(db: Session, user: User, date_from: date | None, date_to: date | None):
    query = db.query(Transaction).filter(Transaction.user_id == user.id)
    if date_from:
        query = query.filter(Transaction.transaction_date >= date_from)
    if date_to:
        query = query.filter(Transaction.transaction_date <= date_to)
    return query


@router.get("/summary", response_model=Summary)
def get_summary(
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Total des revenus, des dépenses, solde et taux d'épargne sur une période."""
    _check_range(date_from, date_to)
    rows = (
        _base_query(db, current_user, date_from, date_to)
        .with_entities(Transaction.type, func.sum(Transaction.amount), func.count(Transaction.id))
        .group_by(Transaction.type)
        .all()
    )
    totals = {row[0]: (_money(row[1]), row[2]) for row in rows}
    income, income_count = totals.get(TransactionType.INCOME, (0.0, 0))
    expense, expense_count = totals.get(TransactionType.EXPENSE, (0.0, 0))
    balance = round(income - expense, 2)
    return Summary(
        total_income=income,
        total_expense=expense,
        balance=balance,
        savings_rate=round(balance / income * 100, 2) if income > 0 else None,
        transaction_count=income_count + expense_count,
    )


@router.get("/monthly", response_model=MonthlyReport)
def get_monthly(
    year: int | None = Query(default=None, ge=1970, le=2100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Revenus, dépenses et solde net pour chacun des 12 mois d'une année (par défaut : l'année en cours)."""
    year = year or date.today().year
    month_col = extract("month", Transaction.transaction_date)
    rows = (
        db.query(month_col, Transaction.type, func.sum(Transaction.amount))
        .filter(
            Transaction.user_id == current_user.id,
            extract("year", Transaction.transaction_date) == year,
        )
        .group_by(month_col, Transaction.type)
        .all()
    )

    income = {m: Decimal(0) for m in range(1, 13)}
    expense = {m: Decimal(0) for m in range(1, 13)}
    for month, tx_type, total in rows:
        target = income if tx_type == TransactionType.INCOME else expense
        target[int(month)] += Decimal(str(total or 0))

    months = [
        MonthlyPoint(
            month=f"{year}-{m:02d}",
            income=_money(income[m]),
            expense=_money(expense[m]),
            net=_money(income[m] - expense[m]),
        )
        for m in range(1, 13)
    ]
    return MonthlyReport(year=year, months=months)


@router.get("/by-category", response_model=CategoryReport)
def get_by_category(
    type: TransactionType = TransactionType.EXPENSE,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Répartition par catégorie (par défaut : les dépenses), triée du plus au moins gros poste."""
    _check_range(date_from, date_to)
    total_col = func.sum(Transaction.amount)
    rows = (
        _base_query(db, current_user, date_from, date_to)
        .filter(Transaction.type == type)
        .with_entities(Transaction.category, total_col, func.count(Transaction.id))
        .group_by(Transaction.category)
        .order_by(total_col.desc(), Transaction.category)
        .all()
    )
    grand_total = sum(_money(row[1]) for row in rows)
    categories = [
        CategoryShare(
            category=row[0],
            total=_money(row[1]),
            percentage=round(_money(row[1]) / grand_total * 100, 2) if grand_total else 0.0,
            count=row[2],
        )
        for row in rows
    ]
    return CategoryReport(type=type.value, total=round(grand_total, 2), categories=categories)
