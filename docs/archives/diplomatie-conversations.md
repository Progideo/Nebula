# Lot 16a — Conversations privées après rencontre publiée

Couche de conversations en mémoire, sans route web, courriel, notification
ou action en jeu. Un échange ne vaut pas ordre ou déclaration dans le moteur.

## Sources consultées

[NBL-D02](../decisions/README.md), [référence 2002 v1.0 § 5 et A9](../regles/reference-jeu-2002.md#5-visibilité-et-parcours-joueur),
[publication V09](publication-diplomatie.md), planche 04 des
[maquettes validées](maquettes-nebutil.md) et [conception du lot 3 § 3](https://chatgpt.com/library?file_id=libfile_fde3_f-989f77370090819197a7b2490647cbca_72ea1bff1f588191993ad969985db4cb&account_id=personal).

## Contrat

`Conversations` reçoit une source de rapports publiée et l'horloge UTC de
confiance. Le compte vient du transport et le service détermine la partie
et le pseudonyme. Il vérifie la rencontre officielle et publiée pour
**chaque paire** du groupe. L'autorisation est revérifiée en lecture et en
réponse. Le contenu est réservé aux participants. Le même refus couvre
un fil absent, un tiers et un groupe interdit, sans révéler le membre
bloquant ou une identité civile.

Les participants d'un fil restent fixes. Cette première couche ne
réattribue pas un historique à un nouveau participant. Former un autre
groupe crée un autre fil, après les mêmes contrôles. Une fermeture du
processus perd ses conversations. Le stockage durable et l'interface
web font l'objet de travaux distincts.

## Contrôles

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_diplomacy.py -v
```

V09 sur vraie publication fictive : le message n'est accepté ni avant
résolution ni après résolution privée, mais seulement après publication.
Deux joueurs rencontrés peuvent lire le même fil et se répondre. Un
tiers ne peut ni le lire ni répondre. Tous les membres d'un groupe
doivent s'être rencontrés par paires.

## Stockage durable facultatif

Le service en mémoire reste le comportement par défaut. L'adaptateur
`DurableConversations.create(path, source, clock)` crée un fichier
SQLite privé. À la reprise, utiliser `DurableConversations.reopen` avec
la source courante et l'injecter par `conversation_store` dans
`create_app`, avec `enable_diplomacy=True`. Le montage refuse une source
différente de celle qui fournit les rapports et les autorisations.

Le fichier contient les pseudonymes de la partie, les participants fixes
et les messages. Il ne contient ni identités de compte, ni rapports, ni
reçus. Chaque lecture ou réponse revérifie les droits en vigueur.
L'ouverture d'un fil enregistre ses participants et son premier message
dans la même transaction. Les réponses simultanées restent distinctes.
Une panne SQLite ne crée ni fil partiel ni message visible et se traduit
par une indisponibilité neutre.

Ce stockage n'active aucun transport externe ni sauvegarde automatique.
Les [tests](../../tests/partie/test_durable_conversations.py) couvrent publication
préalable, reprise WSGI, séparation des comptes et des parties,
concurrence et retour arrière.
