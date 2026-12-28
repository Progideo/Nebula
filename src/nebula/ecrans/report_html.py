"""Vue HTML du rapport, de la carte et de la fiche latérale."""

from html import escape
from typing import Callable, Optional

from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import (
    DetailedFleet, OwnFleet, OwnPosturedFleet, TotalFleet, carried_converts, carried_population, carried_robots,
    carries_bomb,
)
from nebula.partie.known_worlds import (
    CONVERTED_DETAILS, ROBOT_DETAILS, BombedWorldIntel,
    MevaWorldDetails, NamedWorldIntel, PlunderedWorldIntel, WorldIntel, active_industries,
)
from nebula.partie.player_report import OwnBlackHoleOutcome, OwnMpLoadOutcome, OwnUnforeseenOutcome
from nebula.partie.publication import PublishedReport
from nebula.regles.espionage import CATEGORIES, LABELS
from nebula.regles.report_mentions import FleetTrail


_MOTIVES = {
    "populations": "Populations",
    "industries": "Industries",
    "industries_actives": "Industries actives",
    "livraisons_mp": "Livraisons de matières premières",
    "dechargements_pc": "Déchargements de PC",
    "capacite_miniere": "Capacité minière",
    "pillages": "Pillages",
    "flottes_possedees": "Flottes possédées",
    "mondes_possedes": "Mondes possédés",
    "vaisseaux_detruits": "Vaisseaux détruits",
    "mondes_robotises": "Mondes robotisés",
    "populations_detruites": "Populations détruites",
    "bombes_larguees": "Bombes larguées",
    "industries_detruites": "Industries détruites",
    "mondes_convertis": "Mondes convertis",
    "convertis": "Convertis",
    "destructions_en_combat": "Destructions en combat",
    "destructions_en_jihad": "Destructions en Jihad",
    "martyrs": "Martyrs",
    "localisations": "Mondes localisés",
    "observations": "Mondes observés",
    "potentiel_exploration": "Potentiel d’exploration des mondes de départ",
    "mises_en_valeur": "Mises en valeur",
    "tresors_ordinaires": "Trésors ordinaires",
    "tresors_speciaux": "Trésors spéciaux",
    "la_chose": "La Chose",
    "tresors_musees": "Musées",
    "bonus_final_musees": "Bonus final des musées",
    "bonus_final_tomes": "Bonus final des tomes",
    "bonus_final_collections": "Bonus final des collections",
    "tresors_familles": "Familles de trésors",
    "bonus_final_familles": "Bonus final des familles",
}


def passage_text(passage) -> str:
    """Ce qu'une flotte a perdu dans un trou noir, et où elle en est sortie."""
    people = f", {passage.people_lost} populations ou robots à bord" if passage.people_lost else ""
    return (f"Passage par le trou noir {passage.entrance}, sortie sur le monde {passage.exit}. Pertes : {passage.vc_lost} VC, "
            f"{passage.vt_lost} VT et {passage.mp_lost} MP{people}.")


def military_levels(report: PublishedReport) -> str:
    rows = "".join(f'<li>{escape(t.player)} · Défense (DEF) {t.defence}{"" if t.attack is None else f" · Attaque (ATT) {t.attack}"}</li>'
                   for t in report.known_military)
    return f"<h3>Niveaux militaires connus</h3><ul>{rows}</ul>" if rows else ""


def jihad_text(report: PublishedReport, world_href: Callable[[str], str]) -> str:
    """Le Jihad du joueur, et les mondes vus ce tour que sa cible a corrompus (R02 § VI.4.1 p. 29)."""
    jihad = report.jihad
    if jihad is None:
        return ""
    worlds = ", ".join(f'<a href="{world_href(world)}">{escape(world)}</a>' for world in jihad.corrupted)
    seen = f"<p>Mondes corrompus par {escape(jihad.target)}, vus ce tour : {worlds}.</p>" if worlds else ""
    return (f'<h3>Jihad</h3><p>Déclaré à {escape(jihad.target)} au tour {jihad.declared:02d} · '
            f'changement possible à partir du tour {jihad.change_from:02d}</p>{seen}')


