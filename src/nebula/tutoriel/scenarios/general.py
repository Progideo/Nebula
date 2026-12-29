"""De la première émigration au premier combat, avec un Empereur."""

from dataclasses import replace

from nebula.creation.galaxy import VERSION, DraftGalaxy, GalaxySpec, MapWorld
from nebula.creation.start_setup import (
    ArchiveStartSettings, ChosenEntry, EntryChoice, Resources, StartDossier, freeze_start,
)
from nebula.partie.draft_route import RouteSelection, route_origin
from nebula.partie.known_fleets import carried_people
from nebula.partie.publication import PublishedReport
from nebula.partie.turn_account import TurnAccount
from nebula.partie.turn_records import Mode, PlayerTurn
from nebula.regles.orders import Action, Order, RouteOrder
from nebula.regles.research import Technology
from nebula.regles.state import Fleet
from ..scenario import ACCOUNT, OPPONENT, Step, profile

TITLE = "Premiers tours avec un Empereur"
TURNS = 6
STORY = ("Trois routes quittent votre monde. Au bout de chacune, vos éclaireurs ont repéré une planète. "
         "Aucune nouvelle de ses habitants. Chez vous, les mines produisent trop peu pour alimenter "
         "durablement les industries. Où enverrez-vous votre première flotte ?")
MISSION = ("Vous êtes Astre, un Empereur. Vos populations, vos industries et vos mines vous rapportent "
           "des points à chaque tour. Pour développer votre empire, il faudra d’abord le ravitailler.")
FIRST_TURN = ("Depuis le monde 1, vous allez envoyer un habitant vers chacun des trois mondes voisins, "
              "puis construire des vaisseaux et faire partir votre première flotte.")
_PLAYER, _RIVAL = "Astre", "Éclipse"


def start() -> StartDossier:
    """Deux départs à six sauts. Le monde 2 alimente le 1, le monde 3 commande le passage vers le 4."""
    worlds = (
        MapWorld("1", (1, 2), ("2", "3", "8")),
        MapWorld("2", (2, 1), ("1", "3")),
        MapWorld("3", (2, 3), ("1", "2", "4")),
        MapWorld("4", (3, 2), ("3", "5")),
        MapWorld("5", (4, 3), ("4", "6")),
        MapWorld("6", (5, 2), ("5", "7")),
        MapWorld("7", (6, 1), ("6", "9", "10")),
        MapWorld("8", (0, 3), ("1",)),
        MapWorld("9", (7, 0), ("7", "10")),
        MapWorld("10", (7, 2), ("7", "9")),
    )
    galaxy = DraftGalaxy(GalaxySpec(8, 4, len(worlds), 2), 0, VERSION, worlds, ("1", "10"))
    settings = ArchiveStartSettings(TITLE, Resources(50, 100, 30, 30, 2, 1, 1), Resources(20, 100, 2, 6, 1),
                                    duration_min=TURNS, duration_max=TURNS, mode=Mode.AUTOMATED)
    entries = tuple(ChosenEntry(account, (EntryChoice("empereur", name, TURNS),), 0)
                    for account, name in ((ACCOUNT, _PLAYER), (OPPONENT, _RIVAL)))
    dossier = freeze_start(galaxy, settings, entries, ((_PLAYER, "1"), (_RIVAL, "10")))
    return _frontier(dossier)


def _frontier(dossier: StartDossier) -> StartDossier:
    """Comme au départ normal, les numéros de flotte ne donnent pas le numéro du monde de départ."""
    numbers = {fleet.id: str(rank) for rank, fleet in enumerate(dossier.fleets, 101)}

    def renamed(fleets):
        return tuple(replace(f, id=numbers[f.id]) for f in fleets)

    reports = tuple(replace(r, knowledge=replace(r.knowledge, own_fleets=renamed(r.knowledge.own_fleets)))
                    for r in dossier.reports)
    worlds = tuple(replace(w, mining_capacity=8, industries=5) if w.id == "2" else w for w in dossier.worlds)
    scouts = (Fleet("111", _RIVAL, "4", 2, 0, 0, False), Fleet("112", _RIVAL, "4", 4, 0, 0, False))
    return replace(dossier, worlds=worlds, fleets=renamed(dossier.fleets) + scouts, reports=reports)


