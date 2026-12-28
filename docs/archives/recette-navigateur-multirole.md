# Recette navigateur multi-rôle fictive

Le lanceur ouvre quatre adresses sur `127.0.0.1` avec des ports choisis
par le système. Toutes utilisent la même partie et le même brouillon
privé par compte. Le rôle est fixé pour chaque écoute, jamais à partir
d'un champ, d'une URL ou d'un en-tête envoyé par le navigateur.
Le lanceur n'accepte aucune base existante ni identité réelle. Ses données
temporaires disparaissent à l'arrêt. Ce n'est pas un service
d'authentification ou de production.

Depuis la racine du dépôt :

```sh
PYTHONPATH=src python3 examples/recette_multirole.py
```

Ouvrir les quatre adresses affichées, chacune dans un onglet. L'onglet
administrateur et l'onglet arbitre démarrent sur Préparation. Après le
lancement interne, ajouter `/rapport`, `/ordres` ou `/archive` à l'origine
du joueur et `/arbitrage` à celle de l'arbitre, selon l'étape.

| Étape | Manipulation et contrôle |
| --- | --- |
| Inscription | Dans chaque onglet joueur, remplir trois préférences avec des pseudonymes fictifs distincts, une classe parmi empereur et antiquaire et la durée 2. Chaque joueur ne voit que ses choix. |
| Préparation | Depuis l'administration, générer une carte de largeur 10, hauteur 1, 10 mondes, deux départs, 0 trou noir, densité 0 et graine 1229. Vérifier la carte. Dans l'onglet arbitre, affecter le choix 1 et deux départs différents, valider puis geler. Avant la commande locale `lancer`, le rapport n'est pas ouvert. |
| Rapport et ordres | Vérifier la carte et la fiche latérale du joueur A en fenêtre large puis en fenêtre d'environ 390 pixels. Parcourir les liens au clavier. Préparer un ordre depuis une fiche et calculer l'aperçu. Saisir `reprendre` au terminal, puis recharger le navigateur. A retrouve son ordre groupé et son aperçu, toujours sans reçu. B ne voit pas cet ordre dans son brouillon. Enlever ensuite l'ordre de A. |
| Gel et arbitrage | Pour A, confirmer explicitement zéro ordre depuis Dépôt. B ne dépose rien. Dans le terminal, saisir `clore`. L'arbitre voit le dépôt vide et l'ONR séparément. Un joueur ne peut pas ouvrir `/arbitrage`. Enregistrer l'accord sur le lot en Résolution. Le rapport officiel reste inaccessible à ce stade. Au terminal, saisir `publier` puis rafraîchir le rapport. Une seconde commande `publier` ne crée pas une nouvelle publication. |
| Archive | Saisir `suivant` et recommencer un tour. Après la publication du dernier tour, chaque joueur ouvre son archive et ses rapports précédents. Le brouillon et le dépôt sont fermés; l'arbitre ne peut pas ouvrir une archive de joueur. |

Le terminal contrôle seulement cette simulation (`etat`, `lancer`,
`clore`, `publier`, `suivant`, `reprendre`, `quitter`). Le navigateur ne peut pas
appeler ces commandes. Aucune notification n'est envoyée. Ce scénario
utilise `fin-pilote-sans-tresors/1`, distinct des pilotes v2/v3.
La commande `reprendre` reconstruit le service de partie et le brouillon
depuis les deux fichiers SQLite temporaires, sans arrêter les écoutes.
Elle ne redémarre ni le processus ni la préparation de partie.

