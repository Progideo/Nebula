# Héberger une partie

Décisions : NBL-D343 et D424 (connexion et courriels), NBL-D344 (départ), NBL-D345 (service), NBL-D370 à D375 (écran de jeu). Rien ici n'autorise un déploiement, une vraie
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

Sans `NEBULA_SMTP_HOTE`, aucun courriel ne part : c'est le réglage d'une partie d'essai. La page de demande le dit et
ne promet aucun envoi : on choisit son mot de passe avec la commande `lien`.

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
- Lien de connexion à remettre soi-même : même commande avec `lien partie PSEUDONYME`. Ce lien, valable une heure, permet de choisir
  un nouveau mot de passe et ouvre la session du joueur.
- Copie, service en marche : même commande avec `sauver partie copie-du-jour`. La sortir ensuite du serveur. Elle contient les
  adresses des joueurs et toute la partie, secrets compris.
- `carnets.sqlite3` garde les notes privées, les fichiers chargés et les messages anonymes. Il est créé au premier démarrage de cette
  version, sans recréer la partie, et fait partie de la copie.
- Copie automatique (NBL-D417) : le service fait une copie par jour dans `deploy/donnees/sauvegardes/`, nommée par sa date, et garde
  les sept dernières. `NEBULA_SAUVEGARDES` dans `deploy/nebula.env` change ce nombre ; `0` coupe les copies. Ces copies sont sur le
  même disque que la partie : elles protègent d'une erreur ou d'un fichier abîmé, pas de la perte du serveur. Pour cela, les
  recopier ailleurs, par exemple chaque nuit depuis un autre poste : `sudo rsync -a deploy/donnees/sauvegardes/ AUTRE:nebula-copies/`.
  Compter la taille du dossier servi multipliée par le nombre de copies gardées, plus une : la nouvelle est faite avant le retrait.
- Journal : `docker compose -f deploy/compose.yaml logs nebula`. Il ne contient ni adresse ni ordre.

## Revenir à une sauvegarde

Les tours joués depuis la copie sont perdus, et des avis peuvent repartir. Exemple pour un site, avec la copie du 10 janvier ; pour une partie seule,
remplacer `site` par `partie`, et 10001 par l'identifiant choisi à l'installation :

```sh
sudo ls deploy/donnees/sauvegardes
sudo docker compose -f deploy/compose.yaml down
sudo mv deploy/donnees/site deploy/donnees/site-avant-retour
sudo cp -a deploy/donnees/sauvegardes/site-2027-01-10 deploy/donnees/site
sudo chown -R 10001:10001 deploy/donnees/site
sudo chmod 0700 deploy/donnees/site
sudo docker compose -f deploy/compose.yaml up -d
sudo docker compose -f deploy/compose.yaml exec nebula python -m nebula.service etat site
```

La dernière commande doit montrer les parties au tour de la copie. Garder `site-avant-retour` jusqu'à cette vérification.

## Ouvrir un site à inscriptions

Un site porte plusieurs parties sur une seule adresse, avec une seule base de comptes (NBL-D404 à D406). Il remplace `creer` :

```sh
docker compose -f deploy/compose.yaml run --rm nebula ouvrir site --adresse https://nebula.exemple.org \
  --administrateur admin@exemple.org
```

Écrire ensuite `NEBULA_DOSSIER=site` dans `deploy/.env`, puis `up -d`. Une partie standard et une partie CRUEL sont aussitôt ouvertes aux inscriptions.

- **Revenir à une version sans mode CRUEL** : les parties CRUEL commencées s'arrêtent, sans rien perdre, jusqu'au retour de la version nouvelle. Ne pas lancer ni
  annuler entre-temps la partie CRUEL ouverte (NBL-D472).
- **Revenir à une version d'avant NBL-D508** : une partie qui a joué un tour depuis s'arrête, sans rien perdre, jusqu'au retour de la version nouvelle.
  Ses rapports portent les industries actives, que l'ancienne version ne sait pas lire.
- **Entrer** : l'administrateur demande un lien par « Mot de passe oublié » et choisit son mot de passe, ou se fait donner le lien par
  `exec nebula python -m nebula.service lien site admin@exemple.org`. Sans réglages d'envoi, personne ne peut créer de compte.
- **Régler** : la page `/admin` porte la durée d'un tour, le délai avant le départ, le nombre de joueurs, la création d'une partie
  privée ou publique (NBL-D513) et le retrait d'un inscrit. La page d'une partie permet aussi de la renommer, à tout moment (NBL-D514).