def opponent(turn: int) -> tuple[Order, ...]:
    if turn == 1:
        return (Order("garde", _RIVAL, Action.BUILD_VI, "10", amount=15),)
    if turn == 4:
        return (Order("avant-garde", _RIVAL, Action.MOVE, "111", "3"),)
    if turn == 6:
        return (Order("riposte", _RIVAL, Action.CONDITIONAL_FIRE, "112", "101"),)
    return ()


# Même numérotation que l’ajout au brouillon, car l’empreinte du lot intervient dans les tirages.
_ORDERS = {
    1: (Order("o001", _PLAYER, Action.EMIGRATE, "1", "2", 1),
        Order("o002", _PLAYER, Action.EMIGRATE, "1", "3", 1),
        Order("o003", _PLAYER, Action.EMIGRATE, "1", "8", 1),
        Order("o004", _PLAYER, Action.BUILD_VC, "1", "101", 8),
        Order("o005", _PLAYER, Action.MOVE, "101", "2")),
    2: (Order("o001", _PLAYER, Action.LOAD_MP, "101", amount=6),
        Order("o002", _PLAYER, Action.MOVE, "101", "1"),
        Order("o003", _PLAYER, Action.BUILD_VI, "3", amount=1)),
    3: (Order("o001", _PLAYER, Action.UNLOAD_MP, "101", amount=6),
        Order("o002", _PLAYER, Action.BUILD_INDUSTRY, "2", amount=1),
        Order("o003", _PLAYER, Action.BUILD_VP, "3", amount=1)),
    4: (Order("o001", _PLAYER, Action.BUILD_INDUSTRY, "2", amount=1),
        Order("o002", _PLAYER, Action.SET_PEACE, "101")),
    5: (Order("o001", _PLAYER, Action.BUILD_INDUSTRY, "1", amount=1),
        RouteOrder("o002", _PLAYER, Action.ROUTE, "101", path=("3", "4"))),
    6: (Order("o001", _PLAYER, Action.RESEARCH_ATT, "2", amount=5),
        Order("o002", _PLAYER, Action.SET_WAR, "101"),
        Order("o003", _PLAYER, Action.FIRE, "101", "112")),
}
_HOME = "/carte?monde=1"
_MINE = "/carte?monde=2"
_PASSAGE = "/carte?monde=3"


def advice(turn: int) -> tuple[Order, ...]:
    """La partie témoin, jouée par les essais. Seul le joueur remplit son brouillon."""
    return _ORDERS[turn]


def _elsewhere(reason: str) -> Step:
    return Step("Adaptez votre plan", reason + " Continuez avec vos ordres ou ouvrez Reprise pour refaire le tour.",
                "Comparez les ordres joués à la position actuelle de vos flottes dans le compte rendu.",
                "Vous pouvez poursuivre avec « Jouer le tour » ou ouvrir « Reprise » pour refaire le tour précédent.",
                link="/bilan")


