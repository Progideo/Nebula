"""Compte rendu complet d'un tour : ordres, combats, mondes, flottes, points et évolutions (NBL-D409 à NBL-D411)."""

from collections import Counter
from html import escape
from typing import Callable, Optional

from nebula.partie.known_worlds import NamedWorldIntel
from nebula.partie.turn_account import LOSSES, Fact, OrderAccount
from nebula.regles.espionage import LABELS
from nebula.regles.fallback import UNFORESEEN
from nebula.regles.orders import Action
from .board_icons import action_icon
from .board_paths import world_order
from .order_labels import order_label, order_words
from .page_frame import chip
from .report_html import _MOTIVES, jihad_text, military_levels, own_fleet_text, passage_text, statistics
from .suggestions import owned_worlds

PAST_TURNS = 8  # Colonnes du tableau des évolutions.

REASONS = {
    UNFORESEEN: "Cas de jeu que les règles codées ne traitent pas encore, signalé à l’arbitre.",
    "possession_requise": "Le monde ou la flotte n’était plus à vous au moment d’exécuter l’ordre.",
    "possession_au_poids_5_requise": "Le monde n’était pas à vous au moment du déchargement.",
    "possession_au_poids_13_requise": "Le monde n’était pas à vous au moment du chargement.",
    "vc_insuffisants": "Il n’y avait plus assez de VC.",
    "vt_insuffisants": "Il n’y avait plus assez de VT.",
    "vi_insuffisants": "Il n’y avait plus assez de VI.",
    "vp_insuffisants": "Il n’y avait plus assez de VP.",
    "robots_insuffisants": "Il n’y avait plus assez de robots sur le monde.",
    "populations_insuffisantes": "Il n’y avait plus assez de populations sur le monde.",
    "technologie_au_maximum": "Ce niveau de technologie était déjà au maximum.",
    "monde_surpeuple": "Le monde n’avait plus de place pour ces arrivants.",
    "monde_deja_mis_en_valeur": "Ce monde avait déjà reçu toutes les mises en valeur possibles.",
    "vc_d_attaque_insuffisants": "Les VC à transformer en robots avaient été détruits par les tirs.",
    "vc_insuffisants_au_poids_15": "La flotte n’avait plus assez de VC pour construire la bombe.",
    "vc_meva_insuffisants_au_poids_12": "La flotte n’avait plus assez de VC pour la mise en valeur.",
    "flotte_meva_indisponible_au_poids_12": "La flotte n’était plus à vous au moment de la mise en valeur.",
    "robots_insuffisants_au_poids_6": "Il n’y avait plus assez de robots sur le monde.",
    "budget_du_poids_1_insuffisant": "Le monde avait moins d’UP à dépenser que votre rapport ne le laissait prévoir : une "
                                     "flotte ennemie bloquait ses industries, ou sa population avait baissé.",
    "aucune_mp_chargeable": "Rien à charger : plus de MP sur le monde, ou plus de place à bord.",
    "aucune_mp_a_decharger": "La flotte ne transportait pas de MP.",
    "aucun_pc_a_decharger": "La flotte n’avait plus de MP à décharger en produits de consommation.",
    "aucune_population_chargeable": "Rien à charger : pas assez de population sur le monde, ou plus de place à bord.",
    "aucune_population_a_decharger": "La flotte ne transportait pas de population.",
    "aucun_converti_chargeable": "Rien à charger : pas de converti de votre Foi sur le monde, ou plus de place à bord.",
    "aucun_converti_a_decharger": "La flotte ne transportait pas de convertis.",
    "aucun_robot_chargeable": "Rien à charger : pas assez de robots sur le monde, ou plus de place à bord.",
    "aucun_robot_a_decharger": "La flotte ne transportait pas de robots.",
    "aucun_robot_sur_monde_humain": "Le monde est peuplé d’humains : il n’a pas de robots.",
    "aucun_non_converti_sur_monde_robotise": "Le monde est robotisé : il n’a pas de population humaine à charger.",
    "convertis_reserves_au_missionnaire": "Seul un Missionnaire charge ses convertis.",
    "robots_d_autrui_reserves_au_robotron": "Seul un Robotron charge des robots sur le monde d’un autre joueur.",
    "autorisation_chargement_mp_requise": "Le monde n’était pas à vous, et personne ne vous autorisait à y charger des MP.",
    "autorisation_chargement_populations_requise": "Le propriétaire du monde ne vous autorisait pas à charger des populations.",
    "autorisation_dechargement_populations_requise": "Le propriétaire du monde ne vous autorisait pas à décharger des populations.",
    "dechargement_sur_monde_neutre_peuple": "Un monde neutre encore peuplé ne reçoit pas de populations déchargées.",
    "cible_vide": "La cible n’avait plus rien à détruire.",
    "condition_non_remplie": "Le tir conditionnel n’a pas été déclenché : le joueur visé n’a attaqué ni vous ni un de vos alliés.",
    "flotte_vide": "Il ne restait aucun vaisseau pour exécuter cet ordre.",
    "monde_non_admissible_au_poids_14": "Le monde avait changé de propriétaire avant les tirs.",
    "nommage_monde_non_possede": "Le monde n’était pas à vous à la fin du tour.",
    "nommage_remplace": "Un ordre plus récent a donné un autre nom à ce monde.",
    "pillage_monde_non_possede": "Vous n’aviez pas le droit de piller ce monde à ce moment du tour.",
    "pillage_monde_en_recuperation": "Le monde se remettait encore d’un pillage précédent.",
    "pillage_non_prioritaire": "Un autre joueur a pillé ce monde avant vous.",
    "destinataire_non_autorise": "Ce joueur ne pouvait pas recevoir ce cadeau.",
    "flotte_non_possedee": "La flotte n’était plus à vous au moment du cadeau.",
    "monde_non_possede": "Le monde n’était plus à vous au moment du cadeau.",
    "transfert_reserve_aux_antiquaires": "Seuls les Antiquaires échangent des trésors.",
    "tresor_a_charger_indisponible": "Le trésor n’était plus disponible au moment du chargement.",
}
# Les mêmes raisons, dites d'un autre joueur quand tous relisent une partie terminée (NBL-D426).
_THIRD_PERSON = (
    ("à vous au moment", "au joueur au moment"), ("à vous à la fin", "au joueur à la fin"), ("à vous, et personne ne vous autorisait",
                                                                                  "au joueur, et personne ne l’autorisait"),
    ("ne vous autorisait pas", "ne l’autorisait pas"), ("votre rapport", "son rapport"), ("votre Foi", "sa Foi"),
    ("Vous n’aviez pas le droit", "Le joueur n’avait pas le droit"), ("avant vous", "avant lui"),
    ("ni vous ni un de vos alliés", "ni son auteur ni un de ses alliés"),
)
OTHER_REASON = "Les conditions de cet ordre n’étaient plus réunies au moment de l’exécuter."

