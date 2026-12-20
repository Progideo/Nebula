"""Lot S1-c : garde du dépôt NBL-D70 étendue à tout `complet/1` (NBL-D269, NBL-D287 et suivantes).

`combat_guard` (`_combat_guard.py`) a été écrit pour les trois classes de `robotron-combat/1` (Robotron, Empereur,
Antiquaire). Dans `complet/1`, les sept classes déposent par le même `GameTurns.submit` ; ce module ajoute les refus
que les ordres des quatre autres classes (Marchand, Pirate, Explorateur, Missionnaire) et les cargaisons réunies
rendent nécessaires : un lot accepté ne doit jamais lever seul, ni au tour même ni pendant les trois tours suivants
sans ordre ; seule l'information cachée au dépôt (ordres d'autrui, mondes non observés, cargaisons d'autrui) reste
une limite connue.

Les contrôles lisent seulement ce que le joueur sait : son rapport publié (vue, flottes étrangères publiées) et sa
fiche (classe, CAR), au pire cas pour ce qu'il ignore. Ils sont appelés par `knowledge.validate` dans `complet/1`
seulement (donc aussi par l'aperçu, `knowledge.preview`, et le brouillon) : aucun autre profil ne change.
"""

from collections import Counter, defaultdict

from .coloniser import FLEET_BUILD_TYPES, FLEET_TRANSFER_TYPES, POSTURES, VESSEL_TRANSFERS, Action

MEVA_CARGO = "cargaison_et_meva_hors_tranche"
MEVA_CARGO_CONDITION = "place_apres_meva_a_verifier"


def meva_cargo_room(fleet, orders, car):
    """Place au plus bas au poids 12, après les MEVA du lot (R02 § VI.6.2, § VIII.1 ; NBL-D287).

    VC et VT publiés, moins les sondages (poids 2), les VC et VT cédés ou transformés par le lot (poids 11, comptés
    en entier même si la résolution peut en refuser une part) et tous les VC des MEVA de la flotte ; les apports du
    lot (constructions, transferts reçus, robots transformés) ne sont pas comptés, une dépense pouvant être refusée au
    poids 1. Aucun autre joueur ne retire de vaisseaux à une flotte avant le poids 12 (combat et embuscades au poids
    14, piratage et cadeaux à la mise au point).
    """
    vc, vt = fleet.vc, fleet.vt
    for o in orders:
        if o.subject != fleet.id:
            continue
        amount = o.amount if type(o.amount) is int and o.amount > 0 else 0
        if o.action is Action.PROBE_VC:
            vc -= 1
        elif o.action is Action.MEVA:
            vc -= amount
        elif o.action in VESSEL_TRANSFERS and not VESSEL_TRANSFERS[o.action].source_world:
            if VESSEL_TRANSFERS[o.action].source_ship == "vc":
                vc -= amount
            else:
                vt -= amount
    return max(0, vc) + max(0, vt) * car


def meva_cargo_diagnostics(fleets, orders, car, cargo_of):
    """NBL-D287 : MEVA d'une flotte qui porte une cargaison (MP, non-convertis, convertis, robots).

    La résolution lève au poids 12 si la cargaison ne tient plus dans la place restante (MP :
    `cargaison_et_meva_hors_tranche` ; populations : `cargaison_populations_et_perte_de_vaisseaux_hors_tranche`,
    au cadre suivant). La cargaison du poids 12 est au plus celle de l'ouverture (déchargements des poids 5, 8 et 9
    ignorés : ils peuvent être refusés ; aucun chargement avant le poids 13). Refus au pire cas, code
    `cargaison_et_meva_hors_tranche`, pour toutes les MEVA de la flotte. Sans la CAR de la fiche (`car` nul :
    aperçu sans fiche), refus si la cargaison ne tient pas même dans un seul VT restant, condition
    `place_apres_meva_a_verifier` si elle ne tient pas à CAR 1.

    Rend une liste de (gravité, code, ordres).
    """
    meva = defaultdict(list)
    for o in orders:
        if o.action is Action.MEVA and o.subject in fleets:
            meva[o.subject].append(o.id)
    found = []
    for ident, ids in sorted(meva.items()):
        fleet = fleets[ident]
        cargo = cargo_of(fleet)
        if not cargo:
            continue
        if car is not None:
            if cargo > meva_cargo_room(fleet, orders, car):
                found.append(("erreur", MEVA_CARGO, tuple(sorted(ids))))
        elif cargo > meva_cargo_room(fleet, orders, cargo):
            found.append(("erreur", MEVA_CARGO, tuple(sorted(ids))))
        elif cargo > meva_cargo_room(fleet, orders, 1):
            found.append(("condition", MEVA_CARGO_CONDITION, tuple(sorted(ids))))
    return found


