"""
Schémas Pydantic : ils définissent ce qui rentre et ce qui sort de l'API,
séparément du modèle de base de données.

Analogie : c'est ton FormRequest de Laravel (validation) + ta Resource
(sérialisation), fusionnés en un seul objet.
"""
import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    full_name: str | None = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str | None
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
