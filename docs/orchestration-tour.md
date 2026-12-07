# Lot 15a — Enchaîner un tour et reprendre après une panne

Commande interne pour un tour déjà ouvert dans une partie SQLite.
`nebula.runner.run_due(game, numero, plan_facultatif)` reprend le tour vers
la publication ou retourne l'attente d'échéance, d'accord ou de plan de
tirages. Cette commande n'est ni un parcours joueur, ni un planificateur,
ni un service de notification. Elle ne lance pas de partie.

## Sources et contrat

[NBL-D04](decisions.md), [référence 2002 v1.0 § 6](reference-jeu-2002.md#6-gestion-des-parties-et-tours-onr),
[scénario pilote § 4](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal),
[T12 et T14](reference-jeu-2002.md#8-premiers-cas-de-recette),
[reprise durable](reprise-durable.md) et procédure [exploitation](../.agents/skills/nebula-exploitation/SKILL.md).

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

Cette fonction interne n'ouvre pas le tour suivant, n'installe aucun
planificateur et n'appelle aucun transport de notification. Elle ne peut
pas préparer d'avis pour un résultat privé non publié.