HUMAN_UNLOADS = (Action.UNLOAD_POPULATION, Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS)
CONVERT_ARRIVALS = (Action.EMIGRATE_CONVERTS, Action.EMIGRATE_POPULATIONS)
ROBOTIZED_UNLOAD = "dechargement_sur_monde_robotise_hors_tranche"
ROBOTIZED_CONVERTS = "convertis_sur_monde_robotise_hors_tranche"
BOMBED_CONVERTS = "convertis_au_dela_de_la_population"
MARKET = "propriete_du_marche_hors_tranche"
TRANSFER_CARGO = "cargaison_transfert_hors_tranche"
GIFT_CARGO = "cargaison_cadeau_hors_tranche"
MINE_CROWDING = "surpopulation_et_mine_hors_tranche"
# Ordres propres qui peuvent changer le propriétaire du monde d'orbite de la flotte (poids 5 à 14).
OWNER_CHANGERS = (Action.DROP_BOMB, Action.FIRE_POPULATIONS, Action.ROBOT_ATTACK, Action.UNLOAD_ROBOTS)


def robotized_unload_diagnostics(fleets, fresh, orders, robotized):
    """NBL-D288 : « D x N », « D x C », « D x P » sur un monde robotisé (I29, lot S2, PC22).

    La résolution lève `dechargement_sur_monde_robotise_hors_tranche` au poids 5 ; un monde est robotisé au poids 5
    exactement s'il l'est à l'ouverture (aucune règle ne robotise ni ne libère un monde avant les déchargements
    humains), donc s'il est publié robotisé : refus exact.
    """
    ids = []
    for o in orders:
        if o.action in HUMAN_UNLOADS and o.subject in fleets:
            details = fresh(fleets[o.subject].world)
            if details is not None and robotized(details):
                ids.append(o.id)
    return [("erreur", ROBOTIZED_UNLOAD, tuple(sorted(ids)))] if ids else []


def robotized_conversion_diagnostics(fleets, fresh, orders, robotized):
    """NBL-D289 : flotte en guerre d'un Missionnaire, avec des VC, sur un monde robotisé à la conversion (poids 15).

    Chaque VC en guerre convertit 0,25 population (§ VI.4.2) ; sur un monde robotisé, la résolution lève à la mise au
    point `convertis_sur_monde_robotise_hors_tranche` (robots et Foi, lot S2, PC10 et PC11), parfois un tour plus tard
    (arrondi tiré au sort). Pire cas : posture finale du lot, monde d'arrivée publié robotisé, VC publiés plus tous
    les VC que le lot apporte. Refus des ordres qui créent la situation (posture, déplacement, apports de VC), sauf si
    la flotte, sans le lot, y est déjà (levée de la base sans ordre). Un monde robotisé au cours du tour par les robots
    d'autrui reste une information cachée.
    """
    peaceful = {k: bool(getattr(f, "peaceful", False)) for k, f in fleets.items()}
    destination = {k: f.world for k, f in fleets.items()}
    gained = Counter()
    touching = defaultdict(set)
    for o in orders:
        if o.action in POSTURES and o.subject in fleets:
            peaceful[o.subject] = POSTURES[o.action]
            touching[o.subject].add(o.id)
        elif o.action is Action.MOVE and o.subject in fleets:
            destination[o.subject] = o.target
            touching[o.subject].add(o.id)
        elif o.action is Action.ROUTE and o.subject in fleets and getattr(o, "path", None):
            destination[o.subject] = o.path[-1]
            touching[o.subject].add(o.id)
        elif o.target in fleets and (o.action in FLEET_BUILD_TYPES or o.action is Action.ROBOTS_TO_VC
                                     or (o.action in VESSEL_TRANSFERS
                                         and not VESSEL_TRANSFERS[o.action].destination_world
                                         and VESSEL_TRANSFERS[o.action].destination_ship == "vc")
                                     or o.action is Action.TRANSFER_VC):
            gained[o.target] += 1
            touching[o.target].add(o.id)
    ids = set()
    for k, f in fleets.items():
        if peaceful[k] or not (f.vc or gained[k]) or k not in touching:
            continue
        details = fresh(destination[k])
        if details is None or not robotized(details):
            continue
        idle = fresh(f.world)
        if (not getattr(f, "peaceful", False) and f.vc and destination[k] == f.world and idle is not None
                and robotized(idle)):
            continue  # Déjà en guerre avec des VC sur ce monde sans le lot : levée de la base sans ordre.
        ids |= touching[k]
    return [("erreur", ROBOTIZED_CONVERTS, tuple(sorted(ids)))] if ids else []


ROBOTS_ON_CONVERTS = "robots_sur_monde_converti_hors_tranche"
# Robots du lot qui arrivent sur le monde d'orbite de la flotte (poids 14 et 5).
ROBOT_LANDINGS = (Action.ROBOT_ATTACK, Action.UNLOAD_ROBOTS)


