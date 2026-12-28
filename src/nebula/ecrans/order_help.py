"""Le texte d'aide sous chaque formulaire d'ordre, et le nom de ses champs."""

from nebula.partie.order_families import DRAFT_RESEARCH, TRANSFER_TO_FLEET
from nebula.regles.orders import (
    BATTERY_FLEET_FIRES, COMBAT_ACTIONS, DIRECTIONAL_DECLARATIONS, FLEET_BUILD_TYPES, MP_ACTIONS, ROBOT_ACTIONS,
    VESSEL_TRANSFERS, Action,
)

_BATTERY = (
    "Phase 14 · Les vaisseaux de protection tirent comme une flotte de VC, au plus une cible par groupe et par tour. "
    "Un groupe qui a reçu un ordre de tir ne fait pas d’embuscade.")
_CONDITIONAL = (
    "Le tir part seulement si le propriétaire de la cible vous agresse, vous ou un de vos alliés, par un tir direct, "
    "une attaque de robots ou une bombe sur ce même monde.")
_EXECUTION = (
    "Phase 14 · Vise la population de votre propre monde. Un monde vidé devient neutre. Les VP qui ont reçu cet ordre "
    "ne font pas d’embuscade.")
_MARTYRS = "Les convertis d’un autre joueur que vous tuez font des martyrs, sauf si vous êtes la cible de son Jihad."
_PROTECTIONS = "Phase 14 · Vise seulement les protections du monde d’orbite."
_TRANSFER = (
    "Phase 11 · Les retraits se font avant les apports. Les vaisseaux reçus ne peuvent pas repartir dans cette phase.")

