"""Aide du nouveau joueur : premier tour, vocabulaire, classes et points (NBL-D430). Règles : R02 § III à VIII.

Les classes et la recherche viennent des mêmes tables que l'écran d'inscription et le moteur, pour ne pas s'en écarter.
"""

from html import escape

from nebula.regles.research import Technology, standard_terms
from .board_icons import icon, planet
from .page_frame import tabs

# classe : (en une phrase, particularité, trésor le plus recherché, façons de gagner des points)
CLASSES = {
    "antiquaire": ("Réunit des trésors et fonde des musées.",
                   "Passe des trésors d’une flotte à l’autre. Défense moins chère. Les trésors maudits ne lui coûtent rien.", "la statue ancienne",
                   ("15 points par tour pour un trésor quelconque, 30 pour un trésor recherché, 90 pour le plus recherché ;",
                    "100 points par tour par musée (12 trésors sur un même monde), et 1 000 par musée à la fin ;",
                    "des points par famille : au moins 5 trésors du même nom ou du même adjectif sur un même monde.")),
    "empereur": ("Agrandit son empire : mondes, populations et industries.",
                 "Industries et attaque moins chères.", "la couronne royale",
                 ("1 point par tour pour 10 populations, par industrie, par industrie active et par capacité minière.",)),
    "explorateur": ("Découvre et met en valeur la galaxie.",
                    "Voit les trous noirs d’avance. Sacrifie des VC pour mettre un monde en valeur. "
                    "Déplacement, radar et ALI moins chers.",
                    "l’arche perdue",
                    ("20 points par monde localisé ;",
                     "jusqu’à 40 points par monde observé, moins s’il a déjà été observé ou mis en valeur ;",
                     "20 points par mise en valeur ;",
                     "jusqu’à 300 points par tour en observant le monde de départ d’un autre joueur.")),
    "marchand": ("Livre des matières premières aux autres.",
                 "Transforme ses VC en VT quand il veut. Cargaison très bon marché ; combat plus cher.", "la monnaie dorée",
                 ("7 points par matière première déchargée sur un monde industrialisé qui n’est pas à vous, "
                  "dans la limite du double de ses industries ;",
                  "1 point par produit de consommation déchargé, 15 s’il déconvertit une population.")),
    "missionnaire": ("Convertit les populations à sa foi.",
                     "Ses VC en guerre, ses VP et ses convertis convertissent seuls ; un monde entièrement converti devient le sien. Peut déclarer le Jihad.",
                     "la croix sacrée",
                     ("5 points par tour par monde, et 20 de plus s’il est entièrement converti ;",
                      "1 point par tour pour 10 convertis ;",
                      "2 points par converti tué par un autre joueur, et par vaisseau ou population détruits chez l’ennemi du Jihad.")),
    "pirate": ("Pille les mondes et capture les flottes des autres.",
               "Prend les flottes voisines quand ses VC en guerre sont trois fois plus nombreux que les vaisseaux adverses.", "l’épée brillante",
               ("80 points au premier pillage d’un monde, puis 50, 40, 30 et 20 ;", "5 points par tour par flotte.")),
    "robotron": ("Remplace les populations par des robots.",
                 "Un robot tue quatre populations. Transforme un VC en deux robots lancés sur un monde.", "la machine noire",
                 ("2 points par population, industrie ou vaisseau détruit ;", "20 points par tour par monde robotisé ;",
                  "200 points par bombe larguée.")),
}

_WORDS = (
    ("VC", "vaisseau de combat, sur une flotte. Il porte une unité de cargaison."),
    ("VT", "vaisseau de transport, sur une flotte. Sa cargaison croît avec le niveau CAR ; il combat mal."),
    ("VI, VP", "vaisseaux posés sur un monde, qui protègent ses industries (VI) ou ses populations (VP)."),
    ("MP", "matière première. Chaque industrie en consomme une par tour."),
    ("UP", "unité de production : une industrie, une population et une MP en donnent une par tour. Un vaisseau coûte 1 UP."),
    ("Industrie active", "industrie qui a sa population et sa MP, donc qui produira au prochain tour."),
    ("Capacité minière", "MP extraites par tour. Elle augmente de 1 tous les sept tours de possession, jusqu’à 10."),
    ("Mise en valeur", "ordre de l’Explorateur : il sacrifie des VC pour améliorer un monde, huit fois au plus."),
    ("Monde corrompu", "monde que la cible d’un Jihad possède, a possédé la première, ou a possédé cinq tours en tout. "
                       "Seul le Missionnaire qui a déclaré ce Jihad le sait."),
    ("PC", "matières premières déchargées pour la population : elles peuvent la déconvertir."),
    ("La Chose", "trésor capricieux. Chez un joueur, elle agit un tour sur deux environ : elle change son monde, ses technologies ou "
                 "son score, ou s’en va ailleurs. L’administration peut la retirer avant le départ."),
    ("Trou noir", "faux monde qui détruit une partie des vaisseaux et envoie le reste au hasard."),
)