def robots_on_converts_diagnostics(fleets, fresh, orders, converted):
    """NBL-D314 (seconde revue de S1, B-1) : robots du lot sur un monde où vivent des convertis.

    Miroir de NBL-D289 du côté des robots. Les robots tuent les populations sans toucher au registre des convertis
    (R02 § VI.5.1 pp. 31–32, § VI.4.2 p. 30 ; robots et Foi : PC10 et PC11, lot S2) : s'il reste des robots, le monde
    est robotisé avec ses convertis et la mise au point lève `convertis_sur_monde_robotise_hors_tranche` ; s'il reste
    des populations, le registre peut dépasser la population (`convertis_au_dela_de_la_population`). Refus de toute
    arrivée de robots du lot sur un monde que la vue publie avec des convertis, ou vers lequel le lot lui-même amène
    des convertis au poids 5 (« E x C », « E x P », « D x C », « D x P ») : attaque de robots (« F_f T x R », poids
    14), déchargement de robots (« F_f D x R », poids 5), émigration de robots (« M_m E x R M_n », poids 5). La bombe
    sur un tel monde est déjà refusée (NBL-D290) : aucun monde converti n'est vidé par le lot avant ses robots. Des
    convertis d'autrui arrivés au poids 5, et la conversion du poids 15 par la flotte en guerre d'un Missionnaire
    dont le rapport ne publie ni la classe ni la posture, restent une information cachée.
    """
    arriving = {o.target for o in orders if o.action in CONVERT_ARRIVALS}
    arriving |= {fleets[o.subject].world for o in orders
                 if o.action in (Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS) and o.subject in fleets}
    ids = []
    for o in orders:
        if o.action in ROBOT_LANDINGS and o.subject in fleets:
            ident = fleets[o.subject].world
        elif o.action is Action.EMIGRATE_ROBOTS and type(o.target) is str:
            ident = o.target
        else:
            continue
        details = fresh(ident)
        if ident in arriving or details is not None and converted(details):
            ids.append(o.id)
    return [("erreur", ROBOTS_ON_CONVERTS, tuple(sorted(ids)))] if ids else []


def bomb_converts_diagnostics(fleets, fresh, orders, converted):
    """NBL-D290 : bombe larguée sur un monde où vivent des convertis (I6, lot S2).

    La bombe tue toute la population sans toucher au registre des convertis : la résolution lève à la mise au point
    `convertis_au_dela_de_la_population` (martyrs et registre de la bombe, lot S2). Refus si le monde d'orbite est
    publié avec des convertis, ou si le lot y amène des convertis au poids 5 (« E x C », « E x P », « D x C »,
    « D x P »). Des convertis d'autrui arrivés au poids 5 restent une information cachée.
    """
    arriving = {o.target for o in orders if o.action in CONVERT_ARRIVALS}
    arriving |= {fleets[o.subject].world for o in orders
                 if o.action in (Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS) and o.subject in fleets}
    ids = []
    for o in orders:
        if o.action is Action.DROP_BOMB and o.subject in fleets:
            ident = fleets[o.subject].world
            details = fresh(ident)
            if ident in arriving or details is not None and converted(details):
                ids.append(o.id)
    return [("erreur", BOMBED_CONVERTS, tuple(sorted(ids)))] if ids else []


def market_diagnostics(fleets, fresh, orders, openings):
    """NBL-D291 : livraison de MP du Marchand (« F_f D x MP », poids 8) sur un marché dont la possession peut changer.

    La résolution lève `propriete_du_marche_hors_tranche` (`_merchant_turn.trade_points`) si un monde où le Marchand
    a livré des MP, avec des industries, est neutre au poids 8 ou change de propriétaire au cours du tour. Pire cas sur
    ce que le Marchand sait : monde neutre à l'ouverture dans un des cas publiés (publié neutre, ou plafond qui peut le
    vider), ou monde dont le lot lui-même peut changer le propriétaire (bombe, tir sur les populations, attaque ou
    déchargement de robots depuis son orbite). Un marché sans industrie publiée ni construite par le lot ne compte pas.
    Une prise par autrui (capture, conversion) reste une information cachée.
    """
    building = {o.subject for o in orders if o.action in (Action.BUILD_INDUSTRY, Action.CONVERT_VI_TO_INDUSTRY,
                                                          Action.ROBOTS_TO_INDUSTRY)}
    changed = {fleets[o.subject].world for o in orders if o.action in OWNER_CHANGERS and o.subject in fleets}
    ids = []
    for o in orders:
        if o.action is not Action.UNLOAD_MP or o.subject not in fleets:
            continue
        ident = fleets[o.subject].world
        details = fresh(ident)
        if details is None or not (details.industries or ident in building):
            continue
        if ident in changed or any(owner is None for _, owner in openings(details)):
            ids.append(o.id)
    return [("erreur", MARKET, tuple(sorted(ids)))] if ids else []


