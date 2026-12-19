# Alliances : profil `alliances/1`

Le profil optatif `alliances/1` prolonge `rapport-chargements-mp/1`. Il raccorde les déclarations « A : j » et
« E : j » et leurs effets (R02 § VII.3.1 p. 42). Décisions :
[NBL-D170](decisions.md#nbl-d170--lot-alliances--profil-alliances1-sur-rapport-chargements-mp1-acceptée-le-14-décembre-2026)
à [NBL-D178](decisions.md#nbl-d178--lot-alliances--hors-tranche-acceptée-le-14-décembre-2026).

## Base retenue

`rapport-chargements-mp/1` est le dernier profil lançable de la capture ordinaire. Il porte tout ce qu’une alliance
modifie : embuscade d’orbite, blocage IV.7, capture, tirs conditionnels et règles complètes du combat (P8), piratage
automatique, noms officiels gelés, C/N et PI/NPI. v7 n’a ni le piratage ni les noms gelés. Le prédicat chaîné
`alliances_supported` devient la tête de la chaîne, et `mp_load_report_supported` l’inclut. Les autres profils
gardent leur matrice des `*_supported` et de `action_supported`, ce qu’ont vérifié le script de matrice du lot et la revue indépendante (scripts hors dépôt).

## Déclarations (poids 1)

| Ordre structuré | Code historique | Effet |
| --- | --- | --- |
| `declarer_allie` | `A : j` | (auteur, j) entre au registre |
| `declarer_ennemi` | `E : j` | (auteur, j) sort du registre |

- **Visibilité** : la cible doit figurer dans la rubrique des noms connus du rapport publié (§ VII.3 p. 41-42), selon
  le même contrôle que PI/NPI au dépôt et au gel. Seul l’auteur reçoit le résultat de son ordre. Le registre reste
  privé : instantané, résultat et point de reprise.
- **Durée** : la déclaration agit dès le poids 1 (§ VIII.1 p. 46) et reste active jusqu’à « E : j ». Par défaut, tous
  les autres joueurs sont ennemis.
- **Réciprocité** : aucune. L’effet est directionnel. Le neutre ne peut pas être déclaré allié (§ VII.2 p. 41).
- **Contradiction** : « A : j » et « E : j » du même auteur sur la même cible sont refusés au dépôt
  (`declaration_conflicts`, famille `a`).

## Effets : le déclarant D a déclaré X allié

| Règle | Effet | Source |
| --- | --- | --- |
| Embuscade | Les flottes de D ne font pas d’embuscade à X. | § VII.3.1 p. 42, § VII.1.5 p. 40 |
| Blocage IV.7 | Les VC de D ne bloquent pas les industries de X. | § IV.7 p. 22, § VII.3.1 p. 42 |
| Capture | D, seul en guerre, ne prend pas le monde de X ; lot Q (NBL-D218) : X garde aussi son monde quand seuls X et des joueurs qui l’ont déclaré allié y sont en guerre. Face à un ennemi de X, D compte comme un camp en guerre. | § VII.3.1 p. 42, § VII.4 p. 44 |
| Tir conditionnel | Le tir conditionnel de D part aussi si la cible agresse X. | § VII.1.3 p. 39, § VII.3.1 p. 42 |
| Piratage | Le Pirate D ne prend pas les flottes de X, mais elles comptent dans le décompte. | § VI.2.2 p. 28 |

Les tirs directs entre alliés restent possibles : aucune règle ne les interdit, et la paix (§ VII.3.4 p. 43) est le
moyen prévu d’éviter les interférences.

## Données

`Snapshot.alliance_grants` et `Resolution.alliance_grants` contiennent des paires triées (déclarant, allié). La
valeur est `None` hors du profil. Dans ce cas, le champ est omis de l’empreinte du lot gelé et du codec de reprise.
`local_pilot` part d’un registre vide et le reporte d’un tour à l’autre. Au dépôt, `GameTurns` vérifie que le
registre de l’ouverture est celui du résultat précédent. Le point de reprise (`_valid_result_alliances`) recalcule
le registre à partir des issues appliquées du lot gelé. Le relevé du blocage du budget caché (NBL-D162) lit ce
registre.

## Brouillon

Lot Q, bloc F (Q42, [NBL-D264](decisions.md)) : un formulaire unique « Alliances », parmi les « Ordres généraux »,
propose « Déclarer allié (A : j) » ou « Déclarer ennemi (E : j) » vers un joueur connu du rapport, avec l’aide sur la
durée, la non-réciprocité et les effets. La modification d’une déclaration le reprend, présélectionné. Le serveur
juge la saisie comme toute action du brouillon, puis `knowledge.validate` comme au dépôt.

Limites : le registre n’est pas publié (R5), donc le brouillon n’affiche pas les alliances en cours ; aucune
maquette, selon la consigne du propriétaire du projet (refonte de fin de projet). Dans cette refonte, la déclaration
d’alliance, ordre général, pourra rester hors de l’écran de la carte.

## Mesures

- `PYTHONPATH=src:tests python3 tests/alliances_fuzz.py 300 [--pirates]` (NBL-D177). Sur 300 galaxies d’Empereurs
  et 300 avec Pirate (environ 1 700 lots acceptés chacune), aucune levée n’est imputable aux alliances, ni sur un lot
  seul ni pendant les trois tours sans ordre qui le suivent. Les levées observées sont toutes des levées de base
  héritées : 22 côté Empereurs et 18 côté Pirates.
- Différentiel (script hors dépôt : `tests/parite_fuzz.py 300 --traces`, avec et sans `--pirates`, sur `main` et sur la branche) : les traces de `parite_fuzz` des profils existants sont identiques à
  `main`, en variante Empereurs comme en variante Pirate.

```sh
PYTHONPATH=src:tests python3 -m unittest tests.test_alliances -v
```
