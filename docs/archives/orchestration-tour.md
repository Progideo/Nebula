# Lot 15a — Enchaîner un tour et reprendre après une panne

Commande interne pour un tour déjà ouvert dans une partie SQLite.
`nebula.runner.run_due(game, numero, plan_facultatif)` reprend le tour vers
la publication ou retourne l'attente d'échéance, d'accord ou de plan de
tirages. Cette commande n'est ni un parcours joueur, ni un planificateur,
ni un service de notification. Elle ne lance pas de partie.

## Sources et contrat

[NBL-D04](../decisions/README.md), [référence 2002 v1.0 § 6](../regles/reference-jeu-2002.md#6-gestion-des-parties-et-tours-onr),
[scénario pilote § 4](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal),
[T12 et T14](../regles/reference-jeu-2002.md#8-premiers-cas-de-recette),
[reprise durable](reprise-durable.md) et procédure [exploitation](../../.agents/skills/nebula-exploitation/SKILL.md).

La clôture applique l'horloge de confiance. Sans accord requis ou après
accord enregistré, la commande utilise exclusivement le lot gelé et le plan
de tirages fixé. Elle ne peut pas créer un accord. Une panne est remontée
au processus appelant. Les transactions de gel, de résolution et de
publication restent distinctes. Reprendre après un échec de publication
réutilise le résultat commité. Un tour déjà publié n'est ni recalculé ni
republié. Fournir un plan différent sur un tour déjà résolu ou publié est
refusé. Aucune notification ou ouverture du tour suivant n'est produite.

## Vérification

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_turn_runner.py -v
```

Oracles observés avec SQLite isolé, temps et tirages fictifs. Avant H,
aucune clôture. Après H, un accord obligatoire n'est pas contourné,
qu'il revienne à l'arbitre ou à l'administrateur en garde ONR. Une
projection en panne laisse l'ancien rapport visible. Après réouverture,
la reprise publie le résultat sans refaire le calcul.
## Cycle interne du tour ouvert

`run_open_cycle(game, ledger)` choisit le tour déjà ouvert et, s'il est à
échéance, avance avec la graine générée en interne. Il attend les accords
requis sans les fabriquer. En l'absence de tour ouvert, il peut encore
rattraper les avis d'une publication antérieure. La base des avis ne crée
que les clés manquantes. Une panne entre commit de publication et écriture
du registre n'impose donc ni recalcul, ni republication, ni renvoi d'avis.

Tant que l’échéance n’est pas atteinte, le cycle peut préparer les
[relances privées H−48 et H−6](relances-ordres.md), distinctes des avis
de publication. Cette fonction interne n'ouvre pas le tour suivant,
n'installe aucun planificateur et n'appelle aucun transport de notification. Elle ne peut
pas préparer d'avis pour un résultat privé non publié.

## Ouvrir le prochain tour sur un calendrier explicite

`run_scheduled_cycle(game, ledger, tour, ScheduledOpening(echeance_utc, revision))`
enchaîne un tour déjà ouvert puis, seulement après publication, ouvre le
suivant selon l’échéance fournie par l’appelant. Sans plan d’ouverture il
s’arrête après la préparation des avis. Le plan n’est pas un nouvel écran
ni un ordonnanceur. Aucune échéance n’est déduite, aucune partie n’est
lancée et aucun message n’est envoyé.

Avant l’échéance ou en attente d’accord, le prochain tour reste fermé.
Après publication, le cycle prépare d’abord les avis manquants, puis
vérifie que l’état suivant est résoluble dans le profil en cours. La
première ouverture exige une échéance future, contrôlée sous le même
verrou SQLite que l’enregistrement. Une répétition du même plan ne
rouvre pas un tour et une échéance différente ne le modifie pas. Le
dernier tour garde son caractère secret dans les vues joueur. Une fois
publié, il mène aux archives et non à une nouvelle fenêtre de dépôt.

En cas de panne du registre après publication, la reprise vérifie la
publication déjà commise sans la recalculer, complète le registre et
ouvre le suivant une seule fois. Une échéance devenue passée reste
refusée et n’entraîne pas de report automatique. Au prochain appel
avec une échéance future explicite, il n’est pas nécessaire de republier.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_scheduled_cycle.py -v
```
