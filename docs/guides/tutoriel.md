# Jouer ses premiers tours avec un Empereur

Après connexion, choisissez **Tutoriel** dans le menu de **Mes parties**. Découvrez la situation
de votre monde puis choisissez **Découvrir les commandes** pour repérer les fonctions principales.
À la question **Prêt à jouer ?**, vous pouvez revenir au hall ou lire les conditions de la partie.
Seul **Démarrer ma partie** lance les six tours. Vous jouez alors Astre, un Empereur.

Le bandeau jaune **Tutoriel** indique la prochaine action. Pour commencer, lisez la case **Industries**
sur la fiche du monde 1 puis choisissez **Étape suivante →**. Vous arrivez à la première émigration.
La même flèche vous laisse le temps de lire un compte rendu ou de comparer les mines.

Le bandeau change de consigne dès que le brouillon contient l’ordre demandé. Pour un déplacement,
**Tracer** montre le trajet et **Enregistrer ce déplacement** ajoute l’ordre. Les liens **Monde 1**
et **Flotte 101** ouvrent directement la fiche utile. Ouvrez **Indice** si vous hésitez, puis **Solution**
pour connaître les gestes précis. Pour gagner de la place, repliez le bandeau en cliquant sur son
titre ou en appuyant sur Entrée quand le titre a le focus.

**Ajouter au brouillon** prépare un ordre. Dans **Mes ordres**, vérifiez vos choix, envoyez-les et
cherchez le reçu. Si vous changez d’avis, envoyez à nouveau. **Jouer le tour** vous avertit si le
brouillon a changé. **Jouer quand même** conserve le dernier envoi reçu, même s’il est vide.
Dans une partie du hall, la date affichée fixe la clôture. Dans le tutoriel, vous décidez quand jouer.

Vous pouvez essayer d’autres ordres ou passer un tour. Dans **Reprise**, **Refaire le tour précédent**
rétablit le brouillon et l’envoi juste avant sa clôture. Vous perdez alors le travail du tour en cours.
**Recommencer** efface tout l’exercice. **Revoir la présentation** permet de relire les explications
sans perdre vos ordres. En revenant par le menu du hall, vous reprenez directement votre partie.

## Un parcours possible

Voici ce que donne la [partie témoin](../../tests/tutoriel/test_scenario.py) avec les ordres conseillés.
Le guide se fonde sur votre propre compte rendu si vous faites d’autres choix.
Le [lexique](../lexique.md) explique les abréviations.

| Tour | À essayer | À retrouver dans le compte rendu ou sur la carte |
| --- | --- | --- |
| 1 | Émigrez vers chacun des trois voisins. Construisez 8 VC sur la flotte 101 et envoyez-la au monde 2. | Vous prenez les mondes 2, 3 et 8. Le monde de départ conserve 21 MP. Sur 92 points, 30 viennent des industries actives de vos quatre mondes. |
| 2 | Comparez les mines. Chargez 6 MP au monde 2, revenez au 1 et construisez un VI sur le 3. | Le convoi transporte les 6 MP. La mine du monde 2 a déjà reconstitué un stock de 8 MP. Le VI défend le passage vers le monde 4. |
| 3 | Déchargez au monde 1, ajoutez une industrie au 2 et un VP au 3. | Sur le monde 1, les 30 industries sont de nouveau actives. Le monde 2 a six industries et le 3 dispose de deux protections. |
| 4 | Ajoutez une industrie au monde 2 et mettez la flotte 101 en paix. | Les sept industries du 2 travaillent. Votre monde 3 résiste à l’arrivée d’une flotte étrangère. Vous l’observez sans avoir encore rencontré son propriétaire. |
| 5 | Ajoutez une industrie au monde 1, puis traversez le 3 pour atteindre le 4. | La flotte perd 2 VC en embuscade. Il en reste 6 quand elle rencontre Éclipse au monde 4. |
| 6 | Consacrez 5 UP du monde 2 à la recherche en attaque. Passez en guerre au 4 et tirez sur la flotte 112. | Les deux flottes tirent. Vous prenez le monde 4. Astre termine avec 637 points et Éclipse avec 403. |

### Pourquoi ces choix ?

- **Gardez de quoi produire.** Après les trois émigrations, construire 27 VC épuiserait le stock.
  La mine du monde de départ ne fournirait que 2 MP pour le tour suivant. Les 8 VC conseillés
  suffisent ici au convoi et au combat. Adaptez la taille de vos flottes aux risques sur votre carte.
- **Défendez les passages.** Sans le VI ni le VP, la flotte adverse prend le monde 3 au quatrième tour.
  Les protections empêchent la prise mais la flotte ennemie peut encore tendre une embuscade.
- **Vérifiez l’effet d’une recherche avant de la financer.** Avec les 6 VC restants, passer de
  l’attaque 1 à l’attaque 2 donne quatre touches au lieu de trois. Dans cette partie, sans ce progrès,
  un vaisseau adverse survit et le monde reste neutre. Ailleurs, la défense change les pertes.

Au **Classement**, choisissez **Revoir la partie** pour comparer les ordres des deux camps.
**Voir les parties ouvertes** ramène aux inscriptions du hall.

## Comment le site isole l’exercice

