# Héberger une partie

Décisions : NBL-D343 (connexion et courriels), NBL-D344 (départ), NBL-D345 (service), NBL-D370 à D375 (écran de jeu). Rien ici n'autorise un déploiement, une vraie
partie ou un envoi réel : chacun demande l'accord du propriétaire.

## Ce qui tourne

Un seul conteneur, `nebula`, sans droit particulier, avec un système de fichiers en lecture seule sauf `deploy/donnees`. Il répond en HTTP sur
`127.0.0.1:18090`, joignable du serveur seulement. Apache, déjà présent, porte le certificat et lui transmet les requêtes. Le même
processus sert le site, fait avancer les tours et envoie les courriels.

Lancer les commandes `docker compose` avec `sudo` : le fichier de réglages n'est lisible que par l'administrateur.

## Installer

Depuis une copie du dépôt sur le serveur :

1. Vérifier que l'identifiant 10001 est libre sur le serveur : `getent passwd 10001 ; getent group 10001` ne doit rien afficher. Sinon,
   en choisir un autre, l'écrire dans `deploy/.env` (`NEBULA_UID=18090`, par exemple) et l'employer partout à la place de 10001 :
   un compte de même identifiant pourrait lire la partie.
   Puis `sudo install -d -o 10001 -g 10001 -m 0700 deploy/donnees`
2. `sudo install -m 0600 deploy/nebula.env.example deploy/nebula.env`, puis saisir les réglages d'envoi **dans ce fichier, sur le
   serveur**. Le mot de passe ne passe ni par une conversation, ni par le dépôt, ni par une ligne de commande. Une boîte Gmail
   demande un mot de passe d'application, avec `smtp.gmail.com` et le port 465.
3. `docker compose -f deploy/compose.yaml build`
4. Adapter `deploy/apache-nebula.conf.example`, obtenir le certificat, vérifier avec `apache2ctl configtest`, puis recharger Apache.

Sans `NEBULA_SMTP_HOTE`, aucun courriel ne part : c'est le réglage d'une partie d'essai. La page de connexion le dit et
ne promet aucun envoi : on entre avec la commande `lien`.

## Créer une partie

Écrire `deploy/donnees/joueurs.json`, lisible par le compte 10001, puis le supprimer après la création :

```json
[{"courriel": "joueur@exemple.org", "pseudonyme": "Ariane", "classe": "empereur", "tour_final": 20}]
```

Il faut 7 à 24 joueurs et les sept classes : `empereur`, `pirate`, `antiquaire`, `missionnaire`, `robotron`, `explorateur`, `marchand`.

```sh
docker compose -f deploy/compose.yaml run --rm nebula creer partie --joueurs joueurs.json \
  --adresse https://nebula.exemple.org --premier-tour 2027-01-10T20:00:00+00:00 --heures-par-tour 72
docker compose -f deploy/compose.yaml up -d
```

L'univers est tiré au hasard, avec 21 mondes par joueur (NBL-D402). `--mondes` change ce nombre, de 16 à 30 par joueur.

Les courriels d'accueil partent dès que le service tourne avec ses réglages d'envoi.

## Suivre et sauver

- État du tour : `docker compose -f deploy/compose.yaml exec nebula python -m nebula.service etat partie`
- Lien de connexion à remettre soi-même : même commande avec `lien partie PSEUDONYME`. Ce lien ouvre la session du joueur.
- Copie, service en marche : même commande avec `sauver partie copie-du-jour`. La sortir ensuite du serveur. Elle contient les
  adresses des joueurs et toute la partie, secrets compris.
- `carnets.sqlite3` garde les notes privées, les fichiers chargés et les messages anonymes. Il est créé au premier démarrage de cette
  version, sans recréer la partie, et fait partie de la copie.
- Revenir à une copie : `down`, renommer `partie`, mettre la copie à sa place, `up -d`. Les tours joués depuis sont perdus et des
  avis peuvent repartir.
- Journal : `docker compose -f deploy/compose.yaml logs nebula`. Il ne contient ni adresse ni ordre.

Une partie par service. Une seconde partie demande un second dossier, un second port et un second sous-domaine.
