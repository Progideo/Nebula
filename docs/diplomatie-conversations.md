# Lot 16a — Conversations privées après rencontre publiée

Couche de conversations en mémoire, sans route web, courriel, notification
ou action en jeu. Un échange ne vaut pas ordre ou déclaration dans le moteur.

## Sources consultées

[NBL-D02](decisions.md), [référence 2002 v1.0 § 5 et A9](reference-jeu-2002.md#5-visibilité-et-parcours-joueur),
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