[Site.app](../../src/nebula/site/site.py) fournit le dossier, l’horloge, le chemin du site et
`GameSource`. Après authentification, [web.py](../../src/nebula/tutoriel/web.py) choisit le scénario
dans le catalogue installé. Seule l’empreinte SHA-256 du compte issu de `REMOTE_USER` nomme le
dossier sous `tutoriels/general/`. Les écrans, les ordres et les rapports utilisent des comptes fictifs.
Le hall ne reçoit aucune inscription, statistique, demande d’arbitrage ou notification de tour.

[games.py](../../src/nebula/tutoriel/games.py) ouvre le départ figé avec `provision_pilot` et
sert les pages de `create_app`. [guide.py](../../src/nebula/tutoriel/guide.py) ajoute le bandeau
juste avant la fermeture de `#entete`, que la carte actualise aussi en navigation avec script.
Seules ces pages autorisent l’empreinte du style du bandeau. [progress.py](../../src/nebula/tutoriel/progress.py)
compare les ordres au brouillon et sa révision à celle du dernier envoi. La flèche ouvre une fiche
du jeu. Le carnet distingue une lecture ouverte d’une lecture terminée quand le joueur rejoint
la fiche suivante. Actualiser une lecture laisse la consigne en place. Un ordre déjà au brouillon
est reconnu même si le joueur a pris de l’avance. Retirer cet ordre le remet à préparer.

Chaque action du guide exige un POST avec le tour et un jeton lié au compte, au scénario, à la partie
et à l’action. La confirmation d’un brouillon non envoyé dépend aussi des révisions en cours.
La clôture se fait sous verrou dans le processus du site. Elle dépose les ordres du rival, appelle
`cut` puis `run_due` avec la graine du tour. S’il reste un tour, `next_snapshot` et `open_future` l’ouvrent.
L’heure des reçus entre dans les tirages. Les envois sont donc datés du jour du tour en janvier 2099
et la clôture suit une seconde plus tard. L’échéance affichée est fixée au 1er janvier 2100.

[storage.py](../../src/nebula/tutoriel/storage.py) garde les [quatre bases](../architecture.md#les-fichiers-dune-partie)
et une copie du tour précédent. Avant de clore, il remplace en une fois `reprise.json` pour y noter
le tour demandé et les deux dossiers. Après un arrêt, la prochaine visite finit la publication ou
l’ouverture manquante. Si la lecture échoue, le joueur peut recommencer. Un changement du fichier
du scénario fait repartir du début à la prochaine ouverture.

Le serveur garde au plus huit parties en mémoire. Il vérifie à chaque visite l’âge du dossier demandé.
Il parcourt aussi les autres dossiers au premier accès au tutoriel, puis au plus une fois par heure
si des joueurs reviennent. Il efface ceux qui sont restés trente jours sans visite, d’après l’heure réelle.

## Ajouter un scénario dans un seul fichier

Prenez [general.py](../../src/nebula/tutoriel/scenarios/general.py) comme modèle.
Créez `src/nebula/tutoriel/scenarios/nom.py` avec un nom de module Python sans soulignement initial.
Le serveur recense ces fichiers au démarrage du tutoriel. Après redémarrage, ouvrez `/tutoriel/nom`.
Le lien du menu continue d’ouvrir `general`.

1. Écrivez le contexte dans `STORY`, le rôle et le but dans `MISSION` et le premier objectif dans
   `FIRST_TURN`. [La présentation](../../src/nebula/tutoriel/introduction.py) affiche ces textes avant
   le démarrage. Fixez `TURNS` et donnez la même durée minimale et maximale à `ArchiveStartSettings`.
   Dans `start()`, dessinez une `DraftGalaxy`, puis appelez `freeze_start`. Utilisez les comptes
   `ACCOUNT` et `OPPONENT`, des pseudonymes différents de ces comptes et des départs à six sauts au moins.
2. Dans `opponent(tour)`, renvoyez les ordres prévus pour ce tour, ou un tuple vide.
   Gardez les ordres conseillés dans `advice(tour)` pour pouvoir les jouer dans les essais.
3. Dans `steps(report, account, turn)`, utilisez le rapport publié, le compte rendu et les données
   du tour ouvertes au joueur, par exemple son niveau CAR.
   Le premier rapport porte le numéro zéro. Chaque [Step](../../src/nebula/tutoriel/scenario.py) indique
   un objectif, sa raison, un indice et une solution. Donnez-lui un ordre à reconnaître ou, pour une lecture,
   le lien précis à visiter. Prévoyez le cas où la flotte ou le monde visé a été perdu.
4. Dans `finish(report, account)`, résumez le résultat observé. Vérifiez les conseils avec le moteur,
   y compris sans envoi, et vérifiez que les textes ne révèlent aucune unité encore inconnue.

## Essayer en local

Depuis la racine, lancez un hall temporaire et ouvrez le lien affiché. Fermer l’entrée standard
avec Ctrl+D arrête le serveur et efface le site fictif.

```sh
PYTHONPATH=src python3 -u tests/browser/tutoriel_fixture.py
```

Pour les essais du tutoriel, la seconde commande utilise le même `playwright-core` et le même Chromium
que les autres essais du navigateur. Elle joue avec et sans script à 320 et 1 440 pixels.
Définissez `NEBULA_CAPTURES` pour garder les pages d’introduction et les deux vues de la carte dans le dossier de votre choix.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests/tutoriel -t .
node --test tests/browser/recette_tutoriel.test.cjs
```
