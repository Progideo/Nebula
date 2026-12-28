"""Aide des tests : remplir les formulaires de connexion comme une personne (NBL-D418, NBL-D424)."""

import re

from nebula.comptes.access_guards import _NUMBERS


PASSWORD = "trois chats sur le toit"


def chosen(token: str, password: str = PASSWORD) -> dict:
    """Champs à envoyer à `/entrer` pour choisir un mot de passe."""
    return {"jeton": token, "motdepasse": password, "encore": password}


def answer(page: str) -> int:
    """Réponse à la question posée par la page de demande."""
    a, b = re.search(r"Combien font (\S+) plus (\S+) \?", page).groups()
    return _NUMBERS.index(a) + _NUMBERS.index(b)


def request(page: str, address: str, **changes) -> dict:
    """Champs à envoyer à `/creer-un-compte` ou `/mot-de-passe-oublie`, d'après la page du formulaire."""
    token = re.search(r'name="jeton" value="([^"]+)"', page).group(1)
    return {"adresse": address, "jeton": token, "reponse": str(answer(page)), "site": "", **changes}