_THINGS = {"vc": "VC", "vt": "VT", "vi": "VI", "vp": "VP", "mp": "MP", "n": "non-convertis", "c": "convertis", "r": "robots",
           "populations": "populations", "robots": "robots"}
_ONE = {"n": "non-converti", "c": "converti", "r": "robot", "populations": "population", "robots": "robot"}


def _count(number: int, one: str, many: Optional[str] = None) -> str:
    """« 1 robot détruit », « 3 robots détruits »."""
    return f"{number} {one if number < 2 else many or ' '.join(f'{word}s' for word in one.split())}"


_CAUSES = {
    "sondage": "faute de place après un sondage", "transfert": "faute de place après un transfert",
    "la_chose": "faute de place : La Chose a baissé votre niveau CAR", "meva": "faute de place après une mise en valeur", "transformation": "faute de place après une transformation",
    "trou_noir": "dans un trou noir", "changement_proprietaire": "au changement de propriétaire",
}


def sentence(fact: Fact, me: str) -> str:
    """Un fait en une phrase, sans échappement. Une chaîne vide si le fait se lit ailleurs.

    `me` vide : personne n'est « vous », tous les joueurs de la partie terminée lisent la même phrase (NBL-D426)."""
    kind, count = fact.kind, fact.amount or 0

    def of(player):  # « de Rose », « à vous », « neutre »
        return " (vous)" if player == me else f" ({player})" if player else " (neutre)"

    def by(player):
        return " par vous" if player == me else f" par {player}" if player else ""

    def to(player):
        return " à vous" if player == me else f" à {player}" if player else ""

    lost_world = "Le monde n’est plus à vous" if me else f"Le monde n’est plus à {fact.other}" if fact.other else "Le monde devient neutre"
    if kind in _WORLD_SHOTS:
        shooter = f"La flotte {fact.subject}{of(fact.player)}" if fact.subject else "Une flotte inconnue"
        return f"{shooter} tire sur {_WORLD_SHOTS[kind]}."
    if kind in ("tir_vp_non_convertis", "tir_vp_convertis", "tir_conditionnel_vp_convertis"):
        return f"Les VP{of(fact.player)} tirent sur les {'non-convertis' if kind.endswith('non_convertis') else 'convertis'} du monde."
    if kind == "tir_flotte":
        battery, _, _ = fact.subject.partition(" ")
        shooter = f"Les {battery}" if battery in ("VI", "VP") else f"La flotte {fact.subject}"
        return f"{shooter}{of(fact.player)} {'tirent' if battery in ('VI', 'VP') else 'tire'} sur la flotte {fact.target}{of(fact.other)}."
    if kind == "tir_concentre":
        return f"{count} tireurs concentrent leurs tirs sur la flotte {fact.subject}{of(fact.other)}."
    if kind == "embuscade":
        return f"La flotte {fact.subject}{of(fact.player)} tombe dans une embuscade."
    if kind.startswith(_DEATHS):
        # Pour des robots, l'évènement nomme tantôt l'auteur, tantôt le propriétaire : aucun nom n'est dit.
        shot = kind.endswith(("_tir", "_bombe"))
        means = ("sous vos " if shot and fact.player == me else "sous des ") + ("tirs" if kind.endswith("_tir") else "bombes")
        means = f" {means}{f' de {fact.player}' if fact.player not in (None, me) else ''}" if shot else (
            " par des robots" if kind != "robots_detruits" else "")
        return f"{_count(count, *next(words for start, words in _DEAD if kind.startswith(start)))}{means}."
    if kind == "attaque_robots":
        shooter = f"la flotte {fact.subject}{of(fact.player)}" if fact.subject else "une flotte inconnue"
        return f"{_count(count, 'robot')} à l’attaque, depuis {shooter}."
    if kind == "largage_bombe":
        return f"La flotte {fact.subject}{of(fact.player)} largue la bombe." if fact.subject else "Une flotte inconnue largue la bombe."
    if kind == "capture_conversion":
        return f"Le monde passe{to(fact.player)}, par conversion." if fact.player else f"{lost_world}, par conversion."
    if kind in ("capture_ordinaire", "capture_emigration", "capture_robots", "robotisation_par_dechargement"):
        how = {"capture_emigration": ", par émigration", "capture_ordinaire": ""}.get(kind, ", pris par des robots")
        before = "" if fact.other in (None, fact.player) else " Il était à vous." if fact.other == me else f" Il était à {fact.other}."
        return f"Le monde passe{to(fact.player)}{how}.{before}" if fact.player else f"{lost_world}{how}."
    if kind == "neutralisation_monde_dispute":
        return f"Le monde est disputé : il devient neutre.{' Il était à vous.' if fact.player == me else ''}"
    if kind.startswith("monde_vide_"):
        return "Le monde n’a plus de population : il devient neutre."
    if kind == "pillage_monde":
        # Le nombre est la population perdue par le monde : un pillage rapporte des points, pas des MP.
        lost = f" : {_count(count, 'population perdue')}" if count and (fact.player == me or not me) else ""
        return f"Le monde est pillé{by(fact.player)}{lost}."
    if kind == "cadeau_monde":
        return f"Le monde est offert{by(fact.player)}{to(fact.target)}."
    if kind == "cadeau_flotte":
        return f"La flotte {fact.subject} est offerte{by(fact.player)}{to(fact.target)}."
    if kind == "capture_flotte_vide":
        return f"La flotte vide {fact.subject}{of(fact.other)} est prise{by(fact.player)}."
    if kind == "neutralisation_flotte_vide":
        return f"La flotte vide {fact.subject}{of(fact.other)} devient neutre."
    if kind == "piratage_flotte":
        return f"La flotte {fact.subject}{of(fact.other)} est piratée{by(fact.player)}."
    if kind.startswith("martyrs_"):
        return f"{_count(count, 'converti mort')} en martyr pour {'votre Foi' if fact.player == me else f'la Foi de {fact.player}'}."
    return ""


