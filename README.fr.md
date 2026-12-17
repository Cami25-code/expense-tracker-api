🇬🇧 [Read in English](README.md)

# Expense Tracker API

[![CI](https://github.com/Cami25-code/expense-tracker-api/actions/workflows/ci.yml/badge.svg)](https://github.com/Cami25-code/expense-tracker-api/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791)

API REST de gestion de finances personnelles : l'utilisateur enregistre ses revenus et ses dépenses, puis obtient des bilans mensuels et la répartition de ses dépenses. Projet de portfolio backend, centré sur la **sécurité, les tests et l'automatisation** plutôt que sur un simple CRUD.

## Problème

Suivre ses finances dans un tableur ne passe pas à l'échelle : pas d'historique par catégorie, pas de tendance mensuelle, pas d'accès depuis d'autres applications. Une API petite mais bien testée peut servir de backend à un client web ou mobile.

## Objectif

Construire un backend de qualité « production » qui démontre :

- une architecture en couches propre (routes, schémas, modèles, sécurité) ;
- l'authentification et l'isolation des données par utilisateur ;
- de vraies analyses SQL (agrégations, pas de boucles Python) ;
- des tests automatisés et un pipeline CI ;
- un environnement reproductible avec Docker.

## Architecture

```mermaid
flowchart LR
    Client["Client (Swagger UI / web / mobile)"] -->|HTTPS + JWT| API
    subgraph API["Application FastAPI"]
        direction TB
        RL["Limiteur de débit (slowapi)"] --> R["Routeurs : auth, transactions, analytics"]
        R --> D["Dépendances : vérification JWT, session BDD"]
        D --> S["Schémas (validation Pydantic)"]
        D --> M["Modèles (ORM SQLAlchemy)"]
    end
    M --> DB[("PostgreSQL 16")]
```

```
app/
├── api/          # routes HTTP : auth, transactions, analytics + dépendances communes
├── core/         # configuration, hachage des mots de passe / JWT, limiteur de débit
├── db/           # moteur et gestion des sessions
├── models/       # modèles SQLAlchemy (User, Transaction)
├── schemas/      # modèles Pydantic de requête / réponse
└── main.py       # point d'entrée de l'application
tests/            # suite pytest (auth, transactions, analytics, rate limiting)
```

## Stack technique

| Couche | Technologie |
|---|---|
| Langage | Python 3.12 |
| Framework | FastAPI 0.115, Pydantic v2 |
| Base de données | PostgreSQL 16, SQLAlchemy 2.0 |
| Authentification | JWT (python-jose), bcrypt (passlib) |
| Protection | slowapi (limitation de débit) |
| Tests | pytest, httpx / TestClient FastAPI |
| DevOps | Docker, Docker Compose, GitHub Actions |

## Fonctionnalités

**Authentification**
- Inscription, connexion, profil de l'utilisateur courant (`/me`)
- Flux OAuth2 « password » pour le bouton *Authorize* de Swagger

**Transactions**
- Création, lecture, modification (partielle) et suppression de revenus et de dépenses
- Pagination (`page`, `size`, maximum 100) et filtres (`type`, `category`, `date_from`, `date_to`)

**Analytics** (calculés en SQL avec `SUM` / `GROUP BY`)
- Résumé : total des revenus, total des dépenses, solde, taux d'épargne
- Bilan mensuel : revenus, dépenses et net pour chaque mois d'une année
- Dépenses par catégorie, avec pourcentages, du plus gros poste au plus petit

## Documentation de l'API

La documentation OpenAPI interactive est générée automatiquement sur `http://localhost:8000/docs`.

| Méthode | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Créer un compte |
| POST | `/api/auth/login` | Obtenir un JWT (corps JSON) |
| POST | `/api/auth/token` | Obtenir un JWT (formulaire OAuth2, utilisé par Swagger) |
| GET | `/api/auth/me` | Utilisateur courant |
| POST | `/api/transactions` | Créer une transaction |
| GET | `/api/transactions` | Lister (paginé, filtrable) |
| GET / PATCH / DELETE | `/api/transactions/{id}` | Lire, modifier, supprimer une transaction |
| GET | `/api/analytics/summary` | Totaux et taux d'épargne |
| GET | `/api/analytics/monthly?year=2026` | Bilan sur 12 mois |
| GET | `/api/analytics/by-category?type=expense` | Répartition des dépenses |
| GET | `/health` | Vérification de santé |

Tous les endpoints, sauf `register`, `login`, `token` et `health`, exigent l'en-tête `Authorization: Bearer <token>`.

## Sécurité

- **Hachage des mots de passe** : bcrypt, jamais stockés ni renvoyés en clair.
- **JWT** : jetons signés avec expiration ; le secret vient de l'environnement (`SECRET_KEY`).
- **Pas d'énumération de comptes** : la connexion renvoie la même erreur générique, que l'email ou le mot de passe soit faux.
- **Protection contre l'IDOR** : chaque requête est filtrée par l'utilisateur authentifié. Accéder à la transaction d'un autre utilisateur renvoie `404` et non `403`, pour ne pas révéler son existence. Des tests dédiés couvrent ce point.
- **Protection contre le brute-force** : limitation à 5 tentatives par minute et par IP sur `/login` et `/token` (un seul quota partagé, donc alterner entre les deux routes ne sert à rien) et sur `/register`. Au-delà du quota, l'API répond `429`, même avec le bon mot de passe.
- **Validation des entrées** : montants strictement positifs avec au plus 2 décimales, types de transaction énumérés, catégories nettoyées et non vides, pagination bornée.

## Base de données

```mermaid
erDiagram
    USERS ||--o{ TRANSACTIONS : possede
    USERS {
        uuid id PK
        string email UK
        string hashed_password
        string full_name
        datetime created_at
    }
    TRANSACTIONS {
        uuid id PK
        uuid user_id FK
        enum type "income | expense"
        numeric amount "12,2"
        string category
        string description
        date transaction_date
        datetime created_at
    }
```

La suppression d'un utilisateur supprime en cascade ses transactions.

## Tests

```bash
docker compose exec api python -m pytest tests/ -v
```

La suite couvre l'authentification, les règles de validation, la pagination et les filtres, l'isolation entre utilisateurs (IDOR), les analytics (résultats vérifiés contre des valeurs calculées à la main) et le rate limiting. Les tests tournent sur une base SQLite en mémoire pour la rapidité, avec la dépendance de base de données substituée ; le limiteur de débit est désactivé par défaut et réactivé uniquement dans ses propres tests.

## CI/CD

Un workflow GitHub Actions (`.github/workflows/ci.yml`) s'exécute à chaque push et pull request vers `main` : il démarre un conteneur de service PostgreSQL 16, installe les dépendances et lance toute la suite de tests. Ce vrai service PostgreSQL vérifie aussi que l'application sait créer ses tables sur PostgreSQL au démarrage.

## Captures d'écran

**Swagger UI**

![Aperçu de Swagger](docs/screenshots/swagger-overview.png)

**Répartition des dépenses par catégorie**

![Analytics](docs/screenshots/analytics.png)

**Pipeline CI au vert**

![CI](docs/screenshots/ci-green.png)

## Installation

Prérequis : Docker et Docker Compose.

```bash
git clone https://github.com/Cami25-code/expense-tracker-api.git
cd expense-tracker-api
docker compose up --build
```

- API : http://localhost:8000
- Swagger UI : http://localhost:8000/docs

Définis un secret robuste avant tout vrai déploiement :

```bash
export SECRET_KEY="$(openssl rand -hex 32)"
```

Lancer les tests sans Docker (Python 3.12) :

```bash
pip install -r requirements.txt
DATABASE_URL=sqlite:///./dev.db python -m pytest tests/ -v
```

## Ce que j'ai appris

- Isoler les données de chaque utilisateur au niveau de la requête, et pourquoi renvoyer `404` plutôt que `403` compte.
- Concevoir des limites de débit qu'on ne peut pas contourner en changeant de route.
- Déléguer les agrégations à SQL au lieu de boucler en Python.
- Rendre les tests déterministes : substitution de dépendances, base en mémoire, valeurs attendues calculées à la main.
- Déboguer de vrais problèmes d'environnement (volumes Docker, conflits de ports, versions épinglées) et les reproduire en CI.

## Limites

- Les tables sont créées au démarrage (`create_all`) ; il n'y a pas encore de migrations versionnées.
- Le limiteur de débit garde ses compteurs en mémoire : avec plusieurs workers, il faut un stockage partagé comme Redis. Derrière un reverse proxy, le serveur doit être lancé avec `--proxy-headers` pour voir les vraies IP des clients.
- Jetons d'accès uniquement : pas de jetons de rafraîchissement ni de révocation.
- Une seule devise, et les catégories sont du texte libre plutôt qu'une liste gérée.
- Les tests tournent sur SQLite ; PostgreSQL n'est sollicité qu'au démarrage de l'application en CI.

## Améliorations futures

- Migrations Alembic
- Jetons de rafraîchissement et déconnexion
- Limitation de débit via Redis
- Budgets et alertes par catégorie
- Import / export CSV
- Tableau de bord frontend (React)
