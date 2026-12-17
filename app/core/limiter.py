"""
Rate limiting (limitation du nombre de requêtes).

Objectif : rendre le brute-force de mots de passe impraticable.
Sans limite, un script peut tester des milliers de mots de passe par
minute sur /login. Avec 5 tentatives par minute et par adresse IP,
tester 10 000 mots de passe prendrait plus d'une journée.

Analogie : c'est le videur d'une boîte de nuit. Il ne juge pas qui
a raison, il compte combien de fois la même personne se présente
à la porte, et la renvoie chez elle au-delà du quota.

Limites connues (à documenter dans le README) :
- le compteur est en mémoire, donc propre à chaque processus : avec
  plusieurs workers, il faut un stockage partagé (Redis) ;
- derrière un reverse proxy, l'IP vue est celle du proxy, sauf si
  uvicorn est lancé avec --proxy-headers.
"""
from slowapi import Limiter
from slowapi.util import get_remote_address

# Même quota partagé par /login et /token : sinon un attaquant
# disposerait du double de tentatives en alternant les deux routes.
LOGIN_LIMIT = "5/minute"
REGISTER_LIMIT = "5/minute"

limiter = Limiter(key_func=get_remote_address)