_WORLD_SHOTS = {"tir_protections": "les protections du monde", "tir_populations": "la population du monde",
                "tir_industries": "les industries du monde"}
_DEAD = (("populations_", ("population tuée",)), ("convertis_", ("converti tué",)), ("robots_", ("robot détruit",)),
         ("industries_", ("industrie détruite",)), ("mp_", ("MP détruite", "MP détruites")),
         ("protections_", ("VI ou VP détruit", "VI et VP détruits")))
_DEATHS = ("populations_tuees", "convertis_tues", "robots_detruits", "industries_detruites", "mp_detruites", "protections_detruites")
# Ce que devient un monde possédé pendant le tour, en quelques mots.
_GROWTH = {
    "croissance": lambda n, f: f"{n:+d} population", "extraction_mp": lambda n, f: f"{n} MP extraites",
    "augmentation_capacite_miniere": lambda n, f: f"{n:+d} capacité minière",
    "mortalite_surpopulation": lambda n, f: _count(n, "mort") + " de surpopulation",
    "mortalite_convertis": lambda n, f: _count(n, "converti mort") + " de surpopulation",
    "conversion": lambda n, f: _count(n, "nouveau converti", "nouveaux convertis"),
    "deconversion": lambda n, f: _count(n, "converti perdu") + " (PC reçus)",
    "convertis_perdus": lambda n, f: _count(n, "converti perdu") + (f", face à {f.target}" if f.target else ""),
}


