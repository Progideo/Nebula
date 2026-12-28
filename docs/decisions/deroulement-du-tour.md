# Déroulement du tour

Sources, gestion des tours, ordre des phases, cas non prévus. [Toutes les décisions](README.md).

## NBL-D01 — Référence de jeu (acceptée)

Retenir le [PDF des règles de S. Charlier](https://nebula.ludimail.net/regles/Regles_Nebula.pdf) daté du 14 septembre 2002 et [annoncé par Ludimail le 16 septembre](https://nebula.ludimail.net/regles/).

Les pages HTML plus anciennes, la FAQ, les notes d'arbitrage et Nebutil sont complémentaires. Une divergence se documente avant d'être retenue et ne change pas la règle silencieusement. Le PDF n'est pas redistribué dans ce dépôt. Figer la version, la carte finale, les paramètres et les variantes à la création de chaque partie.

## NBL-D04 — Modes de gestion et validation des tours (acceptée)

- **Automatisé.** Le système résout, publie et notifie sans intervention humaine. Une option permet de demander la validation d'un administrateur, avant la résolution, uniquement si au moins un joueur n'a pas rendu ses ordres (ONR).
- **Arbitré.** L'arbitre valide chaque tour avant la résolution, avec ou sans ONR.

Dans les deux modes, le lot d'ordres est gelé à la clôture. La validation ne le modifie pas. Résolution, publication et notification gardent des reprises distinctes. Le [tableau de gestion](../regles/reference-jeu-2002.md#6-gestion-des-parties-et-tours-onr) précise les six cas.

## NBL-D103 — Relevé du blocage repris après chaque phase, budget engagé au poids 1 (acceptée le 13 décembre 2026)

Périmètre : tout profil où `blockade_supported` est vrai (`blockade_follow_supported`,
même matrice), c’est-à-dire `blocage-industriel/1` et ses successeurs, Missionnaire et
Robotron compris. Le budget des UP de chaque monde reste celui du relevé du poids 1
(NBL-D07, NBL-D55) : il fixe toutes les dépenses du tour (constructions, recherche,
plafond, émigration). Après chaque phase (poids 1 à 17, capture et piratage compris),
le relevé d’un monde dont l’orbite (flottes, VC, VT, posture), le propriétaire, la défense
(VI, VP), les industries ou la population ont changé est repris face à l’état de cette
phase : un monde qui n’a plus de VC adverses en guerre sort du relevé, un monde qui en
reçoit y entre. Ce relevé ne sert qu’aux industries actives de la mise au point, comme à
la capture depuis NBL-D50 et NBL-D55 : la mise au point lit donc le relevé de fin de tour,
après les cadeaux du poids 17. Les refus `blocage_industriel_variable_hors_tranche` et
`emigration_et_blocage_hors_tranche` disparaissent de ces profils. L’événement
`blocage_industriel` reste celui du poids 1 ; aucun format publié ne change.

A0, monde d’A, a 30 industries, 100 habitants, 25 MP, 3 VI et 1 VP ; A y a 2 VC en paix,
B 10 VC en guerre (R02 p. 22). Défense 3 × 2 + 1 + 2 = 9 : 1 UP bloquée, A dispose de
24 UP, et 24 industries actives sans ordre. Si B part vers N au poids 14, A ne peut
toujours engager que 24 UP (25 sont refusées : `budget_de_production_insuffisant`), mais
A0 n’est plus assiégé à la mise au point : 25 industries actives, au lieu d’un tour
refusé ; 1 seule s’il a engagé ses 24 UP en recherche (1 MP reste). Si la flotte de B arrive de N en
guerre au poids 14, A engage ses 25 UP au poids 1, et la mise au point bloque 1 industrie :
24 actives sans dépense. Si A construit 1 VI au poids 3 (défense 11), 24 industries
actives (24 MP) ; s’il sonde avec 1 VC au poids 2 (défense 8), 23 ; si 1 habitant émigre
au poids 5 (1 UP), 23 aussi. Sans protection ni flotte d’A, la flotte de B arrivée en guerre prend A0
à la capture et le défend : 25 industries actives pour B. Dans `pilote-ordinaire/7` (D13),
si A0 est une mine de capacité 1 et que la flotte de B y arrive, A0 extrait 1 MP (26) : min(30, 26,
99) − 1 = 25 industries actives, publiées ; au tour suivant, le siège bloque 1 UP sur 26,
soit 25 UP, et l’activité publiée donne la même limite ; si la flotte de B est repartie, la
base est de 26 UP et seule l’activité publiée la limite à 25 UP (limite de NBL-D51).

R02 § IV.7, pp. 21–22 : la production est suspendue « par la simple présence d’un
ennemi », et « pour chaque VC ennemi dépassant le nombre de VC du propriétaire, une
industrie ne peut pas produire ». § VIII.1, pp. 46–47, place les dépenses aux poids 2 à 7,
les tirs et déplacements au poids 14, la capture et le piratage ensuite ; à la mise au
point, « on regarde combien il reste de populations inutilisées et on détermine le nombre
d’industries actives le tour suivant ». La règle ne fixe pas le moment où la présence est
lue ; le projet la lit au poids 1 pour le budget, qui ne dépend ainsi d’aucun ordre du tour,
et en fin de tour pour l’activité de la mise au point, qui décrit le tour suivant.

Lectures écartées :

- **Recalculer le budget à chaque phase** : une dépense déjà acceptée deviendrait
  impossible après l’arrivée d’une flotte d’un autre joueur ; il faudrait exécuter les
  ordres en partie, ce qui relève du lot P7 (budget sous posture cachée) ;
- **Garder le relevé du poids 1 pour la mise au point** : une flotte partie bloquerait
  encore, une flotte arrivée ne bloquerait pas, et un tour de capture (NBL-D50, NBL-D55) ne
  serait plus traité comme les autres ;
- **Refuser au dépôt** : l’auteur d’un ordre ignore la posture adverse au poids 1 et les
  ordres des autres joueurs ; un diagnostic ne peut pas prévenir le refus.

Un tour déjà résolu donne exactement le même résultat : quand le relevé ne change pas,
sa reprise ne fait rien, et tout changement faisait refuser le tour avant NBL-D103. Le
fuzz différentiel contre `origin/main`, dans des processus séparés, et le rejeu entre
versions l’ont vérifié (voir [la parité dépôt-résolution](../archives/parite-depot-resolution.md#p2--nbl-d103-réalisé)).
Politique de version de NBL-D55 (correction sur place des refus du moteur), validée par
le propriétaire du projet le 13 décembre 2026 et rappelée pour ce lot : aucun profil n’est
créé ni renommé.

Garde du dépôt du Robotron (NBL-D70, NBL-D81, NBL-D88, NBL-D95, NBL-D102) : elle ne
refuse plus les ordres qui changent le relevé d’un monde exposé (arrivée, départ, tir,
construction, sondage, transfert, émigration, attaque de robots, bombe), ni la mise en
guerre sur une mine (`blocage_industriel_minier_hors_tranche`, sans objet depuis
NBL-D55). Elle garde le budget du poids 1 sous blocage (`budget_sous_blocage_hors_tranche`)
et le contrôle de capture, qui compte désormais les VI consommés par « VI M_m C x I » :
ce refus du blocage couvrait jusque-là une neutralisation de mine que la garde ne voyait
pas. L’invariant reste vérifié par les générateurs de NBL-D70.

Limites : sans D13 propre au profil, l’activité ne limite pas le budget du tour suivant
(NBL-D89) : la reprise ne change que les industries actives publiées et le motif de score.
Là où D13 s’applique, l’activité publiée, reprise en fin de tour, limite le budget suivant
(NBL-D51). Une flotte qui arrive au poids 14 n’a pas gêné la production des poids 6 et 7,
mais bloque l’activité de la mise au point. Recommandation retenue selon la consigne du
propriétaire du projet du 12 décembre 2026.
Voir [la parité dépôt-résolution](../archives/parite-depot-resolution.md#p2--nbl-d103-réalisé).

## NBL-D160 — Lot P7 : budget du poids 1 insuffisant, ordres exécutés par poids puis dans l’ordre de saisie (acceptée le 14 décembre 2026)

Périmètre : tout profil où le budget des UP du poids 1 peut tomber sous celui que l’instantané décrit
(`hidden_budget_supported`) : les profils du blocage industriel (`blockade_supported`, `capture-ordinaire/1` et
`fuite-directe/1` compris depuis NBL-D106) et ceux de la surpopulation d’ouverture (`population_supported`). Cela
couvre v6, v7, `rapport-chargements-mp/1`, les profils des trésors lançables, leurs prédécesseurs depuis
`capture-ordinaire/1`, et les chaînes Missionnaire, cargaison et Robotron. En sont exclus
`missionnaire-possession/1`, `missionnaire-convertis/1` et `robotron-destructions/1`, qui n’ont ni blocage ni
surpopulation. Seule la résolution change.

Le budget d’un monde reste celui du poids 1 (NBL-D07, NBL-D55, NBL-D103) : relevé du blocage face aux postures
déclarées au poids 1, après les pertes de la surpopulation d’ouverture. Le budget d’ouverture est
`min(industries, population, MP)` de l’instantané, limité par l’activité publiée là où D13 la fait compter : c’est
le budget que le rapport publie au joueur, sans blocage ni pertes. Quand les dépenses d’un monde dépassent le budget
du poids 1 sans dépasser le budget d’ouverture :

1. les ordres qui dépensent ce budget s’exécutent dans l’ordre des poids : constructions, recherche et robots au
   poids 3, plafond de population au poids 4, émigrations au poids 5, industries au poids 6 ;
2. à poids égal, dans l’ordre de saisie, c’est-à-dire le rang dans le lot gelé, comme pour NBL-D40 ;
3. un ordre qui dépasse le reste est refusé en entier, sans dépense ni évènement. Son issue n’est pas appliquée, avec
   le motif `budget_du_poids_1_insuffisant`. Les ordres suivants sont encore examinés ;
4. les ordres refusés sont retirés du lot pour tout le tour.

Des dépenses au-delà du budget d’ouverture font toujours refuser le tour (`budget_de_production_insuffisant`) :
le dépôt les refuse déjà (`budget_connu_insuffisant`). Quand le budget suffit, rien ne dépend de l’ordre de saisie.

N, monde d’E de 10 habitants, 10 industries, 20 MP et 2 VI, porte 8 VC d’A en guerre. La défense vaut 4 : au
poids 1, 4 des 10 UP sont bloquées et E dispose de 6 UP. Son rapport publie 10 UP, et son dépôt accepte une
industrie (4 UP), « C 3 DEP », « C 2 VI » et « C 1 P », saisis dans cet ordre. Avant NBL-D160, le tour entier était
refusé. Désormais, la recherche et les VI s’exécutent au poids 3 (5 UP), le plafond au poids 4 (6 UP) ; l’industrie
du poids 6 ne tient plus : elle est refusée, et N garde 14 MP. Avec « C 5 DEP », « C 2 VI » puis « C 1 VP », les VI
sont refusés (7 UP > 6) et le VP passe. Saisis « C 2 VI », « C 5 DEP » puis « C 1 VP », c’est la recherche qui est
refusée. Dans v7, un monde de 14 habitants pour 12 places publie 14 UP ; si l’ouverture tue les 2 excédentaires,
« C 13 DEP » est refusé de même.

Les exemples de NBL-D51, NBL-D55, NBL-D103 et NBL-D106 où des UP « sont refusées »
(`budget_de_production_insuffisant`) au-delà du budget du poids 1 s’entendent désormais ainsi : l’ordre est refusé,
pas le tour.

R02 § IV.7, pp. 21–22 : la production est suspendue « par la simple présence d’un ennemi », non allié. § VIII.1,
p. 46 : les déclarations du poids 1 « sont immédiatement actives », et « les ordres sont triés selon leur poids.
Pour un poids donné l’ordre n’a plus d’importance ». Les postures du tour sont donc inconnues au dépôt (M09d, D51) ;
les pertes de l’ouverture sont tirées au sort (§ IV.6). R02 ne dit pas ce que devient un ordre de production que le
budget ne couvre plus. Pour l’ordre des poids, la règle suit la chronologie de § VIII.1, où les UP se dépensent des
poids 3 à 6. NBL-D40, acceptée le 12 décembre 2026, tranche un manque de même nature, les VC d’une flotte au poids 12
pour ses MEVA : « elles s’exécutent dans l’ordre où le joueur les a saisies. Un ordre qui demande plus que les VC
restants est refusé sans perte, et les ordres suivants sont encore examinés ». NBL-D40 ne vise que les MEVA et ne
tranche donc pas le budget ; NBL-D160 en reprend la règle. Le
départage ne vaut qu’entre les ordres d’un même joueur sur son propre monde, quand la ressource manque. Ce n’est pas
un conflit de même poids entre joueurs, que la [référence](../regles/reference-jeu-2002.md) interdit de trancher par l’ordre de
saisie.

Lectures écartées :

- **Publier la pression subie** : le relevé du tour précédent ne dit rien des postures déclarées au poids 1 du tour
  même, ni des pertes tirées à l’ouverture. Le dépôt ne pourrait toujours pas garantir le budget, et le rapport
  changerait de format, donc de version de profil ;
- **Refuser tous les ordres du poids qui déborde** (comme NBL-D154 pour « T x R I ») : un ordre qui tient encore
  serait perdu sans raison. NBL-D154 traite des robots d’un monde, sans ordre de saisie propre au joueur ;
- **Réduire la quantité d’un ordre** : une industrie se construit en un seul tour (§ IV.5) et aucune phrase de R02
  ne prévoit une exécution partielle d’un ordre ;
- **Refuser au dépôt** : l’auteur ignore la posture adverse et le tirage de l’ouverture (NBL-D103).

Recommandation retenue selon la consigne du propriétaire du projet du 12 décembre 2026.
Voir [la parité dépôt-résolution](../archives/parite-depot-resolution.md#p7--budget-du-poids-1-réalisé).

## NBL-D268 — Lot S1, PC1 : base et versionnement de `complet/1` (acceptée le 19 décembre 2026)

- **Question** (`docs/partie-complete.md` § 5.3, PC1) : sur quelle base créer le profil de partie complète, et comment
  le faire évoluer.
- **Décision** (recommandation du plan, retenue sans nouvelle question selon la consigne du propriétaire du projet) :
  `COMPLETE_PROFILE = Profile(slice="complet/1")` et `complete_supported(profile)`, en tête des quatre chaînes
  (`alliances_supported`, `missionary_world_fire_supported`, `robotron_world_fire_supported`,
  `explorer_meva_mines_supported`). Tous les prédicats de ces chaînes deviennent vrais dans `complet/1`, et dans lui
  seul. Non lançable, corrigé sur place jusqu’à la fin du lot S4 (comme NBL-D114, NBL-D154, NBL-D249) ; figé à la
  première ouverture d’une partie réelle ; toute règle ultérieure passe par `complet/2`.
- **Contrôle** : seules modifications hors de `complet/1` : `complete_supported` en tête des chaînes et des gardes
  `complete_supported` aux sites de levée. Matrice des 119 prédicats et 79 actions (`tests/partie_complete_matrice.py
  --comparer`) identique à `main` 289413f pour les 103 profils existants ; différentiels octet pour octet (NBL-D281).
- **Sources** : NBL-D55 (politique de version), NBL-D114, NBL-D249.

## NBL-D270 — Lot S1, PC3 : règles natives dans `complet/1` (acceptée le 19 décembre 2026)

- **Décision** (recommandation du plan) : dans `complet/1`, les règles complètes s’appliquent d’emblée : capture
  (NBL-D105, D52, D58), combat (NBL-D163 à D168), D13, D09, embuscades et trajets croisés (lots K à O, lot Q bloc D).
- **Réalisation** : par la chaîne elle-même. `local_mining_workforce_supported` est vrai (D13 natif, l’activité est
  publiée et limite le budget du tour suivant) : la reprise de NBL-D89 (`mine_workforce_settlement_supported`) et le
  repli de NBL-D106 sont sans objet. `combat_chains_supported`, `concentrated_fire_supported`,
  `fleet_destruction_supported`, `mixed_protection_fire_supported`, `empty_fleet_capture_supported`,
  `neutral_protected_envelopes_supported`, `neutral_mines_supported`, `blockade_follow_supported`,
  `crossed_routes_supported` sont vrais : les replis de P3, P5 et P8 ne jouent plus que là où aucune règle native
  n’existe (NBL-D164 à D167, qui n’existent que sous forme de repli et s’appliquent donc dans `complet/1`).
- **Lien** : `test_sept_classes.ProfileTests.test_native_rules`.

## NBL-D275 — Lot S1, PC8 : classes répétées et nombre de joueurs (acceptée le 19 décembre 2026)

- **Décision** (recommandation du plan) : chaque classe de 0 à n fois ; de 7 à 24 joueurs ; l’arbitre retient l’un des
  trois choix (§ VIII p. 48).
- **Contrôle R02** : aucune limite du nombre de joueurs ni d’unicité des classes (§ II pp. 5–6, § VIII p. 48 ;
  classement d’espionnage jusqu’au joueur 16, p. 19). Aucune contradiction.
- **État** : `_check_snapshot` admet toute combinaison des sept classes dans `complet/1` (S1-a) ; le générateur tire 7
  à 10 joueurs, chaque classe au moins une fois, les autres répétées au hasard.
- **Constat de mesure** : `MIN_HOME_JUMPS = 6` interdit le « petit format » de 20 à 40 mondes du § 5.7 : il faut au
  moins 40 mondes pour 7 joueurs et environ 60 pour 10 (densité 0 à 10). Le générateur tire donc 40 à 70 mondes.

## NBL-D339 — Un cas non prévu rend un ordre sans effet, il n'arrête plus le tour (acceptée le 23 décembre 2026)

- **Origine** : plan simplifié validé par le propriétaire le 23 décembre 2026. Choix du projet, sans source dans R02.
- **Décision** (`complet/1` seulement) : quand la résolution lève sur une combinaison qu'aucune règle codée ne traite,
  un ordre est retiré, publié « sans effet », et le tour est refait sans lui, jusqu'à ce qu'il se résolve
  (`nebula.regles.fallback.resolve_turn`). Le tour suivant doit aussi pouvoir s'ouvrir.
- **Ordre retiré** : celui dont le retrait seul débloque le tour, le plus tardif dans l'ordre des poids ; à poids égal, le
  départage est une empreinte de la partie, du tour et de l'ordre, que le rang dans le lot ne change pas (son
  identifiant contient le joueur et son numéro de saisie : elle est arbitraire, sans avantage choisi). Si
  aucun ne suffit seul, le plus tardif du plus petit groupe bloquant. Mêmes entrées et mêmes tirages : même résultat.
- **Information** : le joueur lit que son ordre est sans effet parce que les règles codées ne traitent pas ce cas. Le code
  ne lui est pas donné, car il peut révéler un élément caché. L'arbitre lit les codes et leur nombre, sans joueur ni ordre.
- **Lèvent encore** : un tirage manquant ou hors borne, un tour impossible même sans aucun ordre, tous les autres profils.
- **Conséquences** : NBL-D70 et PC2 ne s'imposent plus à `complet/1`. Un lot accepté au dépôt peut contenir un ordre qui
  restera sans effet. La garde du dépôt demeure, sans être affinée. Un cas non tranché ne bloque plus un lot : il va à la
  liste des règles à écrire, dans l'ordre où les parties le rencontrent.
- **Vérification par rejeu** : un plan de tirages injecté ne contient que les tirages du résultat final. Le tour est alors
  refait sans les ordres déjà marqués. Avec une graine, comme dans une vraie partie, les essais sont refaits aussi. Le
  dossier d'arbitrage (`arbitration_replay`) ne rejoue un tel tour qu'avec une graine.
- **Tests** : `tests/regles/test_ordre_sans_effet.py`. **Mesure** (`tests/aides/parties_entieres_mesure.py`, après
  NBL-D341) : 300 parties avec trésors (270 petites, 30 moyennes), 6 000 tours, 363 553 ordres déposés : 300 terminées,
  0 arrêtée ; 148 tours avec un ordre sans effet (2,5 %) ; rejeux identiques, oracles sans écart.

## NBL-D436 — Le code source d'origine fait foi ; embuscades l'une après l'autre (acceptée le 26 décembre 2026)

- **Origine** : le propriétaire a trouvé le code source du programme d'origine, moteur 4.22 (https://gitlab.com/carambas/nebula), et demande d'aligner notre version. Sur carte, à la
  question « Suivre quoi quand le code d'origine contredit les règles écrites ? », il répond « Le code d'origine partout ». Ce choix remplace celui du
  24 décembre, qui gardait la FAQ pour les VI et les VP.
- **Méthode** : ce code n'a pas de licence. Les règles sont écrites à neuf, sans en copier une ligne. Le programme a été compilé, puis a joué les mêmes tours que
  notre moteur sur des parties tirées au sort ; chaque différence a donné une décision, de NBL-D436 à NBL-D467, ou figure dans « Pas repris ».
- **Portée** : `complet/1` seulement. Les profils antérieurs gardent leurs règles.
- **Règle des embuscades** (`complet/1`) : les défenseurs d'un monde tirent l'un après l'autre, chacun sur ce que les précédents ont laissé. Un monde vidé par un tir du même tour embusque encore pour son
  propriétaire. Cela vaut aussi pour un monde de départ ou d'arrivée où le trajet repasse. Remplace NBL-D366 sur ce point.
- **Pas repris**, jugé comme un défaut du programme et non comme une règle :
  1. les tirs conditionnels qui se déclenchent eux-mêmes ;
  2. le premier joueur, par son numéro, servi avant les autres quand plusieurs chargent plus que le monde n'a : la part au prorata reste ;
  3. des convertis oubliés quand des robots tuent la population ;
  4. un arrondi de nombre à virgule sur 0,30 dans une embuscade ;
  5. un robot perdu quand on en transforme un nombre impair ;
  6. une seconde bombe construite sur une flotte qui en porte une ;
  7. un transfert depuis un monde que l'émigration vient de vider ;
  8. le premier de deux ordres exclusifs gardé : le dépôt les refuse avant l'envoi, sauf en mode Legacy, qui suit l'original (NBL-D505) ;
  9. le compteur affiché après une MEVA CM ;
  10. un tir des VP avant celui d'une flotte sur la même population.
- **Tests** : `tests/regles/test_trous_noirs_et_cargaisons.py`.

## NBL-D442 — Numéro non utilisé (acceptée le 26 décembre 2026)

Réservé pendant le travail, puis abandonné. Aucune règle ne porte ce numéro.

## NBL-D443 — Un ordre qui demande trop est exécuté au maximum (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : production, transferts.
- **Décision** (`complet/1`) : construction, recherche, émigration, transfert, chargement, sondage et transformation prennent ce qui reste, dans l'ordre des phases puis de saisie. Sans reste, l'ordre est sans effet et le compte rendu le dit. Le dépôt continue d'avertir avant l'envoi de ce que le joueur peut prévoir.
- **Robots construits** : ils n'arrivent qu'au poids 5. Une transformation en VC, VI ou VP et une émigration se servent donc dans les robots
  présents à l'ouverture (précision du 28 décembre 2026).
- **Tests** : `tests/regles/test_regles_code_source.py` (`ProductionTests`), `tests/regles/test_robots_construits.py`,
  `tests/partie/test_depot_et_reprise_cargaisons.py`.

## NBL-D444 — Qui a travaillé peut partir ensuite (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : construction, mise au point.
- **Décision** (`complet/1`) : une population qui a construit au poids 3 peut émigrer au poids 5. Celles qui restent sans emploi extraient. Des robots qui viennent de prendre un monde humain n'extraient pas ce tour.
- **Tests** : `tests/regles/test_regles_code_source.py` (`ProductionTests`).

## NBL-D478 à NBL-D489 — Ordre des actes d'un même tour (acceptées le 26 décembre 2026)

- **Origine** : le propriétaire demande un nouveau test de similitude sur Ombres, Odysse et RECONF ; « Le code d'origine partout ». Mêmes tours et mêmes ordres rejoués par notre moteur et par le moteur 4.22 compilé, à
  hasard neutralisé (six tirages de chaque côté). Les parties elles-mêmes, avec les noms des joueurs, ne sont pas dans le dépôt. Seul `complet/1` change.
- **NBL-D478, blocus** : les industries libres du tour sont celles de la fin du tour précédent, que montre le compte rendu, même si la surpopulation tue ensuite des habitants. Une paix, une guerre ou une alliance déclarée ce tour ne change que l'activité de fin de tour.
- **NBL-D479, MP insuffisantes** : les flottes du propriétaire du monde chargent d'abord, dans l'ordre de leurs numéros, chacune jusqu'au stock qui reste. Celles des autres joueurs se partagent le reste une MP à la fois,
  au sort, à proportion de ce qui manque à chacune (au plus le stock du monde). Remplace le prorata de NBL-D05 et NBL-D29.
- **NBL-D480, populations insuffisantes** : les chargements de populations s'exécutent l'un après l'autre, dans l'ordre de saisie ; les robots de même. Remplace le partage au prorata de NBL-D122 et NBL-D396.
  Pour une même flotte, MP et populations suivent aussi cet ordre ; des MP demandées gardent leur place à bord, même non obtenues.
- **NBL-D481, embuscade et cadeau** : seul le cadeau ordonné par le propriétaire empêche sa flotte d'embusquer. Précise NBL-D463.
- **NBL-D482, trésor chargé plusieurs fois** : accepté au dépôt ; les ordres s'exécutent dans l'ordre de saisie et l'auteur garde la main sur le trésor. Un Antiquaire finit donc sur la dernière flotte ; pour une autre
  classe, un trésor à bord ne va que vers un Antiquaire, et le premier chargement reste.
- **NBL-D483, robots et bombe** : l'attaque de robots se résout d'abord, puis la bombe rase le monde qu'elle laisse. Un même joueur peut donner les deux ordres. Remplace l'ordre inverse de NBL-D239 et le refus de NBL-D101.
- **NBL-D484, monde vu à l'arrivée** : une flotte renseigne son propriétaire sur le monde où elle arrive, même prise aussitôt par un Pirate ou perdue dans un trou noir. L'Explorateur en a les points de localisation.
- **NBL-D485, Jihad** : les VP d'un Missionnaire qui tirent sur les convertis de la Foi visée par son Jihad ont le +4 en ATT, comme ses flottes.
- **NBL-D486, monde vidé de ses robots** : si tous les robots d'un monde se transforment, il devient neutre aussitôt. Qui le repeuple dans le tour, même l'ancien propriétaire, le prend : compteur à 0, pas d'extraction. Les constructions
  saisies après par l'ancien propriétaire, et ses ordres sur le plafond, sont refusés.
- **NBL-D487, renforts de robots** : quand des robots rejoignent un monde déjà robotisé, le code d'origine recompte les robots libres pour l'extraction : aucun si les renforts sont au moins aussi nombreux que les libres,
  sinon les libres plus les renforts. Les archives de 2000 et 2001 ne suivaient pas encore cette règle ; le moteur 4.22 fait foi.
- **NBL-D488, sondage** : la cargaison qui ne tient plus après l'envoi d'un VC en sondage se perd au poids 11. La flotte peut donc la décharger en entier avant. Précise NBL-D376.
- **NBL-D489, attaque de robots trop grande** : tous les VC de la flotte se transforment, au lieu du refus de l'ordre.
- **Laissé de côté** : la cargaison d'une flotte prise par un Pirate puis offerte dans le tour perd son excédent à chaque étape, l'original seulement à la fin ; plusieurs chargements de MP d'une même flotte dans le tour, cadeau et tir de la même flotte, nombre impair de robots à transformer : le dépôt les refuse avec un motif, l'original les corrige en silence.
- **Tests** : `tests/regles/test_regles_code_source.py` (`SameTurnTests`).

## NBL-D503 — Deux variantes de règles seulement (acceptée le 28 décembre 2026)

- **Contexte** : le moteur a été construit par étapes, et chaque étape gardait les règles de la précédente dans une variante à part. Il en
  restait une centaine ; le site n'en lance que deux, `complet/1` et `cruel/1`.
- **Décision** du propriétaire : garder ces deux variantes et retirer les autres, avec leur code et leurs tests. Git les garde. Cette décision
  remplace la consigne du 23 décembre de ne pas supprimer les anciennes variantes.
- **Sans effet** sur les règles, les écrans et les parties enregistrées de ces deux variantes. Une partie d'une autre variante est refusée avec un
  motif clair, sans modifier son fichier.
- **Tests** : `tests/regles/test_parties_temoins.py` compare douze parties entières au résultat d'avant le retrait ; `tests/partie/test_refus_du_depot.py` et
  `tests/regles/test_etats_impossibles.py`.