# Ce qui dépend du monde ou de la flotte s'ajoute dans `draft_html.notes`.
HELP = {
    **dict.fromkeys(DRAFT_RESEARCH, (
        "Phase 3 · Budget partagé d’unités de production. La progression dépend du crédit et sera calculée en "
        "résolution.",)),
    **dict.fromkeys(COMBAT_ACTIONS, ("Phase 14 · Cible visible dans votre dernier rapport, en orbite du même monde.",)),
    **dict.fromkeys(VESSEL_TRANSFERS, (_TRANSFER,)),
    Action.SUPPRESS_AMBUSH: (
        "Phase 1 · Valable pour ce tour seulement, sur un monde que vous connaissez : vos VC, VT, VI et VP y laissent "
        "passer les flottes qui le traversent. Les tirs directs et conditionnels restent possibles.",
    ),
    Action.SUPPRESS_AMBUSHES: (
        "Phase 1 · Valable pour ce tour seulement : vos mondes laissent passer toutes les flottes, et vos flottes "
        "n’embusquent nulle part.",
    ),
    Action.DECLARE_JIHAD: (
        "Phase 1 · Actif aussitôt, il remplace le Jihad précédent. Seul un joueur déjà rencontré peut être visé ; "
        "votre classe et le délai entre deux changements sont vérifiés au dépôt. "
        "Votre compte rendu et la fiche d’un monde signalent les mondes vus ce tour que la cible a corrompus.",
    ),
    Action.PROBE_VC: (
        "Phase 2 · Consomme un VC. Aucun déplacement ni nouvelle rencontre.",
    ),
    Action.PROBE_VI: (
        "Phase 2 · Consomme un VI déjà présent sur ce monde. Aucun déplacement ni nouvelle rencontre.",
    ),
    Action.PROBE_VP: (
        "Phase 2 · Consomme un VP déjà présent sur ce monde. Aucun déplacement ni nouvelle rencontre.",
    ),
    Action.RAISE_POPULATION_CAP: (
        "Phase 4 · Une unité de production par place, avant l’émigration.",
    ),
    Action.BUILD_INDUSTRY: (
        "Phase 6 · Budget partagé d’unités de production. Sur un monde neutre que vous prenez à la phase 5, "
        "ses industries actives servent aussitôt.",
    ),
    Action.CONVERT_VI_TO_INDUSTRY: (
        "Phase 7 · Utilise des VI déjà disponibles à cette phase, même ceux d’un monde neutre que vous prenez à la "
        "phase 5.",
    ),
    Action.EMIGRATE_CONVERTS: (
        "Phase 5 · Budget partagé d’unités de production. Au plus les convertis du monde ; ils restent à leur Foi, "
        "qui capture à leur place.",
    ),
    Action.EMIGRATE_POPULATIONS: (
        "Phase 5 · Budget partagé d’unités de production. Non-convertis et convertis partent au prorata de la "
        "population de la phase 5.",
    ),
    Action.EMIGRATE_ROBOTS: (
        "Phase 5 · Une unité de production par robot, budget partagé. Un monde vidé devient neutre. Vers votre monde "
        "robotisé, les robots s’ajoutent ; vers un autre monde, ils sont traités comme une attaque de robots.",
    ),
    Action.UNLOAD_MP: (
        "Laissez vide pour transférer le maximum possible.",
    ),
    Action.UNLOAD_CONVERTS: (
        "Phase 5 · Sur votre monde, celui d’un joueur qui vous y autorise, ou un monde neutre sans population, que "
        "vous prenez ainsi. Les convertis arrivent comme des convertis émigrés de votre Foi. Sur un monde robotisé, "
        "ils combattent les robots. Laissez vide pour tout décharger.",
    ),
    Action.UNLOAD_POPULATIONS: (
        "Phase 5 · Sur votre monde, celui d’un joueur qui vous y autorise, ou un monde neutre sans population, que "
        "vous prenez ainsi. Non-convertis et convertis au prorata de la cargaison. Sur un monde robotisé, ils "
        "combattent les robots. Laissez vide pour tout décharger.",
    ),
    Action.UNLOAD_PC: (
        "Phase 9 · Les PC sont des matières premières de la cargaison, déchargées sur le monde d’orbite après les MP "
        "de la phase 8, avant tout déplacement, puis consommées. Chaque PC a une chance sur deux de déconvertir un "
        "converti. Laissez vide pour toute la cargaison restante.",
    ),
    Action.VP_TO_VI: (
        "La possession et les protections doivent être vérifiées.",
    ),
    Action.CONVERT_VC_TO_VT: (
        "Phase 11 · Les VT restent sur cette flotte et peuvent charger des MP à la phase 13.",
    ),
    Action.CONVERT_VC_TO_VT_ON_FLEET: (
        _TRANSFER,
        "Les MP restent sur la flotte de départ. Si la transformation réussit, les VT arrivent sur la flotte "
        "destinataire.",
    ),
    Action.CONVERT_VI_TO_VT_ON_FLEET: (
        _TRANSFER,
        "Il faut posséder le monde à la phase 11. Chaque protection transformée donne un VT à votre flotte, sans "
        "transférer de MP.",
    ),
    Action.CONVERT_VP_TO_VT_ON_FLEET: (
        _TRANSFER,
        "Il faut posséder le monde à la phase 11. Chaque protection transformée donne un VT à votre flotte, sans "
        "transférer de MP.",
    ),
    Action.LOAD_MP: (
        "Laissez vide pour transférer le maximum possible.",
    ),
    Action.LOAD_CONVERTS: (
        "Phase 13 · Depuis votre monde, ou celui d’un joueur qui vous y autorise, seulement vos convertis, dans la "
        "place restante : les ordres de chargement se servent dans l’ordre de saisie. Un monde vidé devient neutre. "
        "Laissez vide pour charger le plus possible.",
    ),
    Action.LOAD_POPULATIONS: (
        "Phase 13 · Depuis votre monde, ou celui d’un joueur qui vous y autorise : non-convertis et convertis de "
        "votre Foi au prorata, dans la place restante : les ordres de chargement se servent dans l’ordre de saisie. Un "
        "monde vidé devient neutre. Laissez vide pour charger le plus possible.",
    ),
    Action.LOAD_ROBOTS: (
        "Phase 13 · Depuis un monde robotisé, le vôtre ou celui d’un joueur qui vous y autorise, dans la place "
        "restante : les ordres de chargement se servent dans l’ordre de saisie. Chaque VC porte 1, chaque VT autant "
        "que votre niveau CAR. Un monde vidé devient neutre. Laissez vide pour charger le plus possible.",
    ),
    Action.FIRE_PROTECTIONS: (_PROTECTIONS,),
    Action.FIRE_POPULATIONS: (
        "Phase 14 · Vise le monde d’orbite : ses VP d’abord, puis ses populations. Un monde vidé "
        "devient neutre. Ne combinez pas avec un tir sur les protections du même monde.",
    ),
    Action.FIRE_INDUSTRIES: (
        "Phase 14 · Vise le monde d’orbite : ses VI d’abord, puis ses industries. Ne combinez pas "
        "avec un tir sur les protections du même monde.",
    ),
    Action.CONDITIONAL_PROTECTIONS: (_PROTECTIONS, _CONDITIONAL),
    Action.CONDITIONAL_POPULATIONS: (_CONDITIONAL,),
    Action.CONDITIONAL_INDUSTRIES: (_CONDITIONAL,),
    Action.FIRE_VI: (_BATTERY,),
    Action.FIRE_VP: (_BATTERY,),
    Action.CONDITIONAL_VI: (_CONDITIONAL, _BATTERY),
    Action.CONDITIONAL_VP: (_CONDITIONAL, _BATTERY),
    Action.FIRE_VP_NONCONVERTS: (_EXECUTION,),
    Action.FIRE_VP_CONVERTS: (f"{_EXECUTION} {_MARTYRS}",),
    Action.CONDITIONAL_VP_CONVERTS: (_CONDITIONAL, f"{_EXECUTION} {_MARTYRS}"),
    Action.SPY: (
        "Phase 3 · Une unité de production par espion. La marge d’erreur est de 50 % avec un espion, puis 30, 20, 10, "
        "5 et 2 %, et nulle à partir de sept. Les espions envoyés de plusieurs mondes dans la même statistique "
        "s’additionnent.",
    ),
    Action.ROBOT_ATTACK: (
        "Phase 14 · Deux robots par VC, nombre pair, lancés sur le monde d’orbite. Un robot tue 4 populations, chaque "
        "groupe de 4 populations, même incomplet, tue un robot ; s’il reste des robots, vous prenez le monde avec ses "
        "protections. Ordre exclusif : la flotte ne tire ni ne se déplace.",
    ),
    Action.BUILD_ROBOTS: (
        "Phase 3 · Une unité de production par robot, budget partagé. Les robots rejoignent le monde à la phase 5, "
        "sans plafond. Sur un monde peuplé d’humains, ils l’attaquent.",
    ),
    Action.ROBOTS_TO_VC: (
        "Phase 3 · Deux robots par VC, nombre pair. Robots présents à l’ouverture ; Un monde vidé devient neutre.",
    ),
    Action.ROBOTS_TO_VI: (
        "Phase 3 · Deux robots par VI, nombre pair. Robots présents à l’ouverture ; Un monde vidé devient neutre.",
    ),
    Action.ROBOTS_TO_VP: (
        "Phase 3 · Deux robots par VP, nombre pair. Robots présents à l’ouverture ; Un monde vidé devient neutre.",
    ),
    Action.ROBOTS_TO_INDUSTRY: (
        "Phase 6 · Douze robots par industrie, multiple de 12. Un monde vidé devient neutre.",
    ),
    Action.DROP_BOMB: (
        "Phase 14 · Ordre exclusif, possible même si la flotte est vide. Le monde d’orbite est entièrement détruit et "
        "devient neutre ; les flottes en orbite ne subissent rien. Le Robotron gagne 200 points par bombe ; toute "
        "autre classe perd 100 points par bombe et 1 par population humaine détruite.",
        "Une mine perd sa capacité minière. Les convertis tués par un autre joueur font des martyrs. Le Missionnaire "
        "ne perd pas de points sur un monde possédé ou corrompu par la cible de son Jihad.",
    ),
    Action.BUILD_BOMB: (
        "Phase 15 · Transforme 25 VC de la flotte en une bombe, après les combats. La flotte la transporte et pourra "
        "la larguer à partir du tour suivant. Ordre non exclusif.",
    ),
    Action.NAME_WORLD: (
        "Phase 16 · Il faut être propriétaire du monde après la capture. L’identifiant de carte ne change pas.",
    ),
    Action.PLUNDER_WORLD: (
        "Phase 16 · Vous devez posséder le monde à cette phase, ou l’avoir possédé à l’ouverture et en être déclaré "
        "pilleur par le nouveau propriétaire. Le monde doit avoir récupéré d’un pillage précédent. Un pillage réussi "
        "bloque l’extraction pendant quatre tours. Le Pirate marque des points selon le rang du pillage de ce monde. "
        "Pour les autres classes, un pillage réussi coûte la moitié de ces points : 40 au premier, puis 25, 20, 15 et "
        "10.",
        "Si le monde est minier, sa capacité acquise est conservée. Elle rapporte toujours ses points à l’Empereur.",
    ),
}