def reason_text(item: OrderAccount, *, third: bool = False) -> str:
    if third:
        text = reason_text(item)
        for ours, theirs in _THIRD_PERSON:
            text = text.replace(ours, theirs)
        return text
    if item.reason == "flotte_vide" and item.reached is not None:
        return f"La flotte s’est arrêtée sur le monde {item.reached} : une embuscade a détruit tous ses vaisseaux."
    return REASONS.get(item.reason, OTHER_REASON)


def order_text(item: OrderAccount, before, *, third: bool = False) -> str:
    """L'ordre tel qu'envoyé, puis ce qu'il a donné. Échappé. `third` : lu par tous, donc sans « vous »."""
    order = item.order
    text, more = order_words(before.knowledge, order, getattr(before, "own_treasures", ()))
    details = []
    if not item.applied:
        details.append(reason_text(item, third=third))
    elif item.passage is not None:
        details.append(passage_text(item.passage))
    elif item.reached is not None and item.reached == (order.path[-1] if getattr(order, "path", ()) else order.target):
        pass  # La flotte est arrivée là où l'ordre l'envoyait : l'ordre le dit déjà.
    elif item.reached is not None:
        details.append(f"Arrivée sur le monde {item.reached}.")
    elif item.done is not None and order.action is not Action.ROBOT_ATTACK:
        if order.amount is None:
            details.append(f"{item.done} au total.")
        elif item.done < order.amount:
            details.append(f"{item.done} seulement sur {order.amount} demandés.")
    elif item.done is not None and item.done < order.amount:
        details.append(f"{item.done} robots seulement sur {order.amount} : des VC avaient été détruits avant l’attaque.")
    mark = "" if item.applied else '<strong class="blocking">Sans effet</strong> · '
    return (f'<li class="{"fait-ok" if item.applied else "rate"}">{action_icon(order.action)}<div>{escape(text)}'
            + (f'<br><small>{" · ".join(filter(None, (escape(more), mark + escape(" ".join(details)))))}</small>' if more or details else "") + "</div></li>")


