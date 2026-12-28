# Relances privées avant l’échéance

Ce lot applique le [scénario pilote approuvé, § 3](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal)
ainsi que les frontières de [NBL-D04](../decisions/README.md), le [cas T12 de la référence](../regles/reference-jeu-2002.md#8-premiers-cas-de-recette) et le
[registre durable des avis](avis-publication.md). Les deux créneaux sont
des choix d’exploitation web, pas des règles historiques supplémentaires.
Aucune partie et aucun transport externe ne sont lancés par ce lot.

## Contrat de préparation et de reprise

Le cycle interne d’un tour ouvert prépare les clés tant qu’il attend
l’échéance H. Un appel entre H−48 h inclus et H−6 h exclu prépare H−48.
Un appel de H−6 h inclus à H exclu prépare H−6. En cas de reprise tardive,
un créneau dépassé n’est pas rattrapé pendant le suivant. À H, après
franchissement constaté par le service des tours ou après gel, aucun
nouvel avis n’est admissible. L’horloge injectée par le service et
l’échéance UTC du tour sont seules utilisées.

La clé contient la partie, le tour, le pseudonyme interne et le créneau.
Un dépôt accepté, même vide, exclut le joueur. Un brouillon ou le refus
d’un dépôt ne modifie pas les soumissions acceptées. Les relances ne
contiennent ni adresse, ni ordre, ni état des autres joueurs.

Une clé préparée est seulement un candidat. `reserve_order_reminder`
reprend le verrou du checkpoint de la partie avant celui du registre
d’avis, puis relit le créneau et les soumissions au moment de la réserve.
Ce premier verrou ordonne la réserve et un dépôt concurrent, sans bloquer
un dépôt qui arrive ensuite. Aucune réservation de relance n’est permise
par le chemin générique des avis. Une demande périmée peut rester dans
le registre, mais ne peut plus être réservée. Un échec certain permet une
nouvelle vérification. Une issue inconnue ne permet aucune réémission.
La réserve et une future remise externe restent des opérations séparées.
Aucun effet sur la clôture, le gel, la résolution ou la publication.

## Vérification

```sh
PYTHONPATH=src:tests python3 -m unittest test_order_reminders test_notices test_turn_runner test_scheduled_cycle -v
```

Les cas couvrent les seuils exacts, le dépôt vide, la concurrence avec un
dépôt et entre réserves, la reprise avant et après réserve, un créneau
dépassé et le gel. Les tests emploient exclusivement une horloge, des
joueurs et des fichiers SQLite fictifs. Aucun transport n’est simulé comme
étant réellement livré.
