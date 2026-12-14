"""
Schémas Pydantic des transactions.

Règles de validation (c'est ici que se joue la qualité des données) :
- le montant est toujours strictement positif : c'est le `type` qui dit
  si c'est un revenu ou une dépense, pas le signe du montant ;
- la catégorie est nettoyée (espaces retirés) et non vide.
"""
import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

from app.models.transaction import TransactionType


def _clean_category(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("La catégorie ne peut pas être vide")
    return value


class TransactionBase(BaseModel):
    type: TransactionType
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    category: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=255)
    transaction_date: date

    _check_category = field_validator("category")(_clean_category)


class TransactionCreate(TransactionBase):
    pass


class TransactionUpdate(BaseModel):
    """Mise à jour partielle (PATCH) : seuls les champs envoyés sont modifiés."""

    type: TransactionType | None = None
    amount: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    category: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=255)
    transaction_date: date | None = None

    @field_validator("category")
    @classmethod
    def _check_category(cls, value: str | None) -> str | None:
        return None if value is None else _clean_category(value)


class TransactionRead(TransactionBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime

    @field_serializer("amount")
    def _amount_as_number(self, value: Decimal) -> float:
        return float(value)


class TransactionPage(BaseModel):
    items: list[TransactionRead]
    total: int
    page: int
    size: int
    pages: int
