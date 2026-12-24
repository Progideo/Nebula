# Instructions du projet Nebula

## Mission et référence

Recréer Nébula en jeu web Python. Préserver les mécaniques de la version 2002
approuvée et moderniser le parcours des joueurs et des arbitres.
Lire [le registre des décisions](docs/decisions.md) avant un lot lié aux règles.

- Identifier les sources et leur version. Pour chaque règle implémentée, relier
  la référence, l'interprétation et au moins un test.
- Distinguer règle attestée, variante, comportement historique observé et
  proposition web. Documenter les conflits. Un point non tranché ne bloque pas un
  lot : dans `complet/1`, l'ordre concerné est sans effet (NBL-D339) et le cas va à
  la liste des règles à écrire.
- Une demande d'analyse n'autorise ni implémentation, ni déploiement, ni lancement
  d'une partie.

## Moteur et ordres

- Garder le moteur indépendant de l'interface, du stockage, de l'horloge et des
  notifications. Versionner les règles par partie et permettre le rejeu à
  entrées et aléa identiques.
- Distinguer validation de saisie, aperçu sur les connaissances du joueur et
  arbitrage officiel. Le moteur reçoit des ordres structurés. Conserver les codes
  historiques attestés comme correspondance, sans imposer de syntaxe au joueur
  ni promettre l'import d'ordres ou l'export des fichiers historiques. La lecture
  des NBT et NBA suit NBL-D372 : jamais de fichier réel dans le dépôt.
- Créer les ordres sur l'écran de la carte (NBL-D370) ; seuls les ordres qui visent
  un joueur sont ailleurs.
- Préférer une action nommée, des champs typés et des sélections sur la carte
  à la saisie d'une chaîne libre.

## Visibilité et exploitation

- Séparer l'état réel des vues autorisées. Appliquer les droits côté serveur
  sur la carte, les recherches, l'aperçu, les rapports, la messagerie et les exports.
- Séparer compte privé et pseudonyme de partie. Autoriser les échanges
  uniquement entre joueurs rencontrés en jeu, y compris lors d'un envoi collectif.
- Figer les ordres à la clôture. Distinguer résolution, publication et notification
  pour reprendre chaque étape sans doublon. Tracer les interventions arbitre.
  Tester échéances, absences et incidents avant l'automatisation en partie réelle.

## Travail par lots

- Identifier le résultat, le périmètre et les critères d'acceptation avant de coder.
  Faire de petits changements vérifiables. Couvrir les nouveaux comportements et
  les régressions dans le même lot.
- Rapporter les contrôles réalisés, les preuves et les limites. Ne jamais
  déclarer un test passé s'il n'a pas été exécuté.
- Utiliser `nebula-regles` pour l'analyse des mécaniques et `nebula-recette-tours`
  pour la recette d'arbitrage. Ne pas ajouter de dépendance ou de générateur
  sans besoin du lot.

## Consignes complémentaires par lot

- Pour clôture, ONR, traitements planifiés et reprise, appliquer
  [nebula-exploitation](.agents/skills/nebula-exploitation/SKILL.md).
- Pour les projections et droits d'accès, appliquer
  [nebula-visibilite](.agents/skills/nebula-visibilite/SKILL.md).
- Pour la conception et les maquettes, appliquer
  [nebula-nebutil-web](.agents/skills/nebula-nebutil-web/SKILL.md).
  La validation préalable des maquettes n'est plus demandée (propriétaire, 12 décembre 2026).