def _report(report: PublishedReport, world_href: Callable[[str], str], *, orders: Optional[str] = None) -> str:
    """`orders` : le compte rendu des ordres déjà rédigé, à la place de la liste brute."""
    known = {world.id for world in report.knowledge.worlds}
    captures = [
        f'<li>Capture observée · <a href="{world_href(world)}">monde {escape(world)}</a></li>'
        for world in report.captures if world in known
    ]
    contents = ['<section class="report" aria-labelledby="compte-rendu">',
                '<h2 id="compte-rendu">Compte rendu</h2>', "<h3>Événements</h3>"]
    if captures:
        contents.append(f'<ul>{"".join(captures)}</ul>')
    else:
        contents.append('<p class="muted">Aucune capture publiée dans ce rapport.</p>')

    if orders is not None:
        contents.append(orders)
    elif report.orders:
        rows = []
        for order in report.orders:
            text = (f'<li>{escape(order.id)} · phase {escape(order.phase)} · '
                    f'{"appliqué" if order.applied else "sans effet"}')
            if isinstance(order, OwnBlackHoleOutcome):
                passage = order.passage
                text += (f' · Passage par le trou noir <a href="{world_href(passage.entrance)}">'
                         f'{escape(passage.entrance)}</a> · Flotte {escape(passage.fleet)} · Sortie '
                         f'<a href="{world_href(passage.exit)}">{escape(passage.exit)}</a>'
                         f' · Pertes du passage {passage.vc_lost} VC, {passage.vt_lost} VT et {passage.mp_lost} MP')
                if passage.people_lost:
                    text += f', {passage.people_lost} populations ou robots à bord'
            elif isinstance(order, OwnMpLoadOutcome):
                text += f' · {order.amount} MP chargées'
            elif isinstance(order, OwnUnforeseenOutcome):
                text += ' · cas de jeu que les règles codées ne traitent pas encore, signalé à l’arbitre'
            rows.append(text + '</li>')
        items = "".join(rows)
        contents.append(f"<h3>Résultats de vos ordres</h3><ul>{items}</ul>")
    if report.knowledge.encounters:
        players = ", ".join(escape(player) for player in report.knowledge.encounters)
        contents.append(f"<h3>Rencontres publiées</h3><p>{players}</p>")
    contents.append(military_levels(report))
    contents.append(jihad_text(report, world_href))
    if report.score is not None:
        score = report.score
        contents.append(f"<h3>Votre score</h3><p>{score.total} points · {score.delta:+d} ce tour</p>")
        if score.motives:
            items = "".join(f'<li>{escape(_MOTIVES.get(label, label))} · {delta:+d}</li>'
                            for label, delta in score.motives)
            contents.append(f"<ul>{items}</ul>")
    if report.statistics is not None:
        contents.append(statistics(report))
    contents.append("</section>")
    return "".join(contents)


def statistics(report: PublishedReport, title: str = "h3") -> str:
    """Statistiques du joueur et relevés de ses espions (R02 § IV.4 pp. 18–20)."""
    surveys = {CATEGORIES[survey.category]: survey for survey in report.surveys}
    rows = []
    for name, label in LABELS.items():
        value = str(getattr(report.statistics, name))
        survey = surveys.get(name)
        if survey is not None:
            ranking = " · ".join(f'{entry.rank}. {"Inconnu" if entry.player is None else entry.player} : {entry.value}'
                                 for entry in survey.entries)
            value += (f" · Espions : {ranking} · Moyenne : {survey.average} · "
                      f"Marge d’erreur : {survey.error} %")
        rows.append(f"<dt>{label}</dt><dd>{escape(value)}</dd>")
    return f'<{title}>Statistiques</{title}><dl>{"".join(rows)}</dl>'


def _trail(trail: FleetTrail) -> str:
    owner = f"{trail.fleet} · {trail.owner}"
    if trail.destination is None:
        return f'{owner} · Arrivée {"de " + trail.origin if trail.origin else "d’un monde inconnu"}'
    if trail.origin is None:
        return f"{owner} · Partie vers {trail.destination}"
    return f"{owner} · Passée ici, de {trail.origin} vers {trail.destination}"


def meva_indicator(world: WorldIntel, report_turn: int) -> Optional[str]:
    """Valeur brute publiée, datée si l'observation est ancienne (NBL-D39)."""
    details = world.details
    if not isinstance(details, MevaWorldDetails):
        return None
    text = f"E = {details.meva_count}/8"
    return text if world.seen_turn == report_turn else f"{text} au tour {world.seen_turn:02d}"


