"""Progression privée et borne calculable depuis le DEP publié."""

from collections import Counter
from dataclasses import replace

from .research import ResearchCredit, Technology, allocate_research, standard_terms


_FIELDS = {
    Technology.DEP: ("dep", "dep_credit"), Technology.CAR: ("car", "car_credit"),
    Technology.ATT: ("att", "att_credit"), Technology.DEF: ("defence", "def_credit"),
    Technology.RAD: ("rad", "rad_credit"), Technology.ALI: ("ali", "ali_credit"),
}
_LEGACY = (Technology.DEP, Technology.CAR)
_COMBAT = (Technology.ATT, Technology.DEF)
_OBSERVATION = (Technology.RAD, Technology.ALI)

# Les deux classes admises par le profil ont les mêmes termes DEP.
_DEP_TERMS = standard_terms("empereur", Technology.DEP)


def _allocate(player, technology, amount):
    level, retained = _FIELDS[technology]
    terms = standard_terms(player.role, technology)
    credit = ResearchCredit(getattr(player, level), getattr(player, retained))
    return allocate_research(terms, credit, amount)


def validate_research(player):
    technologies = _LEGACY + _COMBAT + _OBSERVATION
    for technology in technologies:
        _allocate(player, technology, 0)


def advance_research(players, investments):
    totals = Counter()
    for player, technology, amount in investments:
        totals[player, technology] += amount
    levels = {}
    for (ident, technology), amount in sorted(totals.items()):
        progress = _allocate(players[ident], technology, amount)
        level, retained = _FIELDS[technology]
        current = levels.setdefault(ident, {})
        current.update({level: progress.level, retained: progress.retained_up})
    return {ident: replace(players[ident], **changes) for ident, changes in levels.items()}


def research_room(player, technology):
    """UP qu'une technologie peut encore recevoir avant son maximum ; `None` : pas de maximum."""
    level, retained = _FIELDS[technology]
    terms = standard_terms(player.role, technology)
    if terms.maximum is None:
        return None
    return max(0, (terms.maximum - getattr(player, level)) * terms.cost - getattr(player, retained))


def dep_investment_limit(dep, role=None):
    terms = standard_terms(role, Technology.DEP) if role is not None else _DEP_TERMS
    return max(0, terms.maximum - dep) * terms.cost


def potential_dep(dep, up, role=None):
    """Borne avec le plus haut crédit possible, jamais une prédiction."""
    if up <= 0:
        return dep
    terms = standard_terms(role, Technology.DEP)
    return min(terms.maximum, dep + (up + terms.cost - 1) // terms.cost)