def _departure(home) -> tuple[Step, ...]:
    mine, passage, third, build, move = advice(1)
    return (
        Step("Repérez le monde 1 au double cadre",
             f"Lisez Industries. Vos {home.active} industries actives donnent {home.active} unités de production "
             "(UP). Rien à construire pour l’instant.",
             "Le double cadre signale votre monde de départ. Sur téléphone, choisissez Agrandir la fiche.",
             f"Ouvrez le monde 1. Industries indique {home.active} actives sur {home.industries}. "
             "Un voisin sans fiche détaillée a seulement été repéré.", link=_HOME),
        Step("Envoyez un habitant sur le monde 2",
             "Dans Population, choisissez Émigrer. Indiquez le monde 2 et 1 habitant, puis Ajouter au brouillon.",
             "Le départ coûte 1 UP. Un habitant peut prendre un monde neutre si personne n’y en envoie autant.",
             "Dans Population, choisissez Émigrer, destination 2, puis tapez 1 et cliquez sur Ajouter au brouillon.",
             mine, _HOME),
        Step("Envoyez un autre habitant sur le monde 3",
             "Prenez de l’avance. Un monde conquis tôt rapporte des points chaque tour. Répétez Émigrer vers le 3.",
             "Les émigrations partiront ensemble. La jauge Production engagée suit vos dépenses.",
             "Dans Population, choisissez Émigrer, destination 3, population 1. Ajoutez cet ordre au brouillon.",
             passage, _HOME),
        Step("Envoyez un habitant sur le monde 8",
             "Suivez les trois liaisons du monde 1. Le 8 reste à explorer. Ajoutez une troisième émigration.",
             "Le point d’interrogation signale un monde inconnu. Une émigration peut échouer si un rival arrive.",
             "Dans Population, choisissez Émigrer, destination 8, population 1. Ajoutez cet ordre au brouillon.",
             third, _HOME),
        Step(f"Construisez {build.amount} VC sur la flotte 101",
             "Dans Industries, choisissez VC et la flotte 101. Chaque vaisseau coûte une matière première (MP). "
             "Gardez un stock pour le prochain tour.",
             "Un vaisseau de combat (VC) porte une unité. Inutile de dépenser toutes vos UP pour le premier convoi.",
             f"Dans Industries, choisissez VC, flotte 101, entrez {build.amount} et ajoutez au brouillon.",
             build, _HOME),
        Step("Faites partir la flotte 101 vers le monde 2",
             "Envoyez la flotte en reconnaissance dès sa construction. Dans Flotte 101, choisissez Déplacer, "
             "destination 2, puis tracez et enregistrez le trajet.",
             "Vous ignorez encore les ressources des trois voisins. Au prochain tour, comparez leurs mines.",
             "Choisissez la destination 2, cliquez sur Tracer puis sur Enregistrer ce déplacement.",
             move, "/carte?monde=1&flotte=101"),
    )


def _supply(report, owned, fleet, car) -> tuple[Step, ...]:
    home, mine = owned.get("1"), owned.get("2")
    score = report.score
    active = dict(score.motives).get("industries_actives", 0)
    read = Step("Lisez le compte rendu du premier tour",
                f"{_captures(report)} Vous marquez {score.delta} points, dont {active} pour les industries actives. "
                "Retrouvez-les dans Points.",
                "Dans le sommaire, Événements et Points expliquent ce résultat.",
                "Ouvrez Événements puis Points. L’Empereur gagne aussi des points pour ses populations, "
                "ses industries et la capacité de ses mines.", link="/bilan")
    if not home or not mine or not fleet:
        plan = _elsewhere("Ce convoi demande les mondes 1 et 2 et une flotte 101 équipée.")
        return (replace(plan, why=f"{read.why} {plan.why}"),)
    find = Step("Comparez les mines des mondes 1 et 2",
                f"Au monde 1, {home.active} industries sur {home.industries} sont actives. Sa mine fournit au plus "
                f"{home.mining_capacity} MP par tour. Lisez Mine sur le monde 2.",
                "Chaque UP demande une industrie, un habitant et une MP. Comparez les stocks avant de charger.",
                f"Au monde 2, Mine indique {mine.mining_capacity} MP par tour. Matières indique les {mine.mp} MP "
                "déjà disponibles.", link=_MINE)
    if fleet.world in ("1", "3"):
        return read, find, Step(
            "Rejoignez la mine du monde 2", "La flotte doit être sur place au début du tour pour charger.",
            "Sur la flotte 101, choisissez Déplacer. Vous pourrez charger au prochain tour.",
            "Choisissez la destination 2, tracez puis enregistrez le déplacement.",
            replace(advice(1)[-1], id="o001"), f"/carte?monde={fleet.world}&flotte=101")
    if fleet.world != "2":
        return read, find, _elsewhere("La flotte 101 est loin du monde 2.")
    return read, find, *_load(mine, fleet, car), _protect(owned.get("3"), advice(2)[2])