def orders_section(desk, *, title: str = "h2") -> str:
    """Les ordres joués à ce tour : ceux qui ont échoué d'abord. Vide pour la position de départ."""
    account = desk.account_of_turn
    if account is None:
        return ""
    head = f'<{title} id="ordres-joues">Vos ordres du tour {account.turn:02d}</{title}>'
    before, parts = desk.before, []
    if account.receipt is None:
        parts.append('<p class="avis blocking">Vous n’aviez envoyé aucun ordre pour ce tour : rien n’a été exécuté.</p>')
    failed = [item for item in account.orders if not item.applied]
    done = [item for item in account.orders if item.applied]
    if failed:
        parts.append(f'<h3>{chip(f"Sans effet ({len(failed)})", "attention")}</h3><ul class="ordres-joues">{"".join(order_text(i, before) for i in failed)}</ul>')
    if done:
        parts.append(f'<h3>{chip(f"Exécutés ({len(done)})", "ok")}</h3><ul class="ordres-joues">{"".join(order_text(i, before) for i in done)}</ul>')
    if account.receipt is not None and not account.orders:
        parts.append("<p>Vous aviez envoyé zéro ordre.</p>")
    left = desk.never_sent
    if left:
        rows = "".join(f"<li>{escape(order_label(before.knowledge, o, getattr(before, 'own_treasures', ())))}"
                       f"{'' if o.amount is None else f' · {o.amount}'}</li>" for o in left)
        parts.append(f'<h3>{chip(f"Préparés mais pas envoyés ({len(left)})")}</h3><p>Ces ordres étaient dans votre brouillon à la clôture. '
                     f'Ils n’ont pas été joués.</p><ul class="ordres-joues">{rows}</ul>')
    return head + "".join(parts)


def _thing(amount: int, ship: str) -> str:
    return f"{amount} {_ONE.get(ship, _THINGS[ship]) if amount < 2 else _THINGS[ship]}"


def _losses(facts: list[Fact], me: str) -> list[str]:
    """Les pertes d'une même flotte, ou d'un même monde, sous un même tireur : une seule phrase."""
    groups: dict[tuple, list[Fact]] = {}
    for fact in facts:
        groups.setdefault((fact.subject, fact.target, fact.other, fact.kind.rpartition("_")[2]), []).append(fact)
    rows = []
    for (subject, target, other, _), group in groups.items():
        first = group[0]
        lost: dict[str, int] = {}
        for fact in group:
            ship = fact.kind.split("_")[1]
            lost[ship] = lost.get(ship, 0) + fact.amount
        what = " et ".join(_thing(amount, ship) for ship, amount in lost.items())
        world = first.kind in ("perte_vi_combat", "perte_vp_combat")
        victim = "Le monde" if world else f"La flotte {subject}" if subject else "Au moins une flotte inconnue"
        owner = "" if first.player == "" else f" ({'vous' if first.player == me else first.player or 'neutre'})"
        author = ""
        if target is not None:
            battery, _, _ = target.partition(" ")
            shooter = (f"des {battery}" if battery in ("VI", "VP") else "des protections du monde" if target.startswith("monde ")
                       else f"de la flotte {target}")
            author = f" sous le feu {shooter} ({'vous' if other == me else other or 'neutre'})"
        elif other is not None:
            author = " sous votre feu" if other == me else f" sous le feu de {other}"
        rows.append(f"{victim}{owner} perd {what}{author}.")
    return rows


