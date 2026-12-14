"""
Ce fichier garantit que TOUS les modèles sont importés (donc enregistrés
dans le registry SQLAlchemy) dès qu'on importe `app.models`.

Pourquoi c'est important : `relationship(back_populates="...")` utilise
des références en chaîne de caractères ("User", "Transaction") résolues
paresseusement. Si un modèle n'a jamais été importé nulle part, SQLAlchemy
ne le connaît pas au moment de résoudre ces chaînes → erreur de mapping.

Analogie : c'est comme l'annuaire d'une école. Un élève qui n'a jamais
été inscrit ne peut pas être appelé par son nom en classe.
"""
from app.models.user import User  # noqa: F401
from app.models.transaction import Transaction, TransactionType  # noqa: F401
