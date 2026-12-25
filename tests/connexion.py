"""Aide des tests : remplir le formulaire de connexion comme une personne (NBL-D418)."""

import re

from nebula._access_web import _NUMBERS


def answer(page: str) -> int:
    """Réponse à la question posée par la page de connexion."""
    a, b = re.search(r"Combien font (\S+) plus (\S+) \?", page).groups()
    return _NUMBERS.index(a) + _NUMBERS.index(b)


def request(page: str, address: str, **changes) -> dict:
    """Champs à envoyer à `/connexion` pour demander un lien, d'après la page du formulaire."""
    token = re.search(r'name="jeton" value="([^"]+)"', page).group(1)
    return {"adresse": address, "jeton": token, "reponse": str(answer(page)), "site": "", **changes}