def transfer_cargo_diagnostics(fleets, fresh, orders, car, player, openings):
    """NBL-D292 : cessions du poids 11 d'une flotte qui porte des MP, à la CAR de la fiche.

    Même calcul que la résolution (`_vessel_transfers.plan_vessel_transfers`) : place des VC et VT qui restent, à CAR 1
    pour une flotte sans transformation marchande, et à la CAR de l'auteur, VT transformés compris, pour une flotte qui
    transforme des VC en VT (`convertir_vc_en_vt`) ; sans la fiche, l'aperçu posait une simple condition. Pire cas :
    sondages retirés, constructions et apports ignorés (une dépense peut être refusée au poids 1), MP déchargées au
    poids 8 comptées seulement sur un monde propre dans tous les cas d'ouverture.
    """
    if car is None:
        return []
    withdrawn, local_vt, merchant, cited = defaultdict(Counter), Counter(), set(), defaultdict(set)
    probes = Counter(o.subject for o in orders if o.action is Action.PROBE_VC)
    for o in orders:
        rule = VESSEL_TRANSFERS.get(o.action)
        if rule is None or rule.source_world or o.subject not in fleets:
            continue
        amount = o.amount if type(o.amount) is int and o.amount > 0 else 0
        withdrawn[o.subject][rule.source_ship] += amount
        cited[o.subject].add(o.id)
        if rule.same_fleet:
            local_vt[o.subject] += amount
        if rule.merchant_only:
            merchant.add(o.subject)
    unloaded = Counter()
    for o in orders:
        if o.action is Action.UNLOAD_MP and o.subject in fleets:
            details = fresh(fleets[o.subject].world)
            if details is not None and all(owner == player for _, owner in openings(details)):
                unloaded[o.subject] += fleets[o.subject].cargo_mp if o.amount is None else (
                    o.amount if type(o.amount) is int and o.amount > 0 else 0)
    ids = set()
    for ident, ships in cited.items():
        f = fleets[ident]
        vc = f.vc - probes[ident] - withdrawn[ident]["vc"]
        vt = f.vt - withdrawn[ident]["vt"]
        if min(vc, vt) < 0:
            continue  # Stock insuffisant : refusé par l'aperçu.
        capacity = vc + (vt + local_vt[ident]) * car if ident in merchant else vc + vt
        cargo = max(0, getattr(f, "cargo_mp", 0) - unloaded[ident])
        if cargo > capacity:
            ids |= ships
    return [("erreur", TRANSFER_CARGO, tuple(sorted(ids)))] if ids else []


def gift_cargo_diagnostics(fleets, orders, people):
    """NBL-D293 : cadeau (« F_f G j », poids 17) d'une flotte qui porte ou charge des populations (I18, lot S3, PC24).

    La cession d'une flotte chargée de populations change le propriétaire de leur cargaison ; la résolution lève
    `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` au cadre du poids 17. Refus, code
    `cargaison_cadeau_hors_tranche`, si la flotte publiée porte des non-convertis, des convertis ou des robots, ou si
    le lot lui en fait charger au poids 13 (un déchargement du poids 5 peut être refusé : il ne lève pas le refus).
    Le cadeau d'une flotte chargée de MP seules reste résolu (excédent perdu, D19).
    """
    from .coloniser import POPULATION_LOADS
    loading = {o.subject for o in orders if o.action in POPULATION_LOADS}
    ids = [o.id for o in orders if o.action is Action.GIFT_FLEET and o.subject in fleets
           and (people(fleets[o.subject]) or o.subject in loading)]
    return [("erreur", GIFT_CARGO, tuple(sorted(ids)))] if ids else []


ROBOT_MINE_WORKFORCE = "mine_robotisee_main_d_oeuvre_hors_tranche"


def meva_robot_mine_diagnostics(fleets, fresh, orders, robotized, pending=frozenset(), player=None):
    """NBL-D299 : MEVA de recherche minière sur un monde robotisé à industries.

    Le moteur exige d'une mine industrielle robotisée assez de robots pour ses industries et l'extraction maximale
    (NBL-D76, `check_robots`) : les robots ne croissent pas, la capacité minière monte jusqu'à 10. Une avance minière
    obtenue par MEVA crée ou relève cette capacité ; pire cas : refus si les robots publiés, moins les robots qui
    partent (émigrations, transformations du lot), ne couvrent pas industries publiées et construites plus 10.

    NBL-D317 (seconde revue de S1, M-1) : le lot peut aussi détruire lui-même les robots du monde. Pire cas : un tir
    sur les populations depuis l'orbite (« F_f * P », poids 14) peut les tuer tous (le monde vidé devient neutre et
    sans mine, mais une perte partielle laisse une mine sans main-d'œuvre) ; des robots lancés ou déchargés sur le
    monde robotisé d'un autre joueur (« F_f T x R », « F_f D x R ») en détruisent autant qu'eux (§ VI.5.1 p. 32) ; des
    robots chargés (« F_f C x R ») ou transformés en industries (comptées aussi comme construites) partent. La bombe
    n'est pas comptée : elle vide le monde, qui devient neutre, et l'avance du propriétaire disparaît (NBL-D42) ;
    aucune mine ne s'ouvre. La mine s'ouvre jusqu'à six tours après la MEVA : `pending` (mondes du joueur dont une
    avance attend au registre, `own_pending_mines`, NBL-D307) étend le même contrôle aux lots des tours suivants ; là,
    seuls les ordres du lot qui retirent des robots ou ajoutent des industries sont refusés, et seulement si le monde
    couvrait ses industries plus 10 sans le lot (sinon : levée de la base sans ordre).
    """
    from .coloniser import INDUSTRY_ACTIONS, MAX_MINING_CAPACITY, ROBOT_TRANSFORMS, EMIGRATIONS
    built, leaving, cited, wiped = Counter(), Counter(), defaultdict(set), set()
    for o in orders:
        amount = o.amount if type(o.amount) is int and o.amount > 0 else 0
        if o.action in INDUSTRY_ACTIONS:
            built[o.subject] += amount
            cited[o.subject].add(o.id)
        elif o.action in ROBOT_TRANSFORMS or o.action in EMIGRATIONS or o.action is Action.EMIGRATE_ROBOTS:
            leaving[o.subject] += amount
            cited[o.subject].add(o.id)
            if o.action is Action.ROBOTS_TO_INDUSTRY:
                built[o.subject] += amount // ROBOT_TRANSFORMS[o.action][1]
        elif o.action is Action.BUILD_ROBOTS:
            leaving[o.subject] += amount  # NBL-D299, inchangé : compté au pire, sans le citer.
        elif o.subject in fleets and o.action in (Action.FIRE_POPULATIONS, Action.LOAD_ROBOTS) + ROBOT_LANDINGS:
            ident = fleets[o.subject].world
            details = fresh(ident)
            if o.action in ROBOT_LANDINGS and (details is None or details.owner == player):
                continue  # Sur son propre monde robotisé, les robots s'ajoutent (renfort).
            if o.action is Action.FIRE_POPULATIONS or not amount:
                wiped.add(ident)
            else:
                leaving[ident] += amount
            cited[ident].add(o.id)
    meva = defaultdict(set)
    for o in orders:
        if o.action is Action.MEVA and o.target == "CM" and o.subject in fleets:
            meva[fleets[o.subject].world].add(o.id)
    ids = set()
    for ident in sorted(set(meva) | set(pending)):
        details = fresh(ident)
        if details is None or not robotized(details):
            continue
        if ident not in meva and (details.owner != player or not cited[ident]):
            continue
        industries = details.industries + built[ident]
        robots = 0 if ident in wiped else details.population - leaving[ident]
        if not industries or robots >= industries + MAX_MINING_CAPACITY:
            continue
        if ident in meva:
            ids |= meva[ident] | (cited[ident] if details.population >= details.industries + MAX_MINING_CAPACITY
                                  else set())
        elif details.population >= details.industries + MAX_MINING_CAPACITY:
            ids |= cited[ident]
    return [("erreur", ROBOT_MINE_WORKFORCE, tuple(sorted(ids)))] if ids else []


