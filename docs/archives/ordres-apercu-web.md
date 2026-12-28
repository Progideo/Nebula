# Lot 11 — Ordres par monde et aperçu Nebula

**Parcours joueur actuel.** Le bouton de calcul décrit dans ce lot n’est
plus proposé. [Les vérifications avant envoi](depot-web.md) se font dans
une fenêtre ouverte depuis la liste des ordres. Le calcul sur connaissances
publiées reste séparé de l’arbitrage.

Première partie de la planche 02. Depuis la fiche du dernier rapport,
« Préparer un ordre » ouvre un brouillon du tour suivant dans le contexte
du monde sélectionné. Les ordres apparaissent sous le monde d'origine
lorsqu'ils impliquent un trajet ou une flotte, et sous le monde concerné
lorsque l'effet est local. La destination se lit dans l'ordre. Le classement
d'affichage ne change ni l'ordre du brouillon ni les phases d'arbitrage.

## Sources et périmètre

- [Maquettes validées](maquettes-nebutil.md), planches 01–02, et
  [Lot 10](rapport-carte-web.md), accès au dernier rapport propre.
- [Lot 2 approuvé, v1, § 2 et § 5](https://chatgpt.com/library?file_id=libfile_fde3_f-5e88d12bdf008191ab89ce9037e17ce5_72ea1bff1f588191993ad969985db4cb&account_id=personal),
  notamment V04 et V07, et [référence 2002 v1.0 § 5](../regles/reference-jeu-2002.md#5-visibilité-et-parcours-joueur).
- [AGENTS.md](../../AGENTS.md) et procédures de [conception](../../.agents/skills/nebula-nebutil-web/SKILL.md),
  [visibilité](../../.agents/skills/nebula-visibilite/SKILL.md) et [recette](../../.agents/skills/nebula-recette-tours/SKILL.md)
  relues sur la base `b904f4d`.

Les seules actions exposées sont celles de « Coloniser N ». Le lot n'ajoute
ni interprétation du PDF, ni accès à l'état réel, ni mécanique moteur.

## Contrat

`create_app(source, profile=profil_public, drafts=magasin_facultatif)`
étend le parcours de lecture existant. L'application sans profil reste en
lecture seule. Les opérations web exigent le compte fourni par
`REMOTE_USER`; elles n'utilisent ni un compte ni un pseudonyme envoyé dans
le formulaire. Le contexte appartient au dernier rapport publié de ce
compte. Un rapport archivé ne devient pas une entrée de saisie d'un autre
tour.

Le magasin de brouillons est **en mémoire par défaut**. Les actions passent par un
formulaire structuré. Le jeton privé et la révision attendue protègent les
modifications du brouillon privé rattaché au compte, à la partie et au
rapport de départ. L'aperçu est non officiel. Une autre
révision oblige à refaire l'aperçu. Signaler un conflit sur les deux
lignes concernées sans calculer un effet à partir de ce brouillon invalide.

Le lot ne dépose aucun ordre. Le brouillon ne crée donc ni reçu, ni joueur
rendu, ni lot gelé. Le profil public injecté correspond à celui de la
partie. La projection du contexte de dépôt est distincte.

## Vérification

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Vérifier le lien depuis la fiche, le classement par monde sans doublon,
l'édition et l'invalidation de l'aperçu, les collisions d'ordres exclusifs,
le refus des sélections hors vue, l'isolation des deux joueurs et
l'invariance lorsque seule une donnée cachée change. La démonstration locale
du lot 10 utilise les mêmes données fictives et permet de préparer des
ordres sans les déposer.

Python 3.9.6, 57 tests réussis dont 8 nouveaux pour ce lot. Le réviseur a
rejoué le parcours WSGI sur la démonstration et contrôlé l'absence de
modification d'un reçu préexistant. Le rendu navigateur n'a pas été vérifié.

## Stockage SQLite facultatif

L’adaptateur `DurableDraftStore` vise la reprise de la saisie, pas le
lancement d’une partie. Créer le fichier une seule fois dans un répertoire
privé, séparé du fichier d’arbitrage, puis l’ouvrir à chaque démarrage.
L’application laisse son stockage en mémoire si `drafts` n’est pas fourni.

```python
from nebula.durable_drafts import DurableDraftStore
from nebula.web import create_app

# À l'initialisation du répertoire de travail :
store = DurableDraftStore.create(path)
# Au démarrage suivant, à la place de create() :
store = DurableDraftStore.reopen(path)
app = create_app(source, drafts=store, enable_submissions=True)
```

Le format local v1 contient le compte authentifié, la partie, le tour du
rapport de départ, le pseudonyme correspondant, le jeton, les révisions,
le prochain identifiant de ligne et les ordres structurés en JSON. Il ne
stocke ni projection du monde ni résultat d'aperçu, et ne crée aucune route
pour lire un ancien brouillon. L'aperçu est recalculé à partir du rapport
autorisé lorsque sa révision est encore courante. Il n'existe pas de
migration automatique depuis les brouillons en mémoire.

Chaque opération ouvre puis ferme sa propre connexion. Deux soumissions
simultanées d'une édition sur la même révision ne peuvent pas toutes deux
réussir. L'édition ne change jamais un dépôt accepté. Au dépôt, l'adaptateur
capture la révision confirmée en lecture SQLite puis libère sa transaction.
Le service officiel continue de décider seul si cette copie est acceptée et
horodatée. Il ne s'agit pas d'une transaction commune aux deux fichiers.
En cas d'échec du magasin, Ordres et Dépôt rendent un refus neutre, sans
recréer de brouillon vide par défaut ni remplacer le dernier reçu accepté.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_durable_drafts.py -v
```

La recette couvre la reprise, l'isolation des comptes, parties et rapports,
la concurrence sur le jeton et la révision, un échec d'écriture et le
parcours WSGI de saisie puis dépôt dans le service officiel. Aucun
transport ni partie réelle n'est nécessaire.