def world_facts(view: Knowledge, world: WorldIntel) -> list[tuple[str, str]]:
    """Tout ce que le rapport dit d'un monde, dans l'ordre d'affichage."""
    coordinates = "Inconnues"
    if world.coordinates is not None:
        coordinates = f"({world.coordinates[0]}, {world.coordinates[1]})"
    facts = [("Coordonnées", coordinates)]
    if isinstance(world, NamedWorldIntel):
        facts.insert(0, ("Nom observé", world.name))
    details = world.details
    if details is not None:
        facts += [
            ("Propriétaire observé", "Neutre" if details.owner is None else details.owner),
            ("Population", str(details.population)), ("Plafond de population", str(details.cap)),
            ("Industries", str(details.industries)),
        ]
        if isinstance(details, ROBOT_DETAILS):
            # R02 § III.1.5 p. 8 : [P=25R(167)], des robots au-delà du plafond survivent (légende p. 52).
            facts[-3] = ("Population", f"{details.population}R · robots")
        if isinstance(details, CONVERTED_DETAILS):
            # R02 § III.1.5 p. 8 : [P=86(167)/12C:"Miria"].
            facts.insert(-2, ("Convertis", f"{details.converts} · Foi de {details.faith}"))
        if active_industries(world) is not None and world.seen_turn == view.turn:
            facts.append(("Industries actives au prochain tour", str(active_industries(world))))
        mine_blocked = (isinstance(world, PlunderedWorldIntel) and world.plunder_countdown > 0
                        and details.mining_capacity > 0)
        capacity_label = "Capacité minière acquise" if mine_blocked else "Capacité minière"
        facts += [
            ("Matières premières", str(details.mp)), (capacity_label, str(details.mining_capacity)),
            ("Protections VP", str(details.vp)), ("Vaisseaux VI", str(details.vi)),
        ]
        if isinstance(world, PlunderedWorldIntel):
            facts.append(("Pillages observés", str(world.plunder_count)))
            recovery = str(world.plunder_countdown) if world.plunder_countdown else "Monde rétabli"
            label = "Tours de récupération restants lors de l’observation"
            facts.append((label, recovery))
        if mine_blocked:
            facts.append(("Extraction lors de l’observation", "Suspendue par le pillage"))
    indicator = meva_indicator(world, view.turn)
    if indicator is not None:
        facts.append(("Mises en valeur", indicator))
    return facts


def industries_text(world: WorldIntel) -> str:
    """« 4 / 8 » : actives, puis total, comme le compte rendu d'origine ; le total seul si les actives manquent."""
    active, total = active_industries(world), world.details.industries
    return str(total) if active is None or not total else f"{active} / {total}"


def world_marks(report: PublishedReport, world: WorldIntel) -> str:
    lines = []
    jihad = report.jihad
    if jihad is not None and world.id in jihad.corrupted:
        # R02 § VI.4.1 p. 29 : « indiqué clairement dans le CR du joueur juste en-dessous du nom du monde ».
        lines.append(f'<p><strong>Monde corrompu par {escape(jihad.target)}</strong> · Jihad</p>')
    return "".join(lines) + bombed_mark(world)


def bombed_mark(world: WorldIntel) -> str:
    """R02 § VII.1.4 p. 39 et notations p. 49 : `M#28`, « détruit par la BOMBE au moins une fois »."""
    return "<p><strong>Monde bombé</strong> · détruit par la bombe au moins une fois</p>" if isinstance(world, BombedWorldIntel) else ""


def own_fleet_text(fleet: OwnFleet) -> str:
    """Contenu et attitude de sa propre flotte."""
    posture = ""
    if isinstance(fleet, OwnPosturedFleet):
        posture = " · En paix" if fleet.peaceful else " · En guerre"
    bomb = " · Transporte la bombe" if carries_bomb(fleet) else ""
    # `[2,7N]`, publié à son seul propriétaire (NBL-D112).
    people = carried_population(fleet)
    people = f" + {people} non-convertis" if people else ""
    # `[2,7N,3C]`, ses convertis à bord (NBL-D130).
    converts = carried_converts(fleet)
    people += f" + {converts} convertis" if converts else ""
    # `[2,7N,2R]`, ses robots à bord (NBL-D136).
    robots = carried_robots(fleet)
    people += f" + {robots} robots" if robots else ""
    return f"{fleet.vc} VC + {fleet.vt} VT · {fleet.cargo_mp} MP{people} en cargaison{posture}{bomb}"


def foreign_fleet_text(fleet) -> Optional[str]:
    if isinstance(fleet, DetailedFleet):
        ships = f"{fleet.vc} VC + {fleet.vt} VT"
    elif isinstance(fleet, TotalFleet):
        ships = f"{fleet.total} vaisseaux au total"
    else:
        return None
    owner = "Neutre" if fleet.owner is None else fleet.owner
    return f"{owner} · {ships}{' · Transporte la bombe' if carries_bomb(fleet) else ''}"