def meva_mine_diagnostics(fleets, fresh, orders, people):
    """NBL-D294 : MEVA de recherche minière (« F_f MEVA x CM ») sur un monde qui peut rester au-dessus de son plafond.

    L'avance minière peut donner une capacité minière au monde dès les tours suivants sans ordre ; un monde minier
    au-dessus de son plafond lève (`surpopulation_et_mine_hors_tranche`, invariant de l'instantané, lot S2, PC19).
    Pire cas : population publiée (aucun excédentaire ne meurt), plus les arrivées du lot (émigrations, déchargements),
    moins ses départs ; refus si elle dépasse le plafond publié.
    """
    from .coloniser import EMIGRATIONS
    arriving, leaving = Counter(), Counter()
    for o in orders:
        amount = o.amount if type(o.amount) is int and o.amount > 0 else 0
        if o.action in EMIGRATIONS:
            arriving[o.target] += amount
            leaving[o.subject] += amount
        elif o.action in HUMAN_UNLOADS and o.subject in fleets:
            arriving[fleets[o.subject].world] += people(fleets[o.subject]) if o.amount is None else amount
    ids = []
    for o in orders:
        if o.action is not Action.MEVA or o.target != "CM" or o.subject not in fleets:
            continue
        ident = fleets[o.subject].world
        details = fresh(ident)
        if details is None or details.mining_capacity:
            continue
        if details.population + arriving[ident] - leaving[ident] > details.cap:
            ids.append(o.id)
    return [("erreur", MINE_CROWDING, tuple(sorted(ids)))] if ids else []


NAMED_MINE = "nom_et_avance_miniere_hors_tranche"


def named_mine_diagnostics(fleets, named, orders, pending=frozenset()):
    """NBL-D323 : nom d'un monde dont une avance minière de MEVA attend ou va attendre.

    Un monde nommé n'a pas de mine dans les tranches (« monde ordinaire non minier », `NamedWorld`) : à la mise au
    point, une avance minière sur un monde nommé lève `avance_miniere_meva_hors_tranche` (nom d'une mine : formats
    publiés, PC32, lot S3). Refus au dépôt, dans `complet/1` : du nom (« M_m = nom ») d'un monde propre dont l'avance
    attend au registre (`pending`, NBL-D307) ; de la MEVA CM d'une flotte en orbite d'un monde publié avec un nom
    (`named(monde)`) ou que le lot nomme, et alors de ce nom aussi. Le nom donné par un autre joueur au tour d'une
    MEVA CM reste une information cachée.
    """
    naming = defaultdict(list)
    for o in orders:
        if o.action is Action.NAME_WORLD:
            naming[o.subject].append(o.id)
    ids = {i for ident, found in naming.items() if ident in pending for i in found}
    for o in orders:
        if o.action is Action.MEVA and o.target == "CM" and o.subject in fleets:
            ident = fleets[o.subject].world
            if named(ident) or ident in naming:
                ids.add(o.id)
                ids.update(naming.get(ident, ()))
    return [("erreur", NAMED_MINE, tuple(sorted(ids)))] if ids else []


PIRACY_CARGO = "cargaison_et_piratage_hors_tranche"
POPULATION_LOADS = (Action.LOAD_POPULATION, Action.LOAD_CONVERTS, Action.LOAD_POPULATIONS, Action.LOAD_ROBOTS)