Pour refaire ce scénario avec le [pilote v6](recette-pilote-integrale.md#pilote-ordinaire-v6),
utiliser `PYTHONPATH=src python3 examples/recette_multirole.py --profil v6`.
Ce choix se fait au démarrage du lanceur, jamais depuis le navigateur. Le
scénario reste sur des données fictives et une base temporaire. Le joueur A
peut choisir marchand à l’inscription. Le test Chromium garde un parcours
sans argument pour v1 et rejoue le scénario avec `--profil v6` et un
marchand. Les deux profils sont aussi éprouvés par les tests WSGI/SQLite.

Pour tester aussi le sondage depuis la carte, lancer le
[pilote v7](recette-pilote-integrale.md#pilote-ordinaire-v7) avec
`PYTHONPATH=src python3 examples/recette_multirole.py --profil v7`.
Le monde de départ dispose d'un VI. Sur ce monde, la commande
**Sonder un monde avec un VI** propose un voisin connu. Le lancement reste local,
avec des comptes et des échéances fictifs. Le scénario Chromium v7
dépose un sondage après réouverture du brouillon, puis vérifie que son
résultat n'apparaît qu'après publication, dans le rapport de son auteur.
Les scénarios v1 et v6 restent également exécutés.

Les [tests WSGI/SQLite](../../tests/test_recette_multirole.py) vérifient les
rôles, les transitions et les refus sans ouvrir de socket. La
[recette de reprise](recette-pilote-integrale.md) couvre séparément les
incidents de publication. Les tests sans navigateur ne suffisent pas à
constater la lisibilité ni la navigation au clavier.

## Lancer la recette multirôle avec un plan de trésors

Le lanceur multirôle accepte aussi le profil `tresors`. Ce
profil demande un fichier JSON privé avec une version, une graine
privée distincte de la graine de carte, et un catalogue explicite.
Les profils `v1`, `v6` et `v7` ne prennent pas ce fichier.
Le catalogue suivant, à deux pièces, est un exemple fictif :

```sh
dossier_plan=$(mktemp -d)
(
  umask 077
  graine=$(python3 -c 'from secrets import token_hex; print(token_hex(32))')
  cat > "$dossier_plan/plan-tresors.json" <<JSON
{
  "version": "placement-tresors/1",
  "graine": "$graine",
  "catalogue": [
    {"type": "ordinaire", "id": "statue-test", "nom": "statue", "adjectif": "ancien"},
    {"type": "special", "id": "diamant-test", "special": "petit_diamant"}
  ]
}
JSON
)
PYTHONPATH=src python3 examples/recette_multirole.py --profil tresors --plan-tresors "$dossier_plan/plan-tresors.json"
```

Utiliser les quatre adresses locales comme dans la recette
multirôle. Inscrire les joueurs, vérifier la carte et geler les
affectations. La commande terminal `lancer` applique le
[placement privé](scores-tresors.md#t09f--placement-privé-au-lancement)
sur le dossier gelé. Au tour zéro, chaque joueur voit uniquement
ses pièces. La commande `reprendre` relit les positions figées
dans SQLite. Elle ne relit ni le fichier ni sa graine.

Le JSON n’accepte ni attribut de position ni clé supplémentaire.
Un catalogue vide `[]` est permis s’il est explicite. Le lanceur
refuse un fichier illisible ou non conforme avant d’ouvrir les
ports, sans afficher son contenu. La compatibilité avec la carte
est contrôlée à `lancer`, une fois le dossier gelé.
Garder le fichier hors du dépôt et le conserver séparément si
l’on souhaite reproduire le placement initial.

La recette Chromium de ce lanceur part de l’inscription, avec
quatre rôles isolés et un plan de test à placements connus. Elle
supprime la copie du plan après l’annonce des ports, refuse
le lancement avant le gel, puis compare les inventaires du tour
zéro aux résultats attendus. Une fiche de monde neutre reste
accessible sans révéler la pièce qui s’y trouve. La reprise
retrouve les mêmes inventaires et un brouillon de déchargement,
sans dépôt implicite ni accès au fichier supprimé. Après confirmation
du dépôt et autorisation de l’arbitre, le rapport du tour 1 montre
la pièce déchargée au sol, tandis que le rapport du tour zéro
la montre toujours à bord.

### Lancer le profil avec traversées de porteuses

Le lanceur fictif offre aussi le profil cumulatif qui inclut
[la traversée directe d’un trou noir avec des trésors](traversee-tresors.md),
sans modifier l’option `tresors` précédente.

```sh
PYTHONPATH=src python3 examples/recette_multirole.py --profil tresors-trou-noir --plan-tresors "$dossier_plan/plan-tresors.json"
```

Le même contrat de confidentialité s’applique au plan. La recette
Chromium vérifie sur cette option le lancement après gel, la
reprise du brouillon et le premier ordre confirmé et publié. Elle
utilise une carte sans trou noir pour isoler le lanceur. Les
pertes et l’attribution à la sortie sont couvertes par la recette
de moteur du profil.

### Charger des matières premières en concurrence

L’option `--profil chargements-mp-concurrents --plan-tresors <fichier>`
sélectionne [le profil D29](chargements-concurrents.md) dans le
lanceur fictif. Les profils précédents gardent leurs options
et le même contrat de confidentialité pour le fichier de plan.

La [recette Chromium](../../tests/browser/recette_mp_concurrents.test.cjs)
isole la phase de chargement. Le propriétaire demande 6 MP et un
joueur autorisé en demande 4, pour un stock commun de 5. Les
joueurs déposent séparément, puis retrouvent respectivement 3 et
2 MP dans leurs propres soutes après publication. Aucun accès
au reçu ni à l’ordre de l’autre joueur n’est ouvert. Le rapport
du tour précédent garde le stock et les soutes non modifiés.

```sh
PYTHONPATH=src:tests python3 -u tests/browser/mp_contention_fixture.py
```

Cette partie est préconfigurée pour l’exercice. Les commandes
`resoudre`, `reprendre`, `publier` et `quitter` sont locales
au terminal et ne sont pas des routes de l’application.

## Recette navigateur des trésors

Le scénario utilise le profil `tresors-web/1` et deux sessions
isolées de Chromium sur une partie fictive. Le donneur B est Antiquaire.
Il détient douze trésors au sol sur N et un diamant dans chacune
de ses deux flottes.
Le destinataire A est Empereur et sa flotte est à la même orbite.
Le scénario [du dépôt web](../../tests/test_treasure_web_pilot.py)
contrôle aussi les soumissions refusées et les données masquées.

| Étape | Vérification dans Chromium |
| --- | --- |
| Rapport du donneur, fiche de N | Sur écran étroit, les douze trésors au sol et le diamant embarqué sont tous consultables. Les liens ouvrent la pièce choisie. La fiche et la liste locale n’affichent pas le bouton d’envoi. |
| Vue intégrale des ordres | Un chargement sur la flotte de A et un autre ordre apparaissent dans deux groupes. Les formulaires précèdent la liste. Le bouton suit la liste et le reçu n’existe qu’après confirmation. |
| Résolution privée puis publication | Les vues du tour précédent restent seules accessibles jusqu’à la publication. Ensuite A voit la statue à bord. B ne possède plus que onze pièces au sol sur N et ne voit plus de musée. Les deux flottes de B sont désormais à N et gardent des inventaires distincts. Le rapport antérieur de B conserve la statue et le musée, en lecture seule. |

Pour refaire les vérifications à la main depuis la racine :

```sh
PYTHONPATH=src:tests python3 -u tests/browser/treasure_fixture.py
```

Ouvrir les deux adresses affichées. Dans la fiche de N pour B,
choisir la statue au sol, puis la flotte de A. Le terminal
accepte `resoudre`, `publier` et `quitter`. Il ne constitue pas
une route web et ne prend aucune base ni aucun compte réels.
Le test automatique bloque les requêtes de page vers les autres
origines. Les ports locaux ne constituent pas une authentification.

### Finale privée des trésors

Le second scénario part du tour 4 publié et du dernier tour
ouvert, sur la [partie fictive T09i](scores-tresors.md#t09i--recetter-la-finale-privée-du-profil-web).
Les trois joueurs et un compte non inscrit utilisent des origines
locales isolées. Depuis la fiche de N, B charge la couronne royale
sur la flotte FA de A puis confirme l’envoi depuis la liste complète.

Les archives et le rapport du tour 5 restent indisponibles après
résolution et après réouverture de SQLite. Après publication,
les classements individuels attendus sont A 1er avec 1 171 points,
B 2e avec 505 et C 3e avec 2. L’ancien rapport de B garde le musée
et sa couronne. Son rapport final indique onze pièces au sol,
sans musée. Les archives ne permettent ni de préparer ni de
déposer un ordre. Le compte non inscrit ne reçoit aucun rapport
ni classement.

```sh
PYTHONPATH=src:tests python3 -u tests/browser/treasure_fixture.py --finale
```

Les commandes `resoudre`, `reprendre`, `publier` et `quitter`
passent uniquement par le terminal. La reprise rouvre la base
fictive sans changer les adresses affichées. Ne pas confondre
ce parcours avec une qualification de toutes les classes.

## Vérification automatique dans Chromium

L’écran de jeu est aussi joué sous Firefox et WebKit, par un job séparé (NBL-D423).

Le job **Recette navigateur · Chromium** du [workflow de tests](../../.github/workflows/tests.yml)
exécute les [parcours multirôles](../../tests/browser/recette_multirole.test.cjs),
dont le lancement avec plan de trésors,
les [parcours des trésors](../../tests/browser/recette_tresors.test.cjs)
et la [recette du partage des chargements](../../tests/browser/recette_mp_concurrents.test.cjs)
à chaque pull request et sur `main`. Il ouvre des contextes isolés dans
Chromium sans interface graphique. Il utilise les lanceurs ci-dessus
et envoie ses commandes opérateur sur l’entrée standard, sans ajouter de
route HTTP ni de notification. Le lanceur multirôle refuse les en-têtes
de redirection qui ne désignent pas un chemin valide à la même origine. Le
routage Playwright intercepte le premier saut d'une requête de page hors
origine. Une écoute indépendante des requêtes consigne aussi les sauts
ultérieurs et fait échouer le test si une URL extérieure à l’origine du
rôle est observée. Ce contrôle ne remplace pas un filtrage du réseau du
système.

La recette vérifie en particulier les cases et liaisons du SVG, la fiche à
droite sur écran large puis dessous à 390 pixels, la sélection du monde par
Tab et Entrée, la reprise du brouillon groupé avec aperçu mais sans dépôt,
son isolement entre joueurs et son aperçu périmé après modification,
les refus d’accès, le dépôt vide et l’ONR distincts, l’accord avant
publication et les archives propres en lecture seule. La géométrie et le
clavier sont vérifiés dans Chromium, sans prétendre couvrir tous les
navigateurs ni remplacer la lecture visuelle de la recette manuelle.
Le scénario v6 vérifie le choix de la classe marchand et ouvre le
formulaire de nommage. Il ne simule pas de traversée de trou noir. Le
[test WSGI de la traversée](../../tests/test_black_hole_traversal.py)
vérifie cette règle séparément.

Pour exécuter le même test depuis la racine sur une machine où les écoutes
locales sont autorisées, utiliser Node.js 24 et le seul paquet
[`playwright-core@1.65.2`](https://www.npmjs.com/package/playwright-core/v/1.65.2).
Il n’a pas de dépendance npm transitive. Playwright installe sa propre
[version de Chromium headless](https://playwright.dev/docs/browsers#chromium-headless-shell).

```sh
prefix=$(mktemp -d)
npm install --prefix "$prefix" --no-save --no-package-lock --ignore-scripts playwright-core@1.65.2
"$prefix/node_modules/.bin/playwright-core" install --only-shell chromium
NODE_PATH="$prefix/node_modules" node --test tests/browser/recette_multirole.test.cjs
NODE_PATH="$prefix/node_modules" node --test tests/browser/recette_tresors.test.cjs
```

Sous Linux, ajouter `--with-deps` à l’installation de Chromium comme dans le
job CI. `NEBULA_PYTHON` permet d’indiquer l’exécutable Python à utiliser.
Aucune dépendance Python supplémentaire n’est requise.