_LEVELS = (
    (Technology.DEP, "déplacements par tour"), (Technology.ATT, "dégâts de vos tirs"), (Technology.DEF, "résistance de vos vaisseaux"),
    (Technology.CAR, "cargaison d’un VT"), (Technology.RAD, "coordonnées des mondes"),
    (Technology.ALI, "détail des flottes, puis niveaux DEF et ATT des joueurs rencontrés"),
)


def class_list(open_role=None) -> str:
    """Les sept classes, une par bloc à ouvrir."""
    return "".join(
        f'<details class="classe"{" open" if role == open_role else ""}><summary><strong>{role.capitalize()}</strong> : {escape(line)}</summary>'
        f'<p>{escape(gift)}</p><p>Ses points :</p><ul>{"".join(f"<li>{escape(p)}</li>" for p in points)}</ul>'
        f'<p>Trésor le plus recherché : {escape(treasure)}.</p></details>'
        for role, (line, gift, treasure, points) in CLASSES.items())


def _research(role) -> str:
    rows = []
    for technology, effect in _LEVELS:
        terms = {name: standard_terms(name, technology) for name in ([role] if role else CLASSES)}
        costs, tops = sorted({t.cost for t in terms.values()}), sorted({t.maximum for t in terms.values()} - {None})
        top = "sans limite" if not tops else f"{tops[0]}" if len(tops) == 1 else f"{tops[0]} à {tops[-1]}"
        cost = f"{costs[0]}" if len(costs) == 1 else f"{costs[0]} à {costs[-1]}"
        first = next(iter(terms.values())).initial
        rows.append(f'<tr><th scope="row">{technology.value}</th><td>{effect}</td><td>{first}</td><td>{top}</td><td>{cost}</td></tr>')
    return ('<div class="tableau"><table><thead><tr><th scope="col">Recherche</th><th scope="col">Effet</th><th scope="col">Départ</th>'
            f'<th scope="col">Maximum</th><th scope="col">UP par niveau</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


_CRUEL = (
    '<section class="aide"><h2>Les parties CRUEL</h2><p>{}Huit joueurs, tous <strong>Empereurs</strong>, pendant vingt tours : ici, le dernier tour '
    'est connu de tous. Les règles sont celles d’une partie standard, à ceci près :</p><ul>'
    '<li>{}</li>'
    '<li>avec au moins <strong>vingt fois</strong> plus de VC en guerre sur un monde que tous les autres '
    'n’y ont de vaisseaux en guerre, vous y prenez toutes les flottes, '
    'même neutres, vides ou en paix, sauf celles de vos alliés. '
    'Les VI et les VP du monde comptent, s’il n’est pas à vous. Le monde ne change pas de main ;</li>'
    '<li>des mondes plus peuplés, et des départs aussi égaux que possible à trois sauts à la ronde ;</li>'
    '<li>le score du premier et votre place dans le compte rendu des tours 10 et 15.</li></ul></section>')


_NO_DIPLOMACY = (
    '<section class="aide"><h2>Sans diplomatie</h2><p>{}'
    'L’administrateur peut fermer la diplomatie d’une partie standard. '
    'Elle est fermée dans une partie CRUEL, sauf s’il l’ouvre. '
    'La page d’inscription l’annonce. Sans diplomatie :</p><ul>'
    '<li>ni allié ou ennemi à déclarer, ni autorisation de charger, de décharger ou de piller, '
    'ni don de flotte ou de monde ;</li>'
    '<li>aucune flotte en paix : toutes restent en guerre et tendent leurs embuscades, sans pouvoir les annuler ;</li>'
    '<li>ni message, ni carte montrée, ni fiche de monde envoyée à un autre joueur. '
    'Si la partie a un <strong>arbitre</strong>, vous pouvez toujours lui écrire, '
    'dans « Messages ».</li></ul></section>')


def help_body(role=None, *, cruel: bool = False, diplomacy: bool = True) -> str:
    """`role` : la classe du lecteur, ouverte d'office ; absente hors d'une partie. `cruel`, `diplomacy` : la sienne."""
    items = _topics(role, cruel, diplomacy)
    return tabs("aide", items, "premier", side=True)


def public_help() -> str:
    """L'aide ouverte à tous, hors d'une partie : les quatre étapes d'un tour, puis chaque rubrique à déplier."""
    steps = (("Choisissez vos classes", "Indiquez trois préférences pour une partie classique. Votre classe détermine ce qui vous rapporte des points."),
             ("Lisez votre rapport", "Votre carte ne montre que les mondes connus. Le rapport est personnel et les observations portent une date."),
             ("Préparez vos ordres", "Depuis la carte, choisissez un monde ou une flotte. Préparez vos constructions et tracez vos déplacements."),
             ("Envoyez avant l’échéance", "Un ordre préparé mais pas envoyé n’est pas joué. Le joueur qui a le plus de points à la fin de la partie gagne."))
    cards = "".join(f'<li><strong class="precis">{rank:02d}</strong><h2>{title}</h2><p>{text}</p></li>' for rank, (title, text) in enumerate(steps, 1))
    folds = "".join(f'<details class="deplier neutre"><summary>{icon("chevron", "chevron")}{escape(title)}</summary>{body}</details>' for _, title, body in _topics(None, False, True) if body)
    return f'<div class="deux large"><section><ol class="quatre">{cards}</ol></section><section class="rubriques"><div class="ciel-etoile">{planet("autre")}</div>{folds}</section></div>'


def _topics(role, cruel: bool, diplomacy: bool) -> tuple[tuple[str, str, str], ...]:
    """Les rubriques : (clé, titre, contenu) ; un contenu vide retire la sienne."""
    known = role if role in CLASSES else None
    mine = f' La vôtre, <strong>{known.capitalize()}</strong>, est ouverte.' if known else ""
    words = "".join(f"<dt>{escape(word)}</dt><dd>{escape(text)}</dd>" for word, text in _WORDS)
    topic = lambda title, body: f'<section class="aide"><h2>{title}</h2>{body}</section>'
    first = (
        ("Ouvrez votre monde de départ", "Repérez son double cadre sur la <strong>carte</strong>. Ses 30 industries peuvent dépenser 30 UP."),
        ("Prenez les mondes voisins", "Dans <strong>Population</strong>, émigrez une population vers chaque monde voisin. Pour 1 UP, vous prenez un monde neutre, si personne n’y en envoie davantage."),
        ("Préparez vos constructions", "Dans <strong>Industries</strong>, construisez des VC sur vos flottes : une flotte vide ne bouge pas."),
        ("Tracez vos déplacements", "Faites partir ces flottes le même tour : les constructions se font avant les déplacements."),
        ("Relisez et envoyez vos ordres", "Cliquez sur <strong>Mes ordres</strong>. Un ordre préparé mais pas envoyé n’est pas joué. Vous pouvez renvoyer vos ordres jusqu’à l’échéance : le dernier envoi compte."))
    steps = "".join(f"<li><strong>{title}</strong><span>{text}</span></li>" for title, text in first)
    return (
        ("bref", "Le jeu en bref", topic("Le jeu en bref", '<p>Chacun part d’un monde riche et de cinq flottes vides, et ne voit que ce que ses mondes et '
         'ses vaisseaux observent. À chaque tour, tous préparent leurs ordres en secret, puis ils sont joués ensemble à l’échéance. Le '
         'joueur qui a le plus de points au dernier tour gagne. Ce tour reste secret, sauf dans une partie CRUEL, et chaque classe marque ses points à sa façon.</p>')),
        ("premier", "Votre premier tour", topic("Votre premier tour", f'<ol class="pas-a-pas">{steps}</ol>'
         '<p><strong>Ensuite</strong>, les matières premières manquent vite : votre mine en donne 2 par tour pour 30 industries. '
         'Prenez des mondes miniers et rapportez leurs MP à votre monde de départ.</p>')),
        ("reperes", "S’y retrouver", topic("S’y retrouver", '<ul><li>Sur la carte, <strong>Monde suivant à traiter</strong> mène d’un monde sans ordre à l’autre. '
         '« Rien à faire ici » le retire de la liste pour ce tour. '
         'Sur téléphone, écartez ses rappels un à un, sous « Ordres », « À vérifier ».</li>'
         '<li>Vous préférez écrire vos ordres comme dans Nebutil ? '
         'Sur la carte, onglet <strong>Ordres</strong>, choisissez '
         '<strong>Legacy</strong> : tous vos ordres tiennent dans un texte rangé par monde, '
         'à compléter, exporter ou importer. '
         'Si deux lignes se contredisent, la première compte ; '
         'pour la paix, la guerre ou une déclaration, c’est la dernière. '
         'Vous changez de mode quand vous voulez, sans rien perdre.</li>'
         '<li>Une pastille dans le menu compte vos <strong>messages non lus</strong>.</li>'
         '<li>L’<strong>arbitre</strong> est un administrateur qui ne joue pas. Lui seul voit la partie pendant qu’elle se joue, jamais les ordres du tour '
         'en cours. Il peut vous écrire, et vous pouvez lui répondre. '
         'Il peut aussi clore un tour avant l’échéance : envoyez vos ordres sans attendre.</li>'
         '<li>La partie finie, <strong>Revoir</strong> montre chaque monde et le compte rendu de chaque joueur, tour par tour.</li></ul>')),
        ("prendre", "Prendre un monde", topic("Prendre un monde, ou le garder", '<ul>'
         '<li>Une flotte <strong>en guerre</strong>, avec au moins un vaisseau, prend un monde peuplé sans VI ni VP si aucun autre joueur n’y est en guerre.</li>'
         + ("" if not diplomacy else '<li>Une flotte <strong>en paix</strong> ne prend rien et n’embusque personne. Changez son attitude dans sa fiche : « Guerre » ou « Paix ».</li>') +
         '<li>Un monde qui garde un VI ou un VP ne se prend pas ainsi : il faut d’abord les détruire.</li>'
         '<li>Traverser un monde expose à une <strong>embuscade</strong>, de force doublée. '
         'Les flottes en guerre qui ne sont pas à vous y tirent, même neutres. '
         'Les VI et les VP d’un monde qui n’est pas à vous tirent aussi. '
         + ("Un joueur qui vous a déclaré allié ne tire pas.</li>" if diplomacy else "Aucune alliance n’est possible.</li>") +
         '<li>Une flotte tire, se déplace, attaque avec des robots, largue une bombe ou est offerte : un seul de ces ordres par tour.</li></ul>')),
        ("echanger", "Échanger", "" if not diplomacy else topic("Échanger avec les autres", '<ul><li>Vous pouvez écrire à un joueur dès que vous l’avez rencontré, ou lui montrer votre carte.</li>'
         '<li>Sur la fiche d’un monde, « Envoyer la fiche » lui transmet ce que votre rapport en dit. Il peut l’ajouter à sa carte ; il ne peut ni la modifier, ni la renvoyer.</li>'
         '<li>Dans <strong>Joueurs</strong>, le nom d’un joueur ouvre sa fiche : ses mondes connus, ses flottes vues et vos notes.</li></ul>')),
        ("classes", "Les sept classes", topic("Les sept classes", f'<p>Toutes, sauf le Robotron, perdent des points en détruisant des populations.{mine}</p>{class_list(known)}')),
        ("mots", "Les mots du jeu", topic("Les mots du jeu", f"<dl>{words}</dl>")),
        ("recherche", "La recherche", topic("La recherche", _research(known))),
        ("cruel", "Les parties CRUEL", _CRUEL.format(
            "C’est votre partie. " if cruel else "",
            "la diplomatie, d’ordinaire fermée, est ouverte dans celle-ci ;" if cruel and diplomacy
            else "aucune diplomatie, sauf choix contraire de l’administrateur ;")),
        ("sans-diplomatie", "Sans diplomatie", _NO_DIPLOMACY.format("" if diplomacy else "C’est votre partie. ")))