def piracy_cargo_diagnostics(fleets, orders, foreign_fleets, people):
    """NBL-D301 : flotte chargée de populations qu'un Pirate d'autrui peut prendre à la mise au point.

    Le piratage automatique (`plan_piracy`) prend toutes les flottes d'une orbite quand les VC en guerre d'un Pirate
    font au moins le triple des forces en guerre des autres camps ; une flotte prise avec sa cargaison de populations
    lève (`cargaison_populations_et_perte_de_vaisseaux_hors_tranche`, PC24, lot S3). Le joueur ne connaît ni la classe
    ni la posture des flottes d'autrui : au pire, toute flotte publiée d'un autre joueur sur le monde est d'un Pirate en
    guerre, de VC au plus son total publié (ses arrivées et ses renforts, ordres d'autrui, restent une information
    cachée). Forces propres au plus bas : flottes propres qui restent sur le monde, en guerre après le lot, moins
    sondages, MEVA et cessions hors de ces flottes ; protections et flottes propres qui arrivent ne comptent pas.
    Refus, au pire cas, des ordres du lot qui rendent la prise possible sur un monde où une flotte propre porte ou
    charge des populations : mise en paix, départ d'une flotte en guerre, cessions et dépenses de vaisseaux, arrivée
    d'une flotte chargée, chargement de populations, rupture d'alliance (« E : j ») envers un joueur présent.
    """
    threat = defaultdict(Counter)
    for f in foreign_fleets:
        if f.owner is None:
            continue
        size = getattr(f, "total", None)
        threat[f.world][f.owner] += size if size is not None else f.vc + f.vt
    if not threat:
        return []
    peaceful = {ident: getattr(f, "peaceful", False) for ident, f in fleets.items()}
    published_peace = dict(peaceful)
    destination = {}
    for o in orders:
        if o.subject not in fleets:
            continue
        if o.action in POSTURES:
            peaceful[o.subject] = POSTURES[o.action]
        elif o.action is Action.MOVE and isinstance(o.target, str):
            destination[o.subject] = o.target
        elif o.action is Action.ROUTE and getattr(o, "path", None):
            destination[o.subject] = o.path[-1]
    final = {ident: destination.get(ident, f.world) for ident, f in fleets.items()}
    staying = {ident for ident, f in fleets.items() if final[ident] == f.world}

    def kept(target, world):
        return target in staying and fleets[target].world == world and not peaceful[target]

    def defenders(world, after):
        total = 0
        for ident, f in fleets.items():
            if f.world != world:
                continue
            if not after:
                total += 0 if published_peace[ident] else f.vc + f.vt
                continue
            if ident not in staying or peaceful[ident]:
                continue
            total += f.vc + f.vt
        if after:
            for o in orders:
                f = fleets.get(o.subject)
                if f is None or f.world != world or o.subject not in staying or peaceful[o.subject]:
                    continue
                amount = o.amount if type(o.amount) is int and o.amount > 0 else 0
                if o.action is Action.PROBE_VC:
                    total -= 1
                elif o.action is Action.MEVA:
                    total -= amount
                elif o.action in VESSEL_TRANSFERS and not VESSEL_TRANSFERS[o.action].source_world:
                    total -= amount
                elif o.action in FLEET_TRANSFER_TYPES and not kept(o.target, world):
                    total -= amount
        return max(0, total)

    loaded = {o.subject for o in orders if o.action in POPULATION_LOADS and o.subject in fleets}
    ids = set()
    for world, owners in sorted(threat.items()):
        cargo = [ident for ident in fleets if final[ident] == world and (people(fleets[ident]) or ident in loaded)]
        if not cargo:
            continue
        before, after = defenders(world, False), defenders(world, True)
        strongest = max(owners.values())
        if not (strongest > 0 and strongest >= 3 * after):
            continue
        for o in orders:
            # Rompre une alliance (« E : j ») peut lever la protection d'un Pirate allié (NBL-D170).
            if o.action is Action.DECLARE_ENEMY and owners.get(o.target, 0) and owners[o.target] >= 3 * after:
                ids.add(o.id)
        new_cargo = any(ident not in staying or (ident in loaded and not people(fleets[ident])) for ident in cargo)
        if after >= before and not new_cargo:
            continue  # Sans le lot, la prise (et la levée) était déjà possible : levée de la base sans ordre.
        for o in orders:
            f = fleets.get(o.subject)
            if f is None:
                continue
            here, war = f.world == world, not published_peace[o.subject]
            if o.action in POSTURES:
                if here and war and POSTURES[o.action] and o.subject in staying:
                    ids.add(o.id)
            elif o.action in (Action.MOVE, Action.ROUTE):
                if here and war and final[o.subject] != world:
                    ids.add(o.id)
                elif not here and final[o.subject] == world and o.subject in cargo:
                    ids.add(o.id)
            elif here and o.subject in staying and not peaceful[o.subject] and (
                    o.action in (Action.PROBE_VC, Action.MEVA)
                    or (o.action in FLEET_TRANSFER_TYPES and not kept(o.target, world))
                    or (o.action in VESSEL_TRANSFERS and not VESSEL_TRANSFERS[o.action].source_world)):
                ids.add(o.id)
            elif o.action in POPULATION_LOADS and here and final[o.subject] == world:
                ids.add(o.id)
    return [("erreur", PIRACY_CARGO, tuple(sorted(ids)))] if ids else []