def _load(mine, fleet, car) -> tuple[Step, ...]:
    load, move, _ = advice(2)
    free = fleet.vc + fleet.vt * car - fleet.cargo_mp - carried_people(fleet)
    capacity = f"Chaque VT porte {car} MP grâce au niveau CAR." if fleet.vt else "Chaque VC porte une MP."
    amount = min(load.amount, mine.mp, free)
    if amount <= 0:
        return (_elsewhere("Vérifiez le stock de la mine et la place libre à bord avant de charger."),)
    return (
        Step(f"Chargez {amount} MP sur la flotte 101",
             f"Le monde 2 possède {mine.mp} MP et peut en extraire {mine.mining_capacity} par tour. "
             "Choisissez Charger MP. " + capacity,
             "Ce monde peut renouveler son stock. Réservez les matières du convoi au lieu de les dépenser ici.",
             f"Dans Flotte 101, choisissez Charger MP, entrez {amount} et ajoutez cet ordre au brouillon.",
             replace(load, amount=amount), _MINE + "&flotte=101"),
        Step("Ramenez la cargaison au monde 1",
             "La flotte charge avant de partir. Dans Flotte 101, tracez et enregistrez le retour au monde 1.",
             "Le déchargement précède le déplacement. La cargaison doit arriver un tour avant la livraison.",
             "Choisissez Déplacer, destination 1, puis Tracer et Enregistrer ce déplacement.",
             move, _MINE + "&flotte=101"),
    )


def _protect(world, order) -> Step:
    if not world or world.active < 1:
        return _elsewhere("Le monde 3 doit vous appartenir et disposer d’une UP pour construire une protection.")
    if order.action == Action.BUILD_VI:
        return Step("Protégez les industries du monde 3",
                    "Le 3 ouvre la route vers le 4. Sur le monde 3, ouvrez Industries puis VI. Ajoutez-en 1.",
                    "Un VI reste sur place, reçoit les tirs contre les industries et empêche la prise par une flotte.",
                    "Cliquez sur Monde 3 dans le guide, puis Industries, VI, quantité 1 et Ajouter au brouillon.",
                    order, _PASSAGE)
    return Step("Protégez les habitants du monde 3",
                "Revenez au monde 3. Dans Industries, ajoutez 1 VP. Il reçoit les tirs dirigés contre la population.",
                "Un VI protège les industries, un VP les habitants. Les deux restent sur le monde.",
                "Cliquez sur Monde 3 dans le guide, puis Industries, VP, quantité 1 et Ajouter au brouillon.",
                order, _PASSAGE)


def _industry(world, order) -> Step:
    if not world or world.active < 4:
        return _elsewhere(f"Il faut 4 UP sur votre monde {order.subject} pour ajouter une industrie.")
    if order.subject == "2":
        reason = (f"Sa mine peut fournir {world.mining_capacity} MP par tour pour {world.industries} industries. "
                  "Ouvrez Industries et ajoutez-en 1 pour utiliser ce surplus.")
    else:
        reason = (f"Le monde 1 a {world.mp} MP pour {world.industries} industries. Ouvrez Industries et ajoutez-en 1. "
                  "Pensez aussi aux MP du prochain tour.")
    return Step(f"Ajoutez une industrie au monde {order.subject}", reason,
                "Une industrie coûte 4 UP à l’Empereur. Elle rapporte un point par tour et un autre si elle travaille.",
                f"Sur le monde {order.subject}, ouvrez Industries, puis Industries. Entrez 1 et ajoutez au brouillon.",
                order, f"/carte?monde={order.subject}")