def events_section(desk, link: Callable[[str], str]) -> str:
    account, me = desk.account_of_turn, desk.view.player
    if account is None:
        return ""
    worlds: dict[Optional[str], list[Fact]] = {}
    for fact in account.facts:
        if fact.kind in LOSSES or sentence(fact, me):
            worlds.setdefault(fact.world, []).append(fact)
    known, blocks = {w.id for w in desk.view.worlds}, []
    mine = lambda world: any(me in (f.player, f.other) for f in worlds[world])
    for world in sorted(worlds, key=lambda w: (not mine(w), world_order(w or ""))):
        facts = worlds[world]
        rows = [sentence(f, me) for f in facts if f.kind not in LOSSES] + _losses([f for f in facts if f.kind in LOSSES], me)
        name = f"Monde {escape(world)}" if world else "Ailleurs"
        name = f'<a href="{link(world)}">{name}</a>' if world in known else name
        blocks.append(f'<div class="evenement{" mien" if mine(world) else ""}"><h3>{name}</h3>'
                      f'<ul>{"".join(f"<li>{escape(row)}</li>" for row in rows)}</ul></div>')
    cargo: dict[tuple[str, str], list[str]] = {}
    for fact in account.facts:
        _, ship, cause = [*fact.kind.split("_", 2), "", ""][:3]
        if fact.kind.startswith("perte_") and cause in _CAUSES:
            cargo.setdefault((fact.subject, cause), []).append(_thing(fact.amount, ship))
    if cargo:
        rows = "".join(f"<li>Flotte {escape(fleet)} : {' et '.join(lost)} en moins, {_CAUSES[cause]}.</li>"
                       for (fleet, cause), lost in cargo.items())
        blocks.append(f'<div class="evenement mien"><h3>Pertes hors combat</h3><ul>{rows}</ul></div>')
    body = f'<div class="evenements">{"".join(blocks)}</div>' if blocks else \
        '<p class="muted">Aucun combat, aucune capture et aucun pillage sur les mondes que vous voyez.</p>'
    return ('<h2>Combats et événements</h2>' + body
            + '<p class="muted">Seulement ce qui s’est passé sur les mondes que ce rapport vous montre.</p>')


def change(now: int, before: Optional[int]) -> str:
    """L'écart avec le tour précédent, lisible sans couleur."""
    if before is None or now == before:
        return ""
    return f' <span class="ecart {"plus" if now > before else "moins"}">{now - before:+d}</span>'


