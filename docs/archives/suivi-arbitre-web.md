# Lot 14 — Suivi arbitre, Résolution et accord sur le lot exact

L'écran privé suit **Dépôts → Gel → Résolution → Publication**. L'accord
apparaît dans Résolution et autorise le lot gelé exact. Il ne constitue pas
une autre étape et ne lance aucun calcul à lui seul. Aucun ordre n'est
modifiable via cet écran.

## Sources et périmètre

[Maquettes Nebula validées](maquettes-nebutil.md), planche 05, [NBL-D04](../decisions/README.md)
et [référence classique 2002 § 6](../regles/reference-jeu-2002.md#6-gestion-des-parties-et-tours-onr).
[Clôture et ONR](cloture-onr.md) et [reprise durable](reprise-durable.md)
définissent le gel, l'autorisation et les deux points de reprise. Le
[scénario pilote](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal)
sépare l'accord, la résolution, la publication et la notification.
[AGENTS.md](../../AGENTS.md), les procédures [web](../../.agents/skills/nebula-nebutil-web/SKILL.md),
[exploitation](../../.agents/skills/nebula-exploitation/SKILL.md) et
[visibilité](../../.agents/skills/nebula-visibilite/SKILL.md) s'appliquent.

## Contrat

`create_app(source, enable_refereeing=True)` ajoute `/arbitrage`. La
lecture privilégie le dernier tour suivi, ou celui indiqué par `?tour=4`.
Les rôles viennent de la configuration de la partie et de l'identité
`REMOTE_USER` authentifiée par le transport. Les joueurs ne reçoivent ni
ce suivi ni les reçus d'autrui. Le mode arbitré réserve le suivi à
l'arbitre désigné. En automatique avec garde ONR, un administrateur
habilité ne décide que si le lot gelé contient un ONR. Un compte joueur ne
peut pas être le validateur actif de la même partie. La reprise refuse
aussi une ancienne configuration qui cumulait ces rôles. En automatique sans
garde, ou quand aucun accord n'est requis, il n'y a rien à autoriser.

Le formulaire transmet la référence du lot, l'empreinte, un motif et un
jeton lié à l'acteur, au lot et à l'instance web courante. La commande vérifie la référence complète. Elle
écrit la décision horodatée seulement si le rôle et le lot correspondent.
Un accord répété ne rejoue aucune opération. Les dépôts sont résumés par
pseudonyme de partie et reçu, sans contenu d'ordres, identité civile ni
conversation privée. Le résultat non publié reste privé.

## Démonstration en mémoire

```sh
PYTHONPATH=src:tests python3 examples/rapport_carte.py --arbitre
```

Ouvrir [la démonstration arbitre](http://127.0.0.1:8765/arbitrage).
Les comptes sont fictifs. La scène prépare un dépôt et un dépôt vide, puis
gèle le tour avec un ONR. Elle permet d'enregistrer un accord sans
résoudre. Aucun lancement de partie ni notification réelle.

## Vérification

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Recette des rôles et des six combinaisons du mode de gestion, visibilité,
accord exact et répétition, état avant et après publication et reprise de
l'accord après réouverture SQLite. Les déclencheurs planifiés, les
notifications, le rendu navigateur et les incidents de production restent
hors de cette preuve.

Python 3.9.6, 87 tests réussis sur la base intégrée, dont huit nouveaux.
Revue indépendante et démonstration WSGI vérifiées, y compris la lecture
pendant un calcul SQLite encore non commité.