def _unload(home, fleet) -> Step:
    return Step(f"Déchargez {fleet.cargo_mp} MP",
                f"Dans Flotte 101, choisissez Décharger MP. Vos {home.active} UP sont déjà fixées. "
                "La livraison servira au tour suivant.",
                "Le stock du monde et la cargaison de la flotte sont séparés.",
                f"Dans la flotte 101, choisissez Décharger MP, entrez {fleet.cargo_mp} et ajoutez au brouillon.",
                replace(advice(3)[0], amount=fleet.cargo_mp), _HOME + "&flotte=101")


def _deliver(owned, fleet, car) -> tuple[Step, ...]:
    _, build, protect = advice(3)
    home, mine = owned.get("1"), owned.get("2")
    if home and mine and fleet and fleet.world == "2":
        return _load(mine, fleet, car)
    if not home or not fleet or fleet.world != "1" or not fleet.cargo_mp:
        return (_elsewhere("Pour livrer les MP, la flotte 101 doit être revenue avec sa cargaison sur votre monde 1."),)
    return _unload(home, fleet), _industry(mine, build), _protect(owned.get("3"), protect)


def _explore(owned, fleet) -> tuple[Step, ...]:
    build, peace = advice(4)
    invest = _industry(owned.get("2"), build)
    if not fleet or fleet.world != "1":
        return invest, _elsewhere("L’expédition doit partir du monde 1 avec une flotte équipée.")
    delivery = (_unload(owned["1"], fleet),) if "1" in owned and fleet.cargo_mp else ()
    if delivery and invest.order:
        invest = replace(invest, order=replace(build, id="o002"))
        peace = replace(peace, id="o003")
    if fleet.peaceful:
        return *delivery, invest
    return *delivery, invest, Step(
        "Mettez la flotte 101 en paix",
        "Préparez une reconnaissance. Dans Flotte 101, ajoutez Paix au brouillon pour éviter une prise de monde.",
        "En paix, votre flotte ne tend pas d’embuscade. Elle peut toujours en subir une.",
        "Dans la fiche de la flotte 101, choisissez Paix puis Ajouter au brouillon.", peace, _HOME + "&flotte=101")


def _cross(home, fleet, view) -> tuple[Step, ...]:
    build, cross = advice(5)
    invest = _industry(home, build)
    route = RouteSelection(cross.subject, cross.path)
    if not fleet or route_origin(view, profile(), route) != "1":
        return invest, _elsewhere("Il faut la flotte 101 au monde 1 et une route connue pour continuer.")
    return invest, Step(
        "Rejoignez le monde 4 en passant par le 3",
        "Regardez les flottes en orbite au monde 3. Même sur un monde à vous, une flotte adverse peut tendre "
        "une embuscade. Dans Flotte 101, tracez puis enregistrez le trajet.",
        "La traversée expose au tir automatique de force doublée. Comparez ce risque à la taille de votre flotte.",
        "Flotte 101, Déplacer, destination 4, chemin le plus court. Tracez via 3 puis enregistrez le déplacement.",
        cross, _HOME + "&flotte=101")


def _research(mine, turn, fleet) -> tuple[Step, ...]:
    research = advice(6)[0]
    if not mine or mine.active < research.amount:
        return ()
    credit = next((c for t, _, c in turn.own_research if t == Technology.ATT), None)
    if not credit or credit.level > 1:
        return ()
    power = ("Avec 6 VC, passer du niveau 1 au 2 fait passer le tir de 3 à 4 touches."
             if fleet.vc == 6 and not fleet.vt else "Ce niveau renforce les tirs de toutes vos flottes.")
    return (Step("Investissez 5 UP en attaque",
                 "Sur le monde 2, ouvrez Recherche puis ATT et ajoutez 5 UP. " + power,
                 "La recherche sert dès ce tour. Les pertes dépendent aussi de la défense adverse.",
                 "Cliquez sur Monde 2, puis Recherche et ATT. Saisissez 5 et ajoutez au brouillon.",
                 research, _MINE),)