BLACK_HOLE_CARGO = "cargaison_populations_et_trou_noir_hors_tranche"


def black_hole_cargo_diagnostics(fleets, orders, holes, people):
    """NBL-D306 (revue de S1, B1) : flotte qui porte ou charge une cargaison vivante, envoyée dans un trou noir connu.

    La traversée (D14, `plan_black_hole_passage`) tire le nombre de coques perdues, jusqu'à toutes ; l'excédent de MP
    est perdu sans levée (`mp = min(cargo_mp, place)`), mais des non-convertis, des convertis ou des robots qui ne
    tiennent plus dans la place restante lèvent `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` (trous noirs
    et cargaisons vivantes : lot S3, PC30). Le joueur connaît le trou noir (`BlackHoleIntel` de sa vue, quel que soit
    le tour de l'identification : un trou noir ne change pas) et sa cargaison : refus au pire cas (toutes les coques
    perdues) du saut direct, et du trajet qui le traverse, d'une flotte qui porte une cargaison vivante au rapport
    (un déchargement du poids 5 peut être refusé : il ne lève pas le refus) ou à qui le lot en fait charger au
    poids 13. Un trou noir que la vue ne connaît pas reste une information cachée.
    """
    loads = defaultdict(set)
    for o in orders:
        if o.action in POPULATION_LOADS and o.subject in fleets:
            loads[o.subject].add(o.id)
    ids = set()
    for o in orders:
        if o.subject not in fleets or o.action not in (Action.MOVE, Action.ROUTE):
            continue
        steps = (getattr(o, "path", None) or ()) if o.action is Action.ROUTE else (o.target,)
        if not any(step in holes for step in steps):
            continue
        if people(fleets[o.subject]) or o.subject in loads:
            ids.add(o.id)
            ids |= loads[o.subject]
    return [("erreur", BLACK_HOLE_CARGO, tuple(sorted(ids)))] if ids else []


BOMB_EMPTIED = "bombe_flotte_videe_hors_tranche"


def bomb_meva_diagnostics(fleets, orders):
    """NBL-D313 (revue de S1, M2) : construction de bombe d'une flotte sans VT dont le lot sacrifie des VC en MEVA.

    `_build_bombs` lève `bombe_flotte_videe_hors_tranche` si la flotte a exactement 25 VC et aucun VT au poids 15.
    `combat_guard` compte les VC au plus bas (publiés, apports certains, moins sondages, transferts sortants et attaque
    de robots : NBL-D96, NBL-D258) mais pas les MEVA du poids 12, ordre de l'Explorateur que `robotron-combat/1`
    n'avait pas. Chaque MEVA du lot peut s'appliquer ou être refusée sans perte (NBL-D40) : au pire cas, la flotte
    arrive à 25 VC juste. Refus de la construction, et des MEVA de la flotte, si la flotte peut n'avoir aucun VT et
    que ses VC au plus bas, toutes MEVA appliquées, descendent à 25 ou moins alors qu'ils en comptent plus de 25 sans
    elles (à 25 ou en dessous, `combat_guard` refuse déjà).
    """
    from .coloniser import ROBOT_TRANSFORMS
    meva, builds = defaultdict(list), defaultdict(list)
    floor, lost = Counter(), defaultdict(Counter)
    for o in orders:
        amount = o.amount if type(o.amount) is int and o.amount > 0 else 0
        if o.action is Action.MEVA and o.subject in fleets:
            meva[o.subject].append((o.id, amount))
        elif o.action is Action.BUILD_BOMB and o.subject in fleets:
            builds[o.subject].append(o.id)
        elif o.action is Action.BUILD_VC and o.target in fleets:
            floor[o.target] += amount
        elif o.action is Action.ROBOTS_TO_VC and o.target in fleets:
            floor[o.target] += amount // ROBOT_TRANSFORMS[o.action][1]
        elif o.action is Action.PROBE_VC and o.subject in fleets:
            lost[o.subject]["vc"] += 1
        elif o.action is Action.ROBOT_ATTACK and o.subject in fleets:
            lost[o.subject]["vc"] += amount // 2
        elif o.action in VESSEL_TRANSFERS:
            rule = VESSEL_TRANSFERS[o.action]
            if not rule.source_world and o.subject in fleets:
                lost[o.subject][rule.source_ship] += amount
            if o.action is Action.TRANSFER_VC and o.subject in fleets and o.target in fleets:
                floor[o.target] += amount
    found = []
    for ident in sorted(builds):
        if ident not in meva:
            continue
        fleet = fleets[ident]
        low = fleet.vc + floor[ident] - lost[ident]["vc"]
        spent = sum(amount for _, amount in meva[ident])
        if fleet.vt - lost[ident]["vt"] <= 0 and low > 25 and low - spent <= 25:
            found.append(("erreur", BOMB_EMPTIED, tuple(sorted(builds[ident] + [i for i, _ in meva[ident]]))))
    return found