TARGETS = {
    **dict.fromkeys(TRANSFER_TO_FLEET, "Flotte destinataire"),
    **dict.fromkeys((*FLEET_BUILD_TYPES, Action.ROBOTS_TO_VC), "Flotte en orbite"),
    **dict.fromkeys((*COMBAT_ACTIONS, *BATTERY_FLEET_FIRES), "Flotte visée"),
    **dict.fromkeys((*DIRECTIONAL_DECLARATIONS, Action.GIFT_FLEET, Action.GIFT_WORLD), "Joueur connu dans le rapport"),
    **dict.fromkeys((Action.PROBE_VC, Action.PROBE_VI, Action.PROBE_VP), "Monde à sonder"),
    Action.DECLARE_JIHAD: "Joueur rencontré",
    Action.SPY: "Statistique",
}
QUANTITIES = {
    **dict.fromkeys(MP_ACTIONS, "Quantité de MP (facultative)"),
    **dict.fromkeys(DRAFT_RESEARCH, "Unités de production à investir"),
    **dict.fromkeys((*ROBOT_ACTIONS, Action.ROBOT_ATTACK, Action.EMIGRATE_ROBOTS), "Nombre de robots"),
    **dict.fromkeys((Action.LOAD_ROBOTS, Action.UNLOAD_ROBOTS), "Nombre de robots (facultatif)"),
    **dict.fromkeys((Action.LOAD_CONVERTS, Action.UNLOAD_CONVERTS), "Nombre de convertis (facultatif)"),
    **dict.fromkeys((Action.LOAD_POPULATION, Action.UNLOAD_POPULATION), "Nombre de non-convertis (facultatif)"),
    **dict.fromkeys((Action.LOAD_POPULATIONS, Action.UNLOAD_POPULATIONS), "Nombre de populations (facultatif)"),
    **dict.fromkeys((Action.CONVERT_VC_TO_VT, Action.CONVERT_VC_TO_VT_ON_FLEET), "VC à transformer"),
    **dict.fromkeys((Action.BUILD_INDUSTRY, Action.CONVERT_VI_TO_INDUSTRY), "Nombre d’industries"),
    **dict.fromkeys((Action.EMIGRATE, Action.EMIGRATE_POPULATIONS), "Population"),
    Action.CONVERT_VI_TO_VT_ON_FLEET: "VI à transformer",
    Action.CONVERT_VP_TO_VT_ON_FLEET: "VP à transformer",
    Action.EMIGRATE_CONVERTS: "Convertis",
    Action.RAISE_POPULATION_CAP: "Places à ajouter",
    Action.SPY: "Nombre d’espions",
    Action.UNLOAD_PC: "Nombre de PC (facultatif)",
    Action.VP_TO_VI: "Protections VP",
}