def _table(head: list[str], rows: list[str], label: str) -> str:
    return (f'<div class="tableau"><table aria-label="{escape(label)}"><thead><tr>'
            + "".join(f'<th scope="col">{title}</th>' for title in head) + f'</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def worlds_section(desk, link: Callable[[str], str]) -> str:
    view, before = desk.view, desk.before
    old = {w.id: w.details for w in owned_worlds(before.knowledge)} if before is not None else {}
    said: dict[str, list[str]] = {}
    for fact in desk.account_of_turn.facts if desk.account_of_turn is not None else ():
        if fact.kind in _GROWTH and fact.world is not None:
            said.setdefault(fact.world, []).append(_GROWTH[fact.kind](fact.amount or 0, fact))
    fields = (("population", "Population"), ("industries", "Industries"), ("mp", "MP"), ("mining_capacity", "Capacité minière"),
              ("vi", "VI"), ("vp", "VP"))
    rows = []
    worlds = sorted(owned_worlds(view), key=lambda w: world_order(w.id))
    for world in worlds:
        past = old.get(world.id)
        name = f"{escape(world.id)}" + (f" · {escape(world.name)}" if isinstance(world, NamedWorldIntel) and world.name else "")
        new = ' <span class="ecart plus">nouveau</span>' if before is not None and past is None else ""
        cells = "".join(f'<td>{getattr(world.details, key)}{change(getattr(world.details, key), None if past is None else getattr(past, key))}</td>'
                        for key, _ in fields)
        rows.append(f'<tr><th scope="row"><a href="{link(world.id)}">{name}</a>{new}</th>{cells}'
                    f'<td>{escape(", ".join(said.get(world.id, ())))}</td></tr>')
    lost = sorted(set(old) - {w.id for w in worlds}, key=world_order)
    known = {w.id for w in view.worlds}
    gone = "" if not lost else "<p class=\"blocking\">Mondes perdus ce tour : " + ", ".join(
        f'<a href="{link(w)}">{escape(w)}</a>' if w in known else escape(w) for w in lost) + ".</p>"
    return ("<h2>Vos mondes</h2>" + gone + (_table(["Monde", *(title for _, title in fields), "Ce tour"], rows, "Vos mondes")
                                          if rows else '<p class="muted">Aucun monde.</p>'))


def fleets_section(desk, link: Callable[[str], str]) -> str:
    before = desk.before
    old = {f.id: f for f in before.knowledge.own_fleets} if before is not None else {}
    fleets = sorted(desk.view.own_fleets, key=lambda f: world_order(f.id))
    rows = []
    for fleet in fleets:
        past = old.get(fleet.id)
        moved = f"venue de {past.world}" if past is not None and past.world != fleet.world else ""
        new = ' <span class="ecart plus">nouvelle</span>' if before is not None and past is None else ""
        cells = "".join(f"<td>{getattr(fleet, key)}{change(getattr(fleet, key), None if past is None else getattr(past, key))}</td>"
                        for key in ("vc", "vt", "cargo_mp"))
        # Le reste de la cargaison et l'attitude se lisent dans la phrase complète de la flotte.
        rest = own_fleet_text(fleet).partition(" en cargaison")
        extra = " · ".join(part for part in (rest[0].partition(" MP")[2].strip(" +"), rest[2].strip(" ·")) if part)
        rows.append(f'<tr><th scope="row"><a href="{link(fleet.world, fleet.id)}">{escape(fleet.id)}</a>{new}</th>'
                    f'<td>{escape(fleet.world)}{f" <small>{escape(moved)}</small>" if moved else ""}</td>{cells}<td>{escape(extra)}</td></tr>')
    lost = sorted(set(old) - {f.id for f in fleets}, key=world_order)
    gone = f'<p class="blocking">Flottes perdues ce tour : {escape(", ".join(lost))}.</p>' if lost else ""
    return "<h2>Vos flottes</h2>" + gone + (_table(["Flotte", "Monde", "VC", "VT", "MP à bord", "Autre"], rows, "Vos flottes")
                                          if rows else '<p class="muted">Aucune flotte.</p>')


def points_section(desk) -> str:
    score, before = desk.report.score, desk.before.score if desk.before is not None else None
    if score is None:
        return ""
    now, past = Counter(dict(score.motives)), Counter(dict(before.motives) if before is not None else {})
    names = sorted({*now, *past}, key=lambda name: (-now[name], name))
    rows = [f'<tr><th scope="row">{escape(_MOTIVES.get(name, name))}</th><td>{now[name]:+d}</td><td>{past[name]:+d}</td></tr>'
            for name in names]
    rows.append(f'<tr class="total"><th scope="row">Total du tour</th><td>{score.delta:+d}</td>'
                f'<td>{before.delta if before is not None else 0:+d}</td></tr>')
    interim = ""
    if desk.interim is not None:
        first, place = desk.interim
        interim = f"<p>Score du premier : <strong>{first} points</strong>. Votre place : <strong>{place}{'re' if place == 1 else 'e'}</strong>.</p>"
    return (f"<h2>Vos points</h2><p><strong>{score.total} points</strong>, dont {score.delta:+d} ce tour.</p>{interim}"
            + _table(["Motif", "Ce tour", "Tour précédent"], rows, "Vos points par motif"))


def _measures(report) -> dict[str, Optional[int]]:
    """Les chiffres suivis d'un tour à l'autre."""
    found = {"Points": report.score.total if report.score is not None else None,
             "Points du tour": report.score.delta if report.score is not None else None}
    return found | {label: None if report.statistics is None else getattr(report.statistics, name) for name, label in LABELS.items()}


def evolution_section(desk) -> str:
    turns = [t for t in range(max(desk.first, desk.view.turn - PAST_TURNS + 1), desk.view.turn + 1)]
    columns = [_measures(desk.report if turn == desk.view.turn else desk.read(turn)) for turn in turns]
    kept = [(turn, column) for turn, column in zip(turns, columns) if any(value is not None for value in column.values())]
    if len(kept) < 2:
        return ""
    rows = []
    for name in kept[0][1]:
        values = [column[name] for _, column in kept]
        if any(values):
            rows.append(f'<tr><th scope="row">{escape(name)}</th>' + "".join(
                f"<td>{'–' if value is None else value}{'' if rank == 0 or value is None or name == 'Points du tour' else change(value, values[rank - 1])}</td>"
                for rank, value in enumerate(values)) + "</tr>")
    return "<h2>Évolution</h2>" + _table(["", *(f"Tour {turn:02d}" for turn, _ in kept)], rows, "Évolution tour par tour")


def summary(desk) -> str:
    """Les chiffres importants, chacun avec son écart."""
    now, before = _measures(desk.report), {} if desk.before is None else _measures(desk.before)
    names = ("Points", "Mondes", "Flottes", "Vaisseaux", "Populations", "Robots", "Industries", "Industries actives",
             "Capacité minière", "Trésors")
    cards = "".join(f"<li><span>{name}</span><strong>{now[name]}</strong>{change(now[name], before.get(name))}</li>"
                    for name in names if now[name] is not None and (now[name] or before.get(name)))
    return f'<ul class="reperes">{cards}</ul>' if cards else ""


def account_body(desk) -> str:
    view = desk.view
    latest = view.turn if desk.current else desk.latest
    choices = "".join(f'<option value="{turn}"{" selected" if turn == view.turn else ""}>Tour {turn:02d}{" (départ)" if turn == 0 else ""}</option>'
                      for turn in range(latest, desk.first - 1, -1))
    return account_sections(desk, f'<form method="get" action="{desk.base}/bilan"><label class="cache" for="choix-tour">Tour</label>'
                                  f'<select id="choix-tour" name="tour">{choices}</select><button class="action">Voir</button></form>')


def account_sections(desk, turns: str = "") -> str:
    """Le compte rendu lui-même, et son sommaire. `turns` : le choix du tour, s'il y en a un."""
    report, view = desk.report, desk.view
    link = lambda world, fleet=None: desk.link(monde=world, flotte=fleet)
    people = ""
    if view.encounters:
        people += f'<p>Joueurs rencontrés : {escape(", ".join(view.encounters))}.</p>'
    people += jihad_text(report, link) + military_levels(report)
    sections = [("ordres", "Ordres du tour", orders_section(desk) or "<h2>Position de départ</h2><p>Aucun tour n’a encore été joué.</p>"),
                ("evenements", "Événements", events_section(desk, link)), ("points", "Points", points_section(desk)),
                ("evolution", "Évolution", evolution_section(desk)), ("mondes", "Mondes", worlds_section(desk, link)),
                ("flottes", "Flottes", fleets_section(desk, link)), ("statistiques", "Statistiques", statistics(report, "h2") if report.surveys else ""),
                ("autres", "Autres joueurs", f"<h2>Autres joueurs</h2>{people}" if people else "")]
    kept = [item for item in sections if item[2]]
    index = "".join(f'<li><a href="#cr-{key}">{title}</a></li>' for key, title, _ in kept)
    return (summary(desk) + f'<div class="deux bilan"><nav class="sommaire" aria-label="Sommaire du compte rendu">{turns}<ul>{index}</ul></nav>'
            f'<div>{"".join(f"<section id=\"cr-{key}\">{section}</section>" for key, _, section in kept)}</div></div>')