def _encounter(report, account, fleet, mine, turn) -> tuple[Step, ...]:
    _, war, fire = advice(6)
    rival = next((f for f in report.foreign_fleets if f.id == "112" and f.world == "4"), None)
    losses = sum(f.amount for f in account.facts if f.kind == "perte_vc_embuscade" and f.subject == "101")
    result = f"La flotte 101 a perdu {losses} VC en embuscade. " if losses else ""
    if not fleet or fleet.world != "4" or not rival or rival.owner not in report.knowledge.encounters:
        return (_elsewhere(result + "Pour tirer, votre flotte et sa cible doivent être en orbite au même endroit."),)
    read = Step("Retrouvez la rencontre dans le compte rendu",
                result + f"Vous avez rencontré {rival.owner} au monde 4. Lisez Événements puis Autres joueurs.",
                "Dans le sommaire, ouvrez Événements puis Autres joueurs.",
                f"Au monde 4, la flotte 101 garde {fleet.vc} VC. Une rencontre exige au moins un vaisseau de "
                "chaque joueur.", link="/bilan")
    link = "/carte?monde=4&flotte=101"
    attack = Step("Tirez sur la flotte 112",
                  "Dans Flotte 101, choisissez Tirer. Visez la flotte 112 et ajoutez au brouillon. "
                  "Les deux flottes peuvent tirer en même temps.",
                  "Regardez les protections du monde et les flottes en orbite avant de choisir votre cible.",
                  "Sur la flotte 101, choisissez Tirer, visez la flotte 112 et ajoutez au brouillon.", fire, link)
    research = _research(mine, turn, fleet)
    if not fleet.peaceful:
        return read, *research, attack
    return read, *research, Step(
        "Passez la flotte 101 en guerre",
        "Dans Flotte 101, ajoutez Guerre au brouillon. Rester seul en guerre permet de prendre ce monde sans VI ni VP.",
        "L’attitude se règle dans la fiche de votre flotte.",
        "Sur le monde 4, ouvrez la flotte 101, choisissez Guerre puis Ajouter au brouillon.", war, link), attack


def steps(report: PublishedReport, account: TurnAccount | None, turn: PlayerTurn) -> tuple[Step, ...]:
    """Seules les observations publiées au joueur déterminent ce qu’il peut encore essayer."""
    view = report.knowledge
    owned = {w.id: w.details for w in view.worlds
             if w.seen_turn == view.turn and w.details and w.details.owner == view.player}
    fleet = next((f for f in view.own_fleets if f.id == "101" and f.vc + f.vt), None)
    home = owned.get("1")
    if view.turn == 0:
        return _departure(home)
    if view.turn == 1:
        return _supply(report, owned, fleet, turn.own_car or 1)
    if view.turn == 2:
        return _deliver(owned, fleet, turn.own_car or 1)
    if view.turn == 3:
        return _explore(owned, fleet)
    if view.turn == 4:
        return _cross(home, fleet, view)
    return _encounter(report, account, fleet, owned.get("2"), turn)


def _captures(report) -> str:
    if not report.captures:
        return "Vous n’avez pris aucun monde ce tour."
    kind = "le monde" if len(report.captures) == 1 else "les mondes"
    *previous, last = report.captures
    worlds = f"{', '.join(previous)} et {last}" if previous else last
    return f"Vous avez pris {kind} {worlds}."


def finish(report: PublishedReport, account: TurnAccount) -> str:
    shot = any(f.kind == "tir_flotte" and f.player == report.knowledge.player and f.subject == "101"
               and f.target == "112" for f in account.facts)
    result = "Votre flotte 101 a tiré sur la 112. " if shot else ""
    if shot and any(f.kind == "tir_flotte" and f.subject == "112" and f.target == "101" for f in account.facts):
        result = "Les flottes 101 et 112 ont tiré l’une sur l’autre simultanément. "
    return result + f"{_captures(report)} Votre total atteint {report.score.total} points."