- **Utilisateurs** (NBL-D490) : la page `/admin/utilisateurs` liste les comptes, avec recherche et filtre ; la fiche de chacun permet de le
  nommer administrateur, de lui retirer ce rôle, de le bloquer ou de le débloquer. Le journal du service garde chaque action, par numéros de compte.
- **Essayer** : la page d'une partie ouverte permet de forcer son départ dès un inscrit ; des IA tiennent les places vides (NBL-D515),
  et l'arbitre y clôt chaque tour sans attendre, comme dans toute partie (NBL-D408, NBL-D513).
  La page montre d'abord qui a rendu ses ordres (NBL-D412).
- **Rétablir un administrateur** écarté ou bloqué : `exec nebula python -m nebula.service administrateur site admin@exemple.org`.
- **Suivre et sauver** : `etat site`, `sauver site copie-du-jour`, comme pour une partie seule.
- **Mémoire** : trois parties de 24 joueurs ensemble occupent 420 Mo au tour 9 et grossissent à chaque tour. Le conteneur est limité à
  1 Go ; pour plusieurs grandes parties, écrire par exemple `NEBULA_MEMOIRE=3g` dans `deploy/.env`. Compter environ 150 Mo par
  partie de 24 joueurs en cours, plus une marge pour le calcul d'un tour ; au-delà de la limite, le conteneur est arrêté puis relancé.
- **Connexion** (NBL-D424) : adresse et mot de passe, sans courriel. Un lien par courriel sert à créer un compte, à remplacer un mot de
  passe oublié ou à répondre à une invitation. Un compte d'avant les mots de passe passe une fois par « Mot de passe oublié ».
- **Plafonds de courriels** (NBL-D424), sur 24 heures : 60 créations de compte, 60 oublis, 100 invitations ; par adresse, une création par
  jour et deux par mois, un oubli par heure et trois par jour, une invitation par partie. Au plafond du site, les administrateurs
  reçoivent un courriel. Un joueur bloqué par un plafond entre avec `lien`. « Ne plus m'écrire » bloque l'adresse : la débloquer dans `/admin/utilisateurs`.
- **Visiteurs** (NBL-D418) : 8 demandes de lien par 10 minutes et 30 par jour, 30 essais de mot de passe par 10 minutes. Le visiteur est
  reconnu par la dernière adresse de l'en-tête `X-Forwarded-For`, celle que le serveur frontal a vue : le service ne doit donc jamais être
  joignable sans lui. Ces comptes sont en mémoire, un redémarrage les remet à zéro ; les plafonds de courriels, eux, sont gardés.
- **Compte** : l'écran « Mon compte » dit au joueur ce que le site garde et lui permet de supprimer son compte, sauf s'il est
  administrateur ou s'il joue une partie en cours. Une partie terminée garde son pseudonyme, sans adresse.
- **Parties terminées** (NBL-D428) : la page d'une partie terminée permet de l'archiver, sans rien effacer, ou de la supprimer en tapant son
  nom. La suppression efface `parties/N/` dans la minute ; les sauvegardes déjà faites la contiennent encore jusqu'à leur propre retrait.
- **Journal** : une partie dont le calcul ou la création échoue y figure par son numéro ; les autres continuent.
- **Alertes** (NBL-D417) : les administrateurs reçoivent un courriel au premier échec du passage d'un tour, un seul par tour, et un
  par jour si la copie automatique échoue. De même, un par jour si aucune copie n'a quitté le serveur depuis deux jours (NBL-D422) : le
  script qui les envoie écrit l'heure de son dernier succès, en UTC, dans `deploy/donnees/copie-externe`, sous la forme
  `2026-12-25T05:10:00Z`, lisible du compte du conteneur. Ce dossier appartient au conteneur :
  n'y jamais écrire en root, un lien posé là au bon moment ferait écraser un autre fichier du serveur. Prendre le compte du dossier
  (`setpriv`), écrire dans un fichier temporaire, puis `mv -fT`. Sans ce fichier, rien n'est surveillé. Sans réglages d'envoi, ces
  courriels attendent : le journal reste alors la seule trace.

Un service fait tourner soit une partie seule, soit un site. Une partie créée par `creer` ne se transfère pas dans un site ; pour garder
les deux, il faut un second port et un second sous-domaine.