def pending_mine_crowding_diagnostics(fleets, fresh, orders, pending, people, player):
    """NBL-D307 (revue de S1, M1) : arrivées sur un monde propre dont une avance minière attend au registre.

    Une MEVA CM d'un tour passé a avancé le compteur d'un monde sans capacité minière (`exploration.mining`, R02
    § VI.6.2, NBL-D37) : la mine s'ouvre à un tour suivant sans ordre, et un monde minier au-dessus de son plafond lève
    (`surpopulation_et_mine_hors_tranche`, PC19, lot S2). Le registre est celui du joueur lui-même (ses MEVA, ses
    mondes) : le dépôt le lit sur la fiche (`own_pending_mines`), comme sa CAR. Sur ces mondes, la limite des arrivées
    est le plafond publié, sans les dix de tolérance (comme une mine, NBL-D53) : refus au pire cas si la population
    publiée (aucun excédentaire ne meurt), plus les arrivées du lot (émigrations, déchargements d'humains), moins ses
    départs, dépasse le plafond publié (un relèvement du plafond par le lot peut être refusé au poids 1 : ignoré).
    Sans arrivée du lot, rien n'est refusé (levée de la base sans ordre).
    """
    from .coloniser import EMIGRATIONS
    arriving, leaving, cited = Counter(), Counter(), defaultdict(set)
    for o in orders:
        amount = o.amount if type(o.amount) is int and o.amount > 0 else 0
        if o.action in EMIGRATIONS:
            arriving[o.target] += amount
            leaving[o.subject] += amount
            cited[o.target].add(o.id)
        elif o.action in HUMAN_UNLOADS and o.subject in fleets:
            site = fleets[o.subject].world
            arriving[site] += people(fleets[o.subject]) if o.amount is None else amount
            cited[site].add(o.id)
    ids = set()
    for ident in sorted(pending):
        details = fresh(ident)
        if (details is None or details.owner != player or details.mining_capacity or not arriving[ident]):
            continue
        if details.population + arriving[ident] - leaving[ident] > details.cap:
            ids |= cited[ident]
    return [("erreur", MINE_CROWDING, tuple(sorted(ids)))] if ids else []


def complete_diagnostics(view, orders, *, foreign_fleets=(), own_role=None, own_car=None,
                         own_pending_mines=frozenset()):
    """Refus et conditions du dépôt propres à `complet/1` (lot S1-c), sur la vue publiée et la fiche.

    `own_pending_mines` (NBL-D307) : mondes du joueur dont une avance minière attend au registre de l'Explorateur
    (donnée propre, lue par le dépôt sur l'instantané comme la CAR de la fiche).

    Rend une liste de (gravité, code, ordres) ; `knowledge.validate` les convertit en diagnostics.
    """
    from ._combat_guard import _openings
    from .knowledge import CONVERTED_DETAILS, BlackHoleIntel, carried_people, robotized
    fleets = {f.id: f for f in view.own_fleets}
    worlds = {w.id: w for w in view.worlds}

    def fresh(ident):
        w = worlds.get(ident)
        if w is None or isinstance(w, BlackHoleIntel) or w.seen_turn != view.turn:
            return None
        return w.details

    found = []
    found += meva_cargo_diagnostics(fleets, orders, own_car,
                                    lambda f: getattr(f, "cargo_mp", 0) + carried_people(f))
    found += robotized_unload_diagnostics(fleets, fresh, orders, robotized)
    if own_role == "missionnaire":
        found += robotized_conversion_diagnostics(fleets, fresh, orders, robotized)
    found += robots_on_converts_diagnostics(fleets, fresh, orders, lambda d: isinstance(d, CONVERTED_DETAILS))
    found += bomb_converts_diagnostics(fleets, fresh, orders, lambda d: isinstance(d, CONVERTED_DETAILS))
    if own_role == "marchand":
        found += market_diagnostics(fleets, fresh, orders, _openings)
    found += gift_cargo_diagnostics(fleets, orders, carried_people)
    found += meva_mine_diagnostics(fleets, fresh, orders, carried_people)
    found += meva_robot_mine_diagnostics(fleets, fresh, orders, robotized, own_pending_mines, view.player)
    found += named_mine_diagnostics(
        fleets, lambda ident: bool(getattr(worlds.get(ident), "name", "")) and fresh(ident) is not None, orders,
        own_pending_mines)
    found += piracy_cargo_diagnostics(fleets, orders, foreign_fleets, carried_people)
    found += transfer_cargo_diagnostics(fleets, fresh, orders, own_car, view.player, _openings)
    found += black_hole_cargo_diagnostics(fleets, orders, {w.id for w in view.worlds if isinstance(w, BlackHoleIntel)},
                                          carried_people)
    found += bomb_meva_diagnostics(fleets, orders)
    crowded = pending_mine_crowding_diagnostics(fleets, fresh, orders, own_pending_mines, carried_people, view.player)
    # Un même ordre n'est pas cité deux fois sous le même code (NBL-D294 et NBL-D307).
    known = {i for _, code, ids in found if code == MINE_CROWDING for i in ids}
    for severity, code, ids in crowded:
        rest = tuple(i for i in ids if i not in known)
        if rest:
            found.append((severity, code, rest))
    return found
