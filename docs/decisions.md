# Décisions de projet

La [référence de jeu Nébula classique 2002](reference-jeu-2002.md), révision 1.0 acceptée le 6 décembre 2026, regroupe les sources, les matrices de règles, les interprétations et les premiers cas de recette.

## NBL-D01 — Référence de jeu (acceptée)

Retenir le [PDF des règles de S. Charlier](https://nebula.ludimail.net/regles/Regles_Nebula.pdf) daté du 14 septembre 2002 et [annoncé par Ludimail le 16 septembre](https://nebula.ludimail.net/regles/).

Les pages HTML plus anciennes, la FAQ, les notes d'arbitrage et Nebutil sont complémentaires. Une divergence se documente avant d'être retenue et ne change pas la règle silencieusement. Le PDF n'est pas redistribué dans ce dépôt. Figer la version, la carte finale, les paramètres et les variantes à la création de chaque partie.

## NBL-D02 — Échanges après rencontre (acceptée)

Le serveur n'autorise les échanges privés et collectifs qu'entre joueurs qui se sont rencontrés dans la partie. La rencontre doit être officielle et publiée avant d'ouvrir la messagerie. L'identité réelle ne doit jamais être exposée aux autres joueurs. La [matrice de visibilité](reference-jeu-2002.md#5-visibilité-et-parcours-joueur) distingue contact, connaissance du nom et rencontre.

## NBL-D03 — La Chose est optionnelle (acceptée)

> **Complétée par NBL-D467** dans `complet/1`, le 26 décembre 2026.

L'arbitre ou l'administrateur choisit à la création si la Chose participe. Désactivée, elle n'est pas placée et n'agit pas. Aucune source ne décrit précisément son comportement. De futurs effets pourront être proposés et éventuellement inspirés de témoignages, sans être présentés comme des règles historiques. Une partie qui l'active doit pointer vers un comportement défini et versionné. Cette décision ne valide aucun effet particulier.

## NBL-D04 — Modes de gestion et validation des tours (acceptée)

- **Automatisé.** Le système résout, publie et notifie sans intervention humaine. Une option permet de demander la validation d'un administrateur, avant la résolution, uniquement si au moins un joueur n'a pas rendu ses ordres (ONR).
- **Arbitré.** L'arbitre valide chaque tour avant la résolution, avec ou sans ONR.

Dans les deux modes, le lot d'ordres est gelé à la clôture. La validation ne le modifie pas. Résolution, publication et notification gardent des reprises distinctes. Le [tableau de gestion](reference-jeu-2002.md#6-gestion-des-parties-et-tours-onr) précise les six cas.

## NBL-D05 — Arrondi des scores partagés (acceptée le 7 décembre 2026)

Calculer les quotas exacts à partir des contributions, attribuer leurs parties
entières, puis distribuer les points restants aux plus grands restes. En cas
d'égalité au seuil d'attribution seulement, tirer au sort parmi les joueurs
concernés, sans remise, avec l'aléa journalisé du tour. Le total est conservé
et le résultat ne dépend pas de l'ordre de saisie. Ainsi 120 points pour des
contributions de 4 et 5 donnent 53 et 67.

Le PDF R02, § VI.6.2, p. 35, donne un exemple de prorata sans préciser
l'arrondi. Cette décision complète A8 en tant que convention de projet. Elle
ne modifie ni l'éligibilité aux points ni les plafonds propres à chaque règle.

## NBL-D06 — Tour final à la demi-unité (acceptée le 7 décembre 2026)

> **Remplacée par NBL-D466** dans `complet/1`, le 26 décembre 2026.

Calculer la moyenne des durées des choix retenus. Conserver l'entier le plus
proche, et prendre le supérieur si la moyenne est exactement entre deux
entiers. Une moyenne de 12,5 donne le tour 13. Le calcul exact n'est pas
communiqué aux joueurs avant la fin de partie.

R02, §§ II et VIII, p. 5–6 et 48, prescrit le tour final secret et la
moyenne arrondie mais ne fixe pas le départage à la demi-unité. Ce point
est une convention du projet.

## NBL-D07 — Défense des industries par les VC propres en paix (acceptée le 7 décembre 2026)

Les VC du propriétaire en orbite défendent ses industries, que leur flotte
soit en paix ou en guerre. Une flotte en paix ne bloque toujours pas la
production des autres joueurs. Cette convention concerne le calcul industriel
et ne rend pas une flotte en paix éligible à la capture ou à l’embuscade.

Dans le [cas R02 p. 22](blocage-industriel.md), les 10 VC ennemis dépassent
de trois la défense composée de 3 VI et 1 VP. Le monde dispose de 22 UP.
Deux VC propres en paix portent cette défense à neuf et le budget à 24 UP.
R02 § IV.7 indique le total des VC du propriétaire. R02 § VII.3.4 précise
l'effet offensif d'une mise en paix mais pas cet effet défensif. La décision
en fait une convention explicite du projet.

## NBL-D08 — Main-d’œuvre des nouveaux habitants (acceptée le 7 décembre 2026)

> **Amendée dans `complet/1` par NBL-D387.**

Un habitant né pendant la mise au point peut produire immédiatement et
est disponible pour l'extraction de MP de ce tour. Par exemple, si un
monde sans autre dépense de main-d’œuvre passe de 7 à 8 habitants et
que sa capacité minière est de 10, il extrait 8 MP. Cette décision ne
dit pas comment compter le travail d'un habitant ayant émigré au cours
du même tour dans les cas litigieux.

R02 §§ III.1.6 et VIII.1, p. 8 et 47, exclut les habitants déjà occupés et
place la croissance avant l'extraction. Le texte ne précise pas
explicitement la disponibilité immédiate des nouveaux habitants.

## NBL-D09 — Compteur d’une mine capturée (acceptée le 7 décembre 2026)

> **Amendée dans `complet/1` par NBL-D386.**

Compter le tour de capture comme premier tour de possession du nouveau
propriétaire. À la mise au point de ce tour, le nouveau compteur vaut 1
indépendamment de la durée de possession du précédent propriétaire.
Cela ne rétablit ni croissance ni extraction au tour de capture, et
ne modifie pas le traitement des cadeaux.

R02 §§ III.1.5–6, VII.4 et VIII.1, p. 7–8 et 44–47, distingue la prise et
la mise au point. Le point de départ du compteur lors d'une capture est
une convention du projet.

## NBL-D10 — Surplus de cargaison après sondage (acceptée le 7 décembre 2026)

Au poids 2, après le sacrifice d'un VC pour sonder, perdre seulement la
quantité qui ne tient plus dans la flotte. Conserver la cargaison jusqu'à
sa nouvelle capacité, calculée avec le CAR en vigueur à cette phase.
Un nouveau VC construit ou un niveau de CAR atteint au poids 3 ne
récupère pas le surplus déjà perdu.

R02 §§ IV.3.5, V.1 et VIII.1, p. 18, 22 et 46, fixe la capacité et le
sacrifice du VC. Le sort du surplus est une convention du projet.

## NBL-D11 — Arrondi des tirs concentrés de flottes (acceptée le 7 décembre 2026)

> **Amendée dans `complet/1` par NBL-D383.**

Pour plusieurs tirs actifs visant la même flotte, additionner leurs
puissances exactes, puis appliquer une seule fois l'arrondi de puissance
et la défense de la cible. Les arrondis du tir individuel restent
inchangés. Deux tirs de puissance 0,5 contre des VC à défense 100
détruisent ensemble un VC, si la cible en possède au moins un.
Ce choix ne fixe pas de répartition des pertes entre tireurs, de points
associés ou de priorité entre VI et VP pour les tirs sur un monde.

R02 § VII.1.2 p. 36–38 expose le calcul par tir, et § VIII.1 p. 47
organise la simultanéité. Le regroupement avant arrondi est une
convention du projet.

## NBL-D12 — Pertes partielles VI et VP (acceptée le 7 décembre 2026)

> **Remplacée par NBL-D458** dans `complet/1`, le 26 décembre 2026.

Pour un tir direct sur les protections d'un monde, après avoir calculé
le nombre total de pertes, retirer les vaisseaux du type le plus nombreux
à chaque perte. À égalité, retirer un VP plutôt qu'un VI, sans tirage.
Avec 5 VI et 2 VP et quatre pertes, il reste 2 VI et 1 VP.

R02 § VII.1.1–2, p. 36–38, distingue la cible et calcule le total.
La [FAQ historique, R-J04](https://nebula.ludimail.net/FAQ.html) atteste
la priorité au type le plus nombreux et départage toujours dans le même
sens sans identifier le type prioritaire. Le choix de VP est une
convention de Nebula. Elle ne s'étend pas aux protections d'une autre
cible, aux embuscades ou aux tirs concentrés sur un même monde.

## NBL-D13 — Population locale disponible pour la mine (acceptée le 7 décembre 2026)

> **Amendée dans `complet/1` par NBL-D387.**

Calculer l'extraction à partir de la population présente sur le monde après
l'émigration et les naissances. Les arrivants peuvent travailler à la mine
de destination dès ce tour, comme les nouveau-nés selon NBL-D08. Les
départs ont déjà réduit la population d'origine et ne sont pas décomptés
une seconde fois. Les habitants occupés à d'autres tâches restent exclus.
Sans naissance ni autre tâche, deux mines initialement peuplées de cinq
habitants, avec une capacité suffisante, extraient 4 et 6 MP si l'une envoie
un habitant à l'autre.

R02 §§ III.1.6 et VIII.1, p. 8 et 46–47, place l'émigration avant la mise
au point et, à la mise au point, la croissance avant l'extraction puis
le calcul des industries actives. L'utilisation de la population nette,
arrivants compris, est la convention de Nebula pour ce décompte. Les MP
extraites sont créditées seulement à la mise au point et ne financent pas
les ordres de ce tour. Le traitement du tour de capture reste celui de
NBL-D09. Voir [l'oracle D13](extraction-mines.md).

Depuis [NBL-D89](#nbl-d89--main-dœuvre-dune-mine-selon-d13-dans-les-profils-du-blocage-acceptée-le-13-décembre-2026)
(lot P4), la mise au point des profils du blocage industriel qui n'avaient pas
D13 calcule aussi l'extraction et les industries actives selon D13, sans
publier l'activité ni en limiter le budget suivant.

## NBL-D14 — Traversée d’un trou noir et pertes de flotte (acceptée le 7 décembre 2026)

Tirer la sortie uniformément parmi tous les mondes ordinaires réels de la
partie, monde de départ compris. Ne créer aucune liaison, notamment pas de
retour garanti depuis la sortie. Pour une flotte de N coques, tirer
uniformément un nombre entier de pertes de 0 à N inclus, puis choisir au
hasard les coques perdues sans remise et sans priorité entre VC et VT.

Conserver uniquement les MP qui tiennent dans les coques survivantes selon
le CAR en vigueur. Avec 2 VC, 3 VT, CAR 2 et 6 MP, perdre un VC et un VT
laisse 1 VC, 2 VT et 5 MP. S’il ne reste aucune coque, la même enveloppe
arrive au monde tiré et suit les règles usuelles de capture ou de
neutralisation.

R02 §§ III.3–4, p. 9, donne la téléportation aléatoire, les pertes de 0 à
100 % et la persistance des enveloppes. La
[FAQ, R-H01 et R-H02](https://nebula.ludimail.net/FAQ.html) confirme
l’absence de résultat fixe et de liaison. Le bassin uniforme, les deux
tirages de pertes et le sort précis de la cargaison constituent la
convention de Nebula. Voir [la tranche et ses oracles](traversee-trou-noir.md).

## NBL-D15 — Attribution et posture d’une enveloppe vide (acceptée le 7 décembre 2026)

Plusieurs camps en guerre laissent l’enveloppe vide neutre, sans
attributaire. Par exemple, le VI du propriétaire P et le VT en guerre de
A empêchent toute attribution, même si le monde protégé reste à P.
Un seul camp joueur peut prendre une enveloppe, y compris sur un monde
inhabité, dont la propriété reste neutre. Sans camp en guerre, l’enveloppe
est neutre.

Une enveloppe capturée est en guerre chez son nouveau propriétaire,
comme lorsqu’elle était précédemment neutre. Elle ne reprend pas la paix
de l’ancien propriétaire. Une enveloppe qui devient ou reste neutre est
en guerre. Si l’enveloppe reste au même propriétaire joueur, sa posture ne
change pas.

R02 §§ VII.2 et VII.4, p. 41 et 44, distingue le joueur neutre, les
vaisseaux en guerre et la propriété du monde. La
[FAQ R-L01 à R-L04](https://nebula.ludimail.net/FAQ.html) complète ces
exemples. D15 précise les résultats de l’enveloppe et sa posture sans
modifier la capture du monde. Voir [les oracles D15](enveloppes-vides.md).

## NBL-D16 — Arrondi du pillage ordinaire (acceptée le 7 décembre 2026)

Arrondir au plus proche le tiers de la population ordinaire qui disparaît
au poids 16. Avant un pillage, 31 habitants donnent une perte de 10 et
32 une perte de 11. Dans les deux cas il en reste 21. Le calcul est exact
en entiers et sans tirage. Il laisse au moins un habitant, comme dans R02.

R02 § VI.2.1, p. 27–28, prescrit le tiers et le plancher d'un habitant.
Son exemple porte sur un effectif divisible par trois. Cette convention
ne fixe aucun prorata entre convertis et non-convertis. Voir [le profil
et les cas exécutables](phases-du-monde.md#pillage-ordinaire-raccordé-au-poids-16).

## NBL-D17 — Capacité minière pendant la récupération (acceptée le 7 décembre 2026)

> **Amendée dans `complet/1` par NBL-D395.**

Pendant le tour du pillage et les trois suivants, la capacité minière
effective est nulle. La mine n'extrait pas de MP et vaut 0 point de capacité
à l'Empereur, même si sa capacité nominale affichée vaut 3. Dès récupération,
le score retient à nouveau la capacité effective, pas le nombre de MP
effectivement extraites. Un nouveau pillage relance les quatre tours.

Le compteur de possession et les paliers de sept tours ne sont pas
suspendus. Une capacité de 3 passe à 4 dès le septième tour de possession,
même pendant le blocage. Cela ne rétablit ni l'extraction ni les points de
capacité avant récupération. La limite reste de 10. La capture conserve le
délai propre au monde et applique le compteur du nouveau propriétaire selon
D09, sans extraction au tour de capture.

R02 § III.1.6, p. 8, définit le palier. § V.2, p. 23, distingue en pratique
le blocage et la capacité nominale du rapport. § VI.1, p. 27, rattache
les points de l'Empereur à la capacité sans expliciter ce blocage. D17 fixe
leur interaction. Voir [la recette](phases-du-monde.md#pillage-ordinaire-raccordé-au-poids-16).

## NBL-D18 — Seuil et posture du piratage (acceptée le 7 décembre 2026)

Le rapport de force de 3 contre 1 est inclusif. À défense comptée de
10 vaisseaux, 29 VC en guerre ne suffisent pas, 30 suffisent. Au moins un
VC en guerre reste nécessaire quand la défense comptée est nulle.
Toute flotte piratée passe en guerre chez le Pirate, même si elle était
en paix. Le changement n'ouvre pas une seconde phase de capture du monde.

R02 § VI.2.2, p. 28, fixe les forces prises en compte, mais ne tranche
pas explicitement ces deux points. § VIII.1, p. 47, distingue la capture
et le piratage. Voir [la recette D18](piratage-automatique.md).

## NBL-D19 — Excédent de cargaison lors d’un changement de propriétaire (acceptée le 7 décembre 2026)

Lors d’un cadeau ou d’un piratage réussi, la flotte garde au plus la
capacité permise par le CAR du nouveau propriétaire. L’excédent de
matières premières disparaît aussitôt et n’est pas déposé sur le
monde. Le changement de propriétaire est bien effectué. Par exemple,
un VT qui transporte 2 MP à CAR 2 n’en garde qu’une s’il passe à un
propriétaire de CAR 1. Une cargaison d’une seule MP n’est pas réduite.

R02 § IV.3.5, p. 18, et § V.3, p. 23, fixent la capacité du VT selon
le CAR de son propriétaire. R02 § VI.2.2, p. 28, et § VII.3.6, p. 44,
prévoient le transfert avec le contenu mais n’explicitent pas le sort
du surplus. D19 fixe cette interaction dans le [profil et sa recette](cargaison-changement-proprietaire.md).

## NBL-D20 — Priorité des pillages simultanés (acceptée le 7 décembre 2026)

Si plusieurs ordres sont admissibles au poids 16 pour un même monde,
un seul a effet. Le tirage donne à chacun la même chance de l'emporter.
Les ordres non prioritaires ne touchent ni la population, ni le compteur
du monde, ni les points. Un ordre non admissible ne participe jamais
au tirage. Avec zéro ou un candidat, aucun tirage n’est effectué.

R02 § V.2, p. 23, § VI.2.1, p. 28, et § VIII.1, p. 46–47, justifient
les préconditions et la phase, mais ne fixent pas de priorité.
[Le profil et sa recette](pillages-concurrents.md) distinguent cette
nouvelle convention du comportement historique attesté.

## NBL-D21 — Un cadeau de monde par tour (acceptée le 7 décembre 2026)

Un monde ordinaire ne peut être donné qu'une fois par tour. Les droits
de donner sont lus au début du poids 17, après capture, nommage, pillage
et piratage. Si A possède le monde et le donne à B, le don de B à C
ne prend pas effet ce tour, quel que soit l'ordre des lignes ou leurs
identifiants. B doit refaire sa demande au tour suivant et passer les
conditions ordinaires. Aucun ordre n'est reporté automatiquement.
Plusieurs offres du même monde par le même auteur restent rejetées
au dépôt.

R02 § VII.3.6, p. 43–44, et § VIII.1, p. 47, définissent le don et sa
phase, sans déterminer une chaîne de plusieurs dons du même monde.
[T10f](cadeaux-mondes.md) applique D21 sans déduire davantage de droits
de la cession.

## NBL-D22 — Cumul des bonus de collection recherchée (acceptée le 7 décembre 2026)

Au décompte final, une collection complète selon le nom recherché et une
collection complète selon l’adjectif recherché donnent chacune leur bonus.
Ainsi, si les deux sont complètes, l’Antiquaire reçoit 3 000 points
et chacune des autres classes en reçoit 1 000. Avec une seule collection
complète, le bonus reste de 1 500 ou 500 points selon la classe.

R02 § III.6, p. 12–13, distingue les deux catégories et fixe le barème
unitaire dans le tableau retenu par A11, sans préciser leur cumul.
D22 fixe le cumul comme convention de Nebula. Il ne tranche pas le
nombre de musées sur un monde ni ne modifie leurs points.
Voir [les barèmes et leurs tests](scores-tresors.md).

## NBL-D23 — Un musée par monde (acceptée le 7 décembre 2026)

Sur un monde possédé par un Antiquaire, au moins 12 trésors distincts
réunis sur ce monde forment un seul musée. Les trésors d'une flotte
ne comptent pas. Ajouter des trésors au-delà du seuil ne crée pas de
second musée. Ainsi, 24 trésors sur un monde donnent 100 points par
tour et 1 000 en bonus final. Douze trésors sur chacun de deux mondes
du même Antiquaire donnent deux musées, soit 200 points par tour et
2 000 en bonus final.

R02 §§ VI.3 et VI.3.1, p. 28–29, établit le seuil, le lieu et le
barème. D23 explicite la limite d'un musée par monde. Elle ne modifie
ni les points propres à chaque trésor, ni les familles, ni le cumul D22.
Voir [le barème et ses tests](scores-tresors.md).

## NBL-D24 — Collection complète selon les trésors de la partie (acceptée le 7 décembre 2026)

Pour chaque catégorie recherchée (nom et adjectif), les trésors requis
sont les trésors ordinaires qui correspondent à la catégorie et qui ont
été placés à la création de cette partie. Ce catalogue privé est figé.
Le joueur doit tous les posséder au décompte final. Ainsi, si huit
trésors d'une catégorie ont été placés, en posséder huit suffit et
en posséder sept ne rapporte pas le bonus. Une catégorie sans trésor
placé ne rapporte aucun bonus. D22 s'applique si les deux catégories
distinctes sont complètes.

R02 § III.6, p. 11–13, définit les catégories et le bonus, sans fixer
explicitement le catalogue de référence pour une partie à inventaire
réduit. La FAQ U-2 indique qu'une partie peut contenir moins de trésors.
D24 fixe le catalogue de partie comme référence, sans modifier la
taille des familles ni le barème D23 des musées.
Voir [le calcul et ses tests](scores-tresors.md).

## NBL-D25 — Famille de même nom plafonnée au palier de 13 (acceptée le 7 décembre 2026)

Sur un monde d'Antiquaire, une famille de 14 trésors ordinaires
distincts de même nom rapporte autant qu'une famille de 13, soit
190 points par tour et 1 900 points en bonus final. Une famille de
14 trésors de même adjectif conserve son barème de 235 points par
tour et 2 350 en bonus final.

R02 § III.6, p. 11, présente 13 noms et 14 adjectifs. La FAQ U-2
atteste 14 trésors possibles pour un même nom, tandis que R02
§ VI.3.1, p. 29, réserve le dernier palier aux familles de même
adjectif. D25 maintient ce barème sans exclure ni retrancher la
14e pièce. Cette pièce reste comptée pour ses autres effets
éventuels, notamment un musée, une famille d'adjectif ou D24.
La décision ne redéfinit pas le catalogue, et le profil pilote
ne traite pas de famille de plus de 14 trésors.
Voir [la recette des familles](scores-tresors.md).

## NBL-D26 — Transfert de trésor sans restriction de classe (acceptée le 7 décembre 2026)

> **Remplacée dans `complet/1` par NBL-D358.**

Au poids 12, le détenteur d'un trésor peut l'envoyer depuis son monde
ou sa flotte vers une flotte du même monde. La flotte de destination
peut appartenir au détenteur ou à un autre joueur, quelles que soient
les classes du donneur et du destinataire. Une permission de chargeur
ne confère pas la détention d'un trésor sur un monde adverse.

R02 § V.3, pp. 24–25, distingue les chargements ordinaires et les
exceptions de l'Antiquaire. D26 écarte ces restrictions de classe
pour les transferts de trésors. Il ne change ni le détenteur habilité
à donner l'ordre, ni la coprésence, ni l'encombrement nul, ni la
séparation R02 § VIII.1, p. 46, du largage au poids 10 et du
chargement au poids 12. Les profils antérieurs ne changent pas.
Voir [le profil et ses oracles](scores-tresors.md#t09c10--transferts-sans-restriction-de-classe).

## NBL-D27 — Les trésors restent sur la flotte vidée au combat (acceptée le 7 décembre 2026)

Lorsqu’au combat une flotte perd son dernier vaisseau, les trésors
embarqués restent sur cette même flotte, désormais vide. Ils ne sont
ni détruits ni déposés sur le monde. Si la flotte vide est capturée,
son nouveau propriétaire détient les pièces. Si elle devient neutre,
aucun joueur ne reçoit leurs points tant qu’elle reste neutre.

R02 § III.4, p. 9, dit que les flottes elles-mêmes sont indestructibles.
Le § V.3, p. 24, indique qu’une flotte vide peut transporter des trésors
sans encombrement. Le § VII.1.6, p. 41, annule la fuite si tous les
vaisseaux sont perdus, et le § VII.4, p. 44, traite la capture de
l’enveloppe. Ces passages ne disent pas expressément ce que deviennent
les trésors dans ce cas. D27 tranche leur conservation à bord sans
modifier les règles de capture D15.
Voir [le profil et les oracles](scores-tresors.md#t09c13--trésors-dune-flotte-vidée-au-combat).

## NBL-D28 — Les chargements utilisent d’abord le stock non livré (acceptée le 7 décembre 2026)

> **Amendée dans `complet/1` par NBL-D399.**

Pour le score des marchands, les MP effectivement chargées au poids
13 sont d’abord imputées au stock qui restait sur le monde juste
avant les déchargements du poids 8. Seul le prélèvement qui dépasse
ce stock diminue les livraisons du tour éligibles au score. Le
prélèvement sur les livraisons est réparti entre tous les apports
effectifs du monde au prorata, en unités entières selon D05. Le
barème de 7 points et le plafond collectif s’appliquent ensuite aux
seules livraisons nettes des marchands sur un monde adverse.

Avec 10 MP en stock, des livraisons de 6 et 4 et un chargement de 6,
les deux marchands gardent tous leurs points (42 et 28, sans effet
du plafond). Avec 4 MP en stock, le même chargement ampute leurs
livraisons d’une MP chacun. Ils gagnent alors 35 et 21 points.

R02 § VI.7 p. 35 exclut du score les MP déchargées puis rechargées
le même tour. § VIII.1 pp. 46–47 place le décompte après les
chargements, sans attribuer ceux-ci à un stock ou à un livreur.
D28 fixe la priorité du stock et ne modifie ni la quantité ni le
droit de charger. Voir [la recette](marchand-livraisons.md#t09m--stock-non-livré-et-reprises-du-tour).

## NBL-D29 — Prorata des chargements de MP sans priorité au propriétaire (acceptée le 7 décembre 2026)

Au poids 13, lorsque le stock d’un monde ne couvre pas les
demandes autorisées, partager les MP disponibles au prorata
des quantités demandées. Le propriétaire ne passe pas avant
les autres joueurs autorisés. S’il reste 5 MP et que le
propriétaire en demande 6 et un autre joueur 4, ils obtiennent
respectivement 3 et 2 MP.

Les demandes sont d’abord agrégées par joueur, puis la part de
chacun est répartie entre ses flottes demandeuses. À chacune
de ces étapes, allouer des quantités entières par la méthode
des plus forts restes (D05) et ne tirer au sort que pour un
reste à égalité qui ne peut être servi intégralement. Le
décompte marchand D28 utilise les quantités attribuées.

R02 § V.3 p. 24 fixe les droits de chargement et la capacité.
§ VIII.1 p. 47 signale la résolution des conflits de chargement
sans donner leur mode de partage. D29 fixe ce mode sans changer
les droits, ni les demandes de chargement de populations ou de robots.
Voir [la recette](chargements-concurrents.md).

## NBL-D30 — Même compteur pour les premières observations simultanées (acceptée le 8 décembre 2026)

Sur un même monde lors d’un même tour, toutes les premières
observations valides utilisent le compteur tel qu’il était
avant cette série d’observations. Leurs points sont calculés
ensemble, sans tirage. Le compteur augmente ensuite d’une
unité par première observation. Si deux Explorateurs observent
un monde dont le compteur vaut zéro, chacun gagne 40 points
et les observations ajoutent deux unités au compteur.

R02 § VI.6 et VI.6.1 pp. 32–33 fixe le score et l’incrément
d’une observation. § VIII.1 p. 47 place les observations à
la mise au point après les MEVA. Ces passages ne donnent
aucune priorité entre observateurs du même tour. Voir
[le calcul et la recette](explorateur-decouvertes.md#t09u--compter-les-observations-simultanées).

## NBL-D31 — Quota partagé des mises en valeur (acceptée le 8 décembre 2026)

Les MEVA effectivement accomplies et les premières observations des
tours précédents alimentent le même compteur brut E. Au poids 12,
il reste au maximum `max(0, 8 − E)` places de MEVA. Seules les MEVA
effectives incrémentent ensuite E à ce poids, pas l’excédent sacrifié.
Les premières observations du tour n’interviennent qu’à la mise au
point suivant D30. Elles continuent d’incrémenter E, même si les
points d’observation sont nuls et même si E atteint ou dépasse 8.

R02 § VI.6.2, pp. 33–34, décrit l’incrément d’une observation
sans mise en valeur et donne un exemple avec deux MEVA minières
pour E = 3/8, où cinq places restent disponibles. § VIII.1 p. 47
place les MEVA au poids 12 et les observations à la mise au point.
À E = 7 (cinq MEVA effectives et deux premières observations),
deux Explorateurs offrant chacun un VC se disputent une place.
Ils marquent chacun 10 points et un seul effet s’applique.
Voir [le calcul et la recette](meva-partage.md#d31--quota-partagé-avant-les-observations).

## NBL-D32 — PE partagé à parts égales (acceptée le 12 décembre 2026)

Lorsque plusieurs Explorateurs marquent le potentiel d’exploration (PE)
d’un même monde de départ au même tour, chacun reçoit
`min(300, ⌊PE disponible / n⌋)` points, sans tirage. Le reste indivisible
demeure au monde pour le tour suivant. Avec un PE antérieur de 300 et
trois Explorateurs, 400 sont disponibles : chacun marque 133 points et
le monde garde 1 PE.

R02 § VI.6, p. 33, Remarque : « ils marquent chacun le même nombre de
points ». D32 écarte pour ce barème le partage D05 que A8 prévoyait
pour les fractions. D05 reste applicable aux autres scores partagés.
Voir [le calcul](scores-partages.md#d32-et-d34--parts-égales-et-départ-transféré).

## NBL-D33 — Tour zéro sans points de découverte (acceptée le 12 décembre 2026)

Le rapport du tour zéro amorce la mémoire de l’Explorateur. Les mondes
qu’il mentionne sont mémorisés comme localisés, et le départ et les
mondes où se trouvent ses vaisseaux comme observés. Cette amorce ne
rapporte aucun point et n’incrémente aucun compteur E. Le PE d’un
monde de départ vaut 0 au tour zéro et reçoit son premier crédit de
100 au tour 1. Un départ adverse jamais visité vaut donc 300 au tour 3.

R02 § VI.6 et VI.6.1, pp. 32–33, définit la localisation et
l’observation sans traiter le tour zéro, et dit que le PE « commence
à 0 et augmente de 100 tous les tours ».

## NBL-D34 — Le PE d’un départ transféré continue (acceptée le 12 décembre 2026)

Un monde de départ garde son PE quel que soit son propriétaire courant.
Seul son titulaire initial, celui de la création de la partie, ne peut
pas en marquer les points. Si le départ de A, avec un PE de 200, est
capturé par B, et si B et C ont un VC ou un VT en orbite au tour
suivant, ils se partagent 300 points, soit 150 chacun.

R02 § VI.6, p. 32, parle des points « par monde de départ observé
(excepté le sien bien sûr) », sans lien avec le propriétaire courant.
Voir [le calcul](scores-partages.md#d32-et-d34--parts-égales-et-départ-transféré).

## NBL-D35 — MEVA au-delà des places restantes (acceptée le 12 décembre 2026)

> **Remplacée par NBL-D451** dans `complet/1`, le 26 décembre 2026.

Lorsque les sacrifices de MEVA d’un monde dépassent les places restantes
(D31), qu’ils viennent d’un seul ou de plusieurs Explorateurs, tous
les VC engagés sont perdus. Les points (20 par place) et les effets
sont limités aux places, et les effets sont tirés parmi les VC engagés.
À E = 6, un Explorateur seul qui engage 3 VC CM les perd tous,
marque 40 points et produit 2 effets CM. À E ≥ 8, tous les VC
engagés sont perdus sans point ni effet.

R02 § VI.6.2, pp. 34–35, ne traite que le dépassement par plusieurs
Explorateurs. D35 prolonge ce cas particulier.
Voir [le calcul](meva-partage.md#d35--dépassement-seul-ou-sans-place).

## NBL-D36 — Toute mention du rapport vaut localisation (acceptée le 12 décembre 2026)

> **Amendée dans `complet/1` par NBL-D393.**

Un monde est localisé la première fois qu’il apparaît sur le rapport
de l’Explorateur, qu’il y soit décrit sur sa propre ligne ou seulement
signalé par son numéro comme voisin ou comme sortie privée. Un
Explorateur qui arrive sur un monde inconnu W ayant trois voisins
jamais mentionnés marque 4 × 20 = 80 points de localisation.

R02 § VI.6.1, p. 33 : un joueur localise un monde « quand il le voit
pour la première fois sur son compte rendu ». Un trou noir, connu
par son numéro, y est dit « localisable ». Les mentions sont celles
de [`report_mentions`](explorateur-decouvertes.md#t09z-a--partager-les-mentions-du-rapport).

## NBL-D37 — MEVA minière qui franchit un multiple de 7 (acceptée le 12 décembre 2026)

Quand une MEVA de capacité minière fait passer le compteur de
possession par un multiple de 7, la capacité minière augmente dès la
mise au point de ce tour. La prochaine augmentation a lieu au multiple
suivant. Un monde possédé depuis 5 tours, de capacité 2, reçoit 1 VC
en CM : son compteur passe de 5 à 8, la capacité passe à 3 à cette
mise au point et la prochaine augmentation aura lieu à 14.

R02 § VI.6.2, p. 34 : chaque VC « avancera de trois tours la prochaine
augmentation de la capacité minière ». Aucun exemple ne franchit un
multiple de 7. Mise en œuvre : [T09z-e](explorateur-decouvertes.md#t09z-e--effet-capacité-minière).

## NBL-D38 — Compteur minier d’un monde offert après MEVA (acceptée le 12 décembre 2026)

> **Amendée dans `complet/1` par NBL-D390.**

Lors du cadeau d’un monde, le nouveau propriétaire reçoit le compteur
de possession diminué des multiples de 7 qui ont déjà servi à augmenter
la capacité minière. Maxtor possède un monde depuis 3 tours et l’a mis
en valeur avec 2 VC en CM : son compteur vaut 9. S’il le donne, le
nouveau propriétaire part de 9 − 7 = 2. Le nombre de MEVA (E) ne change pas.

R02 § VI.6.2, p. 34 : « seule la différence de compteur n’ayant pas
encore servi à augmenter la capacité minière sera indiquée ». Mise en
œuvre prévue dans un lot ultérieur.

## NBL-D39 — Indicateur E au-delà de 8 (acceptée le 12 décembre 2026)

L’indicateur public des mises en valeur affiche la valeur brute du
compteur E, même au-delà de 8. Un monde à 5 MEVA et 5 premières
observations affiche E = 10/8. Les places restantes valent toujours
`max(0, 8 − E)` (D31).

R02 § VI.6.2, p. 33, montre l’indicateur sous la forme `E = 3/8` sans
traiter le dépassement que D31 permet par les observations.

## NBL-D40 — MEVA d’une flotte dans l’ordre de saisie (acceptée le 12 décembre 2026)

> **Remplacée par NBL-D451** dans `complet/1`, le 26 décembre 2026.

Quand une flotte n’a plus, au poids 12, assez de VC pour toutes ses
MEVA, elles s’exécutent dans l’ordre où le joueur les a saisies. Un
ordre qui demande plus que les VC restants est refusé sans perte, et
les ordres suivants sont encore examinés. FA a 3 VC, en transfère 2 au
poids 11 et demande `E 1 VC P` puis `E 2 VC P` : la première MEVA
passe (20 points), la seconde est refusée.

R02 § VI.6.2 et § VIII.1 ne traitent pas ce cas. L’ordre de saisie est
celui du lot gelé.

## NBL-D41 — MEVA minière sur un monde neutre (acceptée le 12 décembre 2026)

> **Amendée dans `complet/1` par NBL-D390.**

Une MEVA de capacité minière effectuée sur un monde neutre ne donne
aucune avance de compteur : l’avance est perdue. La MEVA compte
toujours dans E et rapporte ses points. E1 sacrifie 1 VC en CM sur le
monde neutre W de capacité 2 : il marque 20 points et E augmente de 1.
Si Maxtor prend W plus tard, son compteur démarre comme pour toute
prise (NBL-D09).

R02 § VI.6.2, p. 34, avance « la prochaine augmentation de la capacité
minière », qui suppose un propriétaire (§ III.1.6, p. 7 : un monde
neutre ne produit pas). Le texte ne traite pas le monde neutre.
Voir [T09z-e](explorateur-decouvertes.md#t09z-e--effet-capacité-minière).

## NBL-D42 — Prise d’un monde après une MEVA minière (acceptée le 12 décembre 2026)

> **Amendée dans `complet/1` par NBL-D390.**

Lors d’une prise, le compteur du nouveau propriétaire repart de 1
(NBL-D09) et l’avance acquise par les MEVA de capacité minière est
perdue. Miranda possède W depuis 3 tours et l’a mis en valeur avec
2 VC en CM : son compteur vaut 9. Si Maxtor prend W, son compteur vaut 1.

R02 § VI.6.2, p. 34, ne traite que le cadeau (NBL-D38). D42 applique à
la prise la règle de D09.
Voir [T09z-e](explorateur-decouvertes.md#t09z-e--effet-capacité-minière).

## NBL-D43 — Plusieurs multiples de 7 franchis au même tour (acceptée le 12 décembre 2026)

Quand le compteur de possession, avancé par des MEVA CM, franchit
plusieurs multiples de 7 au même tour, la capacité minière gagne un
point par multiple franchi, jusqu’à 10. Un monde possédé depuis 5
tours, de capacité 2, reçoit 4 VC CM : son compteur passe de 5 à 17
après la MEVA, puis 18 à la mise au point. Les multiples 7 et 14 sont
franchis et la capacité passe à 4 ; la prochaine augmentation aura
lieu à 21.

R02 § III.1.6, p. 7, donne +1 tous les 7 tours de possession et
§ VI.6.2, p. 34, fait avancer ce compteur de trois tours par VC.
Prolonge D37.

## NBL-D44 — MEVA CM sur un monde pris au même tour (acceptée le 12 décembre 2026)

> **Amendée dans `complet/1` par NBL-D390.**

Quand un monde est pris par émigration au poids 5 et reçoit un effet CM
au poids 12 du même tour, l’avance profite au preneur. Son compteur vaut
1 (D09) plus 3 par effet, sans extraction ce tour. Sur un monde de
capacité nulle, le compteur est l’avance seule, comme dans l’exemple
M_55 de R02. Les paliers franchis
s’appliquent dès cette mise au point (D37, D43). W, neutre et de
capacité 2, est pris par B ; A y sacrifie 2 VC CM : le compteur de B
vaut 1 + 6 = 7 et la capacité passe à 3. L’avance d’un ancien
propriétaire n’est jamais transmise au preneur (D42).

R02 § VIII.1, p. 47, place la prise par émigration (poids 5) avant la
MEVA (poids 12) : le monde a déjà un propriétaire quand il est mis en
valeur. Recommandation retenue selon la consigne du propriétaire du
projet du 12 décembre 2026.

## NBL-D45 — Mondes du Missionnaire comptés à la mise au point (acceptée le 12 décembre 2026)

Les 5 points par tour et par monde possédé du Missionnaire se comptent
sur les propriétaires de l’état final du tour, après la capture, le
pillage et les cadeaux. Un monde pris au cours du tour rapporte dès ce
tour, un monde perdu au cours du tour ne rapporte rien. Miria possède
M0 et M1 et prend le monde neutre N par émigration : elle marque 15
points ce tour, puis 15 au tour suivant si rien ne change.

R02 § VI.4, p. 29, dit « 5 points par tour par monde possédé » sans
fixer l’instant du décompte. § VIII.1, p. 47, place la capture avant la
mise au point. Les scores déjà raccordés de l’Empereur et du Pirate se
lisent sur le même état final, et D09 compte déjà le tour de capture
comme premier tour de possession. Recommandation retenue selon la
consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m1--profil-missionnaire-possession1).

## NBL-D46 — L’émigration raccordée n’emmène que des non-convertis (acceptée le 12 décembre 2026)

L’ordre d’émigration du moteur (`emigrer_non_convertis`) correspond à
« M_m E x N M_n » de R02 § IV.2 (voir [l’émigration](emigration-trou-noir.md)) :
il n’emmène que des non-convertis. Tant que « E x C » et « E x P » ne sont
pas raccordés (lot M4), émigrer plus de populations que le monde n’a de
non-convertis est hors tranche : refus au dépôt
(`emigration_de_convertis_hors_tranche`, sur la somme des départs du
monde) et garde à la résolution. Les arrivées sont des non-convertis.
M_15, possédé par Maxtor, a 86 populations dont 12 converties à la Foi de
Miria : Maxtor peut émigrer jusqu’à 74 populations ; un ordre de 75, ou
deux ordres de 40, sont refusés. S’il émigre ses 74 non-convertis, les 12
convertis restent seuls et le monde passe à Miria à l’étape de capture.

Cette décision ne tranche pas la répartition de « E x P », que R02 laisse
au programme (« Le programme se fera un plaisir de choisir à votre
place »). Elle sera fixée avec le lot M4 ; l’analogue attesté le plus
proche est le chargement et le déchargement « C x P » / « D x P » de
§ V.3, qui conservent le rapport entre convertis et non-convertis
présents. Pour M_15, « E 43 P » donnerait alors environ 37 non-convertis
et 6 convertis. Recommandation retenue selon la consigne du propriétaire
du projet du 12 décembre 2026.

Mise à jour du 13 décembre 2026 : D46 reste la règle de
`missionnaire-convertis/1` et `missionnaire-conversion/1`. Dans
`missionnaire-emigration/1` (lot M4), « E x C » et « E x P » sont raccordés ;
« E x N » n’y emmène toujours que des non-convertis, mais un ordre qui en
demande trop n’est plus « hors tranche » : il est refusé au dépôt et gardé à la
résolution sous le code `emigration_non_convertis_insuffisants`, avec le même
pire cas de surpopulation. La répartition de « E x P » est fixée par
[NBL-D53](#nbl-d53--répartition-de--e-x-p--au-prorata-acceptée-le-13-décembre-2026)
(exactement 37 et 6 pour M_15), l’arrivée de convertis par
[NBL-D54](#nbl-d54--les-convertis-émigrés-restent-à-leur-foi-acceptée-le-13-décembre-2026).
Voir [le Missionnaire](missionnaire.md#m2--profil-missionnaire-convertis1).

## NBL-D47 — 1 point pour 10 convertis, au total de la galaxie (acceptée le 12 décembre 2026)

> **Amendée par NBL-D455** dans `complet/1`, le 26 décembre 2026.

Le motif « 1 point par tour pour 10 convertis possédés » porte sur le total
des convertis de la Foi du Missionnaire dans toute la galaxie, quel que
soit le propriétaire des mondes, arrondi à l’inférieur une seule fois.
Il se lit sur l’état final du tour, comme D45. Jason a 7 convertis sur son
monde M_1, 8 sur M_2 possédé par un Empereur et 5 sur M_3 possédé par un
autre Missionnaire : 20 convertis donnent 2 points, alors qu’un arrondi
par monde donnerait 0 + 0 + 0 = 0. Les 20 points supplémentaires d’un monde
entièrement converti restent réservés aux mondes qu’il possède, et se
comptent eux aussi à chaque tour, comme le résume la
[référence approuvée](reference-jeu-2002.md) (« Par tour, +5 par monde
possédé, +20 supplémentaires si entièrement converti ») : M0 entièrement
converti pendant 10 tours rapporte 200 points, et non une prime unique de 20.

R02 § VI.4, p. 29, compte « 10 convertis possédés » sans préciser le
monde ; les convertis d’un autre monde restent à la Foi du Missionnaire
(§ III.1.5 p. 8, notation `/12C:"Miria"` sur un monde de Maxtor).
Recommandation retenue selon la consigne du propriétaire du projet du
12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m2--profil-missionnaire-convertis1).

## NBL-D48 — La capture par conversion prime sur la capture ordinaire (acceptée le 12 décembre 2026)

À l’étape « Capture » (R02 § VIII.1, p. 47), un monde entièrement converti
après l’étape « Conversion » appartient au Missionnaire de cette Foi, avec ses
protections, quelles que soient les flottes en guerre présentes. La capture
ordinaire (§ VII.4) ne le prend ni ne le neutralise, qu’il vienne d’être
converti ou qu’il le soit déjà. Les enveloppes vides de ce monde suivent la
règle ordinaire, le monde étant compté au Missionnaire, dont les protections
deviennent des vaisseaux en guerre : leur attribution et leur posture suivent
NBL-D15 même dans un profil qui ne la reprend pas ailleurs (un seul camp en
guerre prend l’enveloppe, qui passe en guerre ; plusieurs camps la laissent
neutre). Un monde partiellement converti reste soumis à la capture ordinaire
et garde ses convertis.

E0, monde non protégé de l’Empereur E, compte 10 habitants. Miria y a
40 VC en guerre (10 conversions) et l’Empereur P 3 VC en guerre. La capture
ordinaire seule rendrait E0 neutre (deux camps en guerre) ; avec D48, E0 passe
à Miria. M0, monde de Miria entièrement converti, accueille seul P en
guerre : la capture ordinaire le donnerait à P ; avec D48, il reste à Miria.
Si M0 n’avait que 5 convertis sur 10, ils vaudraient 1,25 : 6 ou 7 convertis
après l’arrondi, M0 resterait partiellement converti et P le prendrait avec
eux (avec 9 convertis, 2,25 suffisent à convertir tout M0, qui reste à Miria).
Si E0 a 1 VP et 9 convertis de Miria, et qu’E vide sa flotte FE de 2 VC dans
les VP d’E0, E0 passe à Miria avec 3 VP et l’enveloppe FE, désormais en
guerre (`capture_flotte_vide`), au lieu d’un refus
`enveloppe_tierce_sur_monde_protege_hors_tranche` ; il en va de même d’une
enveloppe d’E restée du tour précédent.

R02 § VII.4, pp. 44–45, dit qu’un monde entièrement converti est
« automatiquement capturé » et qu’il « ne peut plus être capturé à moins de
déconvertir une partie de la population ou de robotiser le monde » ; § VI.4.2,
p. 30, le capture « avec ses protections » et § VII.3.4, p. 43, le fait même
chez un allié. Aucun passage ne règle l’ordre entre les deux captures au sein
de l’étape ; la lecture retenue est la seule qui respecte ces trois phrases.
§ VII.4 capture le monde « ainsi que toutes les flottes vides » ; D15 fixe
déjà le sort et la posture de ces enveloppes.
Recommandation retenue selon la consigne du propriétaire du projet du
12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m3--profil-missionnaire-conversion1).

## NBL-D49 — Ce que les convertis et la perte d’un monde font voir (acceptée le 12 décembre 2026)

Dans le rapport d’un tour, un Missionnaire voit, comme s’il y avait une
flotte, l’état final des mondes où se trouvent ses convertis en fin de tour et
de ceux où il en a perdu ce tour (Foi perdante d’un conflit, mortalité de
surpopulation, déconversion par PC depuis NBL-D57) : description du monde, convertis publiés, flottes en orbite et
captures. Cette vue ne crée aucune rencontre ni droit de messagerie. L’ancien
propriétaire d’un monde pris par conversion le voit aussi à la fin du tour,
même sans flotte sur place. Les autres règles de visibilité ne changent pas,
y compris pour une perte par capture ordinaire.

Maxtor possède M_15, où Miria a 12 convertis sans y avoir de flotte : Miria
reçoit la description de M_15 et ses flottes en orbite. Jason perd ses
40 convertis de N dans un conflit de Foi gagné par Miria : il reçoit l’état
final de N. Si M_15 devient entièrement converti, Maxtor voit M_15 passé à
Miria et la capture figure dans son rapport. Sans D49, Miria marquerait des
points pour des convertis qu’elle ne voit pas (motif `convertis` de D47) et
Maxtor perdrait un monde sans en être informé.

R02 § VI.4.3, p. 31, dit que les convertis « se font un plaisir d’informer le
missionnaire de tout ce qui s’y passe ». § IV.4, pp. 18–19, ne traite que des
statistiques d’espionnage, qui restent hors tranche. § VIII, p. 46, décrit le
compte rendu comme « la description de tous les mondes et flottes que vous
possédez ou que vous avez croisé ce tour-ci ». L’étendue exacte de
l’information est une convention du projet. Recommandation retenue selon la
consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m3--profil-missionnaire-conversion1).

## NBL-D50 — Mine prise par conversion et blocage repris à la capture (acceptée le 12 décembre 2026)

Dans `missionnaire-conversion/1`, bâti sur `mines-conventions/1`, une mine
prise par conversion suit D09 comme une mine prise par les forces : le
compteur du Missionnaire vaut 1, la capacité acquise et le stock restent au
monde, sans croissance, extraction ni palier au tour de la prise. Une mine
neutre entièrement convertie ouvre de même un compteur à 1. Un monde
entièrement converti n’est jamais neutralisé par la capture ordinaire
(D48), même s’il est minier et disputé. Le blocage industriel (IV.7) reste
relevé au poids 1 et fixe le budget des UP du tour ; à l’étape « Capture »,
un monde qui change de propriétaire, par conversion ou par capture
ordinaire, reprend son relevé face au nouveau propriétaire et à l’orbite de
cette étape, pour la seule activité de la mise au point. Une mine est
reprise de même (NBL-D51, révisée le 13 décembre 2026). Le tour suivant relève
de nouveau le blocage au poids 1.

E0, monde d’E sans protection, a 10 habitants, 10 industries et 20 MP.
Miria y a 40 VC en guerre : au poids 1, les 10 UP d’E sont bloquées. Les
10 conversions font passer E0 à Miria, dont les VC défendent désormais le
monde : 10 industries actives à la mise au point, au lieu d’un refus
`blocage_industriel_variable_hors_tranche` dans la base. Si P y a aussi
45 VC en guerre, E0 passe quand même à Miria (D48) et 45 − 40 = 5 industries
sont bloquées : 5 actives. Si E0 est une mine de capacité 2 au compteur 6,
Miria la prend au compteur 1 avec ses 20 MP, sans extraction ; au tour
suivant, compteur 2 et 22 MP.

R02 § VIII.1, pp. 46–47, place la production aux poids 6 et 7, la capture
après le poids 15 et l’activité à la mise au point ; § IV.7, pp. 21–22, ne
compte que les VC adverses en guerre ; § VI.4.2, p. 30, capture le monde
converti « avec ses protections ». Le point de départ du compteur (D09) et
la reprise du relevé sont des conventions du projet ; `blocage-industriel/1`
et ses successeurs refusaient tout changement du relevé : depuis
[NBL-D55](#nbl-d55--blocage-dune-mine-et-relevé-repris-à-la-capture-dans-les-profils-ordinaires-acceptée-le-13-décembre-2026),
ils reprennent aussi le relevé à l’étape de capture. Recommandation
retenue selon la consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m3--profil-missionnaire-conversion1).

## NBL-D51 — Blocage d’une mine dans `missionnaire-conversion/1` (acceptée le 12 décembre 2026)

Dans `missionnaire-conversion/1`, des VC en guerre d’un autre joueur sur une
mine industrielle possédée bloquent sa production comme sur un monde
ordinaire (IV.7, NBL-D07) : relevé au poids 1, budget des UP du tour réduit
d’autant, au lieu du refus `blocage_industriel_minier_hors_tranche`. À la mise
au point, la croissance et l’extraction suivent D08, D09 et D13 sans tenir
compte du blocage, qui n’arrête que les industries ; les industries actives
sont l’activité retenue par D13, moins les UP que le relevé bloque, comme pour
`min(industries, population, MP)` sur un monde ordinaire. Cette activité est
publiée au propriétaire, compte dans le motif « industries actives » de
l’Empereur et, comme toute activité D13, limite le budget du tour suivant
avec le relevé de ce tour. À l’étape de capture, une mine qui change de
propriétaire reprend son relevé comme un monde ordinaire (D50). L’aperçu
ignore les postures adverses, comme ailleurs. Les autres profils,
`mines-conventions/1` compris, refusaient ce cas ; NBL-D55 y étend ce relevé.

E0, mine d’E de capacité 2, a 10 habitants dont 9 convertis de Miria,
4 industries et 20 MP ; E y garde 2 VC en guerre. Au tour 4, les 9 convertis
valent 2,25 : E0 passe à Miria au compteur 1. Au tour 5, sans ordre, les 2 VC
d’E bloquent 2 des 4 UP de Miria : sa recherche de 2 UP passe, celle de 3 UP
est refusée (`budget_de_production_insuffisant`). À la mise au point, E0 croît
à 11 habitants et extrait 2 MP (22 MP) ; D13 laisse 4 industries, dont 2
bloquées : 2 industries actives. Si E0, mine d’E avec 1 VP, 4 industries et
20 MP, accueille 8 VC de Miria en guerre, 8 − 1 = 7 UP dépassent la défense :
E compte 0 industrie active, comme sur un monde ordinaire ; la première
lecture de D51, qui ignorait le blocage à la mise au point, lui en donnait 4,
soit 4 points d’Empereur pour des industries qui ne produisent pas.

R02 § IV.7, pp. 21–22, compte les VC adverses en guerre contre les industries
d’un monde possédé sans distinguer les mines et dit qu’une industrie bloquée
« ne peut pas produire » ; p. 18, les industries actives sont celles qui
« peuvent effectivement produire » ; § VIII.1, pp. 46–47, place la production
aux poids 6 et 7, l’extraction puis le calcul des industries actives à la mise
au point. Le blocage retiré après l’activité D13 reprend le calcul du monde
ordinaire. Conséquence de D13 : une mise en paix de l’assiégeant au poids 1
suivant lève le relevé de ce tour, mais pas la limite de l’activité publiée
au tour précédent, alors qu’un monde ordinaire retrouve tout son budget.
Révision acceptée le 13 décembre 2026. Recommandation retenue selon la
consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m3--profil-missionnaire-conversion1).

## NBL-D52 — Un monde de Foi suit les règles complètes de capture (acceptée le 13 décembre 2026)

Dans `missionnaire-conversion/1`, à l’étape « Capture », un monde où des
convertis sont présents après l’étape « Conversion », ou où un conflit de Foi
a eu lieu ce tour, suit les règles complètes déjà retenues ailleurs, au lieu
des refus de la base : ses enveloppes vides suivent NBL-D15 (un seul camp en
guerre les prend, en guerre ; plusieurs camps les laissent neutres), et une
mine disputée par plusieurs camps en guerre y est neutralisée comme dans
`neutralisation-mines/1` (stock et capacité acquise conservés, compteur
perdu, ni croissance ni extraction au tour). Les convertis restent au monde,
qui peut ensuite passer à leur Foi (D48, D50). Un monde sans converti ni
conflit garde les gardes de la base.

E0, mine d’E de capacité 2 avec 20 MP, a 10 habitants dont 9 convertis de
Miria ; E y a 12 VC en guerre, Jason 30 VC en guerre. Au tour 4, Miria
(potentiel 12) l’emporte sur Jason (8) et prend la mine au compteur 1. Au
tour 5, sans ordre, Jason l’emporte : ses 8 convertis rendent E0 partiellement
converti, et E et Jason en guerre le disputent à Miria. La base refusait
(`neutralisation_miniere_hors_tranche`) ; avec D52, E0 devient neutre avec
10 habitants, 20 MP et sa capacité 2. Au tour 6, Jason, seul en lice, convertit
tout E0 et le prend au compteur 1. De même, si E0 a 1 VP et l’enveloppe FE
d’E en paix, avec 9 convertis de Miria et 20 VC de Jason en guerre, FE devient
neutre au tour 4 quand Miria prend E0 (deux camps : ses VP et Jason) ; au
tour 5, Jason gagne le conflit, E0 reste à Miria et FE reste neutre, au lieu
du refus `enveloppe_plusieurs_camps_hors_tranche`.

R02 § VI.4.2, pp. 30–31, fait de la conversion et du conflit de Foi des étapes
automatiques ; § VII.4, p. 44, rend neutre un monde non protégé disputé
« ainsi que toutes les flottes vides » ; § III.1.6, p. 8, et § III.1.5, p. 7,
fondent la neutralisation des mines retenue par `neutralisation-mines/1`. Un
tour sans ordre ne doit pas sortir de la tranche du seul fait de ces étapes.
Appliquer D15 et la neutralisation à tout le profil aurait changé des cas
sans Missionnaire, que la recette garde égaux à la base ; les limiter aux
mondes pris par conversion au tour précédent demanderait une mémoire que
l’instantané n’a pas, et laisserait un monde partiellement converti amorcé
sous les refus. Le critère retenu se lit sur l’état du tour. Limite
connue : si la surpopulation d’ouverture tue les derniers convertis d’un
monde dont l’enveloppe a été neutralisée sous cette règle, ce monde reprend
les gardes de la base (voir le Missionnaire, limites M3). Recommandation
retenue selon la consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m3--profil-missionnaire-conversion1).

## NBL-D53 — Répartition de « E x P » au prorata (acceptée le 13 décembre 2026)

> **Remplacée par NBL-D445** dans `complet/1`, le 26 décembre 2026.

Dans `missionnaire-emigration/1`, l’ordre « M_m E x P M_n » emmène des
non-convertis et des convertis dans le rapport où ils sont présents au poids 5,
comme « C x P » et « D x P » de § V.3, sans tirage. Le calcul se fait monde de
départ par monde de départ, après l’ouverture (surpopulation comprise) : les
ordres « E x N » et « E x C » du même monde sont d’abord retirés de leur
catégorie ; il reste N’ non-convertis et C’ convertis. Les ordres « E x P » de ce
monde sont pris dans l’ordre de leurs identifiants, et la part convertie de leur
cumul est `P × C’ / (N’ + C’)` arrondie au plus proche, la demi-unité allant aux
non-convertis ; chaque ordre reçoit l’écart de ce cumul avec celui de l’ordre
précédent. Le total ne dépend que de la somme des ordres, jamais de l’ordre de
saisie, et aucune catégorie ne peut être dépassée. Convention du projet : entre
plusieurs « E x P » d’un même monde, ce cumul par identifiant d’ordre décide seul
quel ordre emporte un converti arrondi, et donc vers quelle destination il part ;
l’aperçu et la résolution appliquent la même fonction (`emigration_parts`).

M_15, monde de Maxtor, a 86 habitants dont 12 convertis de Miria : « E 43 P »
emmène 43 × 12 / 86 = 6 convertis et 37 non-convertis ; vers un monde neutre,
Maxtor (37) l’emporte sur la Foi de Miria (6, NBL-D54). Un monde de 4 habitants
dont 2 convertis : « E 1 P » emmène 1 non-converti (0,5 → 0), « E 3 P » 2
non-convertis et 1 converti (1,5 → 1) ; deux ordres « a » et « b » d’une
population chacun donnent un cumul de 0 puis de 1 converti, porté par « b ».
E0, 10 habitants dont 4 convertis, avec « E 2 C » et « E 4 P » : il reste 6 N et
2 C, et « E 4 P » emmène 3 N et 1 C.

R02 § IV.2, p. 15, laisse le choix au programme ; § V.3, p. 24, conserve le
rapport pour les ordres « P » de chargement et de déchargement. Un arrondi
déterministe, plutôt qu’un tirage, garde l’aperçu exact, ne crée aucune clé de
tirage nouvelle et laisse le rejeu indépendant de l’ordre de saisie ; la
demi-unité aux non-convertis évite qu’un « E x P » serve davantage une Foi
étrangère que le strict rapport. Le refus au dépôt de « E x N » et « E x C »
au-delà de leur catégorie, dans le pire cas de surpopulation (tous les
excédentaires tirés dans cette catégorie, puis morts), suffit : la part de
« E x P » ne dépasse jamais ce qui reste, puisque le budget du poids 3 borne
déjà toutes les émigrations par la population. Recommandation retenue selon la
consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m4--profil-missionnaire-emigration1).

## NBL-D54 — Les convertis émigrés restent à leur Foi (acceptée le 13 décembre 2026)

Dans `missionnaire-emigration/1`, seul le propriétaire du monde de départ
donne l’ordre « E x C » ou « E x P », mais les convertis émigrés restent à la
Foi du monde de départ. Au poids 5, ils comptent pour cette Foi et non pour le
donneur d’ordre : sur un monde neutre, la Foi capture avec la même règle de
majorité et d’égalité que les autres émigrants (§ IV.2, § VII.4). À l’arrivée,
ils rejoignent les convertis de leur Foi. S’ils arrivent sur un monde qui porte
une autre Foi, ou si deux Foi arrivent au même tour, les Foi présentes restent
côte à côte jusqu’à l’étape « Conversion » du même tour, où elles entrent dans
le conflit A3 déjà raccordé (`resolve_faith`) avec leurs convertis présents et
leurs VC en guerre ; les convertis des Foi perdantes redeviennent des
non-convertis (`convertis_perdus`). La visibilité reste celle de D49 : le
donneur d’ordre voit le monde d’arrivée comme pour toute émigration, et rien
de plus ; la Foi le voit par ses convertis, présents ou perdus.

Au dépôt, le donneur ne compte une cible neutre ou inconnue comme capture
potentielle que si ses propres émigrants (ses non-convertis, plus les convertis
de sa propre Foi s’il est Missionnaire) l’emportent strictement sur la part de
chaque autre Foi de son lot, calculée avec D53 sur les non-convertis et
convertis connus, dans tous les cas de surpopulation d’ouverture. En cas
d’égalité ou de Foi gagnante, la cible n’est pas une capture potentielle : un
transfert de VC vers les VI ou les VP de ce monde est refusé dès le dépôt
(`protection_de_monde_neutre_hors_tranche`, le code que lève la résolution sur un
monde encore neutre au poids 11), comme les transferts depuis ce monde et les
chargements de MP qui en dépendent. Les émigrants des autres joueurs restent,
comme dans la base, une condition vérifiée au poids 5. E0, monde de Maxtor, a
10 habitants dont 4 convertis de Miria et sa flotte FE est en orbite de N :
avec « E 4 P » (2 N et 2 C) ou « E 2 N » et « E 2 C », N reste neutre et
« FE transférer 1 VC vers VI » est refusé au dépôt ; avec « E 3 C » seul, N
passe à Miria et le même transfert, qui lui donnerait des protections, est
refusé ; avec « E 3 N » et « E 2 C », Maxtor l’emporte et le transfert est
recevable.

Maxtor émigre de E0 vers N, neutre et vide : avec « E 2 N » et « E 3 C » de
convertis de Miria, Miria prend N (3 contre 2) ; avec 3 et 3, N reste neutre ;
si K, propriétaire de K0, émigre 3 non-convertis de K0 vers N au même tour que
« E 3 C », il y a égalité entre K et la Foi de Miria, pas avec Maxtor. P0, monde de P, a
10 habitants dont 5 convertis de Jason ; Maxtor y émigre 3 convertis de Miria :
P0 a 13 habitants et reste à P. À l’étape « Conversion », Jason a 5 + 1,25 et
Miria 3 + 0,75 convertis potentiels ; avec 6 contre 3, Jason garde ses convertis
avec 5 chances sur 6 et les 3 convertis de Miria redeviennent des
non-convertis, sinon Miria garde 3 convertis et Jason perd ses 5. Si Maxtor
émigre 3 convertis de Miria et K, Missionnaire, 2 convertis de Jason vers N
neutre, Miria prend N au poids 5 (3 contre 2) et le conflit A3 de l’étape
« Conversion » décide des convertis qui y restent ; ses chances dépendent des
arrondis de conversion de chaque Foi (avec deux arrondis vers le bas, 3 contre 2,
Miria l’emporte 7 fois sur 10).

R02 § IV.2, p. 15 : « c’est le propriétaire des convertis émigrés qui capture
le monde s’il est neutre (i.e. pour résoudre l’émigration, on considère que
c’est le propriétaire des convertis qui a émigré) ». § VI.4.2, pp. 30–31, fait
du conflit de Foi la conséquence de « convertis de plusieurs missionnaires […]
sur un même monde », chaque Missionnaire convertissant « comme s’il était seul »
avant le tirage ; § VIII.1, p. 46, limite la « résolution des conflits issus de
l’émigration » au poids 5 à la détermination du propriétaire. Résoudre le
conflit dès le poids 5 aurait demandé un second tirage A3 au même tour et
privé les nouveaux venus de leur conversion. § IV.2 p. 14 fait rapporter les
émigrants « au joueur qui les a envoyés » : la base l’applique au donneur
d’ordre, et D49 informe la Foi. Recommandation retenue selon la consigne du
propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m4--profil-missionnaire-emigration1).

## NBL-D55 — Blocage d’une mine et relevé repris à la capture dans les profils ordinaires (acceptée le 13 décembre 2026)

Périmètre : tout profil pour lequel `blockade_supported` est vrai, c’est-à-dire
`blocage-industriel/1` et chaque profil qui en reprend le blocage industriel
(IV.7). `mine_blockade_supported` et `blockade_retake_supported` valent ce
prédicat. Deux règles du lot M3 s’y appliquent désormais hors du profil
Missionnaire :

1. Des VC en guerre d’un autre joueur sur une mine industrielle possédée
   bloquent sa production comme sur un monde ordinaire (NBL-D07, NBL-D51) :
   relevé au poids 1 et budget des UP du tour réduit d’autant, au lieu du
   refus `blocage_industriel_minier_hors_tranche`. Croissance et extraction
   ignorent le blocage. Les industries actives de la mise au point sont
   l’activité du profil moins les UP que le relevé bloque : l’activité D13
   là où D13 s’applique, sinon `min(industries, population, MP)` après
   l’extraction. Sans D13, cette activité ne limite pas le budget du tour
   suivant, que le relevé du poids 1 fixe de nouveau ; l’instantané suivant
   n’admet sous le maximum que cette valeur, le maximum moins le blocage de
   son orbite.
2. Aux étapes de capture et de piratage automatique, un monde qui change de
   propriétaire (capture ordinaire ou neutralisation) ou dont une flotte
   change (enveloppe vide, flotte prise par le Pirate) reprend son relevé face
   au propriétaire et à l’orbite de cette étape, pour la seule activité de la
   mise au point (NBL-D50), au lieu du refus
   `blocage_industriel_variable_hors_tranche`. Le budget du tour reste celui
   du poids 1.

Tout autre changement du relevé en cours de tour (arrivée, départ, tir,
construction, sondage ou émigration) reste refusé. Un tour qui se résolvait
déjà donne exactement le même résultat. Seuls des tours autrefois refusés,
sans résultat officiel, sont désormais résolus.

A0, mine d’A de capacité 1 au compteur 1, a 30 industries, 100 habitants,
25 MP, 3 VI et 1 VP ; A y a 2 VC en paix et B 10 VC en guerre. Les 10 VC
dépassent d’une unité la défense de 9 (3 VI × 2, 1 VP, 2 VC selon D07) :
A dispose de 24 UP et 25 UP sont refusées (`budget_de_production_insuffisant`),
comme sur le monde ordinaire de R02 p. 22. Sans ordre, A0 passe au compteur 2
et extrait 1 MP (26 MP) : min(30, 26, 100) − 1 = 25 industries actives, au
lieu d’un tour refusé. Sans les 2 VC d’A, 3 UP sont bloquées : 23 industries
actives. Au tour suivant, dans `blocage-industriel/1`, le budget vaut
min(30, 100, 26) − 1 = 25 UP. E0, monde d’E sans protection, a 10 habitants,
10 industries et 20 MP ; P y a 8 VC en guerre. Au poids 1, 8 des 10 UP d’E
sont bloquées : E ne peut engager que 2 UP. À l’étape de capture, P prend
E0 et ses VC le défendent : 10 industries actives, au lieu du refus
`blocage_industriel_variable_hors_tranche`. Si E0 est une mine de capacité 2
avec 4 industries, P la prend au compteur 1 (D09) avec ses 20 MP : 4 industries
actives. Si E0 a 1 VP et qu’E y garde 6 VC en paix face à 12 VC en guerre du
Pirate P, 5 des 10 UP d’E sont bloquées au poids 1 ; le VP empêche la capture,
mais le piratage prend les 6 VC d’E (12 ≥ 3 × 1) : face à 18 VC, E0 compte
0 industrie active, au lieu du refus.

R02 § IV.7, pp. 21–22, compte les VC adverses en guerre contre les industries
de tout monde possédé, sans distinguer les mines. Il précise qu’une industrie
bloquée « ne peut pas produire ». § VIII.1, pp. 46–47, place la production aux
poids 6 et 7, la capture après le poids 15, les piratages après la capture et
les pillages du poids 16 (p. 47), l’extraction puis l’activité à la mise au
point. § VI.2.2, p. 28, rend le piratage automatique : « il n’y a aucun ordre à
donner ». Le fuzz de
[la parité dépôt-résolution](parite-depot-resolution.md) montre que ces deux
refus formaient 53 % des refus sans ordre des neuf profils du blocage mesurés
(1 918 sur 3 615), et 100 % de ceux de `rapport-chargements-mp/1`. Avec un
Pirate, le piratage seul laissait encore 45 à 62 refus sans ordre
`blocage_industriel_variable_hors_tranche` pour 1 000 galaxies dans
`piratage-automatique/1`, `neutralisation-mines/1`,
`rapport-chargements-mp/1` et `tresors-statiques/3` ; la reprise au piratage
les retire tous.

NBL-D55 retire ces deux refus ; elle ne garantit pas qu’un tour sans ordre ne
puisse plus échouer du seul fait d’un siège. Dans les profils sans D13
(`blocage-industriel/1`, `pilote-ordinaire/3` à `/5`, `mines-conventions/1`,
`annulation-embuscade/1`, `embuscade-orbite/1`, `flottes-videes/1`,
`nommage-mondes/1`, `sondage-cargaison/2` et les profils `tirs-*`), le siège
d’une mine dont la population limite l’extraction mène à un refus sans ordre
au tour suivant. A0, mine d’A de capacité 1 au compteur 1, a 10 industries,
5 habitants (plafond 5), 3 MP et 1 VI ; B y a 10 VC en guerre. Avant NBL-D55,
le tour 4 est refusé (`blocage_industriel_minier_hors_tranche`). Depuis, il se
résout : le siège ramène l’activité à 0 et A0 extrait 1 MP (4 MP). Le tour 5,
sans ordre, est refusé (`industrie_et_main_d_oeuvre_miniere_hors_tranche`) :
sans D13, la main-d’œuvre minière ne départage plus les industries actives.
Aucun tour résolu ne change, mais le refus passe du tour du siège au tour
suivant. Le lot P4 (D13 dans les profils qui ne l’ont pas) le lève :
voir [NBL-D89](#nbl-d89--main-dœuvre-dune-mine-selon-d13-dans-les-profils-du-blocage-acceptée-le-13-décembre-2026),
qui remplace aussi la règle de l’instantané ci-dessus (toute activité jusqu’au
maximum est admise).

Limite reprise de NBL-D51 : là où D13 s’applique, l’activité publiée d’une
mine assiégée limite le budget du tour suivant. Si l’assiégeant passe en paix
au poids 1 suivant, le relevé de ce tour est levé, mais la mine reste limitée
par l’`active` publié au tour précédent, alors qu’un monde ordinaire retrouve
tout son budget. Cette limite vaut désormais pour `pilote-ordinaire/6` (v6),
`pilote-ordinaire/7` (v7), `rapport-chargements-mp/1` et tous les profils du
blocage dotés de D13, et non plus pour le seul `missionnaire-conversion/1`.

Politique de version, confirmée par le propriétaire du projet le 13 décembre 2026
(correction sur place des refus du moteur).
Le projet crée en principe une nouvelle version de profil pour toute
évolution de règle, afin qu’une partie garde les règles de son ouverture.
NBL-D55 modifie les profils sur place, sans nouvelle version : aucun tour
déjà résolu ne change, seuls des tours qui échouaient sans résultat officiel
se résolvent, et aucun format publié ne change. Le fuzz différentiel contre
`origin/main`, exécuté dans des processus séparés, l’a vérifié (aucun tour
résolu ni aucun autre refus ne change) ; le rejeu et la reprise entre
versions aussi : chaque résolution du moteur antérieur, encodée par le codec
des points de reprise, est décodée et recalculée à l’identique. Une nouvelle
version par profil aurait laissé les parties en cours sur ces refus sans rien
protéger. Le propriétaire du projet doit encore confirmer cette dérogation au
versionnement par partie. Recommandation retenue selon la consigne du
propriétaire du projet du 12 décembre 2026.
Voir [la parité dépôt-résolution](parite-depot-resolution.md#p1--nbl-d55-réalisé).

## NBL-D56 — Qui décharge des PC, où et combien (acceptée le 13 décembre 2026)

Dans `missionnaire-deconversion/1`, l’ordre structuré `decharger_pc`
(correspondance historique « F_f D (x) PC ») est donné par le propriétaire de
la flotte, quelle que soit sa classe, sur le monde ordinaire de son orbite,
quel qu’en soit le propriétaire : le sien, celui d’un autre joueur, un monde
neutre ou inhabité. Il prend x MP de la cargaison au poids 9, après les
déchargements de MP du poids 8 ; sans x, toute la cargaison restante. Les PC
sont consommés : ils ne s’ajoutent jamais au stock du monde. Une flotte reçoit
au plus un ordre de PC par tour, comme pour les MP (`ordres_mp_multiples_hors_tranche`).
Au dépôt, x ne doit pas dépasser la cargaison connue, diminuée des MP déchargées
au poids 8 (toute la cargaison connue pour un déchargement de MP sans quantité)
et, si la flotte sonde au poids 2, réduite au pire cas de D10 (VC restants plus
VT, le CAR valant au moins 1) : sinon refus `cargaison_pc_insuffisante`, le code
que lève la résolution. Sans x, rien ne peut dépasser : s’il ne reste rien,
l’ordre échoue (`aucun_pc_a_decharger`) sans faire échouer le tour.

FE, flotte de Maxtor de 3 VC et 2 VT, porte 5 MP en orbite d’E0 : « FE D 3 PC »
laisse 2 MP à bord et E0 garde ses 20 MP au sol ; « FE D 3 MP » puis
« FE D 3 PC » est refusé au dépôt (5 − 3 = 2) ; « FE D MP » puis « FE D PC »
est recevable et le second ordre échoue sans effet. Si FE n’a que 2 VC, 0 VT et
2 MP et sonde un voisin, « FE D 2 PC » est refusé (une seule MP survit au
sondage), « FE D 1 PC » et « FE D PC » sont recevables.

R02 § V.3, p. 24 : « F_f D (x) PC : la Flotte f Décharge x MP sous forme de PC.
Si x n’est pas spécifié, tous les MP transportés sont déchargés » et « Il est
possible de décharger des MP sur n’importe quel monde » ; les restrictions de
propriétaire ou de déclaration ne visent que les populations et les robots.
§ VI.4.3, p. 31 : « il est possible à une flotte transportant des MP de
décharger ceux-ci sous forme de Produits de Consommation » et « Les MP sont
ensuite perdus. Ils sont consommés par la population ». § VIII.1, p. 46, place
le poids 9 après le poids 8. Le refus au dépôt du pire cas reprend la parité de
`logistique-mp/1` et de D10. Recommandation retenue selon la consigne du
propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m5--profil-missionnaire-deconversion1).

## NBL-D57 — Un tirage par PC, monde par monde (acceptée le 13 décembre 2026)

À la « Résolution des déchargements de PC », les PC déchargés sur un même monde
sont mis en commun et numérotés dans l’ordre des identifiants de flotte, puis
dans la flotte. Chaque PC fait un tirage de borne 2, succès sur 0, clé
`(partie, tour, "9", "deconversion", monde, rang)`, et un succès déconvertit un
converti, qui devient non-converti. Dès qu’il ne reste plus de converti, les PC
suivants sont perdus sans tirage, le résultat étant certain ; sur un monde sans
converti, aucun tirage n’est fait. Si plusieurs Foi sont présentes (convertis
arrivés au poids 5, NBL-D54), le converti perdu est tiré uniformément parmi les
convertis restants (clé `deconversion_foi`, même rang, borne égale à leur
nombre, Foi dans l’ordre de leurs identifiants) ; une Foi seule restante n’entre
dans aucun conflit, et les autres entrent dans le conflit A3 de l’étape
« Conversion » avec ce qui leur reste. Un PC est efficace s’il a déconverti ;
les autres sont inutilisés. Les points de § VI.7 (+15 par PC efficace, +1 par
PC inutilisé) ne reviennent qu’au Marchand, que la base n’admet pas
(`classe_hors_tranche`) : ils restent hors tranche, et aucune autre classe ne
marque de point pour des PC. L’attribution des PC efficaces aux flottes par
rang (événement interne `pc_efficaces`) est prête pour ce décompte.

E0, monde de Maxtor, a 10 habitants dont 4 convertis de Miria. « FE D 3 PC »
avec les tirages succès, échec, succès déconvertit 2 convertis : il en reste 2,
qui valent 0,5 conversion à l’étape « Conversion ». « FE D PC » sur 5 MP, avec
quatre succès, retire les 4 convertis au rang 3 ; le cinquième PC n’est pas tiré.
Avec 3 convertis, FE (3 PC) et FP (2 PC) : rangs 0 à 2 pour FE, 3 et 4 pour FP ;
succès, échec, succès, succès retirent le dernier converti au rang 3, FE a 2 PC
efficaces, FP 1, et son second PC est perdu sans tirage, quels que soient les
identifiants des ordres. Sur P0, 5 convertis de Jason et 3 de Miria arrivés au
poids 5 : deux succès tirent sur 8 puis sur 7 convertis ; un tirage de 6 retire
un converti de Miria (J J J J J M M M), puis 0 un de Jason : il reste J 4 et M 2.

R02 § VI.4.3, p. 31 : « Les MP déchargés de cette façon ont chacun une chance sur
deux de déconvertir un converti ». Un tirage par PC suit la lettre (« chacun »),
garde le journal lisible et rejouable PC par PC, et donne directement les PC
efficaces de § VI.7 ; un tirage binomial unique demanderait une borne en 2ⁿ et
une convention pour répartir le résultat entre flottes. La mise en commun par
monde et la numérotation par flotte rendent le résultat indépendant de l’ordre de
saisie. § VIII.1, p. 46 : « On note juste les déchargements. Rien ne se passe »,
puis « On détermine quels sont les PC qui déconvertissent ou non ». Le tirage
uniforme entre Foi est une convention du projet : R02 ne prévoit pas plusieurs
Foi hors de l’étape « Conversion ». Recommandation retenue selon la consigne du
propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m5--profil-missionnaire-deconversion1).

## NBL-D58 — Monde déconverti et règles complètes de capture (acceptée le 13 décembre 2026)

Dans `missionnaire-deconversion/1`, la déconversion ne change jamais le
propriétaire au poids 9. Un monde entièrement converti qui perd des convertis
le reste seulement si l’étape « Conversion » le convertit de nouveau en entier ;
sinon D48 ne le protège plus et il suit la capture ordinaire avec les convertis
qui lui restent. Comme un ordre peut maintenant retirer tous les convertis d’un
monde, le critère de D52 (convertis présents ou conflit de Foi au tour) ne
suffit plus : dans ce profil, les règles complètes de capture valent pour tous
les mondes — enveloppes selon D15, neutralisation d’une mine disputée comme dans
`neutralisation-mines/1`, et enveloppes sur un monde neutre protégé comme dans
`enveloppes-protections-neutres/1`. Pour tout lot que M4 résout, le résultat est
identique ; seuls des refus de la base à l’étape de capture disparaissent.

M0, monde de Miria entièrement converti (10 convertis), accueille FE de Maxtor
en guerre avec 8 MP : sans PC, M0 reste à Miria (D48). « FE D PC » avec huit
succès laisse 2 convertis, qui valent 0,5 conversion arrondie vers le bas :
Maxtor prend M0 avec ses 2 convertis de Miria, qui perd 20 points de monde
converti et 5 de monde possédé ; si M0 a 1 VP, il reste à Miria. Avec un seul
succès, 9 convertis valent 2,25 et M0 redevient entièrement converti. N, neutre,
porte 3 convertis de Miria, une enveloppe de K et des VC en guerre de P et de
Maxtor : P décharge 3 PC, tous efficaces, et l’enveloppe devient neutre (D15) ;
au tour suivant, sans ordre et sans converti, M4 lèverait
`enveloppe_plusieurs_camps_hors_tranche`, M5 se résout. Un monde neutre protégé
dont les convertis disparaissent n’est plus pris par sa Foi et garde ses
enveloppes neutres au lieu du refus `enveloppe_protection_neutre_hors_tranche`.

R02 § VII.4, p. 44 : un monde entièrement converti « ne peut plus être capturé à
moins de déconvertir une partie de la population » ; § VII.4, p. 44, rend
neutre un monde disputé « ainsi que toutes les flottes vides ». D52 écartait
l’extension à tout le profil pour garder M3 égal à sa base ; ici, la recette
compare M5 à M4 et ne change que des refus. Limiter l’extension aux mondes
déconvertis au tour ne suffirait pas : le tour suivant, sans ordre, n’en garde
aucune trace. Recommandation retenue selon la consigne du propriétaire du projet
du 12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m5--profil-missionnaire-deconversion1).

## NBL-D59 — Ce que le Missionnaire paie pour ses tirs (acceptée le 13 décembre 2026)

Dans `missionnaire-penalites/1`, le Missionnaire peut donner les tirs de la
base : tir direct, tir conditionnel et tir sur protections. Il perd 1 point
par vaisseau qu’il détruit au poids 14 : VC et VT d’une flotte visée par un
tir isolé, direct ou conditionnel déclenché, et VI ou VP d’un monde visé par un
tir sur protections. Les MP perdues avec une cargaison ne sont ni un vaisseau,
ni une population, ni une industrie : elles ne coûtent rien. Un tir conditionnel
non déclenché ne détruit rien. Les vaisseaux que le Missionnaire perd ne lui
coûtent rien, et aucune autre classe ne gagne ni ne perd de point pour un tir.
La somme est publiée dans son seul rapport privé sous le motif
`destructions_en_combat` (« Destructions en combat »), uniquement quand elle
n’est pas nulle, pour qu’un tour sans tir du Missionnaire garde exactement le
score de M5. Une autre Foi n’est pas une exception. Le Jihad (M7) n’existe pas
dans ce profil : l’exception « sauf s’il a déclaré le Jihad à cet adversaire »
ne s’applique jamais ; `destruction_penalties` reçoit déjà la table des cibles
de Jihad (toujours vide ici) et le joueur visé de chaque destruction.

Miria (M, ATT 1) a FM, 4 VC, en orbite d’E0, avec FE, 6 VC de Maxtor (DEF 1),
et 2 VP sur E0. « FM * FE » : 4 × 50 / 100 = 2 touches, 2 VC détruits, motif −2 ;
le score de Miria passe de 40 à 43 (5 pour M0, −2) au lieu de 45. « FM * M »
détruit les 2 VP : −2. « FM ? FE » ne coûte rien si Maxtor ne tire pas ; si
« FE * FM » part, FM perd 3 VC sans pénalité et sa riposte coûte 2 points. Sur
FE de 2 VC, 4 VT et 4 MP, le même tir détruit 2 VC, 1 VT et 1 MP : −3.

R02 § VI.4, p. 29 : « Il perd un point par vaisseau, population ou par industrie
qu’il détruit en combat sauf s’il a déclaré le Jihad à cet adversaire » ;
§ VII.1.1, p. 36, appelle les VI et VP « vaisseaux de protection » ; § VII.1.2,
pp. 36–38, distingue les vaisseaux détruits de la cargaison. Publier le motif
même à zéro ajouterait une ligne à chaque rapport sans information, et casserait
l’égalité avec M5 que la recette vérifie. Recommandation retenue selon la
consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m6--profil-missionnaire-penalites1).

## NBL-D60 — Part du Missionnaire dans un tir concentré (acceptée le 13 décembre 2026)

> **Remplacée par NBL-D438** dans `complet/1`, le 26 décembre 2026.

Quand plusieurs tirs visent la même flotte, D11 calcule une seule perte commune
sans l’attribuer aux tireurs. Dans `missionnaire-penalites/1`, cette perte (VC
et VT) est répartie entre les flottes tireuses au prorata de leur puissance
exacte, VC × CAtt + VT × 30, la grandeur que D11 additionne : chacune reçoit la
partie entière de sa part, puis les unités restantes vont aux plus grands
restes, à égalité dans l’ordre des identifiants de flotte. La somme des parts
vaut toujours la perte. Chaque Missionnaire perd 1 point par vaisseau de ses
parts ; la répartition ne change ni la perte ni le score des autres classes.
Elle est déterministe, sans tirage, et ne dépend pas de l’ordre de saisie.

FM (Miria, 4 VC, puissance 200) et FP (un Empereur, 3 VC, 150) tirent sur
FE (9 VC) : 3,5 → 4 touches, 4 VC détruits. Parts exactes 2,29 et 1,71 : 2 et 1,
le reste va à FP (0,71 > 0,29) ; Miria perd 2 points. FM (4 VC) et FJ (Jason, Missionnaire,
2 VC) : 3 vaisseaux détruits, 2 pour Miria, 1 pour Jason. FM et FJ à 1 VC chacun :
1 vaisseau détruit, restes égaux, FJ passe avant FM : Jason perd 1 point, Miria 0.

R02 § VI.4, p. 29, compte ce que le Missionnaire « détruit » ; R02 ne prévoit pas
de tir concentré (D11 est une convention du projet) et D11 réserve la
répartition entre tireurs. Le prorata des puissances suit la formule de
§ VII.1.2 ; refuser un tir concentré avec un Missionnaire ne pourrait se faire
qu’à la résolution, car les tirs des autres joueurs ne sont pas connus au dépôt,
et compter toute la perte à chaque Missionnaire ferait payer plus que ce qui est
détruit. Recommandation retenue selon la consigne du propriétaire du projet du
12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m6--profil-missionnaire-penalites1).

## NBL-D61 — Martyrs et tir sélectif des VP hors tranche (acceptée le 13 décembre 2026)

Aucun profil ne raccorde un ordre qui tue une population en combat : ni tir sur
les populations (« F_f * P »), ni tir sur les industries (« F_f * I »), ni tir
des VP sur les convertis ou les non-convertis (« VP M_m * C », « VP M_m * N »),
ni bombe, ni attaque de robots. Le pillage (D16) fait disparaître un tiers de la
population, mais seulement dans la chaîne des pillages, de la piraterie, des
cadeaux et des trésors, qui n’a pas de convertis. Dans `missionnaire-penalites/1`
comme dans M5, toutes ces actions sont refusées au dépôt et à la résolution
(`ordre_hors_tranche`, ou l’ordre n’existe pas) ; un tir de la base ne détruit
que des vaisseaux, et la surpopulation d’ouverture n’est pas un meurtre. Aucun
converti ne peut donc être tué par un joueur : les 2 points par martyr, la
pénalité du Missionnaire pour une population ou une industrie détruite et le tir
sélectif des VP restent hors tranche, sans résultat partiel. Les raccorder
suppose d’abord le tir sur les populations (« Les VP seront détruits avant les
populations »), puis la répartition des morts entre convertis et non-convertis :
au prorata, comme la surpopulation (`opening_losses`) et le pillage de § VI.2.1,
pour un tir de flotte ; au choix du tireur pour les VP.

E0 porte 10 habitants dont 4 convertis de Miria. « FE * FM », « FP ? FE » et
« FM * M » y laissent 10 habitants et 4 convertis au poids 14. Avec 14 habitants
pour 10 places et 7 convertis, la surpopulation tue 4 convertis : événement
`mortalite_convertis`, aucun point de martyr. « F_f L BOMBE », « F_f T x R » et
« M_m P » sont refusés au dépôt et à la résolution.

R02 § VI.4, p. 29 : « 2 points par martyr. Un martyr est une population convertie
tuée par un autre joueur » ; § VI.4.2, p. 30, et § VII.1.1, p. 36 : les VP
« peuvent tirer sélectivement sur les convertis ou les non-convertis » ;
§ VIII.1, p. 47 : « Résolution des conflits issus des attaques de robots et des
tirs sur les populations ». Greffer les convertis sur la chaîne du pillage
reprendrait marchands, trous noirs, embuscades et trésors : ce n’est pas la plus
petite tranche. Recommandation retenue selon la consigne du propriétaire du
projet du 12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m6--profil-missionnaire-penalites1).

## NBL-D62 — L’ordre « J:j » et le délai de cinq tours (acceptée le 13 décembre 2026)

Dans `missionnaire-jihad/1`, le Missionnaire déclare le Jihad par l’ordre
structuré `declarer_jihad` (sujet : lui-même ; cible : le pseudonyme du joueur
visé), correspondance historique « J:j », au poids 1. La déclaration est
immédiatement active : elle vaut pour les tirs du poids 14 du même tour. Elle
remplace la précédente (un seul Jihad à la fois) et reste active, sans ordre,
jusqu’à la suivante ; aucun ordre ne lève un Jihad. Une nouvelle déclaration
n’est admise qu’à partir du tour T + 5, T étant le tour de la déclaration en
cours : le Jihad a alors été actif pendant cinq tours complets (T à T + 4).
Viser à nouveau la cible en cours est refusé, quel que soit le tour : l’ordre
serait sans effet. Un seul ordre « J:j » par Missionnaire et par tour.

La cible doit être un autre joueur que le Missionnaire a rencontré (rencontres
publiées dans son rapport du tour précédent) ; une autre Foi peut être visée.
R02 ne l’exige pas, mais le projet ne permet de nommer que les joueurs connus
(NBL-D02, [déclarations du poids 1](declarations-poids-un.md)) : un pseudonyme
inconnu, le sien ou un joueur jamais rencontré reçoivent le même refus,
`cible_de_jihad_non_autorisee`, sans divulgation. Les autres refus portent le
même code au dépôt et à la résolution, calculés par la même fonction sur le
registre d’ouverture : `jihad_reserve_au_missionnaire`,
`jihad_deja_declare_a_cette_cible`, `changement_de_jihad_trop_tot`,
`declarations_de_jihad_multiples` ; la résolution refuse une cible qui n’est
pas un autre joueur (`cible_de_jihad_invalide`) sans vérifier la rencontre, que
le dépôt garantit. Le Jihad en cours (cible, tour de déclaration) vit dans
l’instantané (`Snapshot.jihad`, `Resolution.jihad`), le point de reprise et le
dossier de rejeu.

Miria déclare « J:E » au tour 4 : actif dès le poids 1 du tour 4. « J:P » est
refusé aux tours 5 à 8 (`changement_de_jihad_trop_tot`) et admis au tour 9 ;
le registre devient alors (Miria, P, 9). « J:E » au tour 9 est refusé
(`jihad_deja_declare_a_cette_cible`).

R02 § VI.4.1, p. 29 : « L’ordre de déclaration de Jihad est le suivant : J:j » ;
« Le missionnaire peut changer son Jihad 5 tours après l’avoir déclaré. Il n’y a
pas de limite au nombre de Jihads pouvant être déclarés sachant que la
déclaration de Jihad envers un ennemi annule la précédente déclaration (un seul
Jihad à la fois) » ; § VIII.1, p. 46 : les déclarations « sont immédiatement
actives » ; annexe « Liste des ordres » : « J:j le Jihad est déclaré au joueur j
(réservé au missionnaire) ». Compter « 5 tours après » à partir du tour suivant
la déclaration (T + 6) ou permettre de renouveler la même cible n’apporterait
rien que le texte ne dise. Recommandation retenue selon la consigne du propriétaire du projet du
12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m7--profil-missionnaire-jihad1).

## NBL-D63 — Le +4 en ATT ne vaut que contre la cible du Jihad (acceptée le 13 décembre 2026)

Quand un Missionnaire en Jihad tire au poids 14 sur une unité de sa cible, son
niveau d’ATT est augmenté de 4, au-delà de son maximum de 10 : tir direct, tir
conditionnel déclenché, part d’un tir concentré (D11, et la répartition D60 lit
la même puissance) et tir sur protections. L’unité est celle de la cible quand
la flotte visée lui appartient, ou quand le monde dont on tire les VI et VP lui
appartient, propriétaires lus avant les tirs. Le CAtt des niveaux 13 et 14 suit
la règle du tableau, « augmenté d’un dixième » : arrondi de 50 × 1,1^(n − 1),
soit 157 et 173, comme les niveaux 1 à 12 (50 à 143). Les VT gardent leur CAtt
de 30. La cible n’a aucun bonus contre le Missionnaire. Les vaisseaux d’un
autre joueur et les protections d’un autre propriétaire, même sur un monde
corrompu, sont tirés sans bonus : le texte réserve le +4 au tir « contre son
ennemi », « lorsqu’il tire sur son Jihad », alors que la corruption n’étend
que les points (NBL-D64).

FM, 4 VC de Miria (ATT 1), tire sur FE, 6 VC d’E (DEF 1) : sans Jihad,
4 × 50 / 100 = 2 VC détruits ; en Jihad contre E, ATT 5 (CAtt 73),
4 × 73 / 100 = 2,92 → 3. À ATT 10 sur 20 VC : 4 × 118 = 4,72 → 5, en Jihad
4 × 173 = 6,92 → 7. Sur 6 VP d’E0 (monde d’E) : 2 sans Jihad, 3 en Jihad ; sur
6 VP de P0, monde de P qu’E a possédé 5 tours : 2. FM (ATT 5 en Jihad, 292) et
FP, 3 VC d’un Empereur (150), sur FE : 4,42 → 5 VC ; parts D60 3,30 et 1,70,
soit 3 et 2.

R02 § VI.4.1, p. 29 : « Lorsque le missionnaire déclare le Jihad, il dispose de
+4 en ATT contre son ennemi, quel que soit son niveau d’ATT. Ainsi un
missionnaire peut avoir une ATT de 10. Dans ce cas lorsqu’il tire sur son Jihad,
il a une ATT de 14 » ; § IV.3.2, p. 16 : tableau du CAtt et sa règle.

Le +4 peut vider une flotte de la cible que M6 laisserait en vie ; la base
refuse alors le tour à la résolution : `combat_flotte_detruite_hors_tranche`,
ou `fuite_flotte_detruite_hors_tranche` si la flotte visée fuit (R02 § VII.1.6).
Pour qu’un lot accepté ne lève jamais à la résolution, le profil M7 refuse au
dépôt, avec le code `tir_en_jihad_destruction_complete_hors_tranche`, le tir
direct ou conditionnel du Missionnaire sur une flotte de sa cible de Jihad
(registre d’ouverture, ou déclaration du même lot, qui le remplace au poids 1)
quand, au pire cas, ses pertes avec le +4 atteignent la taille publiée de cette
flotte (`TotalFleet`). Même formule que la résolution (puissance exacte, un seul
arrondi, D11 pour plusieurs flottes du Missionnaire sur la même cible) ; pire
cas pour la cible : son DEF publié au Missionnaire (renseignement ALI), sinon
DEF 1, le plus fort des coefficients VC et VT (70), cargaison pleine
(coefficient doublé) et pas de fuite (qui divise la défense par deux, donc
couvre la variante de fuite). Côté tireur : son ATT après la recherche ATT de son
lot, comptée comme acquise, et ses flottes publiées augmentées des
constructions et transferts de son lot vers elles, comptés comme des VC. La
garde ne lit que ce que le Missionnaire connaît déjà et ne révèle rien. Ainsi,
4 VC de Miria (ATT 1) en Jihad contre E depuis le tour 1 : « FM * FE » sur 3 VC
d’E (DEF 1) touche 3, soit 6 pertes au pire cas doublé : refusé au dépôt pour
une flotte FE de 6 VC ou moins, admis à partir de 7. Restent, comme dans M6
pour un tir sans bonus, les limites de la base que le dépôt d’un joueur ne peut pas voir : les ordres des
autres joueurs, transferts du poids 11 qui allègent la flotte visée ou
alimentent celle du Missionnaire, tirs concentrés de plusieurs joueurs (D11)
sur la même flotte ; la base refuse alors le tour à la résolution, comme M6.
Les autres profils ne changent pas.

Lecture alternative, que le propriétaire du projet peut arbitrer : « son
Jihad » de § VI.4.1 désignerait tout ce qui rapporte en Jihad (§ VI.4.1, mondes
corrompus), et le +4 vaudrait aussi pour les tirs contre des tiers sur un monde
corrompu par la cible. La lecture retenue reste littérale : le +4 ne vaut que
contre l’« ennemi ». Recommandation retenue selon la consigne du propriétaire du
projet du 12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m7--profil-missionnaire-jihad1).

## NBL-D64 — Points du Jihad et vaisseaux d’un monde corrompu (acceptée le 13 décembre 2026)

Un Missionnaire en Jihad gagne 2 points par vaisseau qu’il détruit au poids 14
(VC, VT, VI, VP, comptés comme en D59, parts de D60 comprises) quand ce vaisseau
appartient à sa cible, ou quand il se trouvait sur un monde corrompu par sa
cible (NBL-D65) : flotte en orbite de ce monde, ou protections de ce monde, quel
que soit leur propriétaire. Une destruction en Jihad ne coûte jamais le point de
D59 ; les autres destructions du Missionnaire le coûtent toujours. Les gains sont
publiés dans son seul rapport privé sous le motif `destructions_en_jihad`
(« Destructions en Jihad »), s’il n’est pas nul. La table des cibles du point
d’extension `destruction_penalties` de M6 est remplie, et les destructions en
Jihad lui sont retirées avant le décompte. La corruption est lue au poids 14 :
compteurs d’ouverture et propriétaire de ce moment, sur le monde du tir que
chaque destruction porte (monde visé, ou orbite de la flotte visée avant les
tirs), jamais déduit de l’identifiant de la cible.

Miria, en Jihad contre E : « FM * FE » détruit 3 VC, +6, aucune pénalité, score
40 + 5 + 6 = 51. « FM * FP » sur FP de P en orbite d’E0 (monde d’E) détruit
2 VC : +4. Le même tir en orbite de N, neutre et sans historique : −2 ; si E a
été le premier propriétaire de N ou l’a possédé 5 tours : +4 ; 4 tours : −2.

R02 § VI.4, p. 29 : « Contre l’adversaire à qui il a déclaré le Jihad : 2 points
par population ou vaisseau ennemi ou industrie détruit » ; « Il perd un point
[…] sauf s’il a déclaré le Jihad à cet adversaire » ; § VI.4.1 : « En Jihad le
missionnaire gagne des points en détruisant des vaisseaux appartenant à son
ennemi mais aussi en détruisant des vaisseaux et populations situés sur un monde
ayant été corrompu par son ennemi ». Les vaisseaux d’un tiers sur un monde
corrompu ne sont pas « à cet adversaire » : les compter +2 − 1 = +1 ferait payer
au Missionnaire une destruction que § VI.4.1 range dans le Jihad ; ne leur
donner que −1 effacerait la seconde moitié de la phrase. Recommandation retenue selon la consigne du propriétaire du projet du
12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m7--profil-missionnaire-jihad1).

## NBL-D65 — Compteurs de corruption et indication dans le compte rendu (acceptée le 13 décembre 2026)

Le registre du Jihad garde, par monde, son premier propriétaire et, par joueur,
le nombre de tours où il l’a possédé, non forcément consécutifs. Au lancement du
profil (`provision_pilot`, ou un instantané amorcé par un constructeur de
confiance), chaque monde possédé a son propriétaire actuel pour premier
propriétaire, sans tour compté, et un monde neutre n’a pas d’historique. Au
tour 1 de `provision_pilot`, c’est exact : les mondes possédés sont les mondes
de départ, qu’aucun autre joueur n’a possédés. Limite : l’amorçage d’un
instantané en cours de partie, lui, déclare le propriétaire actuel « premier
propriétaire » même si le monde a été pris à un autre ; les tours de
possession repartent de zéro, et un monde neutre y perd son historique
(premier capteur, tours de possession). Le passé est donc écrasé, pas
reconstitué. Ce lot n’amorce le registre qu’au lancement du profil. À la mise au point, chaque monde possédé dans l’état final
ajoute 1 au compteur de son propriétaire ; un monde sans premier propriétaire
reçoit le premier preneur des captures du tour (émigration, conversion, capture
ordinaire), sinon son propriétaire final. Un monde est corrompu par un joueur
s’il en est le premier propriétaire, le propriétaire actuel ou s’il l’a possédé
5 tours ou plus. Les compteurs suivent l’instantané, le point de reprise, le
rejeu et le pilote ; l’ouverture d’un tour refuse un registre différent du
résultat précédent.

Seul le Missionnaire en Jihad reçoit, dans son rapport, sa cible, le tour de sa
déclaration et le premier tour où il peut la changer, et la liste des mondes
qu’il voit ce tour (ceux qui reçoivent un détail dans son rapport) et que sa
cible a corrompus, lus après la mise au point. Le rapport web l’affiche juste
sous le nom du monde : « Monde corrompu par E · Jihad ». Les autres joueurs, la
cible comprise, ne reçoivent ni le Jihad, ni la corruption, ni les compteurs ;
leurs rapports sont identiques avec ou sans Jihad. Publier la corruption à tous
les joueurs, ou vis-à-vis de tous, révélerait l’historique de possession des
mondes à des joueurs qui n’en tirent aucun effet.

Miria, en Jihad contre E depuis le tour 2, a FM en orbite d’E0 (monde d’E) ; M0,
son monde, a été possédé 5 tours par E ; P0 a E pour premier propriétaire. Son
rapport porte « E, tour 2, changement au tour 7 » et les mondes E0 et M0 ; P0,
qu’elle ne voit pas, n’y figure pas. Un monde possédé par A, puis B, A, B, A, un
tour neutre, A et B, a les compteurs A : 4 et B : 3.

R02 § VI.4.1, p. 29 : « Un monde est corrompu si l’une des conditions suivantes
est respectée : L’ennemi a été le premier à capturer le monde ; L’ennemi est le
propriétaire actuel du monde ; L’ennemi a possédé 5 tours ou plus le monde (pas
forcément consécutivement). Un tel monde est indiqué clairement dans le CR du
joueur juste en-dessous du nom du monde » ; § VIII.1, p. 47, mise au point :
« On augmente les compteurs (possession, corruption de mondes) ».

Lecture retenue, « premier capteur = premier propriétaire » : les mondes de
départ, attribués à la création, sont comptés comme pris par leur premier
propriétaire, si bien qu’un monde de départ reste corrompu à vie par lui, même
après l’avoir perdu. Autre lecture possible, que le propriétaire du projet peut
arbitrer : « capturer » ne viserait que la prise d’un monde par capture
(émigration, conversion, capture ordinaire), et un monde de départ n’aurait pas
de premier capteur tant qu’il n’est pas pris. Cas limite : un monde neutre
capturé puis neutralisé dans le même tour (neutre dans l’état final) ne reçoit
pas de premier propriétaire à la mise au point ; le preneur suivant le
deviendra (`settle_counters`). Recommandation retenue selon la consigne du
propriétaire du projet du 12 décembre 2026.

Le champ `jihad` des rapports (`PlayerReport`, `PublishedReport`) suit leurs
champs historiques et précède, par héritage, l’inventaire propre des rapports à
trésors (`own_treasures`, `museum_worlds`) : Python 3.9 n’a pas `kw_only`.
Ces champs se passent par mot-clé ; un inventaire passé par position tombe dans
`jihad` et le rapport est refusé (`jihad_publie_invalide`,
`jihad_publie_hors_profil`), aucun profil à trésors n’ayant de Jihad.
Voir [le Missionnaire](missionnaire.md#m7--profil-missionnaire-jihad1).

## NBL-D66 — Martyrs, populations, industries et bombe du Jihad hors tranche (acceptée le 13 décembre 2026)

Dans `missionnaire-jihad/1` comme dans M6 (NBL-D61), aucun ordre ne tue de
population ni ne détruit d’industrie, et la bombe (« F_f L BOMBE ») n’est pas
raccordée : elle est refusée au dépôt et à la résolution (`ordre_hors_tranche`).
Restent donc hors tranche, sans résultat partiel : les 2 points par population ou
industrie de la cible (ou d’un monde corrompu) détruite, la levée de la pénalité
de 100 points de la bombe pour le Missionnaire en Jihad (§ VII.1.4) et
l’exception des martyrs « sauf si le tueur est la cible du Jihad », sans objet
tant qu’aucun converti ne peut être tué par un joueur. Le jour où ces ordres
seront raccordés, le registre du Jihad fournira la cible et la corruption au
poids 14 ; `jihad_awards` comptera les populations et industries comme les
vaisseaux.

Miria en Jihad contre E, sur E0 : « FM L BOMBE » et un tir sur les populations
n’existent pas ; ses tirs ne changent ni la population ni les industries d’E0.

R02 § VI.4, p. 29 : « 2 points par martyr * » et « * Sauf si la personne tuant
le converti est celle à qui le missionnaire a déclaré le Jihad » ; « Larguer la
bombe sur un des mondes de cet ennemi ne lui fait plus perdre de points » ;
§ VII.1.4, p. 39 : « tout joueur non robotron utilisant la bombe se verra
pénalisé de 100 points. La seule exception à cette règle est le missionnaire en
Jihad ». Recommandation retenue selon la consigne du propriétaire du projet du
12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m7--profil-missionnaire-jihad1).

## NBL-D67 — Ce que le Robotron gagne par vaisseau détruit (acceptée le 13 décembre 2026)

Dans `robotron-destructions/1`, le Robotron reçoit 2 points par vaisseau qu’il
détruit lui-même au poids 14 : VC et VT d’une flotte visée par son tir isolé,
direct ou conditionnel déclenché. Les MP perdues avec une cargaison ne sont pas
des vaisseaux et ne rapportent rien. Un tir conditionnel non déclenché ne détruit
rien. Les vaisseaux que le Robotron perd, et ceux que d’autres joueurs détruisent
entre eux, ne lui rapportent rien. Un autre Robotron visé n’est pas une
exception. Les points sont comptés au tour de la destruction, pas à chaque tour.
La somme est publiée dans son seul rapport privé sous le motif
`vaisseaux_detruits` (« Vaisseaux détruits »), à chaque tour, même à zéro, comme
les mondes possédés du Missionnaire (NBL-D45) : aucun profil antérieur n’admet le
Robotron, il n’y a donc pas d’égalité de score à préserver comme pour NBL-D59.
La base n’a ni tir concentré ni tir sur protections : la part d’un Robotron dans
une perte commune et les VI ou VP détruits seront tranchés avec le lot qui
admettra ces tirs (R2).

Léo (R, Robotron, ATT 1, 40 points) a FR, 6 VC, en orbite de R0 avec FE, 5 VC de
Maxtor (E). « FR * FE » : 6 × 50 / 100 = 3 VC détruits, motif +6, score 46. Si
c’est « FE * FR » qui part, FR perd 3 VC et Léo reste à 40 : la lecture « tout
vaisseau détruit dans la galaxie » ou « y compris ses propres pertes » lui
donnerait 6 points. Sur FE de 1 VC et 4 VT chargés de 2 MP, le même tir détruit
1 VC, 3 VT et 1 MP : +8, et non +10 en comptant la cargaison.

R02 § VI.5, p. 31 : « Son objectif est de tuer le plus de populations
possible » ; « Points : […] 2 points par vaisseau détruit. » La phrase ne dit
pas « par lui », mais la classe vise ses propres destructions et le passage
parallèle du Missionnaire (§ VI.4 p. 29) parle de ce qu’« il détruit en
combat » ; compter les pertes de toute la galaxie ferait marquer le Robotron sans
agir, contre l’objectif énoncé. § VII.1.2, pp. 36–38, distingue les vaisseaux
détruits de la cargaison. Lecture alternative écartée : tout vaisseau détruit
au tour, quel qu’en soit l’auteur. Recommandation retenue selon la consigne du
propriétaire du projet du 12 décembre 2026.
Voir [le Robotron](robotron.md#r1--profil-robotron-destructions1).

## NBL-D68 — Part du Robotron dans une perte commune (acceptée le 13 décembre 2026)

Dans `robotron-combat/1`, quand plusieurs flottes tirent sur la même flotte, la
perte commune de D11 (VC et VT) est répartie entre les flottes tireuses comme
pour le Missionnaire (NBL-D60, `split_grouped_loss`) : au prorata de la
puissance exacte VC × CAtt + VT × 30, parties entières puis plus forts restes,
égalités dans l’ordre des identifiants de flotte. Chaque Robotron gagne 2
points par vaisseau de ses parts (NBL-D67), qu’il ait tiré directement ou par un
tir conditionnel déclenché, quels que soient les autres tireurs (Empereur,
Antiquaire, autre Robotron). La répartition ne change ni la perte ni le score
des autres classes ; elle est sans tirage et ne dépend pas de l’ordre de saisie.
Une trace interne `destruction_du_robotron` par part non nulle, publiée à
personne, comme pour le tir isolé.

Léo (M, Robotron, 6 VC d’ATT 1, puissance 300) et Maxtor (E, Empereur, 6 VC,
300) tirent sur FP (20 VC de P) : 6 touches, 6 VC détruits, parts 3 et 3 : Léo
gagne 6 points. Lecture « toute la perte à chaque tireur » : 12 points pour la
même destruction, et 24 si Maxtor était aussi Robotron, alors que 6 vaisseaux
seulement ont disparu. Lecture de R1 (« aucune part ») : 0 point. Deux
Robotrons de 6 et 4 VC : 5 pertes, parts 3 et 2, soit 6 et 4 points.

R02 § VI.5, p. 31 : « 2 points par vaisseau détruit » ; NBL-D67 lit « détruit
par lui ». R02 ne prévoit pas de tir concentré (D11 est une convention du
projet) ; la même convention vaut déjà pour le prix des tirs du Missionnaire
(D60), et le total distribué égale ce qui est détruit. Lectures alternatives
écartées : toute la perte à chaque tireur (points sans destruction
correspondante), aucune part (un tir concentré ne rapporterait rien), partage
égal par tireur (indépendant de la force engagée). Recommandation retenue selon
la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](robotron.md#r2--profil-robotron-combat1).

## NBL-D69 — VI et VP détruits par le Robotron (acceptée le 13 décembre 2026)

Dans `robotron-combat/1`, les VI et VP qu’une flotte du Robotron détruit par un
tir sur protections (« F_f * M », poids 14) sont des vaisseaux détruits : 2
points chacun, dans le motif `vaisseaux_detruits`, comme les VC et VT. Les tirs
sur protections de la base ne sont jamais concentrés
(`tirs_concentres_protections_hors_tranche`) : tout ce que le tir détruit
revient à son auteur. Les industries et les populations ne sont pas des
vaisseaux et ne sont pas détruites par ce tir (§ VII.1.1, « ne tirer QUE sur
les vaisseaux de protection ») ; leurs 2 points relèvent de R9.

Une flotte de 6 VC d’ATT 1 du Robotron tire sur P0 (1 VI, 1 VP, DEF 1) : 3
touches, les deux protections détruites, 4 points. Lecture « VC et VT
seulement » : 0 point, alors que les mêmes 2 vaisseaux tirés par une flotte
rapporteraient 4 points.

R02 § VII.1.1 p. 36 : une flotte peut tirer sur « les vaisseaux de protection
d’un monde » ; § III.1.5 et l’annexe nomment les VI et VP « vaisseaux de
protection d’industrie » et « de population » ; § III.5.1 leur donne les
caractéristiques d’un VC. La même lecture vaut pour la pénalité du
Missionnaire (NBL-D59). Lecture alternative écartée : seuls VC et VT, vaisseaux
de flotte. Recommandation retenue selon la consigne du propriétaire du projet
du 12 décembre 2026.
Voir [le Robotron](robotron.md#r2--profil-robotron-combat1).

## NBL-D70 — Garde du dépôt de `robotron-combat/1` (acceptée le 13 décembre 2026)

Dans `robotron-combat/1`, un lot accepté au dépôt (`GameTurns.submit`) ne doit
jamais faire lever seul la résolution, ni à son tour ni aux tours suivants sans
ordre. Seules restent admises les levées dues à une information cachée au
dépôt (ordres des autres joueurs, monde non observé) et celles de la base sans
aucun ordre. Après l’aperçu, une garde (`combat_guard`) refuse, pour chaque
joueur du profil (Robotron, Empereur, Antiquaire), à partir de son rapport
publié, de sa fiche (niveaux, crédits dont `att_credit` et `dep_credit`, CAR,
rôle : données propres, que le dépôt tire de l’instantané) et de son lot, au
pire cas pour ce qu’il ignore :

- `tir_destruction_complete_hors_tranche` : ses tirs directs ou conditionnels
  sur une flotte qui pourraient la vider (formule de NBL-D63 sans le +4 :
  flottes du même auteur additionnées, constructions et transferts vers la
  flotte tireuse comptés comme des VC, recherche ATT du lot acquise, DEF publié
  de la cible sinon 1 — aucun DEF étranger n’est publié ici, les renseignements
  militaires (`ali_intelligence_supported`) n’étant pas actifs dans ce profil —,
  coefficient 70 des VT s’il est plus fort, cargaison
  pleine, sans fuite) ; `combat_flotte_vide_hors_tranche` pour une cible vide ;
- `repartition_protections_mixtes_hors_tranche` : un tir sur des protections
  mixtes qui pourrait ne pas les détruire toutes (DEF publié, sinon 12) ;
- `blocage_industriel_variable_hors_tranche`, `emigration_et_blocage_hors_tranche`,
  `budget_sous_blocage_hors_tranche` : un ordre qui changerait le relevé IV.7
  d’un monde industriel possédé où une flotte non possédée par son propriétaire
  est ou arrive (flotte étrangère supposée en guerre et en VC) : départ, arrivée,
  tir, transfert, sondage, construction, industrie, plafond, émigration, entrée
  en guerre sur un monde sans protections ; une dépense qui dépasserait le
  budget bloqué au pire cas (population ramenée au plafond) ;
- `blocage_industriel_minier_hors_tranche` (code de la base) : la mise en guerre
  d’une flotte qui a ou reçoit des VC sur une mine industrielle d’un autre
  joueur, protégée ou non ; les autres chemins vers le même état (VC versés à
  une flotte en guerre, arrivée en guerre) tombent sous le blocage ci-dessus ;
- `deplacement_flotte_videe_hors_tranche` : le départ (`MOVE`, `ROUTE`) d’une
  flotte que le lot vide (sondages du poids 2, transferts du poids 11) : la base
  la laisse sur son orbite comme enveloppe vide ; la garde la compte sur place ;
- `capture_en_orbite_hors_tranche` : un ordre qui pourrait rendre l’étape de
  capture non qualifiée (enveloppe vide attribuée à un autre camp ou disputée,
  mine neutralisée, monde industriel ou mine industrielle pris), l’auteur étant
  propriétaire d’un monde neutre où arrivent ses émigrants (poids 5) ; une
  flotte étrangère compte tous ses vaisseaux comme des VC, même si sa
  composition est publiée (`DetailedFleet` ne sert qu’au blocage). Hypothèses
  parcourues : attitude de chaque autre joueur présent (chaque partie d’entre
  eux en guerre, les autres en paix) ; population publiée, ou ramenée au
  plafond par les pertes d’ouverture (un monde vidé redevient neutre, et un
  monde propre perdu ne reçoit ni ne cède plus de protections) ; aux tours
  suivants sans ordre, population d’arrivée ramenée au plafond. Une flotte dont
  le trajet revient à son monde de départ (A → B → A) y compte à la capture.
  La prise d’un monde ordinaire neutre et industriel n’est refusée que si une
  flotte étrangère est publiée sur l’orbite. Le contrôle est incrémental (troisième
  revue) : sous une hypothèse où la même orbite sans le lot (flottes propres
  publiées, même ouverture, mêmes attitudes) lève déjà, le lot n’est pas
  refusé pour cette hypothèse ; ailleurs, il l’est s’il lève, ou si l’issue
  signalée (possession avant et après, enveloppes) diffère de celle sans le
  lot. Ce jumeau n’existe pas pour les tours suivants quand le lot change la
  population du monde (tirages différents) ;
- `interaction_en_trajet_hors_tranche` : un trajet par un monde observé ce tour
  où se trouve une flotte d’un autre joueur ou des protections étrangères, ou
  des protections d’un monde propre que l’ouverture peut vider et rendre
  neutre (plafond inférieur à la population, minimum nul) ;
- `arrivee_en_guerre_monde_non_observe_hors_tranche` : l’arrivée d’une flotte
  en guerre non vide dans un monde que l’auteur n’observe pas ce tour (une flotte
  en paix peut explorer) ;
- `main_d_oeuvre_miniere_hors_tranche` : une dépense, une industrie construite
  ou transformée, ou une émigration sur sa propre mine qui pourrait changer la
  main-d’œuvre de la mine ou des industries, à ce tour ou au suivant (D13 n’est
  pas dans la base) ; condition suffisante : industries (celles du lot
  comprises), extraction maximale, ouvriers et migrants tiennent dans la
  population, sans la croissance ; et une émigration vers la mine observée d’un
  autre joueur dont la population publiée ne couvre pas industries et extraction
  maximale (ses arrivants comptent comme migrants), ou vers une mine neutre et
  industrielle observée que ses émigrants prendraient et dont la population au
  pire (plafond), arrivants compris, ne couvre pas industries et extraction
  maximale (le tour suivant sans ordre lèverait
  `industrie_et_main_d_oeuvre_miniere_hors_tranche`) ;
- sous les codes mêmes de la base, que le dépôt annonce ainsi :
  `up_au_dela_du_plafond` (recherche au-delà du plafond d’une technologie,
  calculée par `allocate_research` sur le niveau et le crédit de la fiche),
  `niveau_ali_hors_tranche` (ALI au-delà de 1),
  `quantite_chargement_mp_hors_tranche` (chargement explicite au-delà des MP
  publiées moins les dépenses du lot sur le monde — constructions, recherche,
  plafond, émigration, industries au coût de la classe —, ou de la place au plus
  bas), `conflit_chargement_mp_hors_tranche` (plus d’un chargement du même
  joueur sur un monde), `quantite_dechargement_mp_hors_tranche` (déchargement
  explicite au-delà de la cargaison laissée par un sondage, D10),
  `surpopulation_et_mine_hors_tranche` et `surpopulation_a_l_arrivee`
  (émigration vers un monde observé, propre, neutre ou d’un autre joueur,
  au-delà du plafond d’une mine, ou du plafond plus 10 ; population publiée
  comptée entière, car au pire aucun excédentaire ne meurt à l’ouverture, moins
  les départs du lot et plus l’agrandissement du lot sur un monde propre),
  `budget_de_production_insuffisant` (dépenses d’un monde propre en
  surpopulation au-delà du budget garanti après les pertes d’ouverture
  maximales : industries, plafond et MP), `dep_insuffisant` (trajet plus long
  que le DEP atteint après la recherche DEP du lot, calculé par `_allocate` sur
  le niveau et le crédit de la fiche ; l’aperçu ne l’admet que sous condition),
  `protection_de_monde_neutre_hors_tranche` (VC versés aux VI ou VP d’un monde
  propre de plafond nul que l’ouverture peut vider et rendre neutre avant le
  poids 11), `tir_protections_ou_orbite_invalide` (tir sur les protections d’un
  monde d’autrui que l’ouverture peut vider et rendre neutre : l’aperçu, qui lit
  le propriétaire publié, l’admet).

Mesures sur les vrais rapports publiés, après la seconde revue (générateur
`fuzz_state`/`fuzz_orders` de `tests/test_robotron_combat.py`, élargi : jusqu’à
quatre ordres par flotte et trois par monde, DEP 3 à 7 avec crédit et trajets
jusqu’à DEP + 2, mondes possédés en surpopulation, mines possédées protégées) :
graines 4 à 12, 400 parties chacune, 5 841 lots acceptés, résolus seuls puis
suivis de deux tours sans ordre, 0 levée hors monde non observé ; graines 1 à
10 du générateur indépendant du réviseur (`fuzz2.py`, 500 parties chacune,
trois tours sans ordre), 18 404 lots acceptés, 0 levée d’un lot seul hors monde
non observé. Hors de ces tirages, rien n’est promis.

Après la troisième revue (trajet aller-retour oublié à la capture, mondes de
plafond insuffisant qui redeviennent neutres à l’ouverture, prise d’un monde
neutre industriel refusée sans témoin, contrôle de capture non incrémental),
trois générateurs, code final : générateur de mi-partie du réviseur
(`tests/robotron_mi_partie.py`, repris de `gen3.py` : vraie galaxie, 5 à 10
tours d’amorce scriptés, puis 5 tours d’ordres tirés du seul rapport publié),
graines 11 à 40, 250 parties chacune : 146 520 lots acceptés, résolus seuls puis
suivis de trois tours sans ordre, 0 levée d’un lot seul hors monde non observé
(2 149 levées par un monde non observé ou un trou noir, dont une reconnue par le
lot réduit) ; `fuzz2.py`, graines 1 à 10, 500 parties chacune : 18 975 lots
acceptés, 0 levée d’un lot seul hors monde non observé, et ses 20 arrêts d’un
tour sans ordre lèvent aussi dans la même partie, mêmes tirages, sans aucun lot ;
recette (`run_fuzz`), graines 4 à 20, 200 parties chacune : 5 266 lots acceptés,
0 levée d’un lot seul hors monde non observé, 4 119 tours sans ordre tous résolus.
En cours de lot, le générateur de mi-partie a trouvé deux familles de plus,
corrigées : émigrants qui prennent une mine neutre industrielle trop peu peuplée
(`industrie_et_main_d_oeuvre_miniere_hors_tranche` au tour suivant) et
protections d’un monde propre perdu à l’ouverture, que le lot ne peut plus
retirer (`enveloppe_protection_neutre_hors_tranche`) ; une première version du
contrôle incrémental, qui ne parcourait que deux attitudes communes à toutes les
flottes étrangères, laissait passer une capture disputée par un seul autre
joueur en guerre (`neutralisation_miniere_hors_tranche`) : chaque autre joueur
a désormais son attitude. La capture ne dépend des attitudes que par le camp
armé (aucun autre joueur en guerre, un joueur précis, ou au moins deux) : la
garde parcourt les parties d’au plus deux autres joueurs, en O(k²), et non les
2^k parties, qui coûtaient 11 s de dépôt à 18 joueurs étrangers sur une orbite
(revue finale : résultat identique à l’énumération complète sur 27 000 lots,
0,8 s à 100 joueurs). La suite n’en joue qu’un échantillon (graine 12,
8 parties, `MidGameFuzzTests`), pour tenir le module sous 15 s.

La revue finale (générateur `gen4.py` : six joueurs, arènes de capture de 3 à
6 joueurs, mondes neutres peuplés, industriels ou de plafond bas ; graines 11
à 16, 40 894 lots acceptés, rejoués seuls sur la réalisation réelle, un second
tirage et deux réalisations cachées perturbées, puis trois tours sans ordre) a
trouvé une dernière famille, d’un seul ordre : la conversion de VI en industrie
sur un monde propre que l’ouverture peut vider (population 1, plafond 0) lève
`industrie_monde_non_possede`, même si des émigrants du lot le reprennent au
poids 5 (`capture_et_industrie_hors_tranche`). La garde la refuse sous
`industrie_monde_non_possede` quand `min(population, plafond)` moins les départs
du lot est nul ; avec ce correctif, graines 21 à 23 (700 parties chacune),
12 631 lots acceptés, 0 levée d’un lot seul. Les chiffres `fuzz2.py` ci-dessus
sont pris avec les arguments `<graine> 500 4 2`.

Coût pour le joueur sur ce générateur (graines 4 à 12, ordres soumis, refus de
la garde au premier ou au second dépôt — la garde ne tourne que sur un lot que
l’aperçu accepte) : tirs directs 49 %, conditionnels 48 %, déplacements 44 %,
tirs sur protections 32 %, sondages 30 %, transferts de VC 28 %, trajets 8 %.
Ces taux, plus forts que ceux du générateur précédent (une action par flotte :
33, 32, 25, 16, 10 et 9 %), viennent surtout des lots plus chargés : un seul
ordre qui touche un monde bloqué refuse tous ceux du lot qui le touchent.
Taux de la recette, graines 4 à 20, après la troisième revue : tirs directs
50 %, conditionnels 49 %, déplacements 44 %, tirs sur protections 31 %,
sondages 30 %, transferts de VC 29 %, trajets 8 %. Deux sources de refus
collatéral demeurent (M2 et M3 de la troisième revue) : sur un monde jugé à
risque (blocage, capture), tous les ordres du lot qui touchent ce monde sont
refusés, même ceux qui n’y changent rien ; un tir conditionnel est jugé comme
un tir direct, alors qu’il ne part que si la cible tire, ce qui dépend des
ordres d’autrui. Le contrôle incrémental ne soulage que la capture. Le
générateur de mi-partie, où l’aperçu refuse d’abord la plupart des lots tirés,
compte (tous dépôts, un ordre redéposé compté à chaque dépôt) 7 % de refus de la
garde pour les tirs directs et conditionnels, 4 % pour les déplacements, 8 %
pour les trajets et les émigrations, 17 % pour les chargements de MP. Un
Robotron d’ATT 10 ne tire que sur une flotte plus de 2,4 fois plus grande que
la sienne ; une flotte en guerre n’entre pas dans un monde voisin non observé
(contournement : la mettre en paix et la déplacer dans le même lot). Ce coût
est temporaire : chaque refus tombera avec le lot qui qualifiera la situation
dans la base.

La base peut aussi lever sans aucun ordre, par la seule croissance de la
population d’une mine (`industrie_et_main_d_oeuvre_miniere_hors_tranche`) ; la
recette écarte les départs qui lèvent sans ordre, ne mesure un tour avec ordres
que si la base le résout sans aucun lot, et n’admet une levée d’un tour sans
ordre que si la même partie, sans aucun lot, lève aussi. Dans `fuzz2.py`, les
13 arrêts d’un tour sans ordre (graines 1 à 10) sont tous de ce type : la même
partie sans aucun lot lève aussi ; après la troisième revue, 20 arrêts, tous de
ce type, vérifiés avec les mêmes tirages.

La garde ne lit dans l’instantané que la fiche de l’auteur (données propres) ;
elle ne lit ni l’état des mondes et des flottes, ni les rapports des autres
joueurs. Comme la garde du Jihad (NBL-D63) avec `att_credit`, elle révèle au
joueur une part de son propre crédit de recherche, non publié : un refus
`up_au_dela_du_plafond` ou `dep_insuffisant`, puis une acceptation avec plus
d’UP, lui en donnent un encadrement. Ce crédit lui appartient ; aucune donnée
d’un autre joueur ne passe par la garde. Ce que l’auteur ne peut pas prévoir
reste une limite de la base : ordres des autres joueurs (tirs concentrés de
plusieurs joueurs sur une flotte ou des protections, fuite de la cible,
transferts du poids 11, constructions de protections, protections retirées
avant un tir, trajets croisés) et état d’un monde non observé où entre une
flotte en paix ou des émigrants. Les autres profils ne changent pas.

Léo (M, Robotron, 6 VC d’ATT 1) est en orbite d’E0 avec FE (3 VC de Maxtor).
« FM * FE » : dans la base, le dépôt l’accepte et la résolution lève
`combat_flotte_detruite_hors_tranche` (3 touches, toute la flotte) ; le tour
entier est bloqué. Ici, le dépôt le refuse (`tir_destruction_complete_hors_tranche`)
et Léo peut redéposer ; sur FE de 7 VC (pire cas 6 pertes), le tir est accepté
et rapporte 6 points. Lecture alternative : garder la limite de la base à la
résolution (comme R1, M3 à M6), ou ne garder que les ordres du Robotron ; un
tir d’Empereur qui vide une flotte bloquerait alors aussi le tour du Robotron.

R02 ne connaît pas ces limites : elles viennent de la base `mines-conventions/1`
(NBL-D07 à D11). La garde ne change aucune règle ; elle déplace un refus
inévitable de la résolution, où il bloque le tour de tous, au dépôt, où l’auteur
peut corriger. Le pire cas reprend la lecture de NBL-D63. Recommandation retenue
selon la consigne du propriétaire du projet du 13 décembre 2026 (invariant exigé
pour ce profil).
Voir [le Robotron](robotron.md#r2--profil-robotron-combat1).

## NBL-D71 — Embuscades hors de `robotron-combat/1` (acceptée le 13 décembre 2026)

La base `mines-conventions/1` n’admet aucune embuscade : un trajet qui traverse
un monde occupé par un autre joueur, ou protégé par un autre joueur, est refusé
(`interaction_en_trajet_hors_tranche`). `robotron-combat/1` reste sur cette
base : une flotte du Robotron n’embusque pas et n’est pas embusquée. Le dépôt
refuse le trajet qui traverse un monde observé occupé ou protégé (NBL-D70) ; un
monde non observé reste une limite de la base. Les destructions en embuscade
(R02 § VII.1.5 pp. 39–40, CAtt doublé) compteront pour le Robotron selon
NBL-D67 quand un lot chaîné sur `embuscade-orbite/1` les admettra.

Léo (FM, 4 VC, en paix) fait « FM MM N E0 » alors que FX (3 VC en guerre de
Pierre) est en orbite de N : refusé au dépôt. Sur une base à embuscades, FX
tirerait gratuitement avec un CAtt doublé (3 × 100 / 100 = 3 touches) et FM
arriverait à E0 avec 1 VC, sans point pour personne (FX n’est pas un Robotron) ;
si FX était au Robotron, il gagnerait 6 points.

R02 § VII.1.5 décrit l’embuscade ; la chaîne qui la raccorde
(`embuscade-orbite/1`, `annulation-embuscade/1`) ajoute aussi le nommage, les
protections mixtes, la main-d’œuvre minière et les flottes vidées, hors du
périmètre de R2. Lecture alternative écartée : chaîner R2 sur
`embuscade-orbite/1`, qui changerait la base de tout le lot. Recommandation
retenue selon la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](robotron.md#r2--profil-robotron-combat1).

## NBL-D72 — Les robots ne croissent pas (acceptée le 13 décembre 2026)

Dans `robotron-robots/1`, la population d’un monde robotisé, entièrement faite
de robots, ne croît pas à la mise au point. Des robots n’apparaissent que par
construction (`M_m C x R`, lot R4), attaque (`F_f T x R`, lot R5) ou émigration
(`M_m E x R M_n`, lot R6). Un monde robotisé sous son plafond n’a donc ni
tirage de croissance ni événement `croissance`.

M_15 `[P=25R(167)]` de Léo compte 25 robots au tour suivant. Avec la lecture
alternative (10 % comme les humains, § III.1.5 p. 7), il en aurait 27, et 28
avec une chance sur deux ; dans le profil, M0 garde 10 robots quand E0, 10
humains, passe à 11.

R02 § III.1.5 p. 7 décrit la croissance de « la population d’un monde » avec des
exemples humains ; p. 8, la règle de croissance d’un monde mixte ou entièrement
converti ne parle que des non-convertis et des convertis. Aucune croissance de
robots n’est donnée, ni par l’exemple de compte rendu ni par la légende (p. 52,
qui a `{-7R}` pour des robots morts, rien pour des robots nés). § VI.5.1 p. 32
fait payer les robots (1 UP, ou 2 robots par VC) et propose l’attaque de robots
« pour augmenter le nombre de robots qu’il possède sur un monde s’il estime que
le nombre de robots est insuffisant », ce qui suppose que le nombre de robots ne
s’accroît pas de lui-même. La lecture alternative reste plausible, puisque les
robots sont l’un des trois types de population et que le texte ne les exclut
pas expressément de la croissance. Lecture alternative écartée : croissance de 10 % comme une
population humaine. Recommandation retenue selon la consigne du propriétaire du
projet du 12 décembre 2026.
Voir [le Robotron](robotron.md#r3--profil-robotron-robots1).

## NBL-D73 — Les robots font fonctionner industries et mines (acceptée le 13 décembre 2026)

Dans `robotron-robots/1`, les robots d’un monde sont sa main-d’œuvre : chaque
robot occupe une industrie (budget de production `min(industries, robots, MP)`,
industries actives) ou extrait une MP, exactement comme une population humaine,
quel que soit le propriétaire du monde (NBL-D74). Le blocage IV.7 et la
main-d’œuvre minière de la base comptent les robots de même.

M0 de Léo (Robotron) : 10 robots, 5 industries, 20 MP. « M0 C 5 VC F_M » est
accepté et produit 5 VC ; M0 garde 5 industries actives. En mine de capacité 2,
M0 extrait 2 MP par tour. Lecture alternative : les robots ne travaillent pas ;
M0 n’aurait aucun budget (« I=0/5 »), aucune extraction, et l’ordre serait
refusé (`budget_connu_insuffisant`).

R02 § III.1.5 p. 8 : la ligne de compte rendu d’un monde robotisé est
`M_15 … [I=2]=3 [P=25R(167)]=1 MP=7(+1)` ; selon la légende (p. 52), `I=2`
sans barre signifie que toutes les industries peuvent produire (`I=1/5` sinon).
§ VI.5.1 p. 32 : « Un robotron peut également construire directement des robots
à partir de ses industries » (`M_m C x R`) ; robots et humains ne coexistant pas
(§ III.1.5 p. 8), un monde déjà robotisé ne pourrait jamais en construire si les
robots ne faisaient pas produire ses industries. § III.1.5 p. 7 ne lie la
production qu’au nombre de « populations ». Lecture alternative écartée : robots
sans emploi. Recommandation retenue selon la consigne du propriétaire du projet
du 12 décembre 2026.
Voir [le Robotron](robotron.md#r3--profil-robotron-robots1).

## NBL-D74 — Vingt points par monde robotisé du Robotron, et autres propriétaires (acceptée le 13 décembre 2026)

Dans `robotron-robots/1`, le Robotron reçoit 20 points par monde robotisé qu’il
possède dans l’état final du tour (après la capture et la mise au point), sous
le motif `mondes_robotises` (« Mondes robotisés »), publié à chaque tour dans son
seul rapport privé, même à zéro, comme les mondes possédés du Missionnaire
(NBL-D45) et ses vaisseaux détruits (NBL-D67). Un monde robotisé peut appartenir
à un autre joueur : il est admis, ses robots travaillent (NBL-D73), il ne
rapporte rien à son propriétaire ni au Robotron qui l’aurait robotisé, et ses
robots ne comptent pas dans les populations de l’Empereur.

Léo (M, Robotron) possède M0 et J0 robotisés : +40 par tour. Maxtor (P,
Empereur) possède P0, 10 robots : aucun motif de robots et `populations` à 0 au
lieu de 1 (10 // 10). Lecture alternative : les 20 points au Robotron qui a
« créé » les robots, quel que soit le propriétaire ; Léo, qui aurait robotisé P0,
gagnerait 60 points.

R02 § VI.5 p. 31 : « 20 points par tour par monde robotisé possédé ». § VIII.1
p. 46 : « Les robots appartiennent au propriétaire du monde d’où il vient, pas
forcément au robotron qui les a créés » ; un monde robotisé d’un autre
propriétaire est donc prévu, et seuls les points de classe du Robotron citent ces
mondes. § IV.4 p. 18 : le total des populations ne compte pas les robots. Le moteur
ne garde aucun « créateur » de robots. Lectures alternatives écartées : points au
créateur ; refus d’un propriétaire non Robotron dans l’instantané (exclut une
situation que R02 prévoit) ; robots comptés dans les populations de l’Empereur
(contraire à § IV.4). Recommandation retenue selon la consigne du propriétaire du
projet du 12 décembre 2026.
Voir [le Robotron](robotron.md#r3--profil-robotron-robots1).

## NBL-D75 — Qui voit les robots d’un monde (acceptée le 13 décembre 2026)

Dans `robotron-robots/1`, les robots suivent la règle de visibilité des
populations : tout joueur dont le rapport publie la population d’un monde
(propriétaire, flotte en orbite ou autre observation de la base) voit que cette
population est faite de robots (`P=25R`), et personne d’autre. Les détails
publiés portent `robots`, égal à la population (variantes `RobotWorldDetails`,
`RobotMiningWorldDetails`, `RobotIndustryWorldDetails`, `RobotIndustryMineDetails`).
Un monde seulement signalé ne montre ni population ni robots. La statistique
« Robots » (§ IV.4) n’est publiée dans aucun profil : aucun rapport n’a de
section de statistiques.

Pierre (E) a une flotte en orbite de M0 (10 robots de Léo) : son rapport montre
`P=10R`, comme celui de Léo ; Paul (J), qui n’a M0 que pour voisin, ne voit
rien. Lecture alternative : robots visibles du seul propriétaire ; Pierre verrait
une population de 10 sans savoir qu’il s’agit de robots, et son aperçu
accepterait une émigration que la résolution refuse.

R02 § III.1.5 p. 8 et légende p. 52 : les robots sont une notation de la
population sur la ligne du monde (`[P=25R(167)]`, `P=50R(26)`), comme les
convertis (`/12C:"Miria"`), publiés avec elle (NBL-D49 pour les convertis).
Lecture alternative écartée : robots réservés au propriétaire. Recommandation
retenue selon la consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Robotron](robotron.md#r3--profil-robotron-robots1).

## NBL-D76 — Surpopulation, capture et émigration d’un monde robotisé, et garde du dépôt (acceptée le 13 décembre 2026)

Dans `robotron-robots/1` :

- **Surpopulation** : les robots peuvent dépasser le plafond sans limite (pas de
  plafond plus 10) et n’en meurent jamais : ni tirage, ni perte d’ouverture. Les
  humains restent soumis à § IV.6.
- **Capture** : un monde robotisé n’est ni pris ni neutralisé par la capture
  ordinaire, quelles que soient les flottes en guerre, comme un monde
  entièrement converti (NBL-D48) ; ses enveloppes vides suivent D15. Un monde
  robotisé neutre (lots R5 et R6) est refusé dans l’instantané
  (`monde_robotise_neutre_hors_tranche`).
- **Émigration** : « E x N » depuis un monde robotisé
  (`emigration_de_robots_hors_tranche`) et toute émigration vers un monde
  robotisé (`emigration_vers_monde_robotise_hors_tranche`) sont hors tranche :
  refusées au dépôt d’après les robots observés (frais ou anciens : aucun ordre
  du profil ne retire de robots) et levées à la résolution sinon. Aucun autre
  ordre existant ne touche aux robots : constructions, recherche, plafond,
  industries, transferts, tirs sur protections et MP restent admis.
- **Mine industrielle robotisée** : les robots ne croissent pas (NBL-D72) quand
  la capacité minière monte d’un par tour jusqu’à 10 (§ III.1.6 p. 8) ; faute de
  D13 (main-d’œuvre des industries et de l’extraction), la base finirait par
  lever un tour sans ordre (`industrie_et_main_d_oeuvre_miniere_hors_tranche`).
  Une mine robotisée qui porte des industries garde donc au moins industries
  plus 10 robots : invariant de l’instantané et du résultat
  (`mine_robotisee_main_d_oeuvre_hors_tranche`), que la garde fait respecter aux
  constructions d’industries (`main_d_oeuvre_miniere_hors_tranche`). Une mine
  robotisée sans industrie n’a pas de minimum.
- **Pillage** : aucun profil de la chaîne n’admet le pillage. Un lot qui l’y
  chaînera épargnera les robots (§ VI.2.1 p. 27).
- **Garde du dépôt** (NBL-D70 étendue) : l’ouverture ne fait rien perdre à un
  monde robotisé (population publiée gardée, même au-delà du plafond) pour le
  budget, le blocage, les protections et les trajets ; le contrôle incrémental de
  capture y garde le propriétaire et applique D15 aux enveloppes, toute enveloppe
  qui change de camp ou devient neutre étant signalée (un tel changement sous
  blocage lève `blocage_industriel_variable_hors_tranche`).

Pierre (E) a FE, 4 VC en guerre, en orbite de M0 sans protection : dans la
base, M0 (10 humains) passe à Pierre ; ici M0 reste à Léo. M0 `P=30R(20)` garde
30 robots, quand 30 humains pourraient en perdre jusqu’à 10. Sur M0 industriel
protégé d’un VI, où Léo a une enveloppe vide, la mise en guerre de FE rendrait
l’enveloppe neutre (deux camps) et ferait lever la résolution : le dépôt la
refuse (`capture_en_orbite_hors_tranche`). Une mine robotisée de capacité 2 avec 8
industries et 18 robots peut fonctionner ; « C x I » d’une industrie y est
refusé au dépôt (il faudrait 19 robots), alors que 18 humains, qui croissent,
l’admettent.

R02 § III.1.5 p. 7 (« exception faite des robots ») et légende p. 52
(`P=50R(26)`, « ce qui dépasse le seuil maximum, mais c’est possible pour des
robots ») ; § VII.4 p. 45 : « Un monde robotisé ne peut être capturé sans
détruire les robots qui le peuplent en tirant sur les populations ou bien en
réussissant une attaque de robots » ; § VII.4 p. 44 : un monde sans population
est neutre, « sans ajout de populations ou de robots » ; § IV.2 p. 14 et § VI.5.1 :
robots et populations mis en présence s’entre-tuent (lots R5 et R6). Lectures
alternatives écartées : robots soumis à la surpopulation ; capture ordinaire
d’un monde robotisé par des flottes en guerre ; conflit humains contre robots
résolu dès ce lot ; robots comptés seulement pour l’extraction courante (les
mines robotisées industrielles finiraient par lever sans ordre). Recommandation retenue selon la consigne du propriétaire du
projet du 12 décembre 2026.
Voir [le Robotron](robotron.md#r3--profil-robotron-robots1).

## NBL-D77 — Qui construit et transforme des robots, et où (acceptée le 13 décembre 2026)

> **Amendée dans `complet/1` par NBL-D389.**

Dans `robotron-construction/1`, « M_m C x R » et « M_m T x R I | F_f | VI | VP » ne sont admis que
du Robotron, sur un monde robotisé qu'il possède. Sur un monde peuplé d'humains, même le sien,
l'ordre est refusé (`robots_monde_humain`) ; d'un autre joueur propriétaire d'un monde robotisé
(NBL-D74), il est refusé (`robots_reserves_au_robotron`), transformations comprises ; sur un monde
qu'il ne possède pas, `robots_monde_non_possede`. Ces refus sont des règles du jeu : l'aperçu les
annonce au dépôt et la résolution les lève (`InvalidTurn`) si un lot les contient. Les VC
transformés vont à une flotte de l'auteur en orbite du monde (`construction_source_ou_flotte_invalide`
sinon, comme « M_m C x VC F_f »). Aucun point n'est gagné ni perdu par ces ordres : les 20 points par
monde robotisé (NBL-D74) ne changent pas.

J (Robotron) possède J0, 10 humains et 5 industries : « J0 C 2 R » est refusé au dépôt. Lecture
alternative : les 2 robots construits, « comptés comme étant émigrés » au poids 5 (§ VIII.1),
combattraient les humains (1 robot tue 4 populations, § VI.5.1) : 8 humains morts, 2 robots morts,
J0 garde 2 humains ; avec « J0 C 3 R », les 10 humains et 2 robots mourraient (10 = 4 × 2,5), le
monde resterait avec 1 robot et deviendrait robotisé. P (Empereur) possède P0 robotisé : « P0 T 2 R
VI » est refusé ; lecture alternative (seuls les VC sont réservés au Robotron) : P0 gagnerait 1 VI.

R02 § III.1.5 pp. 7–8 : « seul un joueur robotron peut construire des robots sur un monde. Cela
implique nécessairement qu'il ait détruit toutes les populations humaines vivantes sur ce monde. En
effet des robots et des populations humaines ne peuvent coexister sur un même monde » ; § VI.5.1 p. 32 :
« Un robotron peut également construire directement des robots à partir de ses industries », « Enfin
le robotron est le seul à pouvoir à l'inverse construire des VC à partir de ses robots. Il peut
également construire des industries » ; la propriété spéciale du Robotron est « la robotisation »
(§ VI.5 p. 31). La phrase de § VIII.1 sur les robots construits « comptés comme étant émigrés » règle
leur place dans l'étape du poids 5 (lots R6 et R8, où d'autres robots ou populations peuvent arriver
au même tour), pas une robotisation par construction que § III.1.5 exclut ; le conflit entre robots et
humains, avec ses points (2 par population détruite), appartient à l'attaque de robots (lot R5). Le
texte de § VI.5.1 décrit les capacités du Robotron ; un autre propriétaire n'a ni la propriété spéciale
ni d'ordre de robots. Lectures alternatives écartées : conflit dès la construction sur un monde
humain ; transformations en industries, VI et VP ouvertes à tout propriétaire d'un monde robotisé.
Recommandation retenue selon la consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Robotron](robotron.md#r4--profil-robotron-construction1).

## NBL-D78 — Quantités de robots transformés (acceptée le 13 décembre 2026)

Dans `robotron-construction/1`, x désigne le nombre de robots transformés : il doit être pair pour
« T x R F_f », « T x R VI » et « T x R VP » (x/2 vaisseaux), multiple de 12 pour « T x R I » (x/12
industries). Sinon, l'ordre est refusé au dépôt et à la résolution (`robots_quantite_non_multiple`),
sans arrondi ni robot perdu. « C x R » accepte tout x positif (1 UP par robot).

M0 a 40 robots : « M0 T 13 R I » est refusé, et Léo peut redéposer « T 12 R I » (1 industrie, 28
robots restent). Lectures alternatives : arrondi inférieur avec perte du reste (1 industrie, 27
robots) ; arrondi inférieur sans perte (1 industrie, 28 robots, comme le refus suivi d'un ordre
corrigé, mais sans que le joueur le sache) ; « T 3 R VI » donnerait 1 VI pour 3 ou 2 robots.

R02 § VI.5.1 p. 32 : « les Robots du Monde m se Transforment en x/12 Industries », « en x/2 VC sur la
flotte f », « en x/2 VI », « en x/2 VP » ; aucun arrondi n'est donné. § IV.5 p. 20 : « Il n'est pas
possible de construire ½ industrie lors d'un tour et de la finir plus tard. » Le refus ne fait rien
perdre au joueur et l'avertit au dépôt ; un arrondi changerait silencieusement le nombre de robots
consommés. Lectures alternatives écartées : arrondi avec ou sans perte du reste. Recommandation
retenue selon la consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Robotron](robotron.md#r4--profil-robotron-construction1).

## NBL-D79 — Budget, main-d'œuvre et poids des ordres de robots (acceptée le 13 décembre 2026)

Dans `robotron-construction/1` :

- **Construction** : 1 UP par robot (une MP et un robot au travail par UP, comme toute
  construction), pris sur le budget commun du poids 3, fixé à l'ouverture : min(industries, robots,
  MP). Les robots construits rejoignent le monde au poids 5 (« comptés comme étant émigrés »), sans
  plafond (NBL-D76), et ne travaillent qu'à partir du tour suivant : à la mise au point d'une mine,
  ils comptent comme des migrants, ni ouvriers ni extracteurs.
- **Transformations du poids 3** (VC, VI, VP) : elles puisent dans les robots de l'ouverture, ne
  coûtent ni UP ni MP, et ne réduisent pas le budget du tour, fixé à l'ouverture ; les robots
  construits au même poids ne peuvent pas être transformés au poids 3.
- **Transformation en industries** (poids 6, avec les constructions d'industries) : elle puise dans
  les robots présents après le poids 5, robots construits compris.

M0 a 10 robots, 10 industries et 30 MP, et FM y stationne : « M0 C 10 VC FM » et « M0 T 8 R VI » sont
acceptés : 10 VC, 4 VI, 2 robots restent ; au tour suivant, le budget vaut 2. Lecture alternative
(budget après transformations) : min(10, 2, 30) = 2, et la construction de 10 VC est refusée. Mine
robotisée de capacité 2, 8 industries, 18 robots : « C 1 I », « C 1 R », « C 2 VI » emploient 8
ouvriers ; avec 2 extracteurs, il ne reste que 8 robots pour 9 industries, la base lève
(`industrie_et_main_d_oeuvre_miniere_hors_tranche`) et la garde refuse au dépôt ; si le robot
construit travaillait dès ce tour, le lot passerait. Avec « C 3 R » et « T 12 R I » sur un monde de
10 robots, 1 industrie de plus et 1 robot restent (10 + 3 − 12) ; lecture alternative (poids 6 sur les seuls robots de
l'ouverture) : refusé.

R02 § VI.5.1 p. 32 : « le coût d'un robot est de 1 UP » ; § VIII.1 pp. 46–47 : « 3. Constructions de
VC, VT, VI, VP, Robots, Espions et Technologies / Transformation de robots en VC, VI et VP » ; « Les
robots qui ont été construits en 3. sont également comptés comme étant émigrés » (poids 5) ; « 6.
Constructions d'industries » ; « Pour un poids donné l'ordre n'a plus d'importance » : les ordres du
poids 3 ne dépendent pas les uns des autres, d'où un budget et des robots disponibles fixés avant ce
poids. Les émigrants qui arrivent sur une mine ne travaillent pas au tour de leur arrivée dans la base
(migrants de `mines-conventions/1`) ; les robots construits, « comptés comme émigrés », suivent la même
règle. Lectures alternatives écartées : budget réduit par les transformations du même poids ; robots
construits transformables au poids 3 ou au travail dès leur tour ; transformation en industries au
poids 3. Recommandation retenue selon la consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Robotron](robotron.md#r4--profil-robotron-construction1).

## NBL-D80 — Un monde robotisé n'est jamais vidé, et limites de R3 revues (acceptée le 13 décembre 2026)

Dans `robotron-construction/1`, les transformations doivent laisser au moins un robot sur le monde
après le poids 3 et après le poids 6 : sinon, l'ordre est refusé au dépôt et levé à la résolution
(`monde_vide_apres_transformation_hors_tranche`) ; au-delà des robots disponibles,
`robots_insuffisants`. Aucun ordre du profil ne robotise un monde humain (NBL-D77) ni ne vide un
monde robotisé : l'ensemble des mondes robotisés reste celui de l'instantané, et seuls leurs robots
changent.

Conséquences pour deux limites de R3 (NBL-D76) :

- le refus au dépôt d'une émigration vers un monde vu robotisé lors d'un tour précédent reste exact :
  un monde robotisé le reste ; il sera à revoir avec R5 ou R6, qui feront varier l'ensemble ;
- la réserve des mines robotisées industrielles (industries plus 10 robots) n'est pas relâchée : les
  tours suivants sans ordre ne construisent rien, et la capacité minière peut monter jusqu'à 10. La
  construction de robots permet en revanche de la tenir : sur une mine de capacité 2, 8 industries,
  18 robots, « C 1 I » seul est refusé (19 robots requis), « C 1 I » avec « C 1 R » est accepté
  (19 robots, 9 industries). Transformer des robots d'une telle mine sous la réserve est refusé
  (`main_d_oeuvre_miniere_hors_tranche` au dépôt, `mine_robotisee_main_d_oeuvre_hors_tranche` à
  la résolution).

M0 a 10 robots : « M0 T 10 R VI » est refusé, même avec « M0 C 2 R » (le monde serait vide entre le
poids 3 et le poids 5). Lecture alternative : M0 donne 5 VI et devient un monde sans population,
donc neutre (§ VII.4 p. 44), avec ses industries et ses 5 VI ; Léo perdrait le monde et ses 20 points
par tour.

R02 § VII.4 p. 44 : « Un monde sans population est toujours neutre et ne peut être capturé sans
ajout de populations ou de robots » ; la base ne représente pas un monde possédé sans population
(`monde_vide_apres_emigration`, `emigration_videant_le_monde_hors_tranche` au dépôt). Le texte ne
dit pas si un Robotron peut vider un monde en transformant ses robots ; le refus garde la possession
et ne fait rien perdre au joueur, qui peut garder un robot. Lecture alternative écartée : monde
vidé, rendu neutre avec ses industries et protections. Recommandation retenue selon la consigne du
propriétaire du projet du 12 décembre 2026.
Voir [le Robotron](robotron.md#r4--profil-robotron-construction1).

## NBL-D81 — Garde du dépôt étendue aux ordres de robots (acceptée le 13 décembre 2026)

Dans `robotron-construction/1`, l'invariant de NBL-D70 vaut aussi pour les ordres de robots : un lot
accepté au dépôt ne fait jamais lever seul la résolution, ni à son tour ni aux tours suivants sans
ordre, hors information cachée (ordres des autres joueurs, monde non observé) et levées de la base
sans aucun ordre. Les règles de NBL-D77 à NBL-D80 sont vérifiées exactement par l'aperçu (mondes et
robots propres, publiés sans perte d'ouverture, NBL-D76). La garde (`combat_guard`) les compte
ensuite partout où un ordre de la base compte :

- VC transformés : apport à la flotte au poids 3, pour le tir (`tir_destruction_complete_hors_tranche`),
  les flottes vidées, le blocage et la capture ; VI et VP transformés : protections du monde ;
  « T x R I » : industries construites (blocage, main-d'œuvre minière) ;
- population changée (construits moins transformés) : tout ordre de robots sur un monde exposé au
  blocage IV.7 (flotte étrangère publiée) est refusé (`blocage_industriel_variable_hors_tranche`),
  comme une construction ; « C x R » entre dans le budget bloqué (`budget_sous_blocage_hors_tranche`)
  et dans le stock de MP au poids 13 (`quantite_chargement_mp_hors_tranche`) ; la capture
  incrémentale compte la population du monde robotisé après le lot (jamais prise, enveloppes D15) ;
- mine propre : main-d'œuvre du tour sur les robots de l'ouverture moins les transformés (les
  construits ne travaillent pas), réserve de NBL-D76 sur les robots après le lot, construits compris
  (`main_d_oeuvre_miniere_hors_tranche`).

Mesures (code final, chaque lot accepté rejoué seul sur les vrais rapports publiés puis trois tours
sans ordre) : voir [le Robotron](robotron.md#r4--profil-robotron-construction1) ; 0 levée d'un lot
seul hors information cachée sur plus de 20 000 lots de trois générateurs. Hors de ces tirages, rien
n'est promis.

Léo (M, Robotron) a FM (1 VC) en orbite de M0 (30 robots) avec FE (4 VC de Pierre) : « FM * FE » est
accepté (1 touche au plus) ; avec « M0 T 20 R FM », FM tire avec 11 VC et peut vider FE : le dépôt
refuse le lot (`tir_destruction_complete_hors_tranche`), que la base lèverait
(`combat_flotte_detruite_hors_tranche`). Lecture alternative : garde inchangée, les VC transformés
ignorés ; le tour entier serait bloqué à la résolution.

R02 ne connaît pas ces limites (NBL-D70) ; la garde ne change aucune règle et lit les mêmes entrées
que pour R2 et R3 (rapport publié, fiche, lot de l'auteur). Recommandation retenue selon la consigne
du propriétaire du projet du 13 décembre 2026 (invariant exigé pour ce profil).
Voir [le Robotron](robotron.md#r4--profil-robotron-construction1).

## NBL-D82 — Échange entre robots et populations, à l'arrondi inférieur (acceptée le 13 décembre 2026)

> **Amendée dans `complet/1` par NBL-D397.**

Dans `robotron-attaque/1`, R robots lancés sur un monde de P populations humaines (ou d'un monde
neutre peuplé) s'échangent en une seule fois : les robots tuent min(P, 4R) populations, les
populations détruisent min(R, ⌊P/4⌋) robots. S'il reste des robots, ils occupent le monde (NBL-D83) ;
sinon il reste P − 4R populations, ou personne si P = 4R. Aucun tirage, aucun reste fractionnaire.

10 robots contre 39 populations : 39 populations tuées, ⌊39/4⌋ = 9 robots détruits, le monde est pris
avec 1 robot. Lecture alternative (échange proportionnel, 39/4 = 9,75 arrondi à 10, ou combat par
tranches où le dernier robot meurt sous les 3 dernières populations) : aucun robot ne survit, le
monde est vidé et neutre, sans capture. 10 robots contre 45 populations : 40 populations tuées, les
10 robots détruits, 5 populations restent, comme dans les deux lectures.

R02 § VI.5.1 p. 31 : « 1 robot tue 4 populations et réciproquement 4 populations tuent 1 robot » ;
p. 32 : « Si à la fin du combat des populations contre les robots il reste des robots, le robotron
capture le monde ». Le texte donne un taux, pas d'arrondi ; « 4 populations tuent 1 robot » ne dit pas
qu'un groupe de 3 en tue un. L'arrondi inférieur suit l'usage du projet (D53, NBL-D78 : pas de
fraction de vaisseau ni de robot) et rend le résultat calculable au dépôt. Lectures alternatives
écartées : arrondi au plus proche ou supérieur ; combat tour par tour avec tirage. Recommandation
retenue selon la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](robotron.md#r5--profil-robotron-attaque1).

## NBL-D83 — Cibles de l'attaque et capture par les robots (acceptée le 13 décembre 2026)

Dans `robotron-attaque/1`, « F_f T x R » vise le monde d'orbite de la flotte au poids 14, après les
déplacements :

- **Monde humain d'autrui ou neutre peuplé** : échange de NBL-D82 ; s'il reste des robots, le
  Robotron prend le monde avec ses protections, industries et VI/VP, même sous des vaisseaux en guerre
  d'autres joueurs (évènement `capture_robots`, compté dans les captures du rapport) ; le monde
  devient robotisé et ne produit pas de MP au tour de la capture. Si les populations restent, le
  propriétaire est inchangé.
- **Monde robotisé d'un autre propriétaire** : conflit de robots de T07 (duel A4) : le plus grand nombre
  l'emporte et garde la différence ; à égalité, le monde est vidé et neutre.
- **Monde robotisé du Robotron** : les robots s'ajoutent (`renfort_robots`), sans conflit.
- **Monde neutre sans population** : les robots s'y posent tous et le prennent avec ses protections.
- **Monde humain du Robotron** : échange de NBL-D82 ; s'il reste des robots, le monde devient
  robotisé et reste au Robotron ; sinon, « il ne se passe rien » (§ VI.5.1 p. 32) : les humains
  survivants restent humains et croissent comme tels (30 humains contre 4 robots : 14 humains, puis
  16 après la croissance ; 32 points).
- **Monde vidé** (P = 4R ou égalité de robots) : neutre, sans population ni robot, protections
  conservées (`monde_vide_apres_attaque`).
- **Mine** : hors tranche (`attaque_robots_mine_hors_tranche`, au dépôt et à la résolution) : compteurs
  D08 et D09 et réserve de main-d'œuvre de NBL-D76 non tranchés pour un monde qui change de camp.

N7 est neutre, sans population, avec 2 VP : « FM T 2 R » de Léo lui donne N7 avec 2 robots et 2 VP. Lecture alternative : § VII.4 p. 44
interdit de capturer un monde sans population « sans ajout de populations ou de robots » ; si l'on
exigeait des populations à tuer, N7 resterait neutre et les 2 robots seraient perdus. Sur E0 (Pierre,
8 humains, FE de Pierre en guerre en orbite) : « FM T 4 R » prend E0 avec 2 robots ; lecture
alternative (la capture ordinaire, § VII.4, exige qu'aucun autre joueur n'ait de vaisseau en
guerre) : E0 resterait à Pierre avec 2 robots, ou neutre.

R02 § VI.5.1 p. 32 : « le robotron capture le monde s'il ne le possédait déjà », « augmenter le nombre
de robots qu'il possède sur un monde », exemple 60 contre 40 ; § VII.4 p. 44 : « Un robotron peut
capturer un monde avec ses protections s'il réussit à faire une attaque de robots […] Et cela même si
d'autres joueurs ont des vaisseaux en guerre », « Un monde sans population est toujours neutre et ne
peut être capturé sans ajout de populations ou de robots » (les robots lancés sont un tel ajout) ;
§ VII.4 p. 45 : « un monde entièrement robotisé n'est pas automatiquement capturé par le robotron qui a
robotisé ce monde » se lit pour un monde robotisé d'autrui (NBL-D74) : rien ne le prend hors d'une
attaque réussie. Lectures alternatives écartées : attaque d'un monde vide sans effet ; attaque de son
propre monde humain refusée (le Robotron n'aurait aucun moyen de robotiser ses mondes de départ,
NBL-D77) ; mines admises dès ce lot. Recommandation retenue selon la consigne du propriétaire du projet
du 13 décembre 2026.
Voir [le Robotron](robotron.md#r5--profil-robotron-attaque1).

## NBL-D84 — Deux points par population humaine tuée (acceptée le 13 décembre 2026)

Dans `robotron-attaque/1`, le Robotron gagne 2 points par population humaine tuée par ses robots au
tour, quel que soit le propriétaire du monde, le sien compris, sous le motif privé
`populations_detruites`, publié à chaque tour, même à zéro, et seulement pour le Robotron. Les robots
détruits (d'un autre propriétaire ou les siens) ne rapportent rien ; les 20 points par monde robotisé
(NBL-D74) se comptent après la mise au point, mondes pris au tour compris.

Léo lance 10 robots sur E0 (39 humains de Pierre) : +78 points, puis +20 par tour tant qu'il garde E0.
S'il lance 60 robots sur le monde robotisé (40 robots) d'Inès : 0 point au titre des populations ;
lecture alternative (un robot est une population pour le score, § III.1.5 : « trois types de
population ») : +80. Robotiser son propre monde de 12 humains avec 4 robots : +24 ; lecture
alternative : rien pour ses propres populations.

R02 § VI.5 p. 31 : « 2 points par population détruite » ; § IV.4 p. 18 : « les robots ne sont pas pris
en compte dans ce total » des populations ; l'objectif du Robotron est « de tuer le plus de
populations possible ». Le texte ne distingue pas le propriétaire des populations tuées. Lectures
alternatives écartées : robots détruits comptés comme populations ; populations propres exclues.
Recommandation retenue selon la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](robotron.md#r5--profil-robotron-attaque1).

## NBL-D85 — La flotte qui attaque (acceptée le 13 décembre 2026)

Dans `robotron-attaque/1`, « F_f T x R » est un ordre exclusif du Robotron (`attaque_robots_reservee_au_robotron`
sinon), sur une flotte qu'il possède (`attaque_robots_flotte_invalide`) :

- x est pair (`robots_quantite_non_multiple`, comme NBL-D78) et x/2 ne dépasse pas les VC de la flotte
  au poids 14 (`vc_d_attaque_insuffisants`) ;
- les VC perdus sous le feu du poids 14 sont pris d'abord sur les x/2 qui devaient se transformer :
  la flotte lance 2 × max(0, x/2 − VC perdus) robots ;
- la flotte doit garder au moins un vaisseau (`attaque_robots_flotte_videe_hors_tranche`) et ne porter
  aucune MP (`attaque_robots_cargaison_hors_tranche`) : une enveloppe vide en orbite d'un monde qui
  change de camp, et sa cargaison, relèvent de D15 et D19, non tranchés ici ;
- l'attaque est une agression contre le propriétaire du monde, qui déclenche ses tirs conditionnels
  (« ? F_f ») au même poids ; elle ne l'est pas contre un monde neutre ni contre soi.

FM (6 VC, 1 VT) dépose « FM T 8 R » et Pierre lui fait perdre 2 VC : FM lance 4 robots et garde 2 VC
et 1 VT. Lecture alternative (pertes prises sur les VC qui ne se transforment pas) : 8 robots lancés,
plus aucun VC. « FM T 12 R » sur FM (6 VC, 0 VT) est refusé au dépôt ; lecture
alternative : FM devient une enveloppe vide en orbite d'un monde qui change de camp.

R02 § VI.5.1 p. 31 : « ses flottes qui transforment 1 VC en deux robots » ; p. 32 : « ce sont les
vaisseaux qui devaient se transformer en robots qui seront détruits en premier » ; § VII.1.3 p. 39 :
« Est considéré comme une agression tout tir ou une attaque de robots » ; § VIII.1 p. 47 : attaques de
robots au poids 14, conflits résolus après les déplacements. Lectures alternatives écartées : x
impair arrondi ; flotte vidée admise ; perte répartie. Recommandation retenue selon la consigne du
propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](robotron.md#r5--profil-robotron-attaque1).

## NBL-D86 — Plusieurs attaquants, autres classes et Missionnaire (acceptée le 13 décembre 2026)

Dans `robotron-attaque/1` :

- plusieurs flottes du même Robotron sur un même monde additionnent leurs robots avant l'échange ;
- deux joueurs qui lancent des robots sur un même monde au même tour sont hors tranche
  (`attaques_robots_concurrentes_hors_tranche`, levée de la résolution) : le dépôt ne peut pas le
  prévoir (ordres d'autrui : information cachée de NBL-D70) ; *réglée par le lot I* (NBL-D201) : conflit A4
  entre les robots lancés, puis les survivants contre les populations ;
- populations des autres classes : la base de la chaîne n'admet ni Missionnaire ni convertis, ni
  population spécialisée (classes Empereur, Antiquaire et Robotron seulement) ; convertis et martyrs
  (NBL-D61, NBL-D66) restent hors tranche, et les populations de l'Empereur se comptent sur ses mondes
  humains après l'attaque.

Léo lance 6 robots depuis FM et 4 depuis FN sur E0 (39 humains) : 10 robots, E0 pris avec 1 robot.
Lecture alternative (une seule attaque par monde et par tour, la seconde refusée) : seuls les 6
robots de FM combattent, tuent 24 populations et meurent tous ; E0 reste à Pierre avec 15 humains.

R02 § VI.5.1 p. 32 : « On regarde le nombre de robots largués pour l'attaque » (un nombre par
attaquant) ; A4 traite plusieurs forces de robots mais pas plusieurs attaquants contre des humains.
Lectures alternatives écartées : une attaque par monde ; conflit à trois voies entre deux
Robotrons et les humains, à trancher avec un lot multi-Robotron. Recommandation retenue selon la
consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](robotron.md#r5--profil-robotron-attaque1).

## NBL-D87 — Ensemble robotisé variable, limites de R3 et R4 revues, visibilité (acceptée le 13 décembre 2026)

Dans `robotron-attaque/1`, les mondes robotisés entrent dans l'ensemble (capture, robotisation de son
propre monde) ou en sortent (monde vidé) par les seules attaques du tour ; le point de reprise
l'accepte pour les mondes d'orbite des attaques du lot gelé et refuse tout autre changement. Un monde
robotisé n'est jamais neutre : l'égalité de robots le vide (NBL-D83), si bien que
`monde_robotise_neutre_hors_tranche` reste un refus de l'instantané.

Limites de R3 et R4 revues :

- le refus au dépôt d'une émigration vers un monde vu robotisé, même lors d'un tour précédent, est
  maintenu : un tel monde a pu être vidé depuis, mais l'accepter arrêterait le tour entier dans le cas
  le plus probable, où il est encore robotisé (revue de R5). Lecture alternative écartée : accepter
  sous condition et lever à la résolution si le monde est encore robotisé (information cachée) ; le
  refus est prudent et ne révèle rien que le joueur n'ait déjà vu ;
- un monde observé humain au tour courant peut être robotisé au poids 14 du même tour, après
  l'émigration du poids 5 : sans effet sur le dépôt ;
- les robots arrivés au poids 14 ne travaillent pas sur une mine (les mines sont hors tranche) et ne
  changent pas le budget du tour.

Visibilité : la capture, les robots et la population du monde sont publiés au tour suivant à qui voit
le monde à la fin du tour, selon NBL-D75 ; la capture figure dans les captures du rapport de ceux qui
la voient. Le motif `populations_detruites` est privé (rapport du Robotron). Les évènements d'attaque,
de populations tuées et de robots détruits ne sont pas publiés en tant que tels, comme les pertes au
combat.

Pierre voit au tour 3 E0 robotisé, à Inès (40 robots, NBL-D74) ; au tour 4, Léo y lance 40 robots
et le vide : au tour 5, « E 2 N » de Pierre vers E0, non revu, est accepté avec une condition et
capture E0 neutre. Lecture alternative (R3 inchangé) : refusé au dépôt d'après une observation périmée.

R02 § VII.4 p. 44 ; § IV.4 p. 18 ; NBL-D75 et NBL-D76. Recommandation retenue selon la consigne du
propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](robotron.md#r5--profil-robotron-attaque1).

## NBL-D88 — Garde du dépôt étendue à l'attaque de robots (acceptée le 13 décembre 2026)

Dans `robotron-attaque/1`, l'invariant de NBL-D70 et NBL-D81 vaut pour l'attaque de robots : un lot
accepté ne fait jamais lever seul la résolution, à son tour ni aux tours suivants sans ordre, hors
information cachée (ordres des autres joueurs, monde non observé) et levées de la base sans ordre.
L'issue dépend de la population au poids 14, que le joueur ne connaît pas exactement (pertes
d'ouverture, émigrations) : la garde ne refuse que ce qui peut lever pour une population quelconque,
au pire de ce qu'il connaît.

- **VC du poids 14 au plus bas** : VC publiés de la flotte, plus constructions de VC, robots
  transformés en VC et VC reçus d'une flotte propre, moins sondages, retraits et touches possibles
  des tirs connus : x/2 au-delà, `vc_d_attaque_insuffisants` ; flotte vidée au pire,
  `attaque_robots_flotte_videe_hors_tranche` ; MP à bord ou chargées au poids 13,
  `attaque_robots_cargaison_hors_tranche` ;
- **Blocage IV.7** : sur un monde industriel exposé (flotte étrangère publiée avec des VC), la prise
  ou la population changée modifierait le relevé du blocage : refus
  (`blocage_industriel_variable_hors_tranche`) ;
- **Enveloppes** : une flotte étrangère sans vaisseau publiée, ou une flotte propre vidée au pire, en
  orbite du monde attaqué : refus (`capture_en_orbite_hors_tranche`), D15 n'étant pas tranché pour un
  monde qui change de camp au poids 14 ;
- **Autres ordres** : mines, classe, parité et flotte sont refusés par l'aperçu (NBL-D83, NBL-D85).

E0 (Pierre, 30 humains, 2 industries) a FE (Pierre, 2 VC) en orbite : « FM T 10 R » de Léo est refusé
(blocage) ; sans industrie, il est accepté et ses trois issues (prise, humains restants, monde vidé)
se résolvent. Lecture alternative : garde inchangée ; le tour entier lèverait à la résolution.

R02 ne connaît pas ces limites (NBL-D70). Mesures : voir [le Robotron](robotron.md#r5--profil-robotron-attaque1).
Recommandation retenue selon la consigne du propriétaire du projet du 13 décembre 2026 (invariant
exigé pour ce profil).

## NBL-D89 — Main-d’œuvre d’une mine selon D13 dans les profils du blocage (acceptée le 13 décembre 2026)

Périmètre : tout profil pour lequel `blockade_supported` est vrai et qui n’a
pas D13 (`local_mining_workforce_supported` faux) : `blocage-industriel/1`,
`pilote-ordinaire/3` à `/5`, `mines-conventions/1`, `tirs-concentres/1`,
`tirs-protections/1`, `tirs-protections-mixtes/1`, `sondage-cargaison/2`,
`flottes-videes/1`, `embuscade-orbite/1`, `annulation-embuscade/1`,
`nommage-mondes/1` et les profils Robotron `robotron-combat/1`,
`robotron-robots/1`, `robotron-construction/1` et `robotron-attaque/1`. Les
profils dotés de D13 (v6, v7, `rapport-chargements-mp/1`, Missionnaire M3 à
M7, etc.) ne changent pas. `mine_workforce_settlement_supported` vaut
`local_mining_workforce_supported` ou `blockade_supported`.

À la mise au point, l’extraction et les industries actives d’une mine possédée
suivent NBL-D13 : la main-d’œuvre est la population après l’émigration (départs
déduits au poids 5, arrivants compris) et les naissances du tour, moins les
ouvriers des autres tâches ; les industries actives valent
`min(industries, MP, population − ouvriers − MP extraites)`, moins le blocage
relevé (NBL-D55). Dans les profils Robotron, les robots construits au tour ne
travaillent pas (NBL-D79). Cela remplace les refus
`industrie_et_main_d_oeuvre_miniere_hors_tranche`, `emigration_et_mine_hors_tranche`
et `croissance_et_main_d_oeuvre_miniere_hors_tranche`. D09 (tour de prise) ne
change pas ; la prise ordinaire d’une mine reste refusée là où D09 manque (P5).

Le reste du profil ne change pas : le rapport ne publie pas l’activité
(`IndustryMineDetails`), l’aperçu ne la lit pas, et le budget d’ouverture reste
`min(industries, population, MP)` moins le blocage du poids 1, que l’activité
publiée ne limite pas (comme dans NBL-D55). L’instantané admet toute activité
entière d’une mine jusqu’à son maximum, au lieu du seul maximum moins le blocage
de son orbite.

A0, mine d’A de capacité 1 au compteur 1, a 10 industries, 5 habitants
(plafond 5), 3 MP et 1 VI ; B y a 10 VC en guerre. Au tour 4, l’activité tombe à
0 et A0 extrait 1 MP (4 MP), comme avant. Au tour 5 sans ordre, autrefois refusé,
5 habitants dont 1 à l’extraction laissent 4 industries possibles, toutes
bloquées : activité 0, 5 MP, comme dans `mines-population-locale/1`. Dans
`mines-conventions/1`, A0 (capacité 5, 1 industrie, 6 habitants au plafond,
5 MP) envoie 1 émigrant vers N : 5 habitants, 1 UP d’émigration, 4 MP extraites,
9 MP et 0 industrie active, au lieu de `emigration_et_mine_hors_tranche` ; au
tour suivant, A peut encore engager 1 UP sur A0. Dans `blocage-industriel/1`,
sans D08, une mine de 7 habitants (plafond 8, capacité 10, sans industrie)
compte sa naissance et extrait 8 MP, comme `mines-conventions/1`, au lieu de
`croissance_et_main_d_oeuvre_miniere_hors_tranche`.

Un tour déjà résolu donne exactement le même résultat : les trois refus
levaient dès que migrants, naissances ou extraction auraient changé l’extraction
ou l’activité, et l’ancien calcul encadre celui de D13. Seuls des tours
autrefois refusés, sans résultat officiel, se résolvent. Le fuzz différentiel
contre `origin/main`, dans des processus séparés, le vérifie sur 25 600
galaxies (aucun tour résolu ni autre refus changé), et 13 366 résolutions
d’`origin/main` sont décodées par le codec des points de reprise et recalculées
à l’identique. Dans les 17 profils concernés mesurés, aucun refus de
main-d’œuvre minière ne reste et aucun refus sans ordre après un tour résolu
(164 sur 1 000 ou 600 galaxies par profil avant P4) ; les 211 refus de ces codes
dus à des lots acceptés au dépôt sont levés. Voir
[la parité dépôt-résolution](parite-depot-resolution.md#p4--nbl-d89-réalisé).

La garde du dépôt de Robotron (NBL-D70, NBL-D81, NBL-D88) refuse encore
(`main_d_oeuvre_miniere_hors_tranche`) des lots que la base résout désormais,
et la réserve d’une mine robotisée industrielle (NBL-D76) reste exigée : ces
refus deviennent seulement prudents.

Lectures alternatives : (a) D13 entier, avec l’activité publiée au rapport et
limitant le budget suivant : le rapport des tours déjà résolus changerait de
format (`ActiveIndustryMineDetails`), d’où de nouvelles versions de profil, et
l’aperçu de ces versions devrait lire une activité que les rapports antérieurs
ne publient pas ; (b) de nouvelles versions `…/2` avec le présent calcul :
elles laisseraient les parties en cours sur ces refus sans rien protéger.
Limite retenue : dans ces profils, une mine dont tous les habitants ont extrait
garde au tour suivant `min(industries, population, MP)` UP, alors qu’un profil
doté de D13 la limite à l’activité publiée. Cet écart à R02 (§ VIII.1 p. 47 : « on
détermine le nombre d’industries actives le tour suivant ») est retenu, selon la consigne
du propriétaire du projet du 12 décembre 2026 : sans lui, ces tours restaient refusés et
la partie bloquée ; le corriger exige un nouveau format publié, donc de nouvelles versions
de profil. Dans les profils Robotron, les arrivants humains travaillent dès le tour (D13)
et les robots construits non (NBL-D79) ; les deux ne coexistent jamais sur un monde
(NBL-D77). Dans ces profils, une partie des anciens refus devient
`mine_robotisee_main_d_oeuvre_hors_tranche` (réserve de NBL-D76), qui reste un refus.

R02 § III.1.6, p. 8 (les habitants occupés ne travaillent pas à la mine),
§ VIII.1, pp. 46–47 (émigration avant la mise au point ; croissance, extraction
puis industries actives) ; NBL-D08, NBL-D13, NBL-D55, NBL-D79. Politique de
version de NBL-D55 (correction sur place des refus du moteur), validée par le
propriétaire du projet le 13 décembre 2026.

## NBL-D90 — Qui émigre des robots, et à quel coût (acceptée le 13 décembre 2026)

Dans `robotron-emigration/1`, « M_m E x R M_n » (`emigrer_robots`, poids 5) est admis pour le
propriétaire d'un monde robotisé, quelle que soit sa classe (un Empereur qui possède un monde robotisé,
NBL-D74, y compris), vers un monde voisin (`emigration_source_ou_liaison_invalide` sinon) :

- la source doit être robotisée (`emigration_robots_monde_humain` sinon : un monde humain n'a pas de
  robots, § III.1.5 p. 8) ;
- 1 UP par robot émigré, pris sur le budget commun du poids 3 fixé à l'ouverture, min(industries,
  robots, MP) (NBL-D79), avec les constructions du monde (`budget_connu_insuffisant` au dépôt) ;
- les robots appartiennent au propriétaire du monde de départ ;
- « E x N » depuis un monde robotisé, qui n'a pas de population non convertie, devient un ordre
  invalide (`emigration_non_convertis_monde_robotise`, au dépôt et à la résolution) ; le refus
  `emigration_de_robots_hors_tranche` de NBL-D76 est levé dans ce profil et reste inchangé ailleurs.

Pierre (Empereur) possède E1, robotisé (6 robots, 3 industries, 4 MP) : « E1 E 2 R N2 » est accepté,
coûte 2 UP et prend N2, neutre et vide, à Pierre avec 2 robots. Lecture alternative (ordre réservé au
Robotron, comme l'attaque, NBL-D85, et la construction, NBL-D77) : refusé, et les robots d'E1 ne
servent qu'à faire fonctionner ses industries. « E1 E 2 N N2 » est invalide ; lecture alternative
(« E x N » lu comme « E x P », le programme choisissant le type de population) : 2 robots émigrés.

R02 § IV.2 p. 14 : « Cette opération coûte 1 UP par population émigrée », « Il est possible d'émigrer
tous les types de populations, aussi bien des populations normales que des convertis ou des robots » ;
p. 15 : « M_m E x R M_n le Monde m Emigre x Robots sur le Monde n » ; § VIII.1 p. 46 : « Les robots
appartiennent au propriétaire du monde d'où il vient, pas forcément au robotron qui les a créés ». Le
texte réserve au Robotron la construction de robots et leur transformation en VC, jamais leur
émigration. Lectures alternatives écartées : émigration réservée au Robotron ; coût nul (les robots ne
sont pas des populations, § IV.4). Recommandation retenue selon la consigne du propriétaire du projet
du 13 décembre 2026.
Voir [le Robotron](robotron.md#r6--profil-robotron-emigration1).

## NBL-D91 — Le monde de départ n'est jamais vidé (acceptée le 13 décembre 2026)

Dans `robotron-emigration/1`, les robots émigrés partent au poids 5 des robots restés après les
transformations du poids 3, avant toute arrivée ; comme pour les transformations (NBL-D80), le monde de
départ doit en garder au moins un :

- au-delà des robots restés, `robots_insuffisants` ; exactement tous, `monde_vide_apres_emigration_de_robots_hors_tranche`
  (au dépôt et à la résolution) ;
- les robots construits au poids 3 rejoignent le monde au poids 5 après les départs (« comptés comme
  étant émigrés ») : ils ne peuvent ni partir ni compter pour la réserve d'un robot ;
- les robots arrivés sur un monde robotisé propre (NBL-D92) et les robots construits s'ajoutent avant
  le poids 6 : la transformation en industries (`T x R I`) peut y puiser, le monde gardant toujours au
  moins un robot.

R2 (4 robots, 4 industries, 4 MP) : « R2 E 3 R N2 » laisse 1 robot ; « R2 E 4 R N2 » est refusé ;
« R2 T 2 R VP », « R2 C 1 R » et « R2 E 2 R N2 » aussi : les 2 robots restés après le poids 3 partent
tous, et le robot construit n'arrive qu'ensuite. Lecture alternative (robots construits comptés avant
les départs) : ce dernier lot laisserait 1 robot. Autre lecture alternative (monde vidé admis, il
devient neutre et sans robot, comme après une égalité de NBL-D83) : R2 serait perdu par le propre ordre
de son propriétaire.

R02 § VIII.1 p. 46 : constructions au poids 3, émigration au poids 5, « Les robots qui ont été
construits en 3. sont également comptés comme étant émigrés » ; § VII.4 p. 44 : « Un monde sans
population est toujours neutre ». Lecture retenue : la plus prudente, qui ne fait jamais perdre un
monde par ses propres ordres (NBL-D80). Recommandation retenue selon la consigne du propriétaire du
projet du 13 décembre 2026.
Voir [le Robotron](robotron.md#r6--profil-robotron-emigration1).

## NBL-D92 — Arrivée sur un monde robotisé propre ou sur un monde neutre (acceptée le 13 décembre 2026)

Dans `robotron-emigration/1`, l'émigration de robots est « traitée comme une attaque de robots sur le
monde où ils arrivent », résolue au poids 5, après les émigrations de populations et avant l'arrivée
des robots construits :

- **Monde robotisé du même propriétaire** : renfort ; les robots s'ajoutent, sans plafond ni
  surpopulation (NBL-D76), et le monde ne change pas de camp (`renfort_robots`).
- **Monde neutre, peuplé** : échange de NBL-D82 avec ses populations au poids 5 (la croissance du
  tour vient après) : min(P, 4R) populations tuées, min(R, ⌊P/4⌋) robots détruits. S'il reste des robots, le
  propriétaire du monde de départ prend le monde avec ses protections, « même si d'autres joueurs ont
  des vaisseaux en guerre » (`capture_robots`, dans les captures du rapport) ; il est robotisé et n'est
  plus pris par la capture ordinaire (NBL-D76). Sinon il reste neutre, avec les populations qui
  restent, ou vide (`monde_vide_apres_emigration_de_robots`).
- **Monde neutre vide** : pris avec tous les robots, comme une attaque (NBL-D83).
- **Plafond et surpopulation** : aucun pour les robots (NBL-D76), ni au départ ni à l'arrivée ; un
  monde pris garde son plafond pour la suite.

Léo émigre 3 robots de R0 sur N4, neutre : avec 9 ou 10 humains, il tue tout, perd 2 robots et prend
N4 avec 1 robot et ses 2 VP ; avec 12 humains, N4 reste neutre et vide ; avec 13, il garde 1 humain.
Sous une flotte en guerre de Pierre, la résolution prend N4 de la même façon, mais la garde du dépôt
refuse l'ordre dès qu'une flotte étrangère est publiée sur l'orbite (NBL-D95). Lecture alternative (émigration ordinaire, § IV.2 : les
émigrants s'ajoutent aux populations) : N4 serait pris avec 12 ou 13 habitants mêlant robots et
humains, ce que § III.1.5 interdit. Autre lecture alternative (capture ordinaire, § VII.4, qui exige
qu'aucun autre joueur n'ait de vaisseau en guerre) : N4 resterait neutre sous la flotte de Pierre. « R0
E 4 R R2 » porte R2 de 3 à 7 robots, même au-delà de son plafond de 5 ; lecture alternative (marge de
dix habitants des émigrations humaines) : sans effet ici, refus au-delà du plafond plus 10.

R02 § IV.2 p. 14 ; § VII.4 p. 44 : « L'émigration de robots est traitée comme une attaque de robots.
Le monde ne peut être capturé que si les robots émigrés détruisent toute la population et qu'au moins
un robot survit. Et cela même si d'autres joueurs ont des vaisseaux en guerre sur ce monde » ;
§ VI.5.1 p. 32 (renfort) ; § III.1.5 p. 7 (les robots dépassent le plafond). Recommandation retenue
selon la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](robotron.md#r6--profil-robotron-emigration1).

## NBL-D93 — Arrivées hors tranche (acceptée le 13 décembre 2026)

Dans `robotron-emigration/1`, sont refusés au dépôt et levés à la résolution
(`UnsupportedScenario`) :

- **monde humain du même joueur** (`emigration_robots_monde_humain_hors_tranche`) : la robotisation
  de son propre monde se fait par l'attaque (NBL-D83) ; au poids 5, elle croiserait les émigrations
  humaines, le budget et la surpopulation du monde ;
- **monde d'un autre joueur, humain ou robotisé** (`emigration_robots_monde_d_autrui_hors_tranche`) :
  une prise au poids 5, avant les ordres du propriétaire (constructions d'industries, chargements,
  tirs conditionnels), et le duel de T07 contre ses robots relèvent d'un lot ultérieur ;
- **mines**, au départ ou à l'arrivée (`emigration_robots_mine_hors_tranche`) : réserve de NBL-D76 et
  compteurs D08 et D09, comme l'attaque (NBL-D83) ;
- **trou noir** (`emigration_trou_noir_hors_tranche`) ;
- **monde d'arrivée non observé au tour** (`emigration_robots_monde_non_observe_hors_tranche`, dépôt
  seulement) : il peut appartenir à un autre joueur, être une mine ou être robotisé ;
- **robots et populations vers un même monde** (`emigration_robots_et_populations_hors_tranche`), et
  **plusieurs joueurs** qui y émigrent des robots ou des populations au même tour
  (`emigrations_robots_concurrentes_hors_tranche`, à la résolution : ordres d'autrui, information
  cachée de NBL-D70) : § IV.2 désigne le nouveau propriétaire au plus grand nombre d'émigrants, sans
  dire comment robots et humains s'y comptent.

Léo, sur R0, voit E0 à Pierre (12 humains) : « R0 E 4 R E0 » est refusé ; lecture alternative (attaque
au poids 5) : 4 robots tuent 12 humains, perdent 3 robots et prennent E0 avec 1 robot avant que Pierre
n'y construise. Sur S0, robotisé d'Inès (5 robots) : refusé ; lecture alternative (duel de T07) :
« R0 E 6 R S0 » prendrait S0 avec 1 robot. Sur RH, son monde humain (8 humains) : refusé ; lecture
alternative : « R0 E 2 R RH » le robotise.

R02 § IV.2 p. 14 ; § VI.5.1 p. 32 ; § VII.4 p. 44. Les lectures alternatives (fidèles au texte) sont
renvoyées à un lot ultérieur pour garder ce lot petit. Recommandation retenue selon la consigne du
propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](robotron.md#r6--profil-robotron-emigration1).

## NBL-D94 — Visibilité, travail et points des robots émigrés (acceptée le 13 décembre 2026)

Dans `robotron-emigration/1` :

- **Visibilité** : comme des populations émigrées, les robots renseignent leur propriétaire sur le
  monde d'arrivée au tour suivant, qu'il soit pris ou non ; la prise se voit comme une capture
  ordinaire (NBL-D75) ; les évènements d'émigration, de populations tuées et de robots détruits ne
  sont pas publiés en tant que tels (NBL-D87).
- **Travail** : les robots émigrés ne travaillent pas au tour de leur arrivée, comme les robots
  construits (NBL-D79, D13) : le budget du poids 3 est fixé à l'ouverture et les mines sont hors
  tranche (NBL-D93), si bien que la règle n'a aujourd'hui aucun effet. Un monde pris au poids 5 ne
  produit rien au tour : ses ordres, déposés avant la prise, sont refusés au dépôt (monde non possédé).
- **Points** : 2 points par population humaine tuée, au seul Robotron, sous le motif privé
  `populations_detruites` (NBL-D84), cumulé avec ses attaques ; un autre propriétaire ne gagne rien
  pour les humains que tuent ses robots ; les 20 points par monde robotisé (NBL-D74) comptent le monde
  pris dès la mise au point du tour.

Léo tue 9 humains de N4 par émigration et 12 par attaque au même tour : +42 points, puis +20 par tour
tant qu'il garde N4. Pierre émigre 2 robots d'E1 sur N5 (8 humains) : N5 est vidé et reste neutre, sans point
pour lui ; lecture alternative (2 points pour tout propriétaire de robots) : +16, contraire à § VI.5, qui donne ces points
à la seule classe Robotron. Lecture alternative du travail (les robots arrivés travaillent dès
l'arrivée, comme les humains de D13) : sans effet dans ce profil.

R02 § IV.2 p. 14 : les émigrés « vont rapporter ce qui s'y passe le tour suivant au joueur qui les a
envoyées » ; § VI.5 p. 31 ; § VIII.1 p. 46. Recommandation retenue selon la consigne du propriétaire
du projet du 13 décembre 2026.
Voir [le Robotron](robotron.md#r6--profil-robotron-emigration1).

## NBL-D95 — Garde du dépôt étendue à l'émigration de robots (acceptée le 13 décembre 2026)

Dans `robotron-emigration/1`, l'invariant de NBL-D70, NBL-D81 et NBL-D88 vaut pour l'émigration de
robots : un lot accepté ne fait jamais lever seul la résolution, à son tour ni aux tours suivants sans
ordre, hors information cachée (ordres des autres joueurs, monde non observé) et levées de la base sans
ordre. L'aperçu refuse ce qui est hors tranche d'après le rapport publié (NBL-D93) ; la garde ajoute :

- **Budget et MP** : les robots émigrés sont une dépense du poids 3, comptée avec les constructions
  (blocage, MP chargées, surpopulation) ;
- **Population changée** : départs et renforts changent la population de la source et d'un monde
  robotisé propre ; ils sont pris en compte pour le blocage IV.7 (`emigration_et_blocage_hors_tranche`
  sur un monde exposé, au départ comme à l'arrivée) et pour la capture ordinaire des tours suivants ;
- **Monde neutre d'arrivée** : selon sa population au poids 5, qu'il ne connaît pas exactement (pertes
  d'ouverture, croissance), le joueur prend le monde ou non ; une flotte étrangère publiée sur l'orbite
  (blocage IV.7 d'un monde qui change de camp, enveloppe D15), ou une flotte propre vidée au pire par le
  lot, rendraient une des issues non qualifiée : refus (`capture_en_orbite_hors_tranche`).

N4 neutre (9 humains) porte FE, flotte de Pierre : « R0 E 3 R N4 » est refusé ; sans FE, il est
accepté et ses trois issues (prise, humains restants, monde vidé) se résolvent. Lecture alternative :
garde inchangée ; le tour entier lèverait à la résolution, ou la prise sous une flotte étrangère serait
tranchée sans règle.

R02 ne connaît pas ces limites (NBL-D70). Mesures : voir [le Robotron](robotron.md#r6--profil-robotron-emigration1).
Recommandation retenue selon la consigne du propriétaire du projet du 13 décembre 2026 (invariant
exigé pour ce profil).

## NBL-D96 — Construction de la bombe (acceptée le 13 décembre 2026)

Dans `robotron-bombe/1`, « F_f C BOMBE » (`construire_bombe`, poids 15, non exclusif) est admis pour
toute classe du profil (Empereur, Antiquaire, Robotron), sur une flotte de l'auteur, sans cible ni
quantité :

- au poids 15, après les combats, la flotte transforme 25 de ses VC en une bombe qu'elle transporte
  ensuite (`F#`) ; avec moins de 25 VC à ce poids (pertes au combat comprises), l'ordre est sans effet
  (`vc_insuffisants_au_poids_15`), sans levée ; au dépôt, la garde refuse une flotte dont les VC connus
  au poids 15 n'atteignent pas 25 (`vc_de_bombe_insuffisants`) ;
- une flotte transporte une bombe au plus : construire sur une flotte porteuse est invalide
  (`bombe_deja_transportee`), sauf si elle largue la sienne au même tour ; deux constructions sur une
  flotte au même tour aussi (`constructions_de_bombe_multiples`) ;
- une flotte que la construction viderait (25 VC, aucun VT : enveloppe vide de D15 sur son orbite) ou
  dont la cargaison de MP dépasserait la place restante (délestage de D19) est hors tranche
  (`bombe_flotte_videe_hors_tranche`, `bombe_cargaison_hors_tranche`), refusée au dépôt ;
- une bombe construite au poids 15 ne se largue qu'à un tour suivant (`bombe_absente`).

Pierre (Empereur) a FE, 30 VC en orbite de N : « FE C BOMBE » laisse 5 VC et une bombe ; au tour
suivant, « FE L BOMBE » rase N. Avec 25 VC exactement, l'ordre est refusé au dépôt ; lecture
alternative (le texte conseille « prévoyez au moins un vaisseau de plus que nécessaire », sans
interdire) : la flotte devient une flotte vide porteuse, que D15 attribuerait ou neutraliserait. Une
seconde lecture alternative du poids (la bombe existe dès le poids 15 et se largue au même tour) est
écartée : le largage est au poids 14, avant la construction.

R02 § VII.1.4 p. 39 : « Pour construire la bombe, il faut transformer 25 VC se trouvant sur une flotte en
bombe. La flotte transporte alors la bombe » ; « La construction de la bombe n'est pas exclusive elle. Si
vous voulez que votre flotte n'ait pas de problème, prévoyez au moins un vaisseau de plus que nécessaire.
En effet la construction de la bombe diminue de 25 VC le nombre de VC de la flotte » ; § VIII.1 p. 47 :
« 15. Constructions des bombes ». Le texte ne dit pas combien de bombes une flotte transporte ; la
notation `F#102` n'en compte pas. Recommandation retenue selon la consigne du propriétaire du projet du
13 décembre 2026.
Voir [le Robotron](robotron.md#r7--profil-robotron-bombe1).

## NBL-D97 — Largage de la bombe (acceptée le 13 décembre 2026)

Dans `robotron-bombe/1`, « F_f L BOMBE » (`larguer_bombe`, poids 14, exclusif) est admis pour toute
classe du profil, sur une flotte de l'auteur qui transporte une bombe à l'ouverture
(`bombe_absente` sinon) :

- la bombe tombe sur le monde d'orbite de la flotte, au poids 14 avec les autres actes de combat, après
  les tirs ; la flotte la largue même vide, même sous le feu au même tour ;
- le largage n'est pas une agression : il ne déclenche pas le tir conditionnel (§ VII.1.3 ne nomme que
  les tirs et l'attaque de robots) ;
- la bombe appartient à la flotte, non au joueur : le registre `BombLedger.fleets` suit l'identifiant de
  la flotte ; une flotte porteuse prise (enveloppe attribuée par D15) garde sa bombe, que son nouveau
  propriétaire peut larguer.

Léo a FM, vide, porteuse, en orbite de N ; Karl tire sur FM au même tour : N est rasé quand même. Lecture
alternative (la flotte vidée par les tirs ne largue plus) : contraire au texte. Si Karl a un tir
conditionnel sur FM, il ne tire pas ; lecture alternative (le largage est une agression) : Karl tire,
sans changer le largage.

R02 § VII.1.4 p. 39 : « L'ordre de largage de bombe est exclusif. Cet ordre peut être donné à une flotte
vide (sans vaisseaux). Autrement dit, il n'est pas possible d'empêcher une flotte de larguer sa bombe même
en tirant dessus » ; « Si une flotte transportant la bombe se fait capturer, le nouveau propriétaire peut
disposer de la bombe » ; § VII.1.3 p. 39 : « Est considéré comme une agression tout tir ou une attaque de
robots » ; § VIII.1 p. 47 : « 14. […] acte de combat (tir, tir conditionnel, attaque de robots, largage de
bombe) ». Recommandation retenue selon la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](robotron.md#r7--profil-robotron-bombe1).

## NBL-D98 — Effets de la bombe sur le monde (acceptée le 13 décembre 2026)

Dans `robotron-bombe/1`, le monde bombé est « entièrement détruit » au poids 14 :

- toute sa population meurt, humains comme robots ; un monde robotisé sort de l'ensemble robotisé ;
- industries, VI, VP et MP tombent à 0, ainsi que la limite de population ;
- il devient neutre et porte pour toujours la marque des mondes bombés (`BombLedger.worlds`, `M#`) ;
- les flottes en orbite ne subissent rien ;
- le monde reste un monde ordinaire : une émigration le reprend au tour suivant, dans la limite du
  plafond plus 10 (D20), et la capture ordinaire s'y applique (monde sans population : toujours neutre).

E0 (Pierre, 10 habitants, 3 industries, 2 VI, 1 VP, 7 MP) est bombé par Léo : il est neutre, vide, sans
industrie ni protection ni MP, de plafond 0 ; au tour suivant, 4 habitants émigrés d'un monde voisin
de Pierre le lui rendent, avec un plafond de 0 (puis la surpopulation de D20). Lecture alternative des MP (« Seuls les éventuels trésors […] restent »
ne vise que les trésors ; les MP, stock du monde, restent) : E0 garde ses 7 MP, que le premier
émigrant récupère. La lecture retenue suit la phrase et l'exemple, où `MP=2(+3)` disparaît du compte
rendu bombé. Lecture alternative de la marque (monde inutilisable) : aucune émigration n'y entre ; le
texte ne l'interdit nulle part et ne fait que remettre la limite de population à 0.

R02 § VII.1.4 p. 39 : « Lorsque la bombe est larguée sur un monde, celui-ci est entièrement détruit. Toute
vie qui s'y trouvait est entièrement et instantanément tuée, les industries retombent à zéro, les VP et VI
disparaissent et la limite de population devient 0. Seuls les éventuels trésors qui étaient sur le monde
restent. Comme il n'y a plus de population, le monde devient forcément neutre. Les flottes qui se
trouvent sur un monde qui se fait bomber ne prennent pas de dégâts » ; exemple : « M_51 (8,541,26)
" Maxtor:5" [P=351(351)]=3 MP=2(+3) Pi=2 » devient « M#51 (8,541,26) P=0{-351}(0) » ; « Le monde 51 a donc
été rasé et porte la marque des mondes bombés (#) » ; notations p. 49 : « M#28 - Le monde 28 a été
détruit par la BOMBE "Au moins une fois." ». « Un monde bombé est considéré comme vierge de pillage » et
les trésors restent hors de la chaîne Robotron (pas de pillage ni de trésors dans le profil). Recommandation
retenue selon la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](robotron.md#r7--profil-robotron-bombe1).

## NBL-D99 — Points de la bombe (acceptée le 13 décembre 2026)

Dans `robotron-bombe/1` :

- **Robotron** : 200 points par bombe larguée (motif privé `bombes_larguees`, publié à chaque tour,
  même à 0) ; en plus, ce que sa bombe détruit compte comme ses autres destructions : 2 points par
  population humaine tuée (`populations_detruites`, NBL-D84), 2 par industrie (nouveau motif
  `industries_detruites`, publié à chaque tour) et 2 par VI ou VP (`vaisseaux_detruits`, NBL-D69, avec
  la trace interne `destruction_du_robotron`) ; les robots détruits ne comptent pas (NBL-D84), ni les
  flottes en orbite, qui ne subissent rien ;
- **autres classes** (Empereur, Antiquaire) : 100 points de pénalité par bombe (`bombes_larguees`,
  négatif, publié seulement s'il n'est pas nul, comme NBL-D59), sans gain de destruction, et 1 point de
  moins par population humaine que leur bombe détruit (`populations_detruites`, négatif, publié seulement
  s'il n'est pas nul) : « Il perd un point par population (convertie ou non convertie) détruite » ; les
  robots détruits ne coûtent rien ;
- **plusieurs bombes du même joueur sur un monde au même tour** : chaque bombe compte (200 points ou
  −100), le monde n'est détruit qu'une fois, ses destructions comptées une fois ;
- l'exception du Missionnaire en Jihad (NBL-D66) reste hors tranche : le Missionnaire n'est pas admis
  dans le profil.

Léo (Robotron) bombe E0 (10 habitants, 3 industries, 2 VI, 1 VP) : +200 +20 +6 +6 = +232. Lecture
alternative (la bombe vaut ses seuls 200 points, la destruction n'étant pas un tir) : +200 ; le texte
compte « 2 points par population détruite » et « par industrie détruite » sans en exclure la bombe, et
la bombe est l'arme du Robotron, « Son objectif est de tuer le plus de populations possible ». Sur P0
robotisé (10 robots, 10 industries) : +200 +20, rien pour les robots. Pierre (Empereur) bombe N
(8 humains) : −100 −8 = −108 ; son propre monde E0 (10 humains) : −110.

Le motif des populations détruites par l'Empereur ou l'Antiquaire n'existait pas : aucun combat de la
base ne tue de population, et `destructions_en_combat` (NBL-D59) est la pénalité du seul Missionnaire,
qui compte aussi vaisseaux et industries. Le motif retenu est celui des populations tuées par le Robotron
(`populations_detruites`, « Populations détruites », NBL-D84), ici négatif. Lecture retenue, active
(« qu'il détruit », comme NBL-D59 pour le Missionnaire) : le joueur qui largue perd les points des
populations que sa bombe tue. Lecture alternative, passive (le joueur dont la population est détruite
perd les points, quel qu'en soit l'auteur) : Pierre perdrait 10 points quand Léo bombe E0 ; écartée, car
elle punirait la victime d'une perte qu'elle subit déjà, et le Missionnaire en Jihad, qui « ne perd
plus » de points en larguant la bombe (§ VI.4), suppose que larguer en fait perdre à l'auteur.

R02 § VI.5 p. 31 : « L'utilisation de la bombe lui fait gagner des points, contrairement aux autres
joueurs » ; « 2 points par population détruite • 2 points par industrie détruite • 2 points par vaisseau
détruit. • 200 points par bombe larguée » ; § VII.1.4 p. 39 : « tout joueur non robotron utilisant la
bombe se verra pénalisé de 100 points. La seule exception à cette règle est le missionnaire en Jihad » ;
§ VI.4 p. 29 : « Larguer la bombe sur un des mondes de cet ennemi ne lui fait plus perdre de points » ;
§ VI.1 p. 27 (Empereur) et § VI.3 p. 28 (Antiquaire) : « Il perd un point par population (convertie ou non
convertie) détruite ». Recommandation retenue selon la consigne du propriétaire du projet du 13 décembre
2026 ; points des autres classes amendés après revue (lecture contraire au texte corrigée).
Voir [le Robotron](robotron.md#r7--profil-robotron-bombe1).

## NBL-D100 — Qui voit la bombe (acceptée le 13 décembre 2026)

Dans `robotron-bombe/1` :

- une flotte porteuse est publiée comme telle (`F#`) à son propriétaire et à tout joueur qui la voit
  (`OwnBombFleet`, `BombDetailedFleet`, `BombTotalFleet`) ;
- un monde bombé vu au tour est publié avec sa marque (`BombedWorldIntel`, `M#`), à tout joueur qui le
  voit, comme ses détails (NBL-D75) ;
- l'ancien propriétaire, sans flotte sur place, l'apprend à sa prochaine observation, comme un monde
  pris (NBL-D87) : dès le tour, il cesse de voir le monde (publié avec ses derniers détails, d'un tour
  passé) et les flottes qui y sont, et son score baisse, sans marque ni cause ;
- largage, monde bombé, populations, robots, industries, protections et MP détruits sont des évènements
  internes, non publiés en tant que tels ; les motifs de points restent privés.

Léo largue FM sur E0, où Karl a une flotte : Léo et Karl voient E0 marqué, neutre et vide, au tour
suivant ; Pierre, ancien propriétaire, ne voit E0 qu'à sa prochaine observation. Lecture alternative
(le monde bombé est publié à tous, comme une explosion visible de loin) : tous les joueurs l'apprennent
au même tour ; le texte ne publie la marque que dans le compte rendu du monde.

R02 notations p. 49 : « F#102 - La flotte 102 transporte la BOMBE », « M#28 - Le monde 28 a été détruit
par la BOMBE "Au moins une fois." », « [...]=5*B - La flotte a largué la bombe à ce tour » ; § VII.1.4
p. 39 : exemple du compte rendu « M#51 » « au tour suivant ». La notation `* B` de la flotte qui largue
n'est pas publiée : les rapports ne portent pas les ordres des flottes vues. Recommandation retenue
selon la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](robotron.md#r7--profil-robotron-bombe1).

## NBL-D101 — Bombe hors tranche (acceptée le 13 décembre 2026)

Dans `robotron-bombe/1`, sont hors tranche, refusés au dépôt d'après le rapport publié et levés à la
résolution :

- **une mine** (`bombe_mine_hors_tranche`) : compteurs de possession (D08), de pillage (D09) et capacité
  minière d'une mine rasée ne sont pas tranchés ;
- **une bombe et une attaque de robots sur un même monde au même tour**
  (`bombe_et_attaque_robots_hors_tranche`) : le texte ne dit pas lequel des deux actes du poids 14 voit
  l'autre ;
- **des bombes de plusieurs joueurs sur un même monde au même tour**
  (`bombes_concurrentes_hors_tranche`) : quel joueur détruit quoi (points) n'est pas tranché ; ce cas
  ne se voit qu'à la résolution (information cachée).

Une construction peut aussi lever par information cachée : des tirs adverses au poids 14 qui laissent à
la flotte exactement 25 VC et aucun VT la vident au poids 15 (`bombe_flotte_videe_hors_tranche`) ; la
garde ne compte que les retraits du lot de l'auteur (NBL-D102).

Les bombes d'un même joueur sur un même monde, elles, se résolvent (NBL-D99).

Léo bombe N, que Karl attaque avec des robots au même tour : le tour lève. Lecture alternative
(l'attaque d'abord, puis la bombe, qui tue les robots arrivés) : Karl gagnerait les points des humains
tués par ses robots, Léo ceux des robots détruits (aucun), et le monde serait rasé ; lecture inverse :
les robots arrivent sur un monde vide et le prennent. Une mine bombée : lecture alternative (capacité
minière conservée, comme les trésors) ou remise à 0 ; aucune n'est attestée.

R02 § VII.1.4 p. 39 ne traite ni des mines ni de plusieurs bombes ; § VIII p. 45 : « 14 Combats
(simultanément) : - tirs - attaque de robots - largage de bombe (ces ordres sont exclusifs) ». Recommandation retenue selon la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](robotron.md#r7--profil-robotron-bombe1).

## NBL-D102 — Garde du dépôt étendue à la bombe (acceptée le 13 décembre 2026)

Dans `robotron-bombe/1`, l'invariant de NBL-D70, NBL-D81, NBL-D88 et NBL-D95 vaut pour la bombe : un
lot accepté ne fait jamais lever seul la résolution, à son tour ni aux tours suivants sans ordre, hors
information cachée (ordres des autres joueurs, monde non observé) et levées de la base sans ordre.
L'aperçu refuse ce qui est hors tranche d'après le rapport publié (NBL-D101) ; la garde ajoute :

- **Largage, blocage** : sur un monde industriel exposé au blocage IV.7 (flotte en guerre d'un autre
  camp avec des VC, publiée ou propre), le relevé changerait au poids 14
  (`blocage_industriel_variable_hors_tranche`) ;
- **Largage, capture** : sur le monde vidé, une enveloppe vide (flotte étrangère publiée sans vaisseau,
  ou flotte propre vide à la capture, porteuse comprise) et une flotte armée (étrangère non vide, ou
  propre en guerre non vide) font lever la capture de la base
  (`enveloppe_monde_sans_population_hors_tranche`), ce tour et les suivants : refus
  (`capture_en_orbite_hors_tranche`) ;
- **Construction** : VC du poids 15 au plus bas (publiés, plus constructions, robots transformés et VC
  reçus, moins sondages, retraits et VC lancés en robots) : moins de 25 (`vc_de_bombe_insuffisants`),
  flotte vidée, cargaison ; et blocage IV.7 du monde de la flotte, au départ et à l'arrivée (les VC
  d'une flotte en guerre changent entre le poids 1 et la capture) ;
- **Enveloppe déjà vide** : une flotte propre vide au rapport, avec un ordre de déplacement ou de trajet,
  reste sur son orbite (`flotte_vide` au poids 14, sans levée) ; la garde la compte sur place, pour le
  largage comme pour la capture ordinaire (NBL-D70), l'attaque de robots (NBL-D88) et l'émigration de
  robots (NBL-D95), au lieu de la tenir pour partie ;
- **Transfert vers les protections d'un monde neutre** (antérieur à R7, rendu fréquent par les mondes
  bombés) : « F_f T x VC VP » ou « VC VI » en orbite d'un monde neutre vu au tour, ou d'un monde d'autrui
  que l'ouverture peut vider (surpopulation au pire, plafond nul), sans émigrant du lot qui le prenne au
  poids 5, lève `protection_de_monde_neutre_hors_tranche` au poids 11 ; refus au dépôt, sous le même
  code, comme l'aperçu de M4 et la garde des mondes propres. Le refus vaut aussi dans R2 à R6 :
  correction sur place d'un défaut de la garde, sans changement de résolution ; seuls des lots qui font
  lever le tour (au pire cas de l'ouverture, comme pour un monde propre) sont refusés.

FM, vide et porteuse, et GM, en guerre avec 2 VC, sont en orbite de N : « FM L BOMBE » est refusé ;
sans GM, ou GM en paix, il est accepté. Si FM a 3 VC et GM est vide avec un ordre de départ, le largage est
aussi refusé : GM reste sur N. FE, 5 VC, en orbite de N neutre : « FE T 2 VC VP » est refusé ; avec une
émigration de 3 habitants d'E0 vers N dans le même lot, il est accepté. Lecture alternative : garde
inchangée ; le tour entier lèverait à la résolution.

R02 ne connaît pas ces limites (NBL-D70). Mesures : voir [le Robotron](robotron.md#r7--profil-robotron-bombe1).
Recommandation retenue selon la consigne du propriétaire du projet du 13 décembre 2026 (invariant
exigé pour ce profil).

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
versions l’ont vérifié (voir [la parité dépôt-résolution](parite-depot-resolution.md#p2--nbl-d103-réalisé)).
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
Voir [la parité dépôt-résolution](parite-depot-resolution.md#p2--nbl-d103-réalisé).

## NBL-D104 — Coût des industries de la classe du joueur au dépôt (acceptée le 13 décembre 2026)

Périmètre : `GameTurns.submit`, tous les profils où « M_m C x I » ou « VI M_m C x I » est
raccordé. Le dépôt passe à `knowledge.validate` la classe du joueur, lue dans sa fiche
de l’instantané (`own_role`). Quand le rapport publié ne joint pas de classe aux détails
du monde (rapport du tour zéro, ou classe Pirate et Explorateur, absentes de
`INDUSTRY_COST_ROLES`), le contrôle du coût des industries prend le coût exact de cette
classe (`industrial_plan`, le barème de la résolution) au lieu du plus bas de l’Empereur
et de l’Antiquaire. Les codes ne changent pas : `vi_de_conversion_insuffisants`,
`budget_connu_insuffisant`, `vi_connus_insuffisants`. L’aperçu, qui ne lit que le
rapport, garde la condition `cout_classe_non_publie` et le bas de la fourchette ; aucun
format publié ne change et la résolution n’est pas touchée. *Depuis le lot Q, bloc E (NBL-D257), l’aperçu du
brouillon lit aussi la classe et la CAR de la fiche.*

R02 § IV.5 p. 20 : une industrie coûte 4 UP ou 4 VI à l’Empereur, 5 UP et 5 VI au
Missionnaire, 5 UP et 6 VI aux autres classes. Un Robotron de `robotron-combat/1` dont
le monde de départ a 2 VI dépose au tour 1 « M_m C 2 VI » et « VI M_m C 1 I » : 4 VI au
poids 7, assez pour un Empereur, pas pour lui. Avant NBL-D104, le lot était accepté
(seule la condition `cout_classe_non_publie`), puis le tour gelé levait
`vi_de_conversion_insuffisants` ; il est désormais refusé au dépôt. Le même lot avec
4 VI au départ (6 au poids 7) est accepté et résolu (0 VI, 11 industries), comme celui
d’un Empereur à 2 VI. Avec un budget de 8 UP, « M_m C 2 I » coûte 10 UP au Robotron :
refusé au dépôt (`budget_connu_insuffisant`) au lieu de `budget_de_production_insuffisant`
à la résolution.

La classe est une donnée propre du joueur, déjà connue de lui ; elle ne révèle rien
d’autre (NBL-D70 lit la même fiche pour la garde du Robotron). Le contrôle est celui que
le dépôt applique depuis le tour 2 à toute classe publiée, sur les mêmes stocks
(VI publiés, constructions et transformations du poids 3, sondes du poids 2) : un lot
nouvellement refusé par `vi_de_conversion_insuffisants` ou `budget_connu_insuffisant` lève
à la résolution ; un lot refusé par `vi_connus_insuffisants` (VI vers une flotte après une
conversion) contient un ordre que la résolution refuserait (`vi_insuffisants`), comme dès
le tour 2 quand la classe est publiée (mesure de
[la parité dépôt-résolution](parite-depot-resolution.md#nbl-d104--coût-de-la-classe-au-dépôt)).

Lectures écartées :

- **Publier `own_role` dès le rapport du tour zéro** : nouveau format du rapport de
  départ, rapports déjà publiés différents de ceux d’une partie rejouée ;
- **Contrôle dans la seule garde du Robotron** (`_combat_guard`) : laisse l’Antiquaire, le
  Marchand, le Missionnaire et le Pirate lever au tour gelé, et double un contrôle que
  `validate` sait déjà faire ;
- **Le plus haut coût des classes** quand le rapport se tait : refuserait des lots
  valides d’un Empereur.

Politique de version de NBL-D55 (correction sur place des refus du moteur) : aucun
profil n’est créé ni renommé, aucun tour déjà résolu ne change (les ordres acceptés sont
conservés tels quels par les points de reprise, sans nouveau contrôle). Limites : le
brouillon web reste plus permissif que le dépôt au tour 1 (il annonce la condition
`cout_classe_non_publie`).

La même classe propre fixe deux autres contrôles du dépôt qui ne lisaient que le rapport.
Le plafond de recherche DEP prenait celui de l’Empereur (10 UP par niveau) quand la classe
n’était pas lue : au Marchand du tour 1 (8 UP) et au Pirate de tout tour (9 UP, sa classe
n’entre pas dans le barème des industries). Au DEP 5, 19 UP passaient le dépôt (plafond 20)
et levaient `up_au_dela_du_plafond` au tour gelé (plafond 18 du Pirate) ; la revue en a
mesuré 55 sur 14 303 lots. Ils sont désormais refusés au dépôt. Les transformations en VT
réservées au Marchand étaient refusées au tour 1 (`transformation_vt_non_autorisee`) alors
que la résolution les accepte : elles sont désormais admises.

## NBL-D105 — Règles complètes de capture là où la base refuse (acceptée le 13 décembre 2026)

Périmètre : tout profil de la capture ordinaire (`capture_fallback_supported`, qui vaut
`capture_supported` : 70 des 94 profils nommés). L'effet ne touche que les 45 profils qui ne portent pas
déjà toutes ces règles : `capture-ordinaire/1`, `fuite-directe/1`, `blocage-industriel/1`,
`pilote-ordinaire/3` à `/7` (dont v6 et v7), `mines-conventions/1`, `mines-population-locale/1`, les
profils `tirs-*`, `sondage-cargaison/2`, `flottes-videes/1`, `embuscade-orbite/1`, `annulation-embuscade/1`,
`nommage-mondes/1`, les trous noirs, les profils du Marchand avant `marchand-livraisons-reprises/1`,
`capture-enveloppes/1`, `sondage-protections/1`, les profils du pillage, des noms, des cadeaux et du
piratage, `neutralisation-mines/1`, Missionnaire M3 et M4, et les six profils Robotron R2 à R7. Ce sont
les prédécesseurs de `enveloppes-protections-neutres/1`, profil qui porte les trois règles, et les branches
Missionnaire et Robotron bâties sur `mines-conventions/1`. Les 25 autres (`enveloppes-protections-neutres/1`
et ses successeurs, M5 à M7, déjà complets selon NBL-D58) ne changent pas.

À l'étape de capture, un monde que la base refuse suit, et lui seul, les règles déjà retenues dans les
profils qui les portent, au lieu du refus :

1. **Enveloppes (NBL-D15, `capture-enveloppes/1`)** : un seul camp en guerre prend les enveloppes vides,
   même d'un tiers sur un monde protégé ou sur un monde inhabité, qui reste neutre ; plusieurs camps les
   laissent neutres ; une enveloppe prise passe en guerre chez son nouveau propriétaire. Cela remplace
   `enveloppe_tierce_sur_monde_protege_hors_tranche`, `enveloppe_plusieurs_camps_hors_tranche`,
   `enveloppe_monde_sans_population_hors_tranche` et `posture_enveloppe_capturee_hors_tranche` ;
2. **Protections du neutre (`enveloppes-protections-neutres/1`)** : les VI et VP d'un monde neutre comptent
   comme un camp en guerre pour les enveloppes, au lieu de `enveloppe_protection_neutre_hors_tranche` ;
3. **Mine disputée (`neutralisation-mines/1`, comme NBL-D52 pour M3)** : une mine possédée que plusieurs
   camps en guerre disputent devient neutre, garde son stock et sa capacité acquise, perd son compteur, sans
   croissance ni extraction au tour, au lieu de `neutralisation_miniere_hors_tranche`. Là où D09 manque
   (`capture-ordinaire/1`, `pilote-ordinaire/3`, `blocage-industriel/1`, etc.), la prise d'une mine reste
   refusée (`capture_ordinaire_de_mine_hors_tranche`, lot P5) avant ce cas.

Un monde que la base classe garde exactement son issue : le classement de la capture ne dépend pas de
ces règles, qui ne faisaient que refuser. La projection des rencontres reste celle du profil : D15 n'y est
pas étendue (`empty_fleet_capture_supported` inchangé), comme pour une enveloppe que la base attribuait
déjà sans refus.

Exemples, dans `pilote-ordinaire/6` (v6). N, monde d'E de 10 habitants et 2 VI, porte FV, enveloppe vide
d'A en paix : seul camp en guerre par ses VI, E prend FV, qui passe en guerre ; N reste à E avec ses 2 VI
(au lieu de `enveloppe_tierce_sur_monde_protege_hors_tranche`). Si N est sans protection et que FA (4 VC
d'A) et FE (2 VC d'E) y sont en guerre, N est neutralisé avec ses 10 habitants et FV, ici enveloppe vide d'un tiers P,
devient neutre et en guerre (au lieu de `enveloppe_plusieurs_camps_hors_tranche`). Si FA y est seule en
guerre et que FV est à E, en paix, A prend N et FV, en guerre (au lieu de
`posture_enveloppe_capturee_hors_tranche`). Si N est neutre et vide, A prend FV et N reste neutre (au lieu de
`enveloppe_monde_sans_population_hors_tranche`). Dans `pilote-ordinaire/7` (v7), si N est neutre, vide et
garde 1 VI, le VI et FA font deux camps : FV devient neutre (au lieu de
`enveloppe_protection_neutre_hors_tranche`). Si N est une mine d'E de capacité 2 au compteur 6, avec
10 habitants et 7 MP, que FA et FE disputent, N devient neutre avec 10 habitants, 7 MP et sa capacité 2,
sans compteur ni extraction (au lieu de `neutralisation_miniere_hors_tranche`). Chaque fois, l'issue est
celle de `enveloppes-protections-neutres/1`, et les trois tours suivants sans ordre se résolvent.

R02 § VII.4 p. 44 : « Pour capturer un monde, il faut être le seul joueur à avoir des vaisseaux (VC ou VT)
en guerre sur ce monde. Si cette condition est remplie, le monde est capturé ainsi que toutes les flottes
vides qui s'y trouvent » ; « On appelle vaisseau en guerre tout vaisseau (VC ou VT) se trouvant sur une flotte
en guerre ou tout vaisseau de protection du monde (VI ou VP) » ; « Un monde non protégé sur lequel débarquent
deux ennemis avec des vaisseaux en guerre reste ou devient neutre » ; « Un monde sans population est
toujours neutre et ne peut être capturé […] même si vous êtes le seul à posséder des vaisseaux en guerre sur
ce monde ». § VII.2 p. 41 : le joueur neutre « est en guerre avec tout le monde ». § III.1.6 p. 8 : « Un
monde neutre ne produit pas de MP. Un monde qui change de propriétaire ne produit pas de MP » ; § III.1.5
p. 7 : pas de croissance au tour d'un changement de propriétaire. Ces règles ne laissent aucune de ces
situations sans issue ; NBL-D15, `enveloppes-protections-neutres/1` et `neutralisation-mines/1` les ont
tranchées et le moteur les applique déjà.

Lectures écartées :

- **Étendre les prédicats des profils porteurs** (`empty_fleet_capture_supported`,
  `neutral_protected_envelopes_supported`, `neutral_mines_supported`) : D15 change aussi la projection des
  rencontres (une enveloppe vide n'y compte plus comme présence) ; les rapports déjà publiés des tours
  résolus différeraient de ceux d'une partie rejouée ;
- **Nouvelles versions de profil** : les parties en cours resteraient sur ces refus sans rien protéger ;
- **Refus au dépôt** : ces refus naissent sans ordre (ouverture tirée, tirs, départs ou piratage d'autres
  joueurs) ; aucun diagnostic ne peut les prévenir ;
- **D15 seule, sans les protections du neutre ni la mine** : laisse des refus sans ordre (v7 : 72 sur
  1 000 galaxies, tous de ces deux codes) ;
- **Mine disputée gardée par son propriétaire** : contraire au § VII.4 (« reste ou devient neutre »).

Un tour déjà résolu donne exactement le même résultat ; seuls des tours refusés, sans résultat officiel, se
résolvent. Le fuzz différentiel contre `origin/main`, en processus séparés, le vérifie sur 52 000 galaxies
(aucun tour résolu ni autre refus changé ; tous les refus de ces codes changent d'issue), et le rejeu entre
versions par le codec des points de reprise aussi (voir
[la parité dépôt-résolution](parite-depot-resolution.md#p3--nbl-d105-réalisé)). Aucun format publié ne
change. Politique de version de NBL-D55 (correction sur place des refus du moteur), validée par le
propriétaire du projet le 13 décembre 2026 : aucun profil n'est créé ni renommé.

Garde du dépôt du Robotron (NBL-D70, NBL-D88, NBL-D95, NBL-D102) : la base ne lève plus à la capture pour
une enveloppe ni pour une mine disputée. La garde ne signale plus ces issues : son contrôle de capture ne
retient que le changement de camp d'un monde industriel (et les refus de la base qui restent, comme une
flotte neutre armée) ; elle ne refuse plus l'attaque de robots ni le largage de la bombe au seul titre
d'une enveloppe en orbite, ni l'émigration de robots vers un monde neutre au titre d'une flotte étrangère
publiée ou d'une enveloppe propre. Elle lit le même prédicat que la base. L'invariant de NBL-D70 reste
vérifié par les générateurs de la garde (mesures dans la parité dépôt-résolution).

Limites : dans les profils sans D15 propre, une enveloppe prise ainsi compte comme présence de son
propriétaire dans la projection des rencontres, comme toute enveloppe que la base attribuait déjà ; le
moteur ne distingue pas la règle appliquée par refus dans le rapport (événements `capture_flotte_vide`,
`neutralisation_flotte_vide` et `neutralisation_monde_dispute`, déjà publiés de la même façon). Les
enveloppes qui restent en orbite font plus souvent atteindre `combat_flotte_vide_hors_tranche` (tir sur une
flotte vide, lot P8). Recommandation retenue selon la consigne du propriétaire du projet du 12 décembre 2026.
Voir [la parité dépôt-résolution](parite-depot-resolution.md#p3--nbl-d105-réalisé).

## NBL-D106 — D09, blocage IV.7 et main-d’œuvre minière dans les profils anciens, là où la base refuse (acceptée le 13 décembre 2026)

Lot P5 de la [parité dépôt-résolution](parite-depot-resolution.md#p5--nbl-d106-réalisé). Trois règles déjà
retenues et appliquées dans les profils suivants s’appliquent, sur place, aux profils anciens qui refusaient
le tour à leur place. Trois prédicats nouveaux les portent ; aucun prédicat existant ne change de valeur.

1. **Prise d’une mine (NBL-D09, `mine_capture_fallback_supported`, tout profil doté de mines).** Là où D09
   manque (`mines-ordinaires/1` à `combat-chaines/1`, `capture-ordinaire/1`, `fuite-directe/1`,
   `blocage-industriel/1`, `pilote-ordinaire/3`, `tirs-concentres/1`, `tirs-protections/1`,
   `sondage-cargaison/2`), une mine prise à l’étape de capture ou par émigration suit `mines-conventions/1` :
   compteur du preneur à 1, capacité acquise et stock conservés, ni croissance ni extraction au tour de la
   prise. Une mine disputée est neutralisée (NBL-D105). Cela remplace
   `capture_ordinaire_de_mine_hors_tranche` et `compteur_capture_miniere_hors_tranche`.
2. **Blocage industriel (R02 § IV.7, `blockade_fallback_supported`).** `capture-ordinaire/1` et
   `fuite-directe/1`, seuls profils de la capture sans blocage, relèvent le blocage avec les règles de
   `blocage-industriel/1` (`_blockade_rules`) : relevé et budget au poids 1, D07, mine bloquée (NBL-D55),
   relevé repris après chaque phase (NBL-D103) pour l’activité de la mise au point. Cela remplace
   `blocage_production_hors_tranche`.
3. **Main-d’œuvre d’une mine (NBL-D13 à la mise au point, `mine_workforce_fallback_supported`, tout profil
   doté de mines).** Les profils sans D13 ni blocage (`mines-ordinaires/1` à `combat-chaines/1`,
   `capture-ordinaire/1`, `fuite-directe/1`) comptent l’extraction et les industries actives selon NBL-D89,
   au lieu de `industrie_et_main_d_oeuvre_miniere_hors_tranche`, `emigration_et_mine_hors_tranche` et
   `croissance_et_main_d_oeuvre_miniere_hors_tranche`. Comme dans NBL-D89, le rapport ne publie pas l’activité,
   elle ne limite pas le budget suivant, et l’instantané admet toute activité entière jusqu’à son maximum.

Exemples. Dans `capture-ordinaire/1`, `pilote-ordinaire/3` et `blocage-industriel/1`, N, mine d’E (capacité 2,
compteur 6), 10 habitants, 7 MP, sans protection, et FA, 4 VC d’A en guerre : A prend N au compteur 1, avec
7 MP, sa capacité 2 et ses 10 habitants, sans croissance ni extraction ; au troisième tour suivant sans ordre,
le compteur vaut 4 (au lieu de `capture_ordinaire_de_mine_hors_tranche`). Si FE, 2 VC d’E, y est aussi en
guerre, N devient neutre avec 7 MP et sa capacité. Si N est neutre et vide et qu’A y émigre 2 habitants, A la
prend au compteur 1 avec 2 habitants et 5 MP (au lieu de `compteur_capture_miniere_hors_tranche`). Dans
`capture-ordinaire/1` et `fuite-directe/1`, N, monde d’E de 10 habitants, 10 industries, 20 MP et 2 VI, porte
8 VC d’A en guerre : la défense vaut 4, 4 UP sont bloquées, E dispose de 6 UP (7 sont refusées,
`budget_de_production_insuffisant`) et N compte 6 industries actives, comme dans `blocage-industriel/1` (au
lieu de `blocage_production_hors_tranche`). A0, mine d’A (capacité 3, compteur 4) de 10 industries,
5 habitants au plafond et 10 MP : 3 habitants extraient, 13 MP, et min(10, 13, 5 − 3) = 2 industries actives
(au lieu de `industrie_et_main_d_oeuvre_miniere_hors_tranche`) ; au tour suivant, A peut encore engager
min(10, 5, 13) = 5 UP.

R02 § VII.4 p. 44 : « Tout monde capturé ne produit pas de MP au tour où il est capturé » ; § III.1.6 p. 8 :
« Un monde qui change de propriétaire ne produit pas de MP » et « on regarde le nombre total de populations
auquel on ôte le nombre de populations qui ont effectué une tâche (production, émigration,...) » ; § IV.7
pp. 21–22 : « toute flotte ennemie (non alliée) peut empêcher vos industries de produire » ; § VIII.1
pp. 46–47 (émigration, capture, puis croissance, extraction et activité à la mise au point). NBL-D09, NBL-D13,
NBL-D55, NBL-D89, NBL-D103 et NBL-D105 en tranchent le détail ; le moteur les applique déjà ailleurs.

Un tour déjà résolu donne exactement le même résultat : la prise d’une mine sans D09 et le blocage hors des
profils du blocage faisaient toujours refuser le tour (sans VC adverse en guerre sur un monde industriel à
aucun des trois contrôles de l’ancienne garde, le relevé du blocage reste vide et l’activité vaut
`min(industries, MP, population)`) ; les refus de main-d’œuvre levaient dès que l’ancien calcul différait de
D13, qui l’encadre sinon (NBL-D89). Seuls des tours refusés, sans résultat officiel, se résolvent. Aucun format
publié ne change (`MiningWorldDetails` publiait déjà le compteur, l’événement `blocage_industriel` existe).

Lectures écartées :

- **Étendre les prédicats existants** (`mining_conventions_supported`, `blockade_supported`,
  `mine_workforce_settlement_supported`) : ils portent aussi D08, le blocage du dépôt et d’autres chaînes de
  profils ; la matrice des profils changerait au-delà des refus levés ;
- **Nouvelles versions de profil** : les parties en cours resteraient sur ces refus sans rien protéger ;
- **Refus au dépôt** : ces refus naissent surtout sans ordre (orbite tirée, arrivée d’autres joueurs, siège,
  croissance), qu’aucun diagnostic ne prévient ;
- **Limiter la main-d’œuvre à `capture-ordinaire/1`** (lecture littérale du plan) : `fuite-directe/1` et les
  profils antérieurs à la capture dotés de mines gardaient les mêmes refus sans ordre (environ 30 % des
  galaxies mesurées), que la même preuve lève.

Politique de version de NBL-D55 (correction sur place des refus du moteur), validée par le propriétaire du
projet le 13 décembre 2026 : aucun profil n’est créé ni renommé. Recommandation retenue selon la consigne du
propriétaire du projet du 12 décembre 2026. Limites : voir NBL-D89 (activité sans effet sur le budget) ; la
garde du dépôt du Robotron ne change pas (ses profils portent déjà ces règles).

## NBL-D107 — Enveloppe sur un monde protégé, hors capture (acceptée le 13 décembre 2026)

Lot P5 de la parité. Périmètre : les profils où les enveloppes vides sont neutralisées sans étape de capture
(`construction_supported` sans `capture_supported` : `construction-vc/1` à `combat-chaines/1`, dont
`trajet-ordinaire/1`, `fin-pilote-sans-tresors/1`, `missionnaire-possession/1`, `missionnaire-convertis/1`,
`robotron-destructions/1` et les profils de l’Explorateur). Prédicat `empty_fleet_fallback_supported`.

Une enveloppe vide sur un monde protégé suit D15, au lieu du refus `capture_de_flotte_vide_sur_monde_protege` :
dans ces profils, toutes les flottes sont en paix ; les VI et VP du monde sont donc le seul camp en guerre. Sur
le monde protégé d’un joueur, l’enveloppe lui revient (elle reste à lui si elle l’était déjà) ; sur un monde
neutre protégé, elle devient neutre et en guerre (§ VII.2, protections du neutre comptées comme un camp,
NBL-D105). Une enveloppe prise par un joueur reste **en paix** : ces profils n’ont pas de posture de guerre
(l’instantané la refuse, le rapport ne la publie pas, aucun ordre de posture n’y est raccordé), et la
posture de guerre de D15 ne sert qu’à l’étape de capture, absente ici. Hors monde protégé, rien ne change :
l’enveloppe devient neutre.

Au dépôt, une condition non bloquante `enveloppe_prise_sur_monde_protege` signale un lot qui vide, par des
transferts de VC ou de VT ou un sondage, une flotte du joueur sur un monde protégé publié d’un autre joueur ou
du neutre. Le lot n’est pas refusé : la résolution le tranche désormais, et des protections détruites ou des
VC reçus dans la phase peuvent encore changer l’issue. Le refus au dépôt envisagé par le plan (classe (b))
serait excessif : mesuré sur 3 000 galaxies de `trajet-ordinaire/1`, `fin-pilote-sans-tresors/1` et
`transferts-flottes/1`, les 23 lots ainsi signalés et refusés avant P5 pour ce code se résolvent tous.

Exemples, dans `trajet-ordinaire/1`, `fin-pilote-sans-tresors/1` et `construction-vc/1`. N, monde d’E protégé
par 2 VI, porte FV, enveloppe d’A : E prend FV, en paix (événement `capture_flotte_vide`). Sur N, monde d’A
avec 1 VP, FV reste à A. Sur N neutre avec 1 VI, FV devient neutre et en guerre (`neutralisation_flotte_vide`).
Dans `trajet-ordinaire/1` et `fin-pilote-sans-tresors/1` seulement (`construction-vc/1` n’a pas de transfert de
VC), FA (2 VC d’A) et FB (1 VC d’A) sur N, monde d’E protégé : « FA T 2 VC FB » est accepté avec la condition ; FB
a 3 VC et E prend FA. Chaque fois, les trois tours suivants sans ordre se résolvent.

R02 § VII.4 p. 44 : « On appelle vaisseau en guerre tout vaisseau (VC ou VT) se trouvant sur une flotte en
guerre ou tout vaisseau de protection du monde (VI ou VP) » ; « le monde est capturé ainsi que toutes les
flottes vides qui s’y trouvent » ; « Les flottes, elles, sont capturées à chaque tour. Ainsi toute flotte vide
se retrouvant sur un monde où il n’y a pas un seul vaisseau en guerre deviendra neutre ; même si elle vous
appartenait le tour précédent ». § VII.2 p. 41 : le joueur neutre est en guerre avec tout le monde. NBL-D15.

Lectures écartées :

- **Refus au dépôt seul (b)** : ne couvre ni l’enveloppe neutre sur un monde qui devient protégé, ni les
  ordres d’autres joueurs, et serait excessif dès que la résolution tranche ;
- **Posture de guerre de D15** : l’instantané de ces profils refuse toute flotte de joueur en guerre ; il
  faudrait un nouveau format, sans effet de jeu puisque l’enveloppe ne capture rien ;
- **Enveloppe toujours neutre** : contraire au § VII.4, où les VI et VP sont des vaisseaux en guerre.

Un tour déjà résolu donne exactement le même résultat : la base refusait toute enveloppe sur un monde protégé.
Aucun format publié ne change ; la projection des rencontres reste celle du profil (D15 n’y est pas étendue,
comme dans NBL-D105). Politique de version de NBL-D55. Recommandation retenue
selon la consigne du propriétaire du projet du 12 décembre 2026.

## NBL-D108 — Profil `cargaison-populations/1` et ordres « F_f C (x) N », « F_f D (x) N » (acceptée le 13 décembre 2026)

Lot C1 de la mécanique commune « cargaison de populations » ([plan](cargaison-populations.md)). Nouveau profil
`cargaison-populations/1`, prédicats `robotron_population_cargo_supported` (le maillon de la chaîne du Robotron)
et `population_cargo_supported` (la mécanique, qu’un maillon du Missionnaire pourra rejoindre sans toucher au
Robotron). Base : `robotron-bombe/1` (R7), dont le profil reprend tous les prédicats (`robotron_bomb_supported`
vaut aussi pour lui). Deux actions : `charger_non_convertis` (« F_f C (x) N », poids 13) et
`decharger_non_convertis` (« F_f D (x) N », poids 5), quantité facultative, au plus une de chaque par flotte.
`Snapshot.population_cargo` et `Resolution.population_cargo` (`PopulationCargo(fleet, count)`, triés, comptes
positifs) portent les non-convertis à bord ; ils valent `None` dans tous les autres profils, et l’empreinte du
lot gelé ainsi que le point de reprise omettent alors le champ.

R02 § V.3 pp. 23–24 : une flotte transporte une cargaison mixte (exemple `[2,7N,3C,2R]`) ; ordres
« F_f C (x) MP/P/N/C/R » et « F_f D (x) MP/P/N/C/R ». § IV.3.5 p. 18 : chaque VC porte 1, chaque VT autant que
le niveau CAR (exemple : 4 VC et 2 VT à CAR 3 portent 10). § IV.4 p. 18 : « Cargaison transportée » est une
statistique distincte des « Populations » des mondes.

Pourquoi R7 : c’est la seule chaîne dont la garde du dépôt (NBL-D70) couvre tous les ordres admis et le parent
direct du lot R8 (« C x R », « D x R »). Les non-convertis (N) sont la population de toutes les classes ; les
convertis (C, P) et les robots (R) attendent leurs lots (C5, R8).

Exemple : FE (3 VC, 2 VT, CAR 1) sur E0 (10 habitants) ; « FE C N » charge 5, E0 en garde 5 ; au tour suivant
« FE D 2 N » en décharge 2 : FE porte 3, E0 en a 7 au poids 5.

Lectures écartées : étendre `Fleet` d’un champ de cargaison (change le format de tous les profils et leur
rejeu) ; une base sans garde du dépôt (`pilote-ordinaire/7`), où un lot accepté pourrait lever ; un profil
commun Robotron–Missionnaire dès C1 (la chaîne M n’a pas la garde de R2 à R7).

## NBL-D109 — Chargement au poids 13, après les MP ; x est un plafond (acceptée le 13 décembre 2026)

> **Amendée par NBL-D447** dans `complet/1`, le 26 décembre 2026.

§ VIII.1 p. 47, poids 13 : « Chargement : Matières premières (MP), puis Populations (N, C, R) ». Les MP du poids
13 sont chargées d’abord, dans la place libre après les non-convertis déjà à bord ; les non-convertis prennent
ensuite la place restante. Quantité chargée = min(x, place restante, population du monde − 1) ; sans x, le plus
possible. Le monde garde au moins un habitant (un monde vidé par son propriétaire changerait de mains au poids 13,
cas non attesté). Un chargement nul est un refus motivé (`aucune_population_chargeable`), jamais une levée.

Seul le propriétaire du monde au poids 13 charge (§ V.3 p. 24 : « il faut être propriétaire du monde »). Sinon :
refus motivé `possession_au_poids_13_requise` (le monde a pu changer de mains dans le tour). Un monde robotisé
n’a pas de non-convertis : refus `aucun_non_converti_sur_monde_robotise` (« C x R » : lot R8).

Exemples : 3 VC et 2 VT à CAR 1, E0 avec 20 MP : « FE C 3 MP » et « FE C N » chargent 3 MP puis 2 N. 4 VC et 2 VT
à CAR 3 : « C 7 N » charge 7, « C 15 N » charge 10 ; sur un monde de 4 habitants, 3.

Lectures écartées : x exact, refus si la place manque (contraire à « le plus possible » des MP, NBL-D19 et lot
logistique) ; populations avant MP (contraire au § VIII.1) ; monde vidé jusqu’à zéro.

## NBL-D110 — Déchargement au poids 5, compté comme émigration (acceptée le 13 décembre 2026)

§ VIII.1 p. 46, poids 5 : « Les populations et robots déchargés par les flottes sont comptées comme des
populations émigrées ». Les non-convertis déchargés rejoignent les arrivées d’émigrants du monde, avec la même
limite (§ IV.6 p. 21 : au plus 10 au-delà de la limite ; au-delà, `surpopulation_a_l_arrivee`, refusé au dépôt
d’après le rapport publié) et les mêmes règles de population (catégorie des migrants de NBL-D13). Sans x, toute la
cargaison ; x supérieur à la cargaison : refus au dépôt et `cargaison_populations_insuffisante` à la résolution.
Le déchargement précède les déplacements : il se fait sur le monde d’orbite d’ouverture.

C1 ne décharge que sur son propre monde au poids 5 (§ V.3 p. 24 : propriétaire, déchargeur déclaré, ou monde
sans population ; les deux derniers cas sont les lots C3 et C4). Un monde perdu à l’ouverture : refus motivé
`possession_au_poids_5_requise`, la cargaison reste à bord.

Exemple : E0, 18 habitants, plafond 20 ; FE porte 12 : « FE D N » porte E0 à 30 ; avec 13 à bord, le dépôt refuse
(`surpopulation_a_l_arrivee`), « FE D 12 N » passe.

Lectures écartées : déchargement au poids 13 avec le chargement (contraire au § VIII.1) ; déchargement hors limite
d’émigration (contraire au « comptées comme des populations émigrées »).

## NBL-D111 — Les non-convertis transportés ne travaillent pas, ne croissent pas et ne comptent pas comme populations contrôlées (acceptée le 13 décembre 2026)

> **Amendée dans `complet/1` par NBL-D394.**

Les non-convertis à bord ne sont pas une population de monde : ils ne font fonctionner ni industrie ni mine, ne
croissent pas, ne meurent pas de surpopulation et n’entrent pas dans « populations contrôlées » de l’Empereur
(§ VI.1 p. 27, 1 point par 10 populations de ses mondes). § IV.4 p. 18 sépare « Cargaison transportée » et
« Populations ». Exemple : E0 de 20 habitants, 19 chargés : le score de l’Empereur baisse ; E0 croît comme un
monde de 1 habitant.

Lecture écartée : compter la cargaison dans les populations du joueur (aucune source ; ferait du transport un
moyen de garder des points en vidant ses mondes).

## NBL-D112 — Qui voit la cargaison de populations (acceptée le 13 décembre 2026)

Seul le propriétaire voit les non-convertis de ses flottes (`OwnPopulationFleet`, ligne de rapport
« … · 0 MP + 5 non-convertis en cargaison »), comme la notation p. 52 `F_8 "..." [4N]=3T` ; les autres joueurs ne
voient d’une flotte étrangère que son total (`[?]=3`), sans cargaison. Les événements de chargement et de
déchargement ne sont pas publiés aux autres joueurs. L’ouverture vérifie que les flottes propres publiées portent
exactement la cargaison de l’instantané (`population_cargo_report_matches`).

Lecture écartée : publier la cargaison aux flottes présentes sur le même monde (aucune source ; p. 52 montre `[?]`).

## NBL-D113 — Hors tranche de C1 et garde du dépôt (acceptée le 13 décembre 2026)

Hors tranche, refusés au dépôt quand le rapport publié suffit à les prévoir, avec les mêmes codes à la résolution
(fonction partagée `population_cargo_refusals`) :

- `cargaison_de_populations_hors_tranche` : une flotte chargée à l’ouverture sonde (poids 2) ou cède des
  vaisseaux (poids 11) ; une flotte chargée à l’ouverture ou qui charge au poids 13 tire (poids 14 ; la riposte la
  viserait), lance des robots ou construit la bombe ; une flotte porteuse de bombe charge. La perte de vaisseaux
  d’une flotte chargée suppose de partager la perte entre MP et populations (§ VII.1.2 p. 37 : la cargaison entre
  dans la défense) : lot C2 ;
- `chargements_populations_concurrents_hors_tranche` : deux flottes d’un même joueur chargent sur un même monde
  (partage du stock, § VIII.1 p. 47, « résolution des conflits de chargement ») : lot C3 ;
- monde d’autrui ou neutre (`cargaison_populations_monde_d_autrui_hors_tranche`, dépôt seul ; la résolution
  donne un refus motivé), mine (`cargaison_populations_et_mine_hors_tranche`), déchargement sur un monde robotisé
  (`dechargement_sur_monde_robotise_hors_tranche`, § V.3 p. 24 : conflit robots–humains, lots R8 et R9).

Restent des levées que seul l’ordre d’un autre joueur provoque, information cachée (la cargaison d’autrui n’est
pas publiée, NBL-D112) : `tir_sur_cargaison_populations_hors_tranche` (un tir direct vise une flotte chargée au
poids 14, ou un tir conditionnel la vise et part) et `cargaison_populations_et_perte_de_vaisseaux_hors_tranche`
(toute autre perte de vaisseau ou de propriétaire d’une flotte chargée). La mesure de NBL-D70 classe le premier
cas `information_cachee` : le lot du tireur, sans ces tirs, passe.

Un tir conditionnel ne part que si le propriétaire de sa cible commet une agression, tir direct ou attaque de
robots (§ VII.1.3 p. 39) ; le moteur tranche ce déclenchement au poids 14 et ne lève qu’ensuite. Les flottes
chargées de son propriétaire ne tirent pas : il tient donc entièrement le cas conditionnel (sans agression de sa
part, aucun tir conditionnel ne part).

Face à un tir direct adverse, le propriétaire n’a qu’un moyen d’éviter la levée : décharger toute la cargaison
au poids 5, sur son propre monde et sous le plafond + 10 (§ IV.6 p. 21). Fuir ne sert à rien : « FK T FE » avec
« FE MM M0 » lève, la cible étant visée au poids 14 avant le mouvement. En transit, ou si la limite d’arrivée
empêche de tout décharger, il n’a aucun moyen. **Ce profil ne doit donc pas être ouvert en partie réelle avant
le lot C2** (combat d’une flotte chargée), à traiter avant R8 et C3. Piste pour C2 : résolution partielle, la
cible défendant avec sa cargaison totale (§ VII.1.2 p. 37) et la levée n’intervenant que si la place restante
après le combat devient inférieure à la cargaison.

Exemple : FE (3 VC, 2 VT, 2 N) sur E0, FK de K (2 VC) sur E0. « FK T FE » : levée
`tir_sur_cargaison_populations_hors_tranche`, le lot de K étant accepté. « FK ? FE » seul : condition non remplie,
le tour se résout ; avec « GE T FK » de E (flotte non chargée), le tir conditionnel part et lève. « FE T FK » :
refus au dépôt de E.

Lectures écartées : appliquer le combat sans la cargaison de populations (résultat faux : la défense de la
cible dépend de sa cargaison) ; refuser au dépôt tout tir sur une flotte étrangère (le combat de R2 à R7
deviendrait injouable) ; jeter les populations excédentaires après une perte (partage non tranché).
Recommandations retenues selon la consigne du propriétaire du projet (arbitrages pris et consignés sans attendre).

Le lot C2 remplace la partie combat, sondage et cession de cette décision (NBL-D114 à NBL-D117) : les deux levées
par information cachée n’existent plus, ni donc la raison de ne pas ouvrir le profil en partie réelle.

## NBL-D114 — Lot C2 : profil `cargaison-populations/1` complété sur place (acceptée le 13 décembre 2026)

Le lot C2 (combat, sondage et cession d’une flotte chargée de populations, [plan](cargaison-populations.md))
modifie `cargaison-populations/1` sur place, sans nouveau profil. Les prédicats `*_supported` et
`action_supported` de tous les profils, celui-ci compris, ne changent pas.

Justification au regard du versionnement par partie (AGENTS.md) et de NBL-D55 :

- le profil, ajouté par le lot C1 (#211), n’a jamais été ouvert en partie réelle : il n’est proposé par aucun
  lanceur (`examples/`), et NBL-D113 interdisait de l’ouvrir avant C2 ;
- aucun tour déjà résolu ne change : avant C2, tout tir sur une flotte chargée, toute perte de vaisseau d’une
  flotte chargée et tout sondage ou cession d’une telle flotte levaient (`tir_sur_cargaison_populations_hors_tranche`,
  `cargaison_populations_et_perte_de_vaisseaux_hors_tranche`, `cargaison_de_populations_hors_tranche`) ; un tour
  résolu ne contenait donc aucun de ces cas, et la défense d’une cible sans populations, les MP perdues et les
  points sont calculés comme avant. Seuls des tours autrefois refusés, sans résultat officiel, sont désormais
  résolus, comme pour NBL-D55 ;
- format inchangé : aucun champ nouveau dans l’instantané, le résultat, l’empreinte du lot gelé ou le point de
  reprise ; deux événements internes s’ajoutent (`perte_n_combat`, `populations_detruites_en_cargaison`).

Un lot déposé et gelé sous C1 dont un ordre a été refusé au dépôt (tir d’une flotte chargée, sondage) n’existe
que dans une partie de recette ; il reste valable : la résolution de C2 accepte tout ce que C1 acceptait.

Lecture écartée : un profil `cargaison-populations/2` ; il garderait un profil C1 que rien ne doit ouvrir (un tir
adverse direct y arrête la résolution) et doublerait la chaîne que R8 et C3 reprendront.

## NBL-D115 — Défense d’une flotte chargée et partage de la perte : MP d’abord (acceptée le 13 décembre 2026)

> **Amendée par NBL-D464** dans `complet/1`, le 26 décembre 2026.

R02 § VII.1.2 p. 37 : CD = (N_c × CDC + N_t × CDT) / (N_c + N_t) × (1 + C / C_m), où « C = Cargaison de la flotte 2
(nombre de MP et de pop transportes) » et C_m sa capacité ; « Si la flotte 2 comprend des VC et des VT, les VC sont
détruits en premier de façon à ce que la plus grande cargaison soit conservée ». L’exemple p. 38 (F_258 de GASKOR
`[12]=4+13T` à CAR 2 perd 15 vaisseaux et finit `[4]=2T`) montre que la cargaison que la place restante ne tient
plus est perdue. Dans `cargaison-populations/1` :

- la cargaison de la défense est MP + non-convertis à bord au poids 14 (après les chargements du poids 13) ;
- la place restante garde d’abord les populations : les MP perdent le surplus, puis les non-convertis si les MP ne
  suffisent pas. Populations perdues = max(0, non-convertis − place restante) ;
- la même règle vaut pour un tir isolé, un tir concentré (NBL-D11), une cible qui fuit (§ VII.1.6, défense divisée
  par deux après la cargaison) et un tir conditionnel déclenché ; une flotte chargée tire aussi (la riposte se
  résout).

Exemple (l’exemple de R02 avec des populations) : FE d’E, 4 VC + 13 VT à CAR 2 (place 30), 5 MP et 7 non-convertis ;
18 VC à ATT 4 (CAtt 67) tirent : n = ⌈12,06⌉ = 13 ; CD = (400 + 910) / 1700 × (1 + 12/30) ≈ 1,078 ; Nd = ⌈14,02⌉ =
15 (4 VC, 11 VT) ; restent 2 VT, place 4 : les 5 MP et 3 non-convertis sont perdus, 4 restent à bord. Avec 12 MP et
aucun non-converti, la défense est la même et 8 MP sont perdues. Avec 2 MP et 2 non-convertis : CD ≈ 0,874, 12
vaisseaux détruits, restent 5 VT, rien n’est perdu.

Lectures écartées :

- populations d’abord : aucune source ; tuerait des populations alors que des MP, inertes et produites chaque
  tour, peuvent être perdues à leur place, et ferait gagner ou perdre des points (NBL-D116) pour un choix que le
  joueur ne fait pas ;
- au prorata (MP et populations dans la proportion de la cargaison) : aucune source, un arrondi de plus à
  trancher ;
- choix du propriétaire : aucun ordre n’existe pour le dire ; « la flotte essaye de garder le plus de cargo
  possible » (p. 38) ne distingue pas les types, et garder les populations, que l’on ne charge qu’en vidant ses
  mondes et qui ne se reconstituent pas, est le choix qu’un joueur ferait ;
- lever si la place restante est inférieure à la cargaison (piste de C1) : la levée resterait une information
  cachée pour le tireur, sur un cas courant.

Destruction complète et capture : une flotte détruite n’a plus de place et perd toute sa cargaison, populations
comprises (mêmes formules). Dans ce profil, la base refuse au dépôt (`tir_destruction_complete_hors_tranche`, au
pire cas) et lève à la résolution (`combat_flotte_detruite_hors_tranche`) toute destruction complète, chargée ou
non : ce cas n’arrive que par les ordres de plusieurs joueurs, comme pour une flotte vide de cargaison. Une
flotte chargée n’est jamais capturée : § VII.4 p. 44 ne capture que « les flottes vides », qui n’ont pas de place
(piratage et cadeaux de flottes : classes ou ordres absents du profil).

## NBL-D116 — Populations transportées détruites : points du tireur (acceptée le 13 décembre 2026)

> **Points remplacés dans `complet/1` par NBL-D354.**

Les non-convertis perdus au combat (NBL-D115) sont des populations détruites par le tireur :

- Robotron : 2 points chacune (§ VI.5 p. 31, « 2 points par population détruite »), dans le motif
  `populations_detruites` (NBL-D84), publié à chaque tour ;
- Empereur et Antiquaire : −1 chacune (§ VI.1 p. 27, § VI.3 p. 28, « Il perd un point par population
  (convertie ou non convertie) détruite »), lecture active de NBL-D99, dans le même motif, ajouté aux humains
  tués par sa bombe, publié seulement s’il n’est pas nul ;
- tir concentré (NBL-D11) : partage des populations perdues au prorata de la puissance exacte de chaque tireur,
  plus forts restes puis ordre des flottes, comme les vaisseaux (NBL-D60, NBL-D68) ;
- trace interne non publiée `populations_detruites_en_cargaison` (flotte tireuse, auteur, flotte visée, nombre).

Exemple : dans l’exemple de NBL-D115, K (Robotron) gagne 6 points ; P (Empereur) tirant de même perd 3 points.
J (1 VC) et K (2 VC) tirent ensemble sur FE (3 VC + 2 VT à CAR 1, 5 non-convertis) : 4 vaisseaux détruits, place
1, 4 non-convertis perdus ; parts 4 × 50/150 et 4 × 100/150 : J 1 (2 points), K 3 (6 points).

Délimitation avec R9 : R9 garde les tirs sur les populations et les industries d’un monde (« F_f * P », « F_f * I »,
« VP M_m * N ») et la destruction de robots par le feu. C2 ne compte que les populations d’une cargaison, dont la
mort découle d’un tir de flotte déjà résolu, avec les motifs existants. Les martyrs du Missionnaire (§ VI.4,
convertis tués) et sa pénalité de combat attendent le transport de convertis (C5) : le Missionnaire n’est pas
admis dans ce profil.

Lectures écartées : aucun point (les populations meurent du tir ; R02 ne distingue pas où elles se trouvent) ;
lecture passive, la victime perdant les points (écartée par NBL-D99).

Le −1 ne vaut que pour l’Empereur et l’Antiquaire, seules autres classes admises par le profil ; pour toute autre
classe (Missionnaire et martyrs, § VI.4), le moteur lève `populations_detruites_en_cargaison_hors_tranche`,
à trancher avec C5. Le point de reprise exige que les pertes de chaque flotte égalent les populations
imputées à ses tireurs.


## NBL-D117 — Sondage et cession de vaisseaux d’une flotte chargée (acceptée le 13 décembre 2026)

Une flotte chargée de populations à l’ouverture sonde (poids 2) et cède des VC ou des VT (poids 11, vers une
flotte ou vers les protections d’un monde) si la place des vaisseaux restants tient toute sa cargaison :
MP + non-convertis de l’ouverture ≤ (VC − VC retirés) + (VT − VT retirés) × CAR de l’ouverture, en comptant tous les
retraits du lot pour cette flotte. Sinon, refus `cargaison_de_populations_hors_tranche` de tout le groupe, au
dépôt (CAR de la fiche, `population_cargo_deposit_refusals`) comme à la résolution (même fonction,
`population_cargo_refusals`). L’aperçu, qui ne connaît pas la CAR, refuse si la place manque même avec une CAR
qui ferait tenir toute la cargaison dans un VT (VC seuls), et pose sinon la condition
`place_de_cargaison_a_verifier`.

Bornes prudentes, identiques au dépôt et à la résolution : la cargaison de l’ouverture (un déchargement du poids 5
ou 8 peut échouer), la CAR de l’ouverture (la recherche du poids 3 ne la baisse jamais), sans les vaisseaux
construits ou reçus. La cargaison n’est donc jamais réduite par un ordre de son propriétaire : aucun partage à
trancher, aucune population tuée par son propre joueur.

Exemple : FE, 3 VC + 2 VT à CAR 1, 1 MP et 2 non-convertis (place 5) : sonder et céder un VC passe (place 3) ;
sonder et céder un VC et un VT est refusé (place 2 < 3). À CAR 2, 1 VC + 2 VT et 4 non-convertis : céder le VC
passe au dépôt (place 4) ; l’aperçu pose la condition.

Lecture écartée : appliquer le partage de NBL-D115 (le joueur tuerait ou jetterait sa propre cargaison par un
ordre de logistique ; aucune source).

Restent hors tranche (code `cargaison_de_populations_hors_tranche`) : l’attaque de robots et la construction de la
bombe par une flotte chargée ou qui charge, et le chargement d’une flotte porteuse de bombe.

## NBL-D118 — Ce que le combat publie d’une flotte chargée (acceptée le 13 décembre 2026)

NBL-D112 s’applique au combat. Le propriétaire voit la cargaison restante de sa flotte (`[3N]=1+2T`) ; le tireur et
les autres joueurs voient la flotte par son total (`[?]=3`), sans cargaison ni perte de cargaison. Les événements
`perte_n_combat` et `populations_detruites_en_cargaison`, comme `perte_mp_combat`, restent internes. Seule fuite
consentie : le motif de score `populations_detruites` du tireur, privé, compte les populations qu’il a détruites,
comme R02 compte ses points (§ VI.5 ; pour le Robotron, motif additionné aux populations tuées par ses robots et
sa bombe). Il renseigne le tireur sur le nombre de non-convertis perdus ; avec NBL-D115 (les MP partent d’abord), une perte
de non-convertis implique que la flotte visée finit sans MP et pleine de non-convertis, que le tireur peut
compter avec sa fiche détaillée (VC et VT). Fuite acceptée : conséquence directe des points de R02.

Lecture écartée : ne pas publier ces points (contraire aux points de la classe, publiés à chaque tour depuis R5).

## NBL-D119 — Lot C3 : nouveau profil `cargaison-populations/2` (acceptée le 13 décembre 2026)

Le lot C3 (déclarations « CP : j », « DP : j », « NCP : j », « NDP : j », monde d’autrui, chargements
concurrents, [plan](cargaison-populations.md)) ajoute le profil `cargaison-populations/2`, sur la base de
`cargaison-populations/1` (C1 et C2), avec les prédicats `robotron_population_rights_supported` (maillon de la
chaîne du Robotron) et `population_rights_supported` (la mécanique). Quatre actions au poids 1 :
`declarer_chargeur_population` (« CP : j »), `retirer_chargeur_population` (« NCP : j »),
`declarer_dechargeur_population` (« DP : j »), `retirer_dechargeur_population` (« NDP : j ») : sujet l’auteur,
cible le joueur j, sans quantité (les valeurs de la primitive `declarations-r02/1`). Deux registres
`population_loading_grants` et `population_unloading_grants` (paires (déclarant, bénéficiaire) triées) dans
l’instantané et le résultat ; `None` dans tous les autres profils, champ omis de l’empreinte du lot gelé et du
point de reprise.

Pourquoi un nouveau profil, et non une modification sur place comme NBL-D114 : le format change (deux champs
dans l’instantané, le résultat, l’empreinte du lot gelé et le point de reprise). Modifier `/1` sur place
rendrait indécodables (décodage strict) ses points de reprise et changerait l’empreinte de ses lots gelés, même
de recette ; et `/1` est désormais ouvrable (C2 a levé l’interdiction de NBL-D113). Le plan prévoit un nouveau
profil par lot ; NBL-D114 n’en était l’exception que parce que le format ne changeait pas. `/1` reste identique :
un chargement sur le monde d’autrui y est un refus motivé, deux flottes d’un joueur sur un monde y lèvent
`chargements_populations_concurrents_hors_tranche` (refusé au dépôt). Les lots R8 et C4 partiront de `/2`.

Lecture écartée : modifier `/1` en tolérant l’absence des registres (décodage non strict, deux sens pour un même
profil).

## NBL-D120 — Déclarations de chargeur et de déchargeur de populations : poids 1, persistantes (acceptée le 13 décembre 2026)

R02 § VII.3.3 p. 42 : « vous pouvez autoriser un joueur à charger ou décharger des populations sur vos mondes.
Pour cela, il faut le déclarer chargeur et/ou déchargeur de population » ; « Ces ordres peuvent être
respectivement annulés par NCP : j, NDP : j ». § VII.3.2 (MP, « De façon similaire ») : « Cette déclaration peut
être annulée par la suite ». § VIII.1 p. 46 : déclarations au poids 1, « immédiatement actives ».

- Le droit est directionnel (déclarant → bénéficiaire), vaut sur **tous** les mondes que le déclarant possède au
  poids où il s’exerce (5 ou 13), y compris un monde acquis plus tard ; il **persiste** d’un tour à l’autre
  jusqu’au retrait. « CP » et « DP » sont indépendants : retirer l’un ne retire pas l’autre.
- Effet dès le poids 1 du tour de la déclaration ; un retrait du même tour s’applique aussi au poids 5 et 13.
- Résolution par la primitive `declarations-r02/1` (`resolve_declarations_among_players`, même cœur que
  `resolve_declarations_v1`) : déclarations opposées du même auteur, pour le même droit et la même cible,
  refusées au dépôt (`declarations_contradictoires`) et levées à la résolution, comme pour les MP et les
  pilleurs.
- Cible : la chaîne du Robotron n’a pas de rubrique des noms officiels. Au dépôt, j doit figurer parmi les
  rencontres publiées de l’auteur, comme « J:j » (NBL-D62) ; sinon `destinataire_non_autorise`, sans dire
  pourquoi. À la résolution, une cible qui n’est pas un autre participant reçoit le même refus motivé.

Exemple : E déclare « CP : J » au tour 4 ; J charge sur E0 aux tours 4, 5, 6… ; « NCP : J » au tour 7 retire le
droit dès le poids 1 du tour 7 ; « DP : J », déclaré au tour 4, reste en vigueur.

Lectures écartées : un droit d’un seul tour (contraire à « annulés par » NCP/NDP) ; un droit par monde (l’ordre
ne nomme aucun monde) ; exiger la rubrique des noms (absente de la base ; l’ajouter changerait les rapports de
toute la chaîne).

## NBL-D121 — Charger et décharger sur le monde d’autrui (acceptée le 13 décembre 2026)

> **Amendée dans `complet/1` par NBL-D396.**

R02 § V.3 pp. 23–24 : « Pour charger une cargaison, il faut être propriétaire du monde. Si le monde ne vous
appartient pas, il faut que le propriétaire du monde vous ait déclaré chargeur » ; « Si vous avez été déclaré
chargeur de populations, vous pourrez charger des populations non converties » ; pour décharger des populations,
« il faut soit être propriétaire du monde, soit avoir été déclaré déchargeur de populations par le propriétaire du
monde, soit être en présence d’un monde n’ayant aucune population ». § VIII.1 p. 46 : « Les populations et robots
déchargés par les flottes sont comptées comme des populations émigrées ».

- Le droit se lit sur le propriétaire du monde au poids de l’ordre (5 ou 13) et le registre après le poids 1.
  Sans droit : refus motivé `autorisation_chargement_populations_requise` ou
  `autorisation_dechargement_populations_requise` ; jamais de levée. Monde neutre : aucun droit
  (`possession_au_poids_13_requise`, `possession_au_poids_5_requise`) ; décharger sur un monde sans population
  le prendrait : lot C4.
- **Déchargement chez autrui = émigration de l’auteur vers ce monde** : les non-convertis rejoignent les arrivées
  du poids 5, avec la limite de NBL-D110 (plafond + 10, toutes arrivées comprises) ; le monde garde son
  propriétaire (seul un monde neutre change de mains par émigration) et sa population compte les arrivants. Ils
  cessent d’être une cargaison et deviennent des habitants du monde d’autrui (D111 : ils ne comptaient pour
  personne à bord).
- Chargement chez autrui : mêmes règles que NBL-D109 (poids 13, après les MP, x plafond), et **le monde garde au
  moins un habitant**, quel que soit le chargeur : un monde vidé par un chargeur deviendrait neutre (§ VII.4),
  cas non attesté et qui ferait du droit de charger un droit de prendre le monde.
- Mines et mondes robotisés : comme sur son propre monde (NBL-D113 : mine hors tranche ; pas de non-convertis sur
  un monde robotisé ; y décharger des humains reste hors tranche, R8 et R9). Les MP ne suivent pas : le droit
  « C : j » n’est pas dans la chaîne, charger des MP chez autrui reste un refus motivé (`possession_requise`).

Exemple : E0 (E, 10 habitants, plafond 20). FJ (J, 4 VC) avec « CP : J » de E charge 4 au poids 13, E0 en garde 6.
FJ porte 4 non-convertis avec « DP : J » : E0 passe à 14 au poids 5 et reste à E. E0 à 18 habitants : 12
déchargés passent (30), 13 lèvent `surpopulation_a_l_arrivee`, refusé au dépôt de J.

Lectures écartées : prise du monde par l’arrivant le plus nombreux (« Le déchargement ne peut donc pas servir
d’arme pour envahir quelqu’un », § V.3 p. 24) ; chargement jusqu’au dernier habitant chez autrui ; déchargement
hors limite d’arrivée (contraire à « comptées comme des populations émigrées »).

## NBL-D122 — Chargements concurrents de populations : prorata, comme les MP (acceptée le 13 décembre 2026)

§ VIII.1 p. 47 : poids 13, « Matières premières (MP) », « Populations (N, C, R) », puis « Résolution des conflits
lors du chargement (ex : plusieurs joueurs veulent charger tous les MP d’un même monde) », sans mode de partage.
NBL-D29 (MP) le fixe ; C3 l’applique aux non-convertis :

- demande de chaque flotte autorisée = min(x, place restante après les MP) ; sans x, sa place ;
- population chargeable du monde = population au poids 13 − 1 (NBL-D121) ;
- si les demandes tiennent, chacune est servie ; sinon, partage au prorata des demandes, d’abord entre joueurs
  (demandes agrégées), puis entre les flottes de chaque joueur, aux plus forts restes (NBL-D05) ; tirage seulement
  pour un reste à égalité (clé `prorata-plus-forts-restes/1/chargements_populations_joueurs` ou
  `…/chargements_populations_flottes/<joueur>`, poids 13, monde) ; ni priorité au propriétaire, ni ordre de dépôt ;
- une demande refusée (sans droit, monde robotisé) ne réduit pas la part des autres ; une part nulle est le refus
  motivé `aucune_population_chargeable`.

Exemples : E0, 10 habitants (9 chargeables). FE (E, 3 VC + 2 VT, place 5) et FJ (J, 8 VC, place 8, chargeur
déclaré) : demandes 13 ; 9 × 5/13 = 3,46 et 9 × 8/13 = 5,54 → 3 et 6, E0 garde 1, aucun tirage. Deux flottes de E
(5 VC chacune) : 10 demandés, 9 chargeables → 4,5 et 4,5, un tirage donne 5 et 4. FE, FF (E, 5 + 5) et FJ (J, 8) :
E 9 × 10/18 = 5, J 4, puis les 5 de E entre FE et FF. Avec un seul chargeur, le résultat est celui de C1
(min(x, place, population − 1)).

Lectures écartées : priorité au propriétaire (écartée pour les MP par NBL-D29) ; ordre de dépôt ou d’identifiant ;
refus du tour (le joueur ne connaît ni les demandes d’autrui ni le registre).

## NBL-D123 — Qui voit les déclarations de populations (acceptée le 13 décembre 2026)

Comme les droits de MP (T12a) et de pillage (T08b) : les registres sont privés, dans l’instantané, le résultat, le
point de reprise et le dossier de rejeu, jamais dans un rapport, la carte ou un dépôt public. Les changements de
droit sont des traces internes du poids 1. Le déclarant reçoit le résultat de sa déclaration (appliquée ou non) ;
le bénéficiaire ne l’apprend que par l’issue de ses propres ordres (le rapport ne publie que « appliqué ou non »,
sans motif) et par sa cargaison (NBL-D112) ; le propriétaire du monde voit sa population changer. Au dépôt et dans
le brouillon, un chargement ou un déchargement sur le monde d’autrui vu au tour est accepté avec la condition
`autorisation_chargement_populations_a_verifier` ou `autorisation_dechargement_populations_a_verifier` ; les
déclarations proposent comme destinataires les rencontres publiées.

Cette absence de publication ne crée pas d’information cachée au sens de NBL-D70 : aucun droit, présent ou absent,
ne fait lever un lot. Sans droit, l’ordre est un refus motivé ; avec droit, la garde a déjà jugé l’ordre au pire
cas (le déchargement compté dans les arrivées).

Lecture écartée : publier au bénéficiaire la liste de ceux qui l’ont déclaré (proposition web à reprendre avec la
refonte de l’interface ; aucun rapport historique attesté ne la montre).

## NBL-D124 — Hors tranche de C3 et garde du dépôt (acceptée le 13 décembre 2026)

Au dépôt (`_population_cargo_diagnostics`, codes de la résolution) : un monde neutre
(`cargaison_populations_monde_neutre_hors_tranche`, lot C4), une mine (`cargaison_populations_et_mine_hors_tranche`),
un monde robotisé (`aucun_non_converti_sur_monde_robotise`, `dechargement_sur_monde_robotise_hors_tranche`), un
monde non vu au tour (`cargaison_populations_monde_d_autrui_hors_tranche`). La garde de NBL-D70 compte le
déchargement chez autrui dans les arrivées du monde (population publiée au plus haut, plafond sans agrandissement
d’autrui) : `surpopulation_a_l_arrivee` au pire cas. Plus de refus `chargements_populations_concurrents_hors_tranche`
dans ce profil.

Restent des levées que seuls les ordres d’autres joueurs provoquent (information cachée) : leurs arrivées sur le
même monde (émigrations, déchargements, `surpopulation_a_l_arrivee`), et celles de la base. Convertis (C5), robots
(R8), monde sans population (C4), droit de MP « C : j » et pillage restent hors de la chaîne.

## NBL-D125 — Lot C4 : nouveau profil `cargaison-populations/3` (acceptée le 13 décembre 2026)

Le lot C4 (déchargement sur un monde sans population, [plan](cargaison-populations.md)) ajoute le profil
`cargaison-populations/3`, sur la base de `cargaison-populations/2` (C1 à C3), avec les prédicats
`robotron_population_capture_supported` (maillon de la chaîne du Robotron) et `population_capture_supported` (la
mécanique). Aucune action nouvelle : « F_f D (x) N » (`decharger_non_convertis`) change seulement de portée. Aucun
champ nouveau : instantané, résultat, empreinte du lot gelé et point de reprise ont exactement les champs de `/2`.

Pourquoi un nouveau profil, alors que le format ne change pas (critère de NBL-D114) : un tour résolu sous `/2`
changerait. Dans `/2`, un déchargement sur son propre monde de plafond nul est accepté au dépôt avec la condition
`possession_au_poids_5_a_verifier` ; si l’ouverture vide ce monde (§ IV.6 p. 21), il est neutre et vide au poids 5,
et `/2` résout le déchargement en refus motivé `possession_au_poids_5_requise` (la cargaison reste à bord). Sous
C4, le même lot prend le monde. Ce cas n’était pas un refus « hors tranche » levé à la résolution, mais un résultat
officiel : la modification sur place est exclue (contrairement à NBL-D114, où chaque cas nouveau levait). `/2` reste
identique : monde neutre refusé au dépôt (`cargaison_populations_monde_neutre_hors_tranche`), refus motivé à la
résolution. Exemple (test `test_own_world_emptied_at_the_opening_is_taken_back`) : E0 de E, 5 habitants, plafond 0,
FE y porte 3 non-convertis ; tirage où les 5 meurent à l’ouverture : `/2` refuse le déchargement, E0 reste neutre ;
`/3` rend E0 à E avec 3 habitants.

Les lots R8 et C5 partiront de `/3`.

Lecture écartée : modifier `/2` sur place (change un résultat officiel possible, dépôt accepté à l’appui).

## NBL-D126 — Décharger sur un monde sans population le prend, comme une émigration (acceptée le 13 décembre 2026)

R02 § V.3 p. 24 : pour décharger des populations, « il faut soit être propriétaire du monde, soit avoir été déclaré
déchargeur de populations par le propriétaire du monde, soit être en présence d’un monde n’ayant aucune population
(ni même un robot). Dans ce dernier cas, le monde sera capturé ». § VIII.1 p. 46, poids 5 : « On note le nombre de
N, C et R émigrés sur chaque monde et qui les émigre » ; « Les populations et robots déchargés par les flottes sont
comptées comme des populations émigrées » ; puis « Résolution des conflits issus de l’émigration […] L’éventuel
nouveau propriétaire du monde est déterminé. Un monde capturé par émigration est immédiatement disponible pour les
ordres qui suivent ». § IV.2 p. 15 et § VII.4 p. 44 : un monde neutre est pris par le seul émigrant, sinon par celui
qui a émigré le plus de populations ; égalité : il reste neutre ; il est pris « avec ses protections ». § VII.4 :
« Un monde sans population est toujours neutre ».

Dans `cargaison-populations/3` (`_unload_populations(capture=True)`) :

- **Condition** : le monde d’orbite d’ouverture est neutre et sans population au poids 5, **avant les arrivées de ce
  poids** (après la surpopulation d’ouverture ; un monde neutre n’a pas de départ). Émigrations et déchargements
  sont notés ensemble avant la résolution du conflit : une émigration du même tour ne ferme pas le monde au
  déchargement. Tout joueur peut y décharger, sans déclaration.
- **Effet** : le chemin de l’émigration, sans code nouveau. Les non-convertis rejoignent les arrivées
  (`incoming`, par joueur, déchargements et émigrations additionnés), avec la limite de NBL-D110 (plafond + 10,
  `surpopulation_a_l_arrivee`) ; la résolution de l’émigration attribue le monde au seul arrivant ou au plus
  nombreux (égalité : neutre, avec tous les arrivants), avec ses VI et VP, et trace `capture_emigration` (liste
  « captures » du rapport, premier preneur du Jihad, comme une émigration). Ensuite, tout se passe comme pour un
  monde pris par émigration : VI et VP utilisables au poids 11, MP et populations chargeables au poids 13 par le
  nouveau propriétaire, capture ordinaire possible par une flotte en guerre (« se le faire reprendre avant la fin
  de ce même tour », § IV.2), enveloppes selon D15 à l’étape de capture.
- **Monde possédé sans population** : il n’existe pas (l’instantané refuse `monde_possede_sans_population` ; un
  monde vidé à l’ouverture devient neutre) ; le cas de R02 est donc couvert par un monde propre ou d’autrui vidé
  par l’ouverture, neutre au poids 5, que le déchargement prend (NBL-D125).
- **Points** : aucun point propre à la prise ; les points suivent l’état final (populations contrôlées de
  l’Empereur, mondes du Robotron : un monde pris par des humains n’est pas robotisé, NBL-D74).

Exemples (`tests/test_cargaison_capture.py`) : N neutre, 0 habitant, 3 VI, 2 VP ; FE (E) y porte 4 non-convertis :
« FE D N » donne N à E avec 4 habitants, 3 VI et 2 VP ; « FE D 2 N » le prend avec 2, 2 restent à bord. Avec K qui
émigre de K0 vers N au même tour : 3 émigrés → E (7 habitants) ; 4 → égalité, N neutre à 8 ; 5 → K (9). FE (E, 4)
et FK (K, 5) déchargent : K, 9 habitants. E décharge 2 et émigre 2 de E0, K émigre 3 : E (7). Monde bombé (plafond
0) : 10 déchargés le prennent, 11 lèvent `surpopulation_a_l_arrivee` (refusé au dépôt).

Lectures écartées : déchargement après la résolution des émigrations (un monde déjà rempli par un émigrant
fermerait le déchargement ; contraire à « comptées comme des populations émigrées », notées ensemble) ;
priorité du déchargeur ou du premier arrivant (aucune source ; § IV.2 tranche par le nombre) ; prise par le
déchargeur même à égalité (contraire à § VII.4) ; ne prendre que les protections (aucune source).

## NBL-D127 — Monde neutre peuplé, mine et garde du dépôt (acceptée le 13 décembre 2026)

- **Monde neutre peuplé** : refus motivé `dechargement_sur_monde_neutre_peuple`, la cargaison reste à bord.
  § V.3 p. 24 n’ouvre que trois cas (propriétaire, déchargeur déclaré, monde sans population) et conclut : « Le
  déchargement ne peut donc pas servir d’arme pour envahir quelqu’un ». Une émigration, elle, prend un monde neutre
  peuplé (§ IV.2) ; un déchargement non. Au dépôt, d’après le rapport : refusé avec le même code si le monde,
  neutre et vu au tour, reste peuplé dans tous les cas d’ouverture (population publiée et plafond tous deux non
  nuls, ou robots) ; accepté avec la condition `prise_par_dechargement_a_verifier` s’il peut être vide (population
  nulle, ou plafond nul : l’ouverture peut tout tuer). La résolution tranche alors : prise ou refus motivé, jamais
  de levée (exemple : N, 6 habitants, plafond 0 ; sur 40 tirages, les deux issues).
- **Mine** : hors tranche, comme toute cargaison de populations sur une mine (NBL-D113) : refus au dépôt et
  `cargaison_populations_et_mine_hors_tranche` à la résolution. La prise d’une mine par déchargement suivrait D09
  (compteur, `_start_mine_possession`) comme l’émigration ; lever le refus pour la seule mine neutre et vide, et non
  pour sa propre mine, serait incohérent : il reste à faire pour toute la cargaison.
- **Garde du dépôt (NBL-D70)** : un déchargement non nul de l’auteur sur un monde neutre vu, vide dans un cas
  d’ouverture, compte comme une émigration de l’auteur : contrôle de capture (population et possession au poids 5
  par cas d’ouverture, monde industriel qui change de camp, enveloppes), transfert vers les protections du monde
  (`protection_de_monde_neutre_hors_tranche` levé seulement si le monde, dans un cas où il est neutre, est peuplé),
  limite d’arrivée (déjà en C1), capture potentielle pour les chargements de MP (`possession_a_verifier_au_poids_13`),
  de populations (`prise_avant_chargement_a_verifier`, sinon `possession_au_poids_13_requise`) et les VP du monde.
  Monde neutre non vu au tour : refusé (`cargaison_populations_monde_d_autrui_hors_tranche`).

Restent des issues que seuls les ordres d’autres joueurs décident (information cachée) : émigrations et
déchargements concurrents (égalité, prise par un autre), et celles de la base.

Lectures écartées : refus au dépôt de tout monde neutre de plafond nul (interdirait un cas que R02 décrit) ;
prise d’un monde neutre peuplé par déchargement (contraire à « ne peut donc pas servir d’arme pour envahir »).

## NBL-D128 — Robots et visibilité du déchargement sur un monde vide (acceptée le 13 décembre 2026)

- **Robots** : des non-convertis déchargés et des robots émigrés (« E x R », R6) sur le même monde au même tour
  relèvent du conflit robots–humains de NBL-D93 (§ V.3 p. 24 : « il en va de même si des populations humaines sont
  déchargées sur un monde robotisé ») : `emigration_robots_et_populations_hors_tranche`, refusé au dépôt quand les
  deux ordres sont de l’auteur, levé à la résolution sinon (information cachée, comme une émigration humaine). Un
  déchargement refusé (monde peuplé) ne compte pas. Un monde robotisé neutre est peuplé (« ni même un robot ») :
  refus motivé. Les robots à bord (« D x R ») restent au lot R8.
- **Visibilité** : comme NBL-D112 et NBL-D118. Le déchargement reste une trace interne ; seule la prise
  (`capture_emigration`) entre dans la liste « captures » de tout joueur qui voit le monde (l’auteur comme un
  observateur), comme pour une émigration. Ces observateurs voient aussi son nouveau propriétaire et sa population,
  ni la flotte déchargeuse ni sa cargaison. Le brouillon propose « Décharger des populations » aux flottes chargées en orbite
  d’un monde neutre vu sans population (au plus bas), avec la règle de prise.
- **Reprise** : `_valid_result_population_rights` lit le droit de déchargement, comme le moteur, sur la phase qui
  précède le poids 5 (avant les arrivées) : monde neutre et vide, propriétaire ou déclarant. Le chargement du poids
  13 se lit au poids 13, comme en C3 (complété par NBL-D129).

Lecture écartée : laisser les robots et les humains se battre au poids 5 (conflit non tranché, lots R8 et R9).

## NBL-D129 — Garde d’un monde pris au poids 5 : stocks, arrivées et reprise (acceptée le 14 décembre 2026)

Revue du lot C4. Trois corrections du dépôt et du point de reprise ; aucune règle ni aucun résultat officiel ne
change (moteur intact).

- **VI et VP d’un monde pris** (`validate`, cessions du poids 11 depuis un monde) : un monde neutre vu au tour, que
  le lot de l’auteur peut prendre au poids 5 (`potential_captures` : émigration gagnante, ou déchargement sur un
  monde vide dans un cas d’ouverture), est borné par ses VI et VP publiés, comme un monde propre :
  `vi_connus_insuffisants` ou `vp_connus_insuffisants` si la somme demandée les dépasse ; sinon la condition
  `possession_et_vaisseaux_a_verifier` demeure. Auparavant, seule la condition était posée et deux cessions de 1 VI
  depuis un monde pris qui n’en a qu’un levaient `conflit_de_ressource_transfert` au poids 11. Jamais excessif : un
  monde neutre ne gagne aucun vaisseau avant le poids 11 (aucune construction ni apport d’autrui sur un monde
  neutre ; flottes neutres armées impossibles dans ces profils), le combat ne peut qu’en ôter ; une somme au-delà du
  stock publié lève donc si le monde est pris et que chaque ordre tient seul, et n’aboutit sinon à aucun transfert
  complet (refus motivés `vi_insuffisants`, `possession_requise`) : même convention que pour un monde propre.
  Le trou existait aussi sur `main` pour une prise par émigration (`robotron-emigration/1`, `robotron-bombe/1`,
  `cargaison-populations/1` et `/2`) : la garde y refuse désormais ces lots, qui levaient seuls (mesure du
  différentiel dans `docs/cargaison-populations.md`). La conversion VP → VI (`possession_et_vp_a_verifier`) n’est
  pas touchée.
- **Surpopulation à l’arrivée sur un monde neutre** (`_combat_guard`, profil `/3`) : les non-convertis déchargés
  n’arrivent que sur un monde vide au poids 5 ; si des habitants survivent à l’ouverture, le déchargement est un
  refus motivé (NBL-D127). Arrivées au plus haut : population publiée + émigrations si le monde reste peuplé dans
  tous les cas d’ouverture ; sinon `max(population publiée, déchargements) + émigrations`. Exemple : N neutre,
  3 habitants, plafond 0, « FE D 9 N » : accepté (survivants : refus motivé ; morts : 9 ≤ 10) ; avec 2 émigrés de
  E0 en plus : refusé `surpopulation_a_l_arrivee` (11 > 10 si l’ouverture vide le monde).
- **Point de reprise** : le droit de déchargement se lit sur la phase qui précède le poids 5, propriétaire compris
  (le monde est pris au poids 5, après le déchargement). Contrefaçon couverte par les tests : N rendu peuplé
  (3 habitants) à la phase 4 en gardant la prise de E : refusée.

Limites : un point de reprise qui retire l’événement de déchargement et rend la cargaison, ou qui porte le
déchargement sur un monde propre de l’auteur autre que celui de l’orbite, n’est pas recoupé par
`_valid_result_population_rights` (contrôle des droits, pas de la cargaison ni de l’orbite ; limite de C1 à C3).

## NBL-D130 — Lot C5 : nouveau profil `missionnaire-cargaison/1` (acceptée le 14 décembre 2026)

Le lot C5 (convertis transportés, [plan](cargaison-populations.md)) ajoute le profil `missionnaire-cargaison/1`
(`MISSIONARY_CARGO_PROFILE`), maillon de la chaîne du Missionnaire sur la base de `missionnaire-jihad/1` (M1 à M7),
avec deux prédicats : `missionary_population_cargo_supported` (le maillon, qui ouvre aussi
`population_cargo_supported`) et `convert_cargo_supported` (la mécanique). Quatre actions nouvelles :
« F_f C (x) C » (`charger_convertis`, poids 13), « F_f C (x) P » (`charger_populations`, poids 13),
« F_f D (x) C » (`decharger_convertis`, poids 5), « F_f D (x) P » (`decharger_populations`, poids 5), avec
« C x N » et « D x N » de C1. Un champ nouveau, `convert_cargo` (`ConvertCargo(fleet, faith, count)`, trié par
flotte, Foi du propriétaire, au moins 1), dans l’instantané et le résultat, `None` dans tous les autres profils ;
l’empreinte du lot gelé l’omet quand il est `None`, et le point de reprise (`_RECORDS`) ne l’écrit que dans ce
profil : les points de reprise antérieurs restent identiques octet pour octet.

Pourquoi la chaîne du Missionnaire et `missionnaire-jihad/1` : R02 § V.3 p. 24, « Un missionnaire est le seul à
pouvoir charger ses convertis » ; seuls les profils du Missionnaire ont des convertis (`converts`, M2), une Foi,
la conversion (M3), l’émigration des convertis (M4, D53, D54), les martyrs et pénalités (M6) et le Jihad (M7),
que § VI.4 lie aux populations détruites. `cargaison-populations/3` est sur la chaîne du Robotron, sans
Missionnaire ni convertis : y ajouter les convertis supposerait d’y raccorder M2 à M7.

Lots repris : C1 (« C x N », « D x N », place, garde d’une flotte chargée, NBL-D108 à NBL-D113) et C2 (combat
d’une flotte chargée, sondage et cession bornés par la place, NBL-D114 à NBL-D118), par `population_cargo_supported`.
Non repris : C3 (déclarations « CP » et « DP », monde d’autrui) et C4 (prise d’un monde vide par déchargement),
hors tranche ici (NBL-D135) : leurs règles de propriété croisent la Foi des convertis déchargés (§ V.3 : un
déchargeur déclaré sur le monde d’une autre Foi) et la prise par une Foi (D54), à trancher ensemble plus tard.

Aucun profil existant ne change : la matrice des `*_supported` et d’`action_supported` des 98 profils existants est
identique à `main` (mesure dans `docs/cargaison-populations.md`).

Lecture écartée : étendre `cargaison-populations/3` (chaîne du Robotron, sans Missionnaire) ou modifier
`missionnaire-jihad/1` sur place (changerait des résultats officiels : refus `ordre_hors_tranche` devenant
acceptés, motifs nouveaux).

## NBL-D131 — Qui charge et décharge des convertis, et leur Foi (acceptée le 14 décembre 2026)

> **Amendée dans `complet/1` par NBL-D396.**

R02 § V.3 pp. 23–24 : « Un missionnaire est le seul à pouvoir charger ses convertis » ; « Si un missionnaire a été
déclaré chargeur de populations, il pourra charger non seulement ses convertis mais également des non-convertis » ;
pour décharger, « il faut soit être propriétaire du monde, soit avoir été déclaré déchargeur […] soit être en
présence d’un monde n’ayant aucune population ». § VIII.1 p. 46 (poids 5) : « Les populations et robots déchargés
par les flottes sont comptées comme des populations émigrées » ; p. 47 (poids 13) : « Chargement des MP puis des
Populations (N, C, R) ».

Dans `missionnaire-cargaison/1` :

- **Chargement (poids 13)** : sur son propre monde seulement (refus motivé `possession_au_poids_13_requise`),
  après les MP, dans la place restante (MP, non-convertis et convertis partagent la place, § IV.3.5), x plafond
  (NBL-D109), un habitant reste sur le monde. « C x C » : réservé au Missionnaire (refus motivé
  `convertis_reserves_au_missionnaire`), qui ne charge que les convertis **de sa Foi** présents sur le monde
  (`aucun_converti_chargeable` sinon). Convertis d’une autre Foi : jamais chargés (« ses convertis »).
- **Foi à bord** : les convertis d’une flotte sont toujours de la Foi de son propriétaire (contrôle de l’instantané :
  `cargaison_convertis_invalide`) ; une flotte ne change pas de propriétaire avec une cargaison dans ce profil.
- **Déchargement (poids 5)** : sur son propre monde seulement (refus motivé `possession_au_poids_5_requise`). Les
  convertis déchargés sont des émigrés de sa Foi : ils rejoignent les arrivées (`incoming`, même limite plafond
  + 10, `surpopulation_a_l_arrivee`) et les arrivées de convertis (`arriving`), puis suivent NBL-D54 : avec les
  convertis de sa Foi, ou face à une autre Foi présente dans le conflit A3 de l’étape « Conversion ».
- **Un ordre par flotte et par phase** : un chargement (C x N, C x C, C x P) et un déchargement (D x N, D x C,
  D x P) au plus par flotte (`ordres_populations_multiples`, au dépôt comme à la résolution) ; un chargement et un
  déchargement de la même flotte restent admis. Un seul chargeur par monde (pas de déclaration) : la garde de
  concurrence de C1 vaut pour les trois chargements.

Exemple (tests `test_load_converts_of_ones_faith`, `test_unload_converts_joins_the_faith`) : M0 de M, 10 habitants
dont 4 convertis de M ; FM (3 VC + 2 VT, CAR 1) : « FM C 3 C » emporte 3 convertis, M0 garde 7 habitants dont 1
converti ; « FM C C » emporte les 4. FM porte 3 convertis en orbite de M0 (2 convertis de M) : « FM D C » donne
13 habitants et 5 convertis au poids 5 (6 après la conversion).

Lectures écartées : un Empereur chargeant des convertis d’un Missionnaire (contraire à « seul ») ; un Missionnaire
chargeant les convertis d’une autre Foi (« ses convertis ») ; des convertis déchargés comptés au donneur d’ordre
plutôt qu’à la Foi (identique ici, la Foi étant le propriétaire de la flotte).

## NBL-D132 — « C x P » et « D x P » : le rapport N / C au prorata de NBL-D53 (acceptée le 14 décembre 2026)

> **Amendée dans `complet/1` par NBL-D400.**

R02 § V.3 p. 24 : « C x P » et « D x P » chargent ou déchargent « en conservant le rapport avec lequel ils sont
présents ». Même règle que « E x P » (NBL-D53), sans tirage : la part convertie est `x × C / (N + C)` arrondie au
plus proche, la demi-unité aux non-convertis (`_half_down`).

- **« C x P »** : N = non-convertis libres du monde (population moins tous les convertis présents, toutes Foi),
  C = convertis de la Foi du chargeur s’il est Missionnaire, 0 sinon : « C x P » ne prend jamais les convertis
  d’une autre Foi ; pour un non-Missionnaire, « C x P » vaut « C x N ». x est d’abord borné (place, N + C,
  population − 1), puis réparti.
- **« D x P »** : N et C = cargaison de la flotte à l’ouverture du poids 5 ; sans quantité, tout.

Exemples (tests `test_load_populations_keeps_the_ratio`, `test_unload_populations_keeps_the_ratio`) : M0, 10
habitants dont 4 convertis de M, « C 5 P » : 5 × 4 / 10 = 2 → 3 N et 2 C. M0 à 12 habitants dont 3 convertis,
place 7 : 7 × 3 / 12 = 1,75 → 5 N et 2 C. 1 N et 1 C chargeables, x = 1 : 0,5 → 1 N. FM porte 4 N et 3 C,
« D 5 P » : 5 × 3 / 7 = 2,14 → 3 N et 2 C déchargés.

Lectures écartées : tirage aléatoire (aperçu inexact, clé de tirage nouvelle) ; demi-unité aux convertis (une Foi
servie au-delà du strict rapport, contraire au choix de NBL-D53) ; « C x P » prenant les convertis d’autres Foi
(contraire à « seul à pouvoir charger ses convertis »).

## NBL-D133 — Les convertis à bord ne convertissent pas et ne comptent pas (acceptée le 14 décembre 2026)

> **Amendée dans `complet/1` par NBL-D394.**

Les convertis à bord ne sont sur aucun monde : ils ne comptent ni pour la conversion (étape « Conversion », M3), ni
pour « 1 point pour 10 convertis » (NBL-D47 : convertis des mondes), ni pour la surpopulation ; les PC (« F_f D x
PC », M5) ne les déconvertissent pas (§ V.4 : les PC agissent sur le monde). Ils comptent dans la place de la
flotte et dans la défense de sa cargaison (§ VII.1.2 p. 37, NBL-D115), avec les non-convertis et les MP.

Exemple (`test_converts_aboard_do_not_convert_nor_count`) : FM en orbite de E0 avec 10 convertis à bord et 2 sur
E0 : conversion, Foi et points identiques au même tour sans cargaison ; motif `convertis` à 0.

Lecture écartée : compter les convertis à bord pour la Foi (aucune source ; § VI.4 compte les convertis « de la
galaxie » par monde).

## NBL-D134 — Combat d’une flotte chargée de convertis : partage N / C, martyrs et points (acceptée le 14 décembre 2026)

> **Martyrs et points remplacés dans `complet/1` par NBL-D354.**

Sources : § VI.4.2 p. 30, les VP « peuvent tirer sélectivement sur les convertis ou les non-convertis, ce qu’une
flotte ne peut pas faire » ; § VI.4 p. 29, « 2 points par martyr * », « Un martyr est une population convertie tuée
par un autre joueur », « * Sauf si la personne tuant le converti est celle à qui le missionnaire a déclaré le
Jihad », « Il perd un point par vaisseau, population ou par industrie qu’il détruit en combat sauf s’il a déclaré
le Jihad », Jihad : « 2 points par population ou vaisseau » détruit, mondes corrompus compris ; § VI.1 et § VI.3 :
l’Empereur et l’Antiquaire perdent un point par population « (convertie ou non convertie) détruite ».

- **Partage** : le nombre de populations perdues reste celui de C2 (NBL-D115, place des vaisseaux restants,
  populations après les MP). Il se répartit entre non-convertis et convertis au rapport de la cargaison, au
  prorata de NBL-D53, demi-unité aux non-convertis (`_split_cargo_loss`) : une flotte ne choisit pas.
- **Martyrs** : chaque converti tué par un autre joueur rapporte 2 points à sa Foi (le propriétaire de la flotte),
  motif `martyrs`, publié seulement s’il n’est pas nul ; aucun si le tireur est la cible du Jihad de cette Foi.
  Trace interne `martyrs_en_cargaison` (flotte, Foi, tireur, nombre), non publiée.
- **Tireur** : Empereur et Antiquaire −1 par population, convertie ou non, motif `populations_detruites` (NBL-D116,
  désormais publié s’il n’est pas nul dans ce profil aussi) ; Missionnaire : les populations détruites s’ajoutent
  à ses destructions (D59, D64) : −1 chacune (`destructions_en_combat`), ou +2 en Jihad contre la victime
  (`destructions_en_jihad`, monde corrompu compris), au lieu de `populations_detruites`.
- **Levée de NBL-D116** : dans ce profil, le Missionnaire tireur n’y lève plus
  `populations_detruites_en_cargaison_hors_tranche` (les profils de C2 à C4, sans Missionnaire, ne changent pas).
- **Tir concentré** : non-convertis et convertis perdus se partagent séparément entre les tireurs au prorata de
  leur puissance exacte (NBL-D60, `split_grouped_loss`), pour attribuer chaque martyr à son tueur.
- **Garde du dépôt (NBL-D70)** : la cargaison double au plus la défense de la flotte visée (§ VII.1.2 p. 37,
  défense × (1 + cargaison / place)) et la base refuse toujours une flotte vidée par un tir
  (`combat_flotte_detruite_hors_tranche`). Dans ce profil seulement, la garde du Jihad (NBL-D63) couvre tous les
  tirs directs et conditionnels de toutes les classes sur une flotte d’autrui : pire cas avec la taille publiée,
  le DEF publié du propriétaire visé (sinon 1), la cargaison pleine, l’ATT au plus haut du tour et les apports
  du lot à la flotte tireuse comptés comme des VC. Refus `tir_destruction_complete_hors_tranche` (code du lot R2),
  ou `tir_en_jihad_destruction_complete_hors_tranche` avec le +4 contre la cible du Jihad. Ce n’est pas une
  information cachée : la cargaison d’autrui n’est pas publiée (`[?]`), mais son pire cas l’est.
- **Reprise** : le point de reprise exige, flotte par flotte, (perte N, perte C) = `_split_cargo_loss` sur la
  cargaison à l’ouverture du poids 14 (ouverture − déchargés + chargés), des martyrs au plus égaux aux convertis
  perdus et de la Foi de la flotte, et un motif `martyrs` égal à 2 × les martyrs de chaque joueur.

Exemple (tests `CombatTests`) : FM (M) 2 VC + 6 VT à CAR 1, 4 N et 2 C, en orbite de E0 (1 VP), touché par 5 VC
de E : il perd 2 VC et 3 VT, place 3, 3 populations perdues : 3 × 2 / 6 = 1 C et 2 N ; E −3, M +2 (martyr). Même
tir par J (Missionnaire) : −8 (5 vaisseaux et 3 populations) ; J en Jihad contre M : puissance +4, 6 vaisseaux et 4
populations (3 N, 1 C) : +20 ; M garde son martyr (+2), le Jihad étant celui de J. M en Jihad contre E : aucun
martyr. Tir concentré de E (4 VC) et P (3 VC) sur 5 N et 5 C : 2 N et 2 C perdus, 1 N et 1 C pour chacun ;
E −2, P −2, M +4.

Lectures écartées : pertes de convertis d’abord, ou de non-convertis d’abord (aucune source ; § VI.4.2 exclut la
sélection pour une flotte) ; tirage (clé nouvelle sans source) ; martyr compté au Missionnaire qui tire sur sa
propre flotte (impossible : un joueur ne tire pas sur lui-même) ; aucun point au Missionnaire tireur pour les
populations (contraire à « par vaisseau, population ou par industrie »).

## NBL-D135 — Hors tranche de C5 (acceptée le 14 décembre 2026)

> **Amendée dans `complet/1` par NBL-D396.**

Restent hors du profil, refusés au dépôt **et** à la résolution :

- **Monde d’autrui ou neutre** : chargement et déchargement (N, C, P) ; au dépôt
  `cargaison_populations_monde_d_autrui_hors_tranche` (comme C1), à la résolution refus motivé
  `possession_au_poids_5_requise` ou `possession_au_poids_13_requise` (le monde peut avoir changé de propriétaire).
- **Déclarations « CP » et « DP »** (C3) et **prise d’un monde vide par déchargement** (C4) : actions
  `ordre_hors_tranche` ; champs `population_loading_grants` et `population_unloading_grants` absents.
- **Mines** : `cargaison_populations_et_mine_hors_tranche` (NBL-D127), au dépôt et à la résolution.
- **Robots et Bombe** (R8, R7) : la classe Robotron n’est pas admise dans la chaîne du Missionnaire.
- **Brouillon** : il nomme les quatre ordres et leurs conditions, mais n’en propose aucun d’office (comme C1).
- **Surpopulation à l’arrivée** : un déchargement est exact (cargaison publiée) et aucune mort de l’ouverture
  n’est garantie (une chance sur deux par excédentaire) ; si le monde peut dépasser sa limite quand tous les
  excédentaires survivent, le dépôt refuse avec le code de la résolution (`surpopulation_a_l_arrivee`, ou
  `surpopulation_et_mine_hors_tranche`) au lieu de la condition `place_a_verifier_au_poids_5`. Une arrivée sans
  déchargement garde la condition, comme dans les autres profils.
- **Aperçu** : « C x N » ou « C x P » sur son monde où restent les convertis d’une autre Foi porte la condition
  `monde_entierement_converti_a_verifier` : avec la conversion du poids 15, le monde peut finir entièrement converti
  et passer à cette Foi à l’étape de capture (R02 § VII.4 p. 44, NBL-D48).

Lecture écartée : ouvrir les déclarations dans ce lot (la Foi des convertis déchargés chez un autre joueur et la
prise d’un monde neutre par une Foi demandent un lot à part, sur `missionnaire-cargaison/1`).

## NBL-D136 — Lot R8 : nouveau profil `robotron-cargaison/1` et robots à bord (acceptée le 14 décembre 2026)

Le lot R8 (robots transportés, [plan](robotron.md#r8--profil-robotron-cargaison1)) ajoute le profil
`robotron-cargaison/1` (`ROBOT_CARGO_PROFILE`), maillon de la chaîne du Robotron sur `cargaison-populations/3` (R2
à R7, C1 à C4), avec deux prédicats : `robotron_robot_cargo_supported` (le maillon, qui ouvre aussi la prise de C4,
`robotron_population_capture_supported`) et `robot_cargo_supported` (la mécanique). Deux actions nouvelles :
« F_f C (x) R » (`charger_robots`, poids 13) et « F_f D (x) R » (`decharger_robots`, poids 5). Un champ nouveau,
`robot_cargo` (`RobotCargo(fleet, count)`, trié par flotte, au moins 1), dans l’instantané et le résultat, `None`
dans tous les autres profils ; l’empreinte du lot gelé l’omet quand il est `None`, le point de reprise (`_RECORDS`)
ne l’écrit que dans ce profil : les points de reprise antérieurs restent identiques octet pour octet.

- **Place** (R02 § V.3 p. 23, cargaison mixte `[2,7N,3C,2R]`) : MP, non-convertis et robots partagent la place de
  la flotte (1 par VC, CAR par VT) ; une flotte chargée a un propriétaire et ne porte pas de bombe (NBL-D113).
  `check_robot_cargo` le vérifie à l’ouverture et à la fin du tour.
- **Un ordre par sens** : une flotte donne au plus un chargement et un déchargement de populations par tour, robots
  compris (`ordres_populations_multiples`, comme C1) ; « D x N » et « D x R » d’une même flotte ne se cumulent pas.
- **Rapport** : la flotte propre qui porte des robots est publiée à son seul propriétaire (`OwnRobotFleet`, avec
  `population` = non-convertis, `robots`) ; `carried_people` = N + C + R. Aucun évènement de cargaison de robots
  (`chargement_robots`, `dechargement_robots`, `perte_r_combat`) n’est publié ; les autres joueurs voient les
  effets sur les mondes (population, propriétaire, robotisation), comme pour une émigration de robots (NBL-D94).
- **Brouillon et aperçu** : « Charger des robots » proposé sur son monde robotisé (au moins 2 robots, place
  libre, pas de bombe) ; « Décharger des robots » aux flottes qui en portent, sur son monde ou un monde d’autrui
  (sous condition) ou un monde neutre vu sans population au plus bas (`vacant_world`). Libellés et conditions
  dans `_draft_html` (les conditions manquantes de C3, `possession_ou_autorisation_au_poids_5` et
  `partage_au_prorata_des_demandes`, y sont ajoutées au passage).
- **Pilote local** : `provision_pilot` amorce `robot_cargo=()` dans ce profil, `next_snapshot` le reporte.

Aucun profil existant ne change : la matrice des `*_supported` et d’`action_supported` des 99 profils de `main`
est identique ; les deux colonnes nouvelles ne sont vraies que pour le nouveau profil (test
`test_matrix_of_existing_profiles_is_unchanged`, mesure `/tmp/r8dev/matrix.py`).

Lectures écartées : modifier `cargaison-populations/3` sur place (un refus `ordre_hors_tranche` officiel deviendrait
un ordre résolu) ; partir de `/1` (perd les déclarations « DP » et la prise d’un monde vide, que § V.3 donne aussi
aux robots).

## NBL-D137 — « F_f C (x) R » : qui charge des robots, où et combien (acceptée le 14 décembre 2026)

> **Amendée par NBL-D448** dans `complet/1`, le 26 décembre 2026.

> **Amendée dans `complet/1` par NBL-D396.**

- **Où** : sur son propre monde robotisé au poids 13, quelle que soit la classe (un Empereur qui possède un monde
  robotisé y charge, comme il y émigre des robots, NBL-D90). « Pour charger une cargaison, il faut être propriétaire
  du monde » ; la déclaration « CP : j » de C3 ne donne que des non-convertis : charger les robots d’autrui
  reviendrait à les lui prendre, ce que § V.3 ne prévoit pas. Refus motivés : `possession_au_poids_13_requise`
  (monde d’autrui ou neutre), `aucun_robot_sur_monde_humain` (son monde humain), `aucun_robot_chargeable` (un seul
  robot) ; mine : `cargaison_populations_et_mine_hors_tranche` (NBL-D127). Mêmes codes au dépôt.
- **Ordre du poids 13** (§ VIII.1 p. 47 : « Matières premières (MP) », puis « Populations (N, C, R) ») : MP,
  puis non-convertis, puis robots ; la place des non-convertis compte les robots déjà à bord.
- **Combien** : x est un plafond, comme « C x N » (NBL-D109) : min(x, place restante) ; le monde garde au moins
  un robot (un monde robotisé n’est jamais vidé, NBL-D80, NBL-D91). Plusieurs flottes du propriétaire sur le même
  monde chargent dans l’ordre du lot ; aucun autre joueur ne charge sur ce monde, donc aucun partage.

## NBL-D138 — « F_f D (x) R » : comptés comme des robots émigrés (acceptée le 14 décembre 2026)

§ VIII.1 p. 46, poids 5 : « Les populations et robots déchargés par les flottes sont comptées comme des
populations émigrées » ; § IV.2 p. 15 : des robots émigrés sont « traités comme une attaque de robots ».

- **Droit** (§ V.3 p. 24), lu au poids 5 avant toute arrivée : propriétaire du monde, déchargeur déclaré par le
  propriétaire (« DP : j », C3), ou monde neutre sans population « (ni même un robot) », qui est alors capturé.
  Monde neutre peuplé : `dechargement_sur_monde_neutre_peuple` ; monde d’autrui sans « DP » :
  `autorisation_dechargement_populations_requise` (refus motivés, codes de C3 et C4).
- **Effet**, par le chemin de l’émigration de robots (R6) et de l’attaque (R5, `_robot_assault`, code partagé) ;
  robots déchargés et robots émigrés du même joueur vers ce monde s’additionnent :
  - son monde robotisé : renfort (`renfort_robots`), sans plafond (NBL-D92) ;
  - monde neutre vide : prise avec ses protections (`capture_robots`), comme R6 ;
  - monde humain (le sien, ou celui d’un déclarant) : 1 robot tue 4 populations et 4 populations tuent un robot, à
    l’arrondi inférieur (NBL-D82) ; s’il reste des robots, le monde est robotisé et passe au déchargeur avec ses
    protections (`capture_robots` ; sur son propre monde, `robotisation_par_dechargement`) ; s’il reste des humains,
    ils restent humains (NBL-D83) ; si les deux camps s’annulent, le monde vidé devient neutre
    (`monde_vide_apres_dechargement_de_robots`). Le « DP » donné à un joueur qui porte des robots est donc une
    invitation à risque, que le déclarant choisit ;
  - monde robotisé d’autrui (avec « DP ») : robots contre robots, le plus nombreux garde la différence (T07, A4) ;
    égalité : monde vidé, neutre.
- **Pas de limite d’arrivée** pour les robots (NBL-D76 : jamais de surpopulation) ; la limite de § IV.6 ne vaut que
  pour les humains.
- **Points** : 2 points par population humaine tuée, au Robotron (NBL-D84, NBL-D94), et 20 par monde robotisé
  possédé ; l’Empereur et l’Antiquaire perdent 1 point par population humaine que tuent leurs robots déchargés
  (NBL-D142, qui remplace ici la première rédaction : « ni gain ni perte », calquée sur NBL-D94).

Lecture écartée : le déchargement « ne peut donc pas servir d’arme pour envahir quelqu’un » (§ V.3) interdirait tout
combat. Cette phrase suit le cas du monde sans population ; chez autrui, le déchargement exige le « DP » du
propriétaire, et § VIII.1 et § IV.2 font des robots déchargés une attaque de robots ; la phrase est donc lue comme :
pas de déchargement chez autrui sans son accord, ni sur un monde neutre peuplé.

## NBL-D139 — Combat d’une flotte chargée de robots : défense, partage et points (acceptée le 14 décembre 2026)

- **Défense** : les robots entrent dans la cargaison (« nombre de MP et de pop transportes », § VII.1.2 p. 37),
  avec les MP et les non-convertis (NBL-D115).
- **Pertes** : MP d’abord (NBL-D115) ; puis le surplus de populations au-delà de la place restante se répartit entre
  non-convertis et robots au rapport de la cargaison, au prorata de NBL-D53, demi-unité aux non-convertis
  (`_split_cargo_loss`, comme N / C au lot C5, NBL-D134) ; évènements internes `perte_n_combat` et `perte_r_combat`,
  imputés au propriétaire de la flotte. Exemple : 4 N, 4 R, 2 MP, place 4 : 2 MP, 1 N, 1 R perdus.
- **Points** : seuls les non-convertis détruits comptent dans `populations_detruites_en_cargaison` (2 points au
  Robotron qui tire, −1 à l’Empereur et à l’Antiquaire, NBL-D116) ; un robot détruit ne rapporte et ne coûte rien
  à personne (« 2 points par vaisseau, population ou par industrie » : les robots n’en sont pas ; R02 ne donne aucun
  point pour un robot détruit, NBL-D82) ; le propriétaire de la flotte (Robotron ou non) ne perd rien pour ses robots.
- **Garde du dépôt (NBL-D70)** : `_combat_guard` compte les robots dans la cargaison au pire cas (pleine) ;
  `tir_destruction_complete_hors_tranche` refuse au dépôt un tir qui pourrait vider la flotte, comme en C2.

## NBL-D140 — Hors tranche du lot R8 et garde du dépôt (acceptée le 14 décembre 2026)

Restent hors du profil, refusés à la résolution et, quand l’auteur peut le prévoir, au dépôt :

- **Humains et robots vers un même monde au poids 5** (non-convertis déchargés ou émigrés, robots déchargés ou
  émigrés) : `emigration_robots_et_populations_hors_tranche` (NBL-D128), refusé au dépôt pour l’auteur ;
  information cachée pour les ordres d’autres joueurs.
- **Robots de deux joueurs vers un même monde** : `emigrations_robots_concurrentes_hors_tranche` (R6) ; information
  cachée (cargaison d’autrui non publiée).
- **Mines** : `cargaison_populations_et_mine_hors_tranche` (NBL-D127), au dépôt et à la résolution.
- **« D x N » sur un monde robotisé** : `dechargement_sur_monde_robotise_hors_tranche` reste (humains contre robots
  de la cargaison : lot R9 avec le tir sur les populations).
- **Dépôt** : monde d’arrivée non vu au tour, `dechargement_robots_monde_non_observe_hors_tranche` (issue inconnue,
  comme NBL-D93) ; sur son propre monde humain, si 4 × R est dans la fourchette de population au poids 5 (plancher
  de l’ouverture à population publiée, moins ses émigrations), `monde_vide_apres_dechargement_de_robots_hors_tranche` :
  le joueur ne vide pas son propre monde par mégarde. Ce refus est **prudent** : la résolution n’a pas
  d’équivalent (le monde vidé devient neutre, `monde_vide_apres_dechargement_de_robots`, sans levée) ; il protège le
  joueur d’une issue que le dépôt ne sait pas exclure, et un lot qui le contourne (population au poids 5 hors de la
  fourchette) se résout normalement. Robots déchargés au-delà de la cargaison publiée :
  `cargaison_robots_insuffisante` ; sans robot : `aucun_robot_a_decharger`. Conditions publiées :
  `robots_traites_comme_une_attaque`, `prise_par_dechargement_a_verifier`,
  `autorisation_dechargement_populations_a_verifier`, `population_au_poids_5_a_verifier`.

## NBL-D141 — Reprise et invariant NBL-D70 du lot R8 (acceptée le 14 décembre 2026)

- **Point de reprise** : décodage strict (`RobotCargo`, `OwnRobotFleet`), puis recalcul
  (`_valid_result_robot_cargo`) : robots finaux = ouverture − déchargés (poids 5) + chargés (poids 13) − perdus
  (poids 14), jamais négatifs, dans la place finale ; chaque perte de cargaison a un montant d’au moins 1 et son
  `player` est le propriétaire de la flotte ; (perte N, perte R) = `_split_cargo_loss` sur la cargaison du poids 14 ;
  motif `populations_detruites` recalculé (Robotron : 2 × humains tués par robots, bombe et tirs sur cargaison ;
  autres classes : −(bombe + cargaison + robots déchargés, NBL-D142), absent si nul). Un monde visé par « D x R »
  compte dans les mondes attaqués du contrôle de l’ensemble robotisé. Droits et populations tuées : NBL-D143.
- **Invariant NBL-D70** : un lot accepté (`GameTurns.submit`, `knowledge.validate`) ne fait jamais lever seul la
  résolution, ni ce tour ni les trois suivants sans ordre, hors information cachée et levées de la base présentes
  dans `cargaison-populations/3` sur le même instantané (mesures dans [robotron.md](robotron.md#mesures-du-lot-r8)).
- **Correctif** trouvé par le fuzz : la place d’un « C x N » compte les robots à bord (`_load_populations`,
  `robots=`) ; sans cela, une flotte pleine de robots qui chargeait des non-convertis levait
  `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` au poids 13.

## NBL-D142 — Points des humains tués par des robots déchargés hors Robotron (acceptée le 14 décembre 2026)

Arbitrage du propriétaire du projet du 14 décembre 2026, après la revue du lot R8. Dans `robotron-cargaison/1`
seulement :

- **Empereur et Antiquaire** : −1 point par population humaine tuée par leurs robots déchargés (« D x R »), sous le
  motif privé `populations_detruites`, publié seulement s’il n’est pas nul, cumulé avec la bombe (NBL-D99) et les
  populations transportées détruites (NBL-D116). R02 § VI.1 p. 27 et § VI.3 p. 28 : « Il perd un point par population
  (convertie ou non convertie) détruite ». Le conflit est celui du monde de déchargement : robots déchargés et robots
  émigrés du même joueur vers ce monde y forment un seul conflit (NBL-D138), dont toutes les populations tuées
  comptent.
- **Robotron** : inchangé, 2 points par population humaine tuée (NBL-D84).
- **Robots seulement émigrés** (« E x R », sans déchargement vers ce monde) : NBL-D94 inchangé, aucun point hors
  Robotron. `robotron-emigration/1` (R6) et tous les profils existants ne changent pas ; l’écart entre robots
  émigrés et robots déchargés d’un Empereur dans ce profil est connu et reste à reprendre avec R6 si le
  propriétaire du projet le souhaite.
- **Autres classes** (Marchand, Pirate, Missionnaire, Explorateur) : choix de C2 (NBL-D116), hors tranche. Le
  moteur lève `populations_tuees_par_robots_decharges_hors_tranche` si l’une d’elles tue des humains par des robots
  déchargés. Le profil refuse déjà ces classes à l’instantané (`classe_hors_tranche` : seuls l’Empereur,
  l’Antiquaire et le Robotron y sont admis) ; aucun dépôt ne peut donc l’atteindre, et aucun refus de dépôt
  supplémentaire n’est utile. Un futur profil qui les admettrait devra trancher (Missionnaire : pénalité de
  combat, § VI.4).
- **Reprise** : le point de reprise recalcule ce −1 depuis les populations tuées au poids 5 sur les mondes de
  déchargement (NBL-D143).

Exemple : P (Empereur, 4 robots à bord de FP, « DP : P » d’E) décharge sur E0 (10 humains) : 10 humains tués, 2 robots
tombent, E0 passe à P avec 2 robots ; P perd 10 points (première rédaction de NBL-D138 : 0). Antiquaire, 1 robot
sur E0 : −4.

Lectures écartées : aucun point (première rédaction, alignée sur NBL-D94) ; changer aussi NBL-D94 dans R6 (un
profil livré changerait de résultat officiel).

## NBL-D143 — Reprise : droits de « C x R » et « D x R » et populations tuées (acceptée le 14 décembre 2026)

`_valid_result_robot_cargo` relisait les évènements de robots sans contrôler les droits : un `chargement_robots`
inventé sur le monde humain d’autrui, un `dechargement_robots` inventé sans « DP » et un `populations_tuees` inventé
avec son motif étaient acceptés (revue du lot R8). Le point de reprise (`_valid_robot_rights_and_kills`) contrôle
désormais, comme `_valid_result_population_rights` pour C3 et C4 :

- **« D x R »** (poids 5) : la flotte appartient à l’auteur et est en orbite du monde avant le poids 5 ; le monde, lu
  avant les arrivées (phase qui précède le poids 5), est à l’auteur, à un déclarant « DP : auteur » du résultat, ou
  neutre sans population après les départs.
- **« C x R »** (poids 13) : la flotte appartient à l’auteur et est en orbite ; le monde est à l’auteur au poids 13
  et robotisé (ensemble de l’ouverture, plus les prises et robotisations du poids 5, moins les mondes vidés) ; sa
  population baisse exactement des robots chargés et garde au moins un robot.
- **Populations tuées au poids 5**, recalculées du conflit : pour chaque monde où arrivent des robots (déchargés et
  émigrés, d’un seul joueur), min(population avant le poids 5 − départs du monde, 4 × robots arrivés) sur un monde
  humain, aucune sur un monde robotisé (robots contre robots) ; un seul évènement par monde, au nom de l’arrivant,
  avec le propriétaire du monde en cible. Au poids 14, les populations tuées par les attaques de robots sont bornées
  par la population du poids 13 et par 4 par robot lancé dans le lot gelé. Aucune autre phase.
- **Points** : NBL-D141, avec le −1 de NBL-D142.

Tests de contrefaçon : `test_checkpoint_checks_the_rights_and_the_kills` (chargement sur le monde humain d’autrui,
déchargement sans « DP », populations tuées inventées avec leur motif, tués au-delà du conflit) et
`test_checkpoint_recomputes_the_emperor_penalty`.

## NBL-D144 — Garde du dépôt : monde qu’un « D x R » peut prendre ou vider (acceptée le 14 décembre 2026)

Défaut bloquant de NBL-D70 trouvé par la revue du lot R8 : un « D x R » chez un déclarant peut prendre le monde ou,
à égalité, le vider dès le poids 5, alors que le dépôt validait les autres ordres de l’auteur comme si le monde
appartenait encore au déclarant. Exemples : P0 (P, 10 robots, « DP : M ») ; FM (M) décharge 10 ou 11 robots, GM (M)
tire sur les protections de P0 : `protections_non_admissibles_au_poids_14` (son monde ou un monde neutre) ; à
égalité, FM transfère 1 VC vers les VP ou les VI de P0 : `protection_de_monde_neutre_hors_tranche`.

- **Pire cas, refus prudent** : les ordres cachés du propriétaire ne peuvent que réduire sa population ou ses robots
  avant le poids 5. La prise est donc certaine quand 4 R dépasse la population visible (monde humain) ou R les robots
  visibles (monde robotisé) ; sinon l’issue reste ouverte (prise, monde neutre ou monde conservé). Par simplicité, tout
  « D x R » sur le monde d’un autre joueur (vu au tour) rend le monde « disputé » pour le lot de l’auteur, même quand
  la prise est certaine : la revue de contrôle mesure environ deux tiers de refus de VC→VP/VI évitables, sans
  risque pour NBL-D70. Un resserrement (refus seulement quand l’issue est ouverte) reste possible plus tard.
  *Réalisé pour les transferts vers les VP et les VI par le lot Q, bloc E (NBL-D259).*
- **Refus** `ordre_sur_monde_dispute_par_dechargement_de_robots_hors_tranche`, au dépôt, de tout ordre de l’auteur
  dont la résolution lève selon le propriétaire après le poids 5, depuis une flotte en orbite du monde disputé :
  tir sur les protections (« F_f * M ») et transferts de VC vers les VP ou les VI du monde (« F_f T x VC VP »,
  « F_f T x VC VI »). L’ordre seul, ou le « D x R » seul, reste accepté.
- **Conditions** (aperçu) : le « D x R » chez autrui porte `monde_d_autrui_pris_ou_vide_au_poids_5` ; les ordres
  de l’auteur sur ce monde dont l’issue (appliqué ou refus motivé) suit le propriétaire du moment, sans levée
  possible, portent `possession_apres_dechargement_de_robots_a_verifier` : « D x MP », « C x MP », « C x N »,
  « C x R », attaque de robots, bombe.
- **Recherche systématique** (`/tmp/r8dev/famille.py`) : chaque action du profil, avec toutes les flottes et tous les
  mondes de l’auteur en sujet et tous les mondes, flottes et joueurs en cible (quantités 1, 2, 4 ou aucune), ajoutée
  à un « D x R » qui perd, vide ou prend le monde : monde robotisé d’autrui (9, 10, 11 robots contre 10), monde humain
  d’autrui (1, 2, 3 robots contre 8 humains), son propre monde humain (le monde devient robotisé), monde neutre vide
  (il devient le sien), auteur Robotron ou Empereur, avec flottes porteuses de bombe, de MP et de non-convertis en
  orbite. Avant : 64 combinaisons acceptées qui lèvent, toutes de la famille ci-dessus ; après : 0. Les autres
  combinaisons qui lèvent étaient déjà refusées au dépôt (monde non possédé, humains et robots vers un même monde,
  monde neutre).
- Son propre monde (renfort ou robotisation) et un monde neutre vide (prise certaine pour un lot seul) ne sont pas
  disputés : rien ne change.

Lecture écartée : refuser le « D x R » lui-même chez autrui (ferme la règle de NBL-D138 pour un cas rare) ; borner
le pire cas par la population publiée (4 × R contre le plancher de l’ouverture) : le propriétaire peut l’abaisser
par des ordres cachés, et le refus ne touche que des combinaisons rares.

## NBL-D145 — Lot R9 : nouveau profil `robotron-tirs/1`, « F_f * P » et « F_f * I » (acceptée le 14 décembre 2026)

R02 § VII.1.1 p. 36 donne à une flotte, outre les flottes et les protections, deux cibles sur son monde d’orbite :
« Les populations (sans distinction de convertis et de non-convertis) Les VP seront détruits avant les populations.
Une population est équivalente à un vaisseau au niveau des dommages » et « Les industries du monde. Les VI seront
détruits avant les industries. Une industrie est équivalente à un vaisseau au niveau des dommages » ; ordres
« F_f * P » et « F_f * I » (annexe p. 49), au poids 14 (§ VIII.1 p. 47).

- **Profil** `robotron-tirs/1` (`WORLD_FIRE_PROFILE`), base `robotron-cargaison/1` (R8) qu’il reprend en entier :
  `robotron_robot_cargo_supported` devient vrai aussi pour lui. Prédicats nouveaux : `robotron_world_fire_supported`
  (maillon de chaîne, seul profil) et `world_fire_supported` (mécanique). Actions `tir_populations` et
  `tir_industries`, poids 14, exclusives (une flotte ne fait qu’un tir), forme `F_f` sans cible ni quantité.
- **Matrice** : les 100 profils de `main` gardent leurs 184 cases ; les quatre colonnes nouvelles ne sont vraies que
  pour `robotron-tirs/1` (script `/tmp/r9dev/matrix.py`, comparé par `/tmp/r9dev/matrix_diff.py`).
- **Toutes les classes admises** (Robotron, Empereur, Antiquaire) tirent : la règle donne la cible à « une flotte »,
  sans réserve de classe ; seuls les points diffèrent (NBL-D150).
- **Populations** : les humains comme les robots (§ VII.4 p. 44 : « Un monde robotisé ne peut être capturé sans
  détruire les robots qui le peuplent en tirant sur les populations ou en les attaquant avec des robots »).

Lecture écartée : réserver le tir au Robotron (la règle ne le fait pas ; seule sa ligne de points le nomme) ;
reprendre `FIRE_PROTECTIONS` avec une cible (« F_f * M ») : une action par ordre historique, comme le catalogue.

## NBL-D146 — Calcul d’un tir sur un monde : VP ou VI d’abord, comme des VC du propriétaire (acceptée le 14 décembre 2026)

- La cible est une force de VC du propriétaire du monde au poids 14, sans cargaison : effectif VP + populations
  (« F_f * P ») ou VI + industries (« F_f * I »), DEF du propriétaire, comme le tir sur les protections
  (`_protection_turn`, III.5.1 « Les VI et les VP ont les caractéristiques des VC ») ; § VII.1.2 p. 37 pour les
  pertes (n = ⌈force⌉, pertes = ⌈n × CD⌉). Le monde ne riposte pas (§ VII.1.1 : seules les flottes tirent).
- Pertes prises d’abord sur les VP (resp. VI), puis sur les populations (resp. industries), plafonnées à l’effectif.
- Jihad : le code appelle `jihad_bonus` comme les autres tirs, mais le Jihad reste hors de cette chaîne (NBL-D151) ; l’appel est sans effet ici et ne vaut pas décision pour la chaîne du Missionnaire.
- Calcul sur l’état qui précède les tirs de flotte du poids 14 (après les tirs sur protections, que NBL-D151 tient
  sur d’autres mondes) ; l’attaque de robots (R5) est résolue après, sur le monde déjà touché, la bombe (R7) ensuite.

Exemple : FM (M, 10 VC, ATT 1) sur J0 (J, 10 habitants, 2 VP, DEF 1) : 5 pertes, 2 VP puis 3 humains.

## NBL-D147 — Plusieurs tireurs sur un même monde (acceptée le 14 décembre 2026)

Plusieurs flottes (d’un ou de plusieurs joueurs) qui tirent sur la même cible d’un même monde additionnent leur
puissance exacte et subissent un seul arrondi (D11, `resolve_concentrated`). Chaque part suit NBL-D60 et NBL-D68
(`split_grouped_loss` au prorata de `attack_power`), les VP (ou VI) et les populations (ou industries) partagés
séparément, comme les non-convertis et les convertis (NBL-D134). Un tir sur les populations et un tir sur les
industries d’un même monde sont deux cibles distinctes, calculées chacune sur l’état d’avant les tirs.

## NBL-D148 — Qui tire, sur quel monde, et refus motivés (acceptée le 14 décembre 2026)

- **Au dépôt** (`knowledge.validate`) : flotte propre en orbite d’un monde vu au tour et possédé par un autre joueur
  (`tir_monde_ou_orbite_non_autorise` sinon : monde neutre, son propre monde, monde non vu) ; flotte non vide
  (`flotte_vide_pour_tir`) ; monde non minier (`tir_monde_mine_hors_tranche`, NBL-D151) ; pas de tir de l’auteur sur
  les protections du même monde (`tir_monde_et_protections_hors_tranche`, NBL-D151).
- **À la résolution** : la possession se lit au poids 14. Un ordre dont la flotte est vide au poids 14
  (`flotte_vide`) ou dont le monde est devenu neutre ou celui de l’auteur avant le poids 14
  (`monde_non_admissible_au_poids_14` : capture, prise par déchargement de robots, émigration) est sans effet, motivé
  dans `outcomes`, et n’est pas une agression : jamais de levée.
- **Agression** (§ VII.1.3 p. 39) : un tir appliqué est une agression directe contre le propriétaire du monde
  (`Fire.DIRECT`), qui déclenche ses tirs conditionnels comme le tir sur les protections.
- **Monde disputé** (NBL-D144) : sur un monde qu’un « D x R » de l’auteur peut prendre ou vider au poids 5, le tir
  n’est pas refusé (il ne lève jamais) : condition `possession_apres_dechargement_de_robots_a_verifier`.
- Aperçu : conditions `flotte_en_orbite_et_monde_d_autrui_au_poids_14`, `vp_detruits_avant_les_populations`,
  `monde_vide_devient_neutre`, `points_des_populations_detruites` (« * P ») ; `vi_detruits_avant_les_industries`,
  `points_des_industries_detruites` (« * I »).

Lecture écartée : refuser au dépôt tout tir sur un monde que d’autres pourraient prendre avant le poids 14
(information cachée ; le refus motivé à la résolution suffit, sans levée).

## NBL-D149 — Monde vidé par le feu, robots et ensemble robotisé (acceptée le 14 décembre 2026)

- « Un monde sans population est toujours neutre » (§ VII.4 p. 44) : un tir sur les populations qui tue toute la
  population rend le monde neutre (`monde_vide_apres_tir`), avec ses industries, VI et VP restants (comme
  `monde_vide_apres_attaque` de R5).
- Sur un monde robotisé, le tir détruit des robots (`robots_detruits_par_tir`) ; vidé, le monde quitte l’ensemble
  robotisé (et le registre des robots). Sinon il reste robotisé, au même propriétaire.
- Un monde humain dont les VP sont détruits sans être vidé reste à son propriétaire au poids 14 ; la capture
  ordinaire du même tour (flottes en guerre, protections nulles) s’applique ensuite comme avant (ex. J0 pris par M
  quand ses VP sont détruits et qu’aucune autre flotte ne le protège).

## NBL-D150 — Points des tirs sur un monde (acceptée le 14 décembre 2026)

- **Robotron** (§ VI.5 p. 31 : « 2 points par population, industrie et vaisseau détruits ») : 2 par population
  humaine tuée (motif `populations_detruites`, comme NBL-D84 et NBL-D116), 2 par industrie détruite (motif
  `industries_detruites`, comme la bombe), 2 par VP ou VI détruit (vaisseaux, NBL-D69).
- **Empereur et Antiquaire** (§ VI.1 p. 27, § VI.3 p. 28) : −1 par population humaine tuée, comme NBL-D99, NBL-D116
  et NBL-D142 ; rien pour les industries, VI et VP.
- **Robots** : aucun point (§ IV.4 p. 18, NBL-D84) ni pour le tireur ni contre lui.
- Autres classes (Pirate −1, Missionnaire et martyrs) : absentes du profil (`classe_hors_tranche`) ; la résolution
  lève `populations_tuees_par_tir_hors_tranche` ou `industries_detruites_par_tir_hors_tranche` si un profil futur les
  y faisait entrer sans trancher.

## NBL-D151 — Hors tranche du lot R9 (acceptée le 14 décembre 2026)

- **Mines** (monde minier ou à capacité minière) : `tir_monde_mine_hors_tranche`, au dépôt et à la résolution
  (compteurs miniers d’un monde vidé non tranchés, comme NBL-D101).
- **Tir sur les protections et tir sur les populations ou les industries d’un même monde** (même auteur ou non) :
  `tir_monde_et_protections_hors_tranche` ; le partage des VP et VI entre deux tirs lus sur le même état n’est pas
  tranché. Refusé au dépôt pour l’auteur ; entre joueurs, information cachée.
- **Convertis et martyrs** : la règle tire sur les populations « sans distinction de convertis » ; aucun profil de la
  chaîne du Robotron n’a de convertis ; si un profil futur en avait, la résolution lève
  `martyrs_tir_populations_hors_tranche`. À reprendre par la chaîne du Missionnaire (martyrs de M6, partage N / C
  de NBL-D132).
- **Tir sélectif** sur les seuls VP ou VI, Jihad du tir sur un monde, Pirate : hors de la chaîne.
- **Classes hors profil** : NBL-D150.

## NBL-D152 — Garde du dépôt et invariant NBL-D70 du lot R9 (acceptée le 14 décembre 2026)

- La garde (`_combat_guard.combat_guard`) compte le tir sur un monde parmi les ordres qui touchent le monde d’orbite.
  Au pire cas, un tir sur les populations détruit tous les VP, un tir sur les industries tous les VI, avant la
  capture ; un tir sur les populations peut aussi vider un monde d’autrui, qui devient neutre. Les cas de capture
  ajoutent ces hypothèses : `capture_en_orbite_hors_tranche` (prise d’un monde industriel qui change de camp,
  prudence héritée de R2) est refusé au dépôt quand l’un d’eux le permet.
- Un tir qui vide une flotte n’existe pas (le monde ne riposte pas) ; une flotte vide est refusée au dépôt
  (`flotte_vide_pour_tir`) et sans effet à la résolution.
- **Refus prudent, systématique** : `capture_en_orbite_hors_tranche` refuse le tir seul dès qu’une hypothèse de pire
  cas permet la prise d’un monde industriel par une flotte de l’auteur en guerre, même quand la chaîne ne lève jamais.
  Exemple : J0 (VP 2, 5 industries), FM de M en guerre en orbite ; « FM * P » est refusé alors que la résolution passe.
  La revue mesure environ 4 % des tirs plausibles seuls refusés, et environ 75 % des tirs sur un monde humain
  industriel dont seul le bouclier visé existe, avec une flotte de l’auteur en guerre. C’est la prudence héritée de R2
  (`F_f * M` est refusé à l’identique dans le même état) : sans risque pour NBL-D70, resserrable plus tard.
- Mesures : `docs/robotron.md`, section R9.

## NBL-D153 — Reprise : tirs sur un monde recalculés (acceptée le 14 décembre 2026)

Le point de reprise (`_checkpoint._valid_result_world_fire`) recalcule le plan des tirs au poids 14 sur l’état
reconstruit avant les tirs (flottes, mondes, joueurs du résultat, ensemble robotisé de l’instantané corrigé des
évènements du poids 5) et exige les mêmes évènements (`tir_populations`, `tir_industries`, `perte_vp_combat`,
`perte_vi_combat` des mondes visés, `populations_tuees_par_tir`, `robots_detruits_par_tir`,
`industries_detruites_par_tir`, `monde_vide_apres_tir`), les mêmes issues (appliqué ou motif), et, au Robotron,
`industries_detruites` égal à 2 × (industries détruites par tir + par bombe), rien aux autres classes. Les
populations tuées entrent dans le contrôle des droits de R8 (`populations_detruites`, joueur lié au propriétaire).
Hors du profil, aucun ordre ni évènement de tir sur un monde n’est admis. Un monde vidé par le feu peut quitter
l’ensemble robotisé.

## NBL-D154 — « T x R I » devenu impossible après un « D x R » d’autrui : refus motivé sans effet (acceptée le 14 décembre 2026)

Défaut de la base R8 trouvé par le fuzz du lot R9, présent sous `robotron-cargaison/1` et `robotron-tirs/1` : A
décharge des robots (« D x R », poids 5) sur le monde robotisé de S, qui a déclaré « DP : A » ; S transforme au même
tour plus de robots qu’il ne lui en reste après le conflit (« M_m T x R I », poids 6, lot validé sur la population
publiée). Chaque lot seul est accepté et résolu ; le lot combiné levait `ValueError: etat_de_capture_invalide`
(population négative à la capture) ou, à égalité exacte, `InvalidTurn: robots_monde_sans_population`. Information
cachée pour chacun (cargaison et ordres d’autrui), donc hors de NBL-D70, mais une partie réelle s’arrêtait.

- **Règle** : R02 § VIII.1 p. 46 place le conflit des robots déchargés avant le poids 6 (« Les populations et
  robots déchargés par les flottes sont comptées comme des populations émigrées », puis « Résolution des conflits
  issus de l’émigration », puis « 6. Constructions d’industries ») et § VI.5.1 p. 32 donne « les Robots du Monde m se
  Transforment en x/12 Industries ». La règle ne dit pas ce que devient une transformation qui n’a plus ses robots ;
  aucune phrase de R02 ne prévoit d’exécution partielle d’un ordre de construction ou de transformation.
- **Décision** : au poids 6, si la somme des « T x R I » d’un monde atteint ou dépasse sa population (robots
  restants après le conflit du poids 5, transformations du poids 3 déduites), aucun de ces ordres ne s’exécute :
  issue non appliquée, motif `robots_insuffisants_au_poids_6`, sans évènement ni industrie. Le seuil inclut
  l’égalité, comme le dépôt, qui ne vide jamais un monde par ses propres transformations
  (`monde_vide_apres_transformation_hors_tranche`). Même traitement quand le monde a été vidé (neutre) ou pris par A.
- **Versionnement (NBL-D55, précédent NBL-D114)** : la correction n’est **pas** limitée aux lots qui levaient. La
  revue indépendante mesure, sur 48 000 lots combinés, 6 016 levées corrigées et **218 tours qui se résolvaient sur
  `main` et changent de résultat** : un « D x R » d’autrui suivi, au même monde, d’une bombe ou d’une attaque de
  robots (de A ou de S). Sur `main`, ces tours passaient par une population nulle ou négative au poids 6 (le
  « T x R I » de S consommait des robots inexistants) ; l’un d’eux n’était même pas restaurable
  (`point_de_reprise_incoherent`). Leur résultat sur `main` est donc invalide, et un dossier de rejeu d’arbitrage
  (`nebula/rejeu-arbitrage/1`) produit sur `main` pour un tel tour est refusé (`resultat_de_rejeu_different`).
  La modification sur place reste admise comme pour NBL-D114 : `robotron-cargaison/1` (#216) et `robotron-tirs/1`
  (#217) n’ont jamais été ouverts en partie réelle (aucun lanceur de `examples/` ne les propose). Un monde qui garde
  plus de robots que la somme demandée transforme comme avant, **même s’il a changé de propriétaire au poids 5** (le
  « T x R I » de S s’applique alors aux robots de A : comportement existant, à reprendre dans un profil ultérieur).
  Format publié inchangé (motif d’issue existant dans `outcomes`) ; rejeu et reprise des tours joués sur la branche
  identiques (5 variantes vérifiées en revue).
- **Variantes de la famille** (recherche systématique `/tmp/r8sdev/famille_proprio.py`, chaque ordre ou paire
  d’ordres du propriétaire acceptés seuls, contre « D x R » de 1 robot au-delà de la prise) : seul « T x R I »
  levait sans motif. Les transformations du poids 3 précèdent le conflit ; « T x VI I » (poids 7), « D x MP »,
  transferts et chargements sont appliqués ou refusés avec un motif. Restent deux levées motivées d’information
  cachée : `emigrations_robots_concurrentes_hors_tranche` (S décharge aussi ses robots sur le monde, NBL-D140) et
  `protection_de_monde_neutre_hors_tranche` (VC de S vers les VP ou VI d’un monde vidé à égalité).

Lecture écartée : plafonner (transformer le plus grand multiple de 12 qui laisse un robot) ; R02 ne prévoit pas
d’exécution partielle d’une transformation et l’ordre en lot de plusieurs « T x R I » rendrait l’issue arbitraire.
Lecture écartée : `UnsupportedScenario` motivé ; il arrêterait encore la partie alors que la règle laisse
l’ordre sans objet, comme le tir de NBL-D148.

## NBL-D155 — Garde du dépôt : protections mixtes créées par le lot de l’auteur (acceptée le 14 décembre 2026)

Défaut de NBL-D70 relevé par la revue du lot R9, présent depuis `robotron-combat/1` dans les onze profils de la
garde (`robotron-combat/1`, `robotron-robots/1`, `robotron-construction/1`, `robotron-attaque/1`,
`robotron-emigration/1`, `robotron-bombe/1`, `cargaison-populations/1` à `/3`, `robotron-cargaison/1`,
`robotron-tirs/1`) : la garde `repartition_protections_mixtes_hors_tranche` ne lisait que les VI et VP publiés.
« FM * M » et « FM T 2 VC VI » vers J0 (1 VP publié) étaient acceptés : au poids 14, J0 a 2 VI et 1 VP, le tir ne les
détruit pas tous et la résolution levait. Même chose avec deux « T 1 VC VI », des VP versés à un monde qui n’a que
des VI, ou les VC d’une autre flotte de l’auteur.

- **Correction au dépôt** : la garde compte, pour le monde visé, les VI et VP que le lot de l’auteur y verse ou y
  retire avant le poids 14 (`world_gain`, `world_loss`, déjà calculés pour la capture), puis applique la même
  règle au pire cas : tireur sans ses VC versés, DEF publié sinon 12. Code inchangé.
- **Prudence** : un lot que la résolution aurait passé avec le DEF réel peut être refusé (exemple : « FM T 1 VC VI »,
  2 VC et 3 VT contre 1 VI et 1 VP, DEF de J non publié). Fuzz ciblé (graines 1 à 3) : 1 203 lots acceptés sur
  `main`, dont 471 levaient ; sur la branche 686 acceptés, 0 levée ; 46 refus nouveaux de lots qui ne levaient pas.
- **Profils antérieurs** (`tirs-protections/1` à `pilote-ordinaire/5`, chaîne du Missionnaire) : pas de garde ni
  d’invariant NBL-D70 ; l’aperçu y annonce `protections_mixtes_destruction_totale_a_verifier` et la résolution
  lève (écart mesuré de la parité, [parite-depot-resolution.md](parite-depot-resolution.md)). Non modifiés.
  `tirs-protections-mixtes/1` et ses descendants répartissent les pertes (NBL-D12) : pas de levée.
- Les trois levées `repartition_protections_mixtes_hors_tranche` classées « base » par `fam_r9.py` (revue de R9)
  sont de cette famille (« T 1 VC VI » répété avec « * M ») et sont désormais refusées au dépôt.

Lecture écartée : répartir à la résolution selon NBL-D12 dans ces profils ; la règle est tranchée, mais ce serait
changer la capacité du profil (matrice) et accepter des lots que la garde refuse aujourd’hui.

## NBL-D156 — Lot P6 : trajet par un monde protégé ou occupé connu, refusé au dépôt (acceptée le 14 décembre 2026)

Lot P6 de la parité. Périmètre : tout profil où « F_f T M_a M_b … » est raccordé (`trajet-ordinaire/1` et ses
successeurs), au dépôt (`knowledge.validate`, donc aussi l’aperçu). La résolution n’est pas touchée.

Un trajet est refusé au dépôt, avec le code de la résolution `interaction_en_trajet_hors_tranche`, quand un monde
traversé (ni le départ, ni l’arrivée) est observé au tour par l’auteur et que :

- ce monde n’est pas à l’auteur et porte des VI ou des VP publiés, sauf si l’auteur tire sur ses protections depuis
  ce monde dans le même lot (exception sans portée pratique : un tel lot lève déjà `traversee_monde_vise_hors_tranche`,
  limite antérieure à P6), ou s’il s’agit d’un monde neutre où il émigre ou décharge des populations (il peut le
  prendre au poids 5) ;
- ou, dans un profil sans embuscade (`fleet_ambush_supported` faux), une flotte d’un autre camp, neutre compris, y
  est publiée.

Le contrôle porte sur l’état de la flotte au déplacement du poids 14, après les tirs. Le refus ne vaut que si la
flotte reste non vide au plus bas : VC et VT publiés moins ses sondages et transferts sortants (une MEVA du poids 12
qui vide la flotte n’est pas déduite : refus excessif connu, `explorateur-meva/1`, profil non lançable) ; constructions et apports propres ne comptent que dans les profils sans posture de guerre, où aucun
blocage ne peut retirer de budget. Une flotte vidée par son propre lot reste en orbite sans lever.

R02 § VIII.1 p. 47 place les déplacements au poids 14 ; `transit_outside_slice` et `plan_fleet_ambushes` lèvent
pour toute traversée d’un monde protégé d’autrui, et `transit_outside_slice` pour toute flotte d’un autre camp sur un
monde traversé. Les VI, VP et flottes publiés d’un monde observé sont ceux de l’ouverture du tour ; une flotte n’est
jamais retirée de l’état avant le poids 14 (une flotte détruite reste une enveloppe).

Restent une information cachée, sans refus : les trajets d’autres joueurs qui croisent celui de l’auteur (649 des
651 levées restantes de ce code sur 15 000 galaxies), un monde traversé que l’auteur n’observe pas ce tour, et, avec l’embuscade, une
flotte d’un autre camp, dont la posture et les ordres ne sont pas publiés.

Pire cas assumé, non mesuré par le fuzz : le refus suppose que le propriétaire du monde traversé n’en retire pas
toutes les protections avant le poids 14, qu’aucun tiers ne les détruit, et, dans les profils de l’annulation
d’embuscade (`annulation-embuscade/1`, `pilote-ordinaire/5` et successeurs, dont v6, v7 et `rapport-chargements-mp/1`),
que le propriétaire ne déclare pas « Z m » sur ce monde. Une traversée concertée avec ce propriétaire (« Z m » au
même tour) est donc refusée alors qu’elle se résoudrait : l’auteur passe par deux déplacements « F_f M_a ». Sans le
refus, le propriétaire qui ne déclare pas « Z m » fait échouer le tour gelé de tous les joueurs.

Lecture écartée : accepter le trajet avec une simple condition là où « Z m » existe. Le cas sans déclaration, le
plus fréquent, laisserait, pour 1 000 galaxies, 52, 49 et 58 levées d’un lot seul
(traversée d’un monde protégé d’autrui) dans v6, v7 et `rapport-chargements-mp/1`.

*Relâché en partie par le lot Q, bloc E* : traversée d’un monde protégé d’un autre joueur non neutre et flotte publiée
vide dans les profils des trajets croisés (NBL-D251), MEVA déduite avant le trajet (NBL-D256) ; monde propre protégé
que l’ouverture peut vider désormais refusé (NBL-D251).

## NBL-D157 — Lot P6 : chargement de MP borné par la place et le stock connus, CAR de la fiche (acceptée le 14 décembre 2026)

Périmètre : tout profil où « F_f C x MP » est raccordé, au dépôt. La résolution n’est pas touchée. `validate` reçoit
la CAR de la fiche du joueur (`own_car`), que `GameTurns.submit` lit comme la classe (NBL-D104) ; c’est une donnée
propre du joueur, que la garde du Robotron (NBL-D70) et le lot C2 (NBL-D117) lisent déjà.

« F_f C x MP » avec une quantité explicite est refusé (`quantite_chargement_mp_hors_tranche`) quand x dépasse, au
poids 13 :

- la place libre au plus haut : VC et VT après les constructions, sondages et transferts du lot (apports propres
  comptés, apports d’autres joueurs ignorés), CAR de la fiche, moins la cargaison au plus bas (troncature D10 d’un
  sondage, MP et PC déchargées au poids 8, sauf si l’ordre est sans quantité) et les populations transportées (sauf
  si la flotte en décharge) ;
- dans les profils sans partage des chargements (`mp_contention_supported` faux), le stock du monde au plus haut :
  MP publiées, plus les MP que ses propres flottes y déchargent au poids 8, moins les UP que le lot y dépense
  (constructions, recherche, plafond, émigration, robots ; industries au plus bas coût de la classe). Aucune borne de
  stock quand une flotte d’un autre camp est publiée en orbite : elle peut y décharger.

Le refus ne vaut que sur un monde de l’auteur, observé, que l’ouverture ne peut pas vider (`lowest_population`) ;
ailleurs, la résolution peut refuser le chargement avant la quantité (`possession_requise`,
`autorisation_chargement_mp_requise`), sans lever. Si le lot investit en CAR, la place des VT n’est pas bornée.
Sans `own_car` (aperçu du brouillon), seule une flotte sans VT est bornée par la place.

R02 § VIII.1 p. 47 (MP au poids 13) ; `plan_mp` lève dès qu’une quantité explicite dépasse
`min(stock, place)` sans partage, ou la place avec partage. Une dépense acceptée ne peut que s’exécuter ou faire
lever tout le tour (`budget_de_production_insuffisant`, P7) : elle consomme donc ses MP avant le poids 13 dans tout
tour résolu. Depuis [NBL-D161](#nbl-d161--lot-p7--correction-sur-place-profils-couverts-acceptée-le-14-décembre-2026),
une dépense peut aussi être refusée sans lever (NBL-D160). La borne reste sûre, mais peut refuser à l’excès sur un
monde en surpopulation d’ouverture.

Pire cas assumé : des VC ou des VT reçus d’un autre joueur au poids 11 sont ignorés ; un chargement qui comptait sur
eux est refusé.

## NBL-D158 — Lot P6 : surpopulation certaine à l’arrivée, refusée au dépôt (acceptée le 14 décembre 2026)

Périmètre : tout profil où « M_m E x M_n » est raccordé, au dépôt. La résolution n’est pas touchée.

Le dépôt des profils de la population (`population_supported`) refusait déjà le dépassement certain sur son propre
monde et sur un monde neutre. Il refuse désormais aussi, avec le code de la résolution, une émigration vers un monde
observé au tour (hors monde robotisé) quand la population au poids 5 au plus bas, plus les émigrants du lot vers ce
monde, dépasse la place :

- **sans les règles de la surpopulation** (`trajet-ordinaire/1`, v1 et les profils antérieurs à
  `plafond-population/1`) : toute arrivée au-delà du plafond lève (`surpopulation_a_l_arrivee`). Sur son propre
  monde ou un monde neutre, la population au poids 5 est la population publiée moins ses propres départs ;
- **sur le monde d’un autre joueur**, dans tous ces profils : population publiée, moins les pertes d’ouverture au
  pire (profils de la population), moins tout ce que le budget publié du propriétaire, `min(industries, population,
  MP)`, lui permet de faire partir ou d’ajouter au plafond (le plafond seulement là où « M_m C x P », relèvement du plafond de population, est raccordé).
  La place est le plafond, plus 10 hors mine dans les profils de la population. Code
  `surpopulation_et_mine_hors_tranche` sur une mine de ces profils, `surpopulation_a_l_arrivee` sinon.

Ce refus remplace alors la condition `place_a_verifier_au_poids_5`. Les arrivées d’autres joueurs ne font qu’ajouter
des habitants. Restent une information cachée : un monde non observé au tour (la plupart des levées restantes) et le
monde d’un autre joueur dont le budget publié couvre l’excédent. Les pertes d’ouverture d’un monde surpeuplé restent
tirées au sort : la condition existante n’est pas changée.

R02 § IV.2 p. 15 et § VIII.1 p. 46 (émigration au poids 5, plafond relevé au poids 4) ; la résolution lève
`surpopulation_a_l_arrivee` hors des profils de la population ou au-delà de 10 excédentaires, et
`surpopulation_et_mine_hors_tranche` sur une mine. La règle de l’excédent d’arrivée (classe (c)) n’est pas dans ce lot.

## NBL-D159 — Lot P6 : ordres déjà refusés exclus, politique de version et mesure (acceptée le 14 décembre 2026)

Les trois contrôles de NBL-D156 à NBL-D158 ne lisent que les ordres du lot que rien d’autre ne refuse : un ordre
déjà en erreur (budget, population, liaison…) ne fait pas refuser les autres. Sans cette règle, le fuzz retirait,
avec un ordre invalide, un ordre valide qui ne levait pas (deux tours résolus changés sur 3 600 galaxies).

Politique de version de NBL-D55, correction sur place : seul le dépôt change. La résolution, les rapports, les
résultats et le codec des points de reprise ne changent pas ; aucun format publié ne change ; un lot gelé se résout
comme avant, et ni la restauration ni le rejeu ne rejouent le dépôt (un lot déjà accepté reste accepté). Un tour
résolvable ne change donc pas ; seuls des lots qui levaient sont désormais refusés au dépôt. Le fuzz différentiel
contre `origin/main` l’a vérifié (voir [la parité dépôt-résolution](parite-depot-resolution.md#p6--diagnostics-de-dépôt-réalisé)) :
aucun tour résolu ne change, et chaque refus qui change s’explique par un lot nouvellement refusé qui levait seul
(`deposit_changes`). Recommandation retenue selon la consigne du propriétaire du projet du 12 décembre 2026.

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
un conflit de même poids entre joueurs, que la [référence](reference-jeu-2002.md) interdit de trancher par l’ordre de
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
Voir [la parité dépôt-résolution](parite-depot-resolution.md#p7--budget-du-poids-1-réalisé).

## NBL-D161 — Lot P7 : correction sur place, profils couverts (acceptée le 14 décembre 2026)

Politique de version de NBL-D55 : la règle de NBL-D160 s’applique sur place, sans nouveau profil, dans tous les
profils de `hidden_budget_supported`, lançables ou non. Un tour change seulement si les dépenses d’un monde dépassent
le budget du poids 1 sans dépasser le budget d’ouverture. Avant NBL-D160, un tel tour levait toujours
`budget_de_production_insuffisant` au dernier contrôle du lot, juste après le poids 1 et avant le poids 2 : il
n’avait aucun résultat officiel. Le tour se résout désormais, ou s’arrête plus loin sur un autre refus. Tout autre tour suit exactement le
même chemin : quand le budget suffit, `budget_refusals` ne rend rien et le lot n’est pas touché.

Le format publié ne change pas. Le motif est une issue (`Outcome`) du champ `outcomes` du résultat, que le codec
des points de reprise encode déjà. Le rapport du joueur publie l’ordre comme non appliqué (`OwnOutcome` :
identifiant, poids, appliqué), comme tout refus motivé, sans le motif. Aucun profil n’est créé ni renommé.
Le rejeu d’un tour déjà résolu donne le même résultat, et sa restauration aussi : ce tour n’a aucun refus de ce
motif, et le recalcul de NBL-D162 n’en trouve aucun.

Mesures du fuzz différentiel contre `main` (`dae5ed6`), dans des processus séparés :

- aucun tour résolu ne change ;
- seuls changent des tours qui levaient `budget_de_production_insuffisant` (`--comparer … --seul-p7`) ;
- sous `before_p7`, le candidat redonne les traces de `main` octet pour octet.

Voir [la parité dépôt-résolution](parite-depot-resolution.md#p7--budget-du-poids-1-réalisé).

Effet sur deux contrôles du dépôt de P6, qui restent inchangés. Ils supposaient qu’une dépense acceptée s’exécute ou
fait lever le tour (NBL-D157). Un ordre que NBL-D160 refuse ne dépense rien et n’émigre pas. Deux refus du dépôt
peuvent donc devenir excessifs ; la surpopulation certaine peut aussi devenir insuffisante (voir la fin) :

- la borne de stock d’un chargement (NBL-D157) retire les UP du lot. Sur un monde en surpopulation d’ouverture, sans
  flotte d’un autre camp en orbite, ces UP peuvent ne pas être dépensées. Avec une telle flotte en orbite, aucune
  borne de stock n’est posée ;
- la surpopulation certaine (NBL-D158) compte les émigrants du lot. Une émigration depuis un monde sous blocage ou
  en surpopulation peut être refusée.

Le fuzz mesure ces refus excessifs sur 1 000 galaxies des 13 profils concernés. Sur 1 579 lots refusés par P6, 5 se
résolvent désormais quand on les rejoue seuls avec le dépôt d’avant P6. Les 5 sont des refus pour surpopulation
certaine sur une mine (NBL-D158). Le fuzz ne tire aucun cas pour la borne de stock.

Insuffisance de NBL-D158 (revue indépendante) : le contrôle déduit les propres départs de l’auteur, que NBL-D160 peut
refuser. Exemple : mine N d’E (10 habitants, plafond 12, budget de 10) sous blocage par 8 VC d’A en guerre ;
« C 5 DEP » sur N, « N E 3 → E0 », « E0 E 4 → N » : le dépôt compte 10 − 3 + 4 = 11 ≤ 12 et accepte ; l’émigration
depuis N est refusée au poids 5, N monte à 14 et le tour lève `surpopulation_et_mine_hors_tranche` au lieu de
`budget_de_production_insuffisant` sur `main`. Le blocage dépend de la posture cachée d’A : information cachée, hors
de NBL-D70, et aucun tour qui se résolvait ne change. Sur 100 profils × 1 000 galaxies, 34 tours lèvent ainsi à cause
d’un refus de NBL-D160 (dont 4 dans les profils lançables).

Recommandation retenue selon la consigne du propriétaire du projet du 12 décembre 2026.

## NBL-D162 — Lot P7 : le point de reprise recalcule les refus du budget (acceptée le 14 décembre 2026)

La restauration (`_checkpoint._valid_result_budget`) ne relit pas les issues `budget_du_poids_1_insuffisant` :
elle les recalcule depuis l’instantané et le lot gelé. Le budget de chaque monde est refait sur l’état du poids 1
du résultat (cadre « 1 », sinon « initialisation », sinon l’instantané) :

- relevé du blocage (`BlockadeWindow`) dans les profils qui le portent, sinon `min(industries, population, MP)`,
  limité par l’activité D13 ;
- budget d’ouverture refait sur l’instantané ;
- coûts des ordres refaits par `production_claims`, la fonction de la résolution, sur les plafonds et les classes
  du résultat.
- Limite : le recalcul fait confiance au cadre « 1 » stocké dans le résultat (même modèle que les validateurs des
  cadres 5, 13 et 14) ; un cadre falsifié de façon cohérente avec les issues passe encore.

`budget_refusals`, partagée avec la résolution, doit rendre exactement les ordres qui portent ce motif. Chacun a une
seule issue, non appliquée, au poids et au nom du joueur de l’ordre. Hors de `hidden_budget_supported`, aucune issue
ne porte ce motif ; un recalcul qui lèverait (dépenses au-delà du budget d’ouverture) rejette le point.

Un point de reprise produit avant NBL-D160 n’a aucun refus de ce motif. Son recalcul n’en trouve aucun, puisque le
tour s’est résolu avec des dépenses dans le budget du poids 1 : il se restaure comme avant. Recommandation retenue
selon la consigne du propriétaire du projet du 12 décembre 2026.

## NBL-D163 — Lot P8 : règles complètes du combat des profils récents, là où le profil refusait (acceptée le 14 décembre 2026)

Périmètre : tout profil doté des tirs de flotte (`duel_supported`, 97 des 100 profils nommés ; seuls
`construction-vc/1`, `sondage-vc/1` et `transferts-flottes/1` n’ont pas de tir). Prédicat :
`combat_fallback_supported`. Seule la résolution change, au poids 14, et seulement là où le profil levait. Classe (a) :
chaque règle est déjà raccordée dans un profil plus récent, et s’applique comme repli, sur le modèle de NBL-D105 et
NBL-D106 :

- **chaînes, cycles et tirs concentrés** (`combat-chaines/1`, puis D11 de `tirs-concentres/1`) au lieu de
  `combat_multilateral_hors_tranche` (profils antérieurs à `combat-chaines/1`, dont v1 et `trajet-ordinaire/1`) et de
  `tirs_concentres_hors_tranche` (`combat-chaines/1` à `sondage-cargaison/2`, dont `capture-ordinaire/1` et
  `pilote-ordinaire/3`) ;
- **flotte vidée par un tir ou en fuite** (`flottes-videes/1`, M10b) au lieu de `combat_flotte_detruite_hors_tranche` et
  `fuite_flotte_detruite_hors_tranche` : les vaisseaux sont détruits jusqu’au dernier, l’enveloppe reste en orbite et
  suit la capture du profil (D15 de NBL-D105 dans les profils de la capture, NBL-D107 avant) ; une fuite interceptée
  ne part pas (`flotte_vide`) ;
- **fuite d’un saut direct** (`fuite-directe/1`, M08d) au lieu de `fuite_combat_hors_tranche` dans les profils qui
  n’avaient pas la fuite (v1, `trajet-ordinaire/1`, `capture-ordinaire/1` et leurs prédécesseurs) : CDef effectif
  divisé par deux, cargaison comprise ;
- **protections mixtes** (D12 de `tirs-protections-mixtes/1`) au lieu de `repartition_protections_mixtes_hors_tranche`
  (`tirs-protections/1` à `pilote-ordinaire/5`, chaîne du Missionnaire et Robotron).

Dans v1 : 8 VC d’A tirent sur les 2 VC d’E (n = 4, CD 1) ; les 2 VC sont perdus, l’enveloppe reste sur N. 10 VC d’A
tirent sur 10 VC d’E qui partent vers E0 : CD 1/2, ⌈5 × 0,5⌉ = 3 pertes, 7 VC arrivent. 1 VC d’A et 1 VC de P sur
10 VC d’E : 0,5 + 0,5, un seul arrondi, une perte (deux si chaque tir était arrondi). Dans `mines-conventions/1`,
8 VC sur 5 VI et 2 VP (quatre pertes) laissent 2 VI et 1 VP, comme l’exemple de D12.

Le prédicat est le même pour toutes ces règles parce que chacune ne joue que là où le profil levait : quand le
profil ne refuse rien, chaînes, D11, destruction admise et défense de fuite donnent le même calcul (un tir par cible,
aucune cible vidée, aucune cible en fuite hors des sauts directs déjà admis). Le dépôt n’annonce plus
`protections_mixtes_destruction_totale_a_verifier`, qui signalait la levée.

R02 § VII.1.2 p. 37, § VII.1.6 p. 41 (« Si pendant sa fuite une flotte perd tous ses vaisseaux, […] son déplacement
n’a donc pas lieu »), § III.4 p. 9 (les flottes sont indestructibles), § VIII.1 p. 47 ; NBL-D11, NBL-D12.

Lecture écartée : refuser au dépôt tout tir qui peut vider sa cible au pire cas (classe (b), comme
`tir_destruction_complete_hors_tranche` de la garde du Robotron). Mesure : sur 1 000 galaxies des 15 profils lançables
(eux seuls, sans leurs prédécesseurs), cette garde simulée refuserait 2 653 des 4 855 lots avec tir, dont 390 lots
seulement levaient seuls la destruction (85 % de refus excessifs) ; la règle existe ailleurs. La garde simulée prend
ATT 1 et la DEF inconnue (DEF 1), qui sont l’ATT et la DEF réels de tous les joueurs de ces galaxies : refaite avec
l’ATT et la DEF réels, la mesure donne les mêmes nombres.
Voir [la parité dépôt-résolution](parite-depot-resolution.md#p8--limites-du-combat-réalisé).

## NBL-D164 — Lot P8 : tir d’une flotte vide ou sur une flotte vide, sans effet (acceptée le 14 décembre 2026)

Périmètre : celui de NBL-D163. Au poids 14, un ordre de tir (« F_f * F_g » ou « F_f ? F_g ») dont la flotte tireuse n’a
aucun vaisseau sur l’état d’avant les tirs est sans effet, motif `flotte_vide` ; sinon, si la cible n’en a aucun, il est
sans effet sur elle, motif `cible_vide`. Dans les deux cas, l’issue n’est pas appliquée et la cible ne subit rien :
aucun évènement de tir, aucune perte. Il remplace la levée `combat_flotte_vide_hors_tranche`. Classe (c) : aucun profil
ne tranchait ce cas.

Agression : le tir direct d’une flotte armée sur une cible vide (`cible_vide`) **est une agression**, comme tout tir : il
déclenche les tirs conditionnels du propriétaire visé, au même titre qu’un tir qui touche. C’est le seul effet
d’agression que le moteur porte (§ VII.1.3, `firing_orders`). La flotte tireuse vide (`flotte_vide`) ne tire pas : son
ordre n’est pas une agression et ne déclenche rien, comme le tir d’une flotte vide sur un monde (NBL-D148).

Un tir sur une enveloppe publiée qui reçoit des vaisseaux avant le poids 14 (construction au poids 3, transfert au
poids 11) s’applique comme avant. Le dépôt ajoute la condition non bloquante `cible_vide_au_rapport` quand la cible est
une flotte d’autrui publiée sans vaisseau : le tir ne lui fera rien, mais un tir direct comptera comme une agression.

Fréquence avant P8 dans les 15 profils lançables (1 000 galaxies) : 314 tours, premier code du combat dans chacun
d’eux ; 275 tirs sur une enveloppe publiée (le lot de l’auteur levait seul), 37 sur une flotte vidée par les
transferts de son propriétaire (information cachée), 2 d’une flotte tireuse vide.

R02 § VII.1.3 p. 39 : « Est considéré comme une agression tout tir » ; § VIII.1 p. 47 : chaque « acte de combat » est
noté avant de décider des tirs conditionnels, et les dégâts potentiels sont notés « sans tenir compte du nombre de
vaisseaux restant à la cible ». Le texte ne fait pas dépendre l’agression de l’état de la cible ; il la fait dépendre
du tir. § VII.1.1 p. 36 et § VII.1.2 p. 37 : ce sont les vaisseaux d’une flotte qui tirent (« nombre de vaisseaux de la
flotte 2 touchés ») ; une enveloppe n’a rien à perdre, une flotte sans vaisseau n’a rien pour tirer (§ VII.1.4 ne fait
exception que pour le largage de la bombe).

NBL-D55 : la règle ne joue que dans un tour qui levait `combat_flotte_vide_hors_tranche` avant P8 ; le tir
conditionnel qu’elle déclenche ne change donc aucun tour déjà résolu (différentiel `--seul-p8` contre `main`, et
`--avant-p8` identique à `main`).

Lectures écartées :

- **Refuser au dépôt le tir sur une enveloppe publiée** (classe (b), `EMPTY_TARGET` de la garde du Robotron) :
  l’enveloppe peut recevoir des VC aux poids 3 et 11 par son propriétaire, et le refus ne couvrirait ni la flotte
  vidée par les transferts d’autrui ni celle de l’auteur ;
- **Ne pas compter le tir sur une enveloppe comme une agression** (comme NBL-D148 pour la flotte tireuse vide) : la
  lecture contredit « tout tir » de § VII.1.3. Elle priverait le propriétaire visé de sa riposte : son tir
  conditionnel contre la flotte qui l’agresse ne partirait pas. Ce n’est pas l’issue d’un tiers qui change, mais
  celle de la riposte du propriétaire visé. NBL-D148 ne s’y oppose pas : il traite un tir qui ne part pas faute de
  vaisseau, alors qu’ici la flotte armée tire.
Voir [la parité dépôt-résolution](parite-depot-resolution.md#p8--limites-du-combat-réalisé).

## NBL-D165 — Lot P8 : fuite par un trajet et fuite sous plusieurs tirs (acceptée le 14 décembre 2026)

Périmètre : celui de NBL-D163. Toute flotte visée qui quitte son monde au poids 14, par un saut direct ou par un trajet
(« F_f MM … »), est en fuite sur son monde de départ : son CDef effectif est divisé par deux pour les tirs qu’elle y
reçoit. Sous plusieurs tirs, la somme D11 s’applique avec la défense de fuite ; quand le tireur est lui-même visé, la
fuite garde sa défense. Le reste du trajet suit les règles du profil sur l’état d’après les tirs (embuscade,
`interaction_en_trajet_hors_tranche`). Remplace `fuite_combat_hors_tranche` (trajet) et
`fuite_combat_non_isole_hors_tranche`. Classe (c) : `fuite-directe/1` (M08d) avait réservé ces cas.

Dans v7 : 10 VC d’A tirent sur 10 VC d’E qui partent par E0 vers A0 : 3 pertes, 7 VC arrivent à A0. 4 VC d’A et 4 VC de
P sur 10 VC d’E qui partent : n = 4, CD 1/2, 2 pertes (4 sans la fuite).

R02 § VII.1.6 pp. 40–41 : « Toute flotte qui était présente sur un monde et qui le quitte au tour suivant est
considérée comme étant en fuite. La flotte n’est en fuite que sur le monde d’où elle part. Pour le reste de son trajet
elle peut subir une embuscade. Quand une flotte est en fuite, elle voit son CDef divisé par deux. » La règle ne
distingue ni le saut du trajet, ni le nombre de tireurs.
Voir [la parité dépôt-résolution](parite-depot-resolution.md#p8--limites-du-combat-réalisé).

## NBL-D166 — Lot P8 : trajet par un monde dont les protections sont visées (acceptée le 14 décembre 2026)

Périmètre : celui de NBL-D163. Un trajet qui traverse un monde dont les protections sont visées au même poids 14 lit,
comme tout trajet, l’état d’après les tirs : protections détruites, le trajet passe ; protections restantes, il suit
la règle du profil (embuscade, ou `interaction_en_trajet_hors_tranche` sans embuscade ni « Z m »). Remplace
`traversee_monde_vise_hors_tranche`. Classe (c).

N, monde d’E à 1 VI : 4 VC d’A le détruisent ; une autre flotte d’A va de A0 à E0 par N et arrive. Le dépôt de P6
(NBL-D156), qui excepte le trajet par un monde où l’auteur tire sur les protections, l’accepte. Avec 9 VI, le tir en
laisse : le tour lève `interaction_en_trajet_hors_tranche`, comme sans le tir.

R02 § VIII.1 p. 47, poids 14 : « On applique les dégâts : phase 1 : on détruit les vaisseaux de protection, phase 2 :
on fait le reste des dégâts », puis « Résolution des déplacements (Reste-t-il des vaisseaux à la flotte ?
Embuscades) ». Le moteur examinait déjà les trajets après les tirs de flotte ; il en fait autant pour les protections.
Voir [la parité dépôt-résolution](parite-depot-resolution.md#p8--limites-du-combat-réalisé).

## NBL-D167 — Lot P8 : flotte vidée par une embuscade, immobilisée (acceptée le 14 décembre 2026)

Périmètre : les profils de l’embuscade d’orbite (`fleet_ambush_supported`), dans celui de NBL-D163. Une flotte qu’une
embuscade vide est immobilisée sur le monde de l’embuscade : elle y finit le poids 14 sans vaisseau ni cargaison, ses
sauts jusqu’à ce monde et l’embuscade sont publiés comme avant, et le reste du trajet n’est pas examiné. L’issue du
trajet n’est pas appliquée (`flotte_vide`, comme la fuite interceptée de `flottes-videes/1`). À la capture,
l’enveloppe suit les règles du profil (D15). Remplace `embuscade_flotte_detruite_hors_tranche`. Classe (c), sous le
texte de la règle.

Dans v7 : 20 VC d’E en guerre sur N ; 1 VC d’A va de A0 à E0 par N. Le CAtt doublé vide la flotte d’A, qui reste sur
N ; E, seul camp en guerre de N, prend l’enveloppe à la capture.

R02 § VII.1.5 p. 40 : « Si suite à une embuscade une flotte devient vide, elle est immobilisée et reste sur le monde où
elle a subi l’embuscade. Elle devient alors soit neutre ou est capturée selon la situation. » Une flotte qui porte un
trésor et subit une embuscade reste refusée (`contenant_de_tresor_non_statique`), comme avant.
Voir [la parité dépôt-résolution](parite-depot-resolution.md#p8--limites-du-combat-réalisé).

## NBL-D168 — Lot P8 : plusieurs tirs sur les protections d’un même monde (acceptée le 14 décembre 2026)

Périmètre : celui de NBL-D163. Plusieurs flottes, d’un ou de plusieurs joueurs, qui tirent au poids 14 sur les
protections d’un même monde additionnent leur puissance exacte et subissent un seul arrondi (D11) ; la perte totale se
répartit en VI et VP (D12, comme NBL-D163) ; puis elle est partagée entre les tireurs au prorata de leur puissance
exacte (NBL-D60, plus forts restes, à égalité dans l’ordre des flottes), VI et VP séparément, comme les tirs sur un
monde de NBL-D147. Chaque tireur publie son tir et sa part (points du Robotron, NBL-D69, et pénalités du Missionnaire
suivant le profil). Remplace `tirs_concentres_protections_hors_tranche` à la résolution. Classe (c), par extension de
NBL-D147 (classe (a) pour les populations et les industries dans `robotron-tirs/1`).

1 VC d’A et 1 VC de P (0,5 + 0,5) sur les 3 VI d’E : une perte (deux arrondies séparément), comptée à FA.

Le dépôt refuse toujours deux tirs du même auteur sur les mêmes protections
(`tirs_concentres_protections_hors_tranche`) : le relâcher changerait l’acceptation de lots déjà mesurés, et l’auteur
peut réunir ses flottes ; ce refus est désormais excessif (voir les limites de P8).
Voir [la parité dépôt-résolution](parite-depot-resolution.md#p8--limites-du-combat-réalisé).

## NBL-D169 — Lot P8 : correction sur place, point de reprise et garde du dépôt (acceptée le 14 décembre 2026)

Politique de version de NBL-D55 : NBL-D163 à NBL-D168 s’appliquent sur place, sans nouveau profil, dans les 97 profils
dotés du tir, lançables ou non. Les trois conditions de NBL-D55 sont tenues :

1. **Aucun tour déjà résolvable ne change** : chaque règle ne joue que dans une situation où le profil levait
   `UnsupportedScenario` au poids 14 (codes de `P8_CODES`) ; ailleurs, le calcul et l’ordre des évènements sont les
   mêmes. Le précédent de NBL-D114 (profil jamais ouvert en partie réelle) n’est pas invoqué : aucune règle ne change
   un tour qui se résolvait.
2. **Format publié identique** : les motifs `flotte_vide` et `cible_vide` sont des issues du champ `outcomes`, que le
   codec encode déjà ; le rapport publie l’ordre comme non appliqué, sans motif (`OwnOutcome`). Les évènements nouveaux
   d’un tour qui levait sont de types existants (`tir_concentre`, `perte_*_combat`, `saut_trajet`, `embuscade`).
3. **Rejeu et restauration identiques** : un tour résolu avant P8 n’a aucun tir sans effet ni trajet arrêté par une
   embuscade ; le recalcul du point de reprise n’en trouve aucun.

Point de reprise (`_checkpoint._valid_result_combat_fallback`) : ce qui est nouveau est recalculé. Sur les flottes de la
phase qui précède le cadre « 14 », chaque ordre de tir dont la flotte tireuse est vide doit porter `flotte_vide`,
sinon chaque ordre dont la cible est vide `cible_vide`, et aucun autre ordre de tir ne porte ces motifs (une issue,
non appliquée, au poids et au nom du joueur de l’ordre). Un tir sans effet ne publie ni `tir_flotte` ni perte de son
fait ; une cible vide ne subit aucune perte de combat et reste vide au cadre « 14 ». Les trajets arrêtés ne sont pas
lus dans les motifs : ils sont déduits des évènements. Un trajet est arrêté quand sa flotte subit une `embuscade` et
que ses vaisseaux du cadre d’avant « 14 », moins ses `perte_vc_*` et `perte_vt_*` de combat et d’embuscade, tombent à
zéro ; il doit alors porter une seule issue, non appliquée, `flotte_vide`, ne publier aucun saut après l’embuscade et
finir vide au cadre « 14 » sur le monde de l’embuscade. Hors de `combat_fallback_supported`, aucun de ces cas n’est
admis. Même limite que NBL-D162 : le recalcul fait confiance aux cadres stockés.

Garde du dépôt du Robotron (NBL-D70) et du Jihad (NBL-D63) : inchangées. Elles refusent toujours, au pire cas, le tir
qui peut vider sa cible (`tir_destruction_complete_hors_tranche`), le tir sur une enveloppe publiée
(`combat_flotte_vide_hors_tranche`) et la répartition mixte incertaine (`repartition_protections_mixtes_hors_tranche`,
NBL-D155). La base ne lève plus dans ces cas : ces refus deviennent excessifs, sans risque pour l’invariant de
NBL-D70, puisque P8 n’ajoute aucune levée. Leur relâchement est laissé à un lot de la garde.

Dépôt : aucun refus nouveau. La condition `protections_mixtes_destruction_totale_a_verifier` disparaît, la condition
`cible_vide_au_rapport` apparaît (NBL-D164) ; l’acceptation d’un lot ne change pas.

Mesures (fuzz différentiel contre `main`, `214d23c`, processus séparés) : aucun tour résolu ne change ; seuls changent
des tours qui levaient un code de `P8_CODES` (`--comparer … --seul-p8`) ; sous `before_p8`, le candidat redonne les
traces de `main` octet pour octet. Rejoués avec les tests de `main`, les 78 253 appels que `main` résout et que le
candidat rejoue donnent le même résultat à tirage égal (78 233 ; les 20 autres sont des appels du fuzz du Jihad joués
sous une autre graine : le `rng` partagé du test se décale après une galaxie que `main` arrêtait, et la graine des
tirages est celle de la galaxie, pas d’un tour résolu qui changerait) ; les 478 levées qui changent sont toutes des
codes de `P8_CODES`.
Recommandation retenue selon la consigne du propriétaire du projet du 12 décembre 2026.
Voir [la parité dépôt-résolution](parite-depot-resolution.md#p8--limites-du-combat-réalisé).

## NBL-D170 — Lot « Alliances » : profil `alliances/1` sur `rapport-chargements-mp/1` (acceptée le 14 décembre 2026)

Nouveau profil optatif `alliances/1` et prédicat chaîné `alliances_supported`, placé en tête de la chaîne
(`mp_load_report_supported` l’inclut). Base : `rapport-chargements-mp/1`, dernier profil lançable de la capture
ordinaire. Il porte déjà l’embuscade, le blocage IV.7, la capture, les tirs conditionnels, le piratage et les noms
gelés, qui sont tous des effets ou des préalables de l’alliance. v7 n’a ni le piratage ni les noms gelés. Ordres
structurés `declarer_allie` et `declarer_ennemi` (codes « A : j » et « E : j », R02 § VII.3.1 p. 42 et annexe p. 48).
Les deux ordres appartiennent à `DIRECTIONAL_DECLARATIONS` : formulaire du brouillon, contrôle des noms au dépôt et
refus des contradictions (famille `a`). La matrice des `*_supported` et de `action_supported` des 100 profils
existants est identique à `main` (script de matrice du lot, hors dépôt, rejoué par la revue indépendante). Voir [les alliances](alliances.md).

## NBL-D171 — Lot « Alliances » : déclaration directionnelle, immédiate, durable et privée (acceptée le 14 décembre 2026)

« A : j » met (auteur, j) au registre et « E : j » l’en retire. Les deux agissent dès le poids 1 (§ VIII.1 p. 46,
« immédiatement actives ») et durent jusqu’à la déclaration contraire. Aucune réciprocité ni transitivité :
§ VII.3.1 ne décrit que les effets sur « vos vaisseaux ». La cible doit être connue de nom (§ VII.3 p. 41-42),
comme pour PI/NPI : la primitive `declarations-r02/1` est utilisée avec la rubrique gelée. Seul l’auteur reçoit
l’issue. Le registre reste privé : instantané, résultat, empreinte du lot gelé (omis quand `None`), codec de reprise
(omis quand `None`, sinon décodage strict) et `local_pilot`. Le point de reprise recalcule le registre à partir de
l’ouverture et des issues appliquées : une issue par ordre, au poids 1, au nom de l’auteur. Comme NBL-D162, il fait
confiance à la rubrique gelée pour les refus `destinataire_non_autorise`.
Lecture écartée : publier le registre dans le compte rendu (§ VIII p. 45 : le compte rendu donne « le nom de vos voisins, alliés, ennemis »). Le format
du rapport n’a pas de rubrique pour cela, et elle relève de la refonte de l’interface (voir NBL-D178).

## NBL-D172 — Lot « Alliances » : blocage IV.7 (acceptée le 14 décembre 2026)

Les VC d’un joueur qui a déclaré le propriétaire allié ne comptent pas dans le blocage d’un monde industriel
(§ IV.7 p. 22 : « un joueur vous ayant déclaré allié […] ne gêne donc pas la production » ; § VII.3.1 p. 42). Le
paramètre `alliances` de la primitive `industry_blockade` est raccordé à `BlockadeWindow`, au relevé du poids 1, aux
reprises et au recalcul du budget caché du point de reprise. Le registre lu est celui d’après les déclarations du
poids 1.

## NBL-D173 — Lot « Alliances » : embuscade (acceptée le 14 décembre 2026)

Les flottes d’un joueur qui a déclaré la victime alliée ne lui font pas d’embuscade (§ VII.3.1 p. 42, « Il pourra donc
se déplacer librement chez vous »). Elles ne comptent pas non plus parmi les forces tierces d’un monde « Z m ». Les
autres refus du trajet (`interaction_en_trajet_hors_tranche`, flottes tierces en mouvement) restent inchangés.

## NBL-D174 — Lot « Alliances » : tirs conditionnels (acceptée le 14 décembre 2026)

Le tir conditionnel d’un joueur part aussi quand le propriétaire de sa cible agresse un joueur que le tireur a déclaré
allié (§ VII.1.3 p. 39 et § VII.3.1 p. 42). `triggered_counterfires` reçoit les alliés du tireur. Les tirs directs
entre alliés ne sont pas refusés : aucune règle ne les interdit, et la paix (§ VII.3.4 p. 43) sert à éviter les
interférences.

## NBL-D175 — Lot « Alliances » : capture d’un monde (acceptée le 14 décembre 2026)

Quand le seul camp en guerre sur un monde non protégé a déclaré le propriétaire allié, le monde reste à ce
propriétaire (§ VII.3.1 p. 42, « Vous ne lui capturerez pas un monde lui appartenant, même si les conditions de
capture sont respectées »). Le motif est `aucun_adversaire_en_guerre`, déjà existant. Pour « seul joueur à avoir des
vaisseaux en guerre » (§ VII.4 p. 44), les alliés comptent comme tout autre camp : deux camps en guerre, même alliés
entre eux, neutralisent le monde. Le texte ne prévoit pas d’exception, et § VII.3.4 p. 43 donne la paix comme moyen de
laisser un autre joueur capturer. Les enveloppes vides suivent la règle du profil (D15) : la déclaration ne protège
que les mondes.

Cas du propriétaire avec ses propres vaisseaux en guerre (relevé en revue) : N appartient à B, sans protections ; B y
a 1 VC en guerre et A, qui a déclaré B allié, 5 VC en guerre. Deux camps en guerre : N devient neutre, que l’alliance
soit à sens unique ou réciproque ; si B met sa flotte en paix, il garde N. C’est la conséquence de la règle de base
(propriétaire et autre camp en guerre : monde neutre), retenue faute d’exception écrite. Lecture concurrente : § VII.4
dit qu’un monde non protégé « reste à son propriétaire tant qu’aucun ennemi ne débarque », ce qui pourrait exclure
l’allié déclarant. Point à revoir avec le profil de partie complète ; le profil `alliances/1` n’a jamais été ouvert en
partie réelle.

## NBL-D176 — Lot « Alliances » : piratage (acceptée le 14 décembre 2026)

Le Pirate ne prend pas les flottes d’un joueur qu’il a déclaré allié. En guerre, ces flottes comptent contre lui dans
le décompte du triple (§ VI.2.2 p. 28). `plan_piracy` reçoit le registre.

## NBL-D177 — Lot « Alliances » : garde du dépôt et invariant NBL-D70 (acceptée le 14 décembre 2026)

Aucun refus nouveau n’est ajouté au dépôt. Une alliance retire des embuscades, du blocage, une prise de monde et des
prises du piratage. Elle ajoute seulement des tirs conditionnels, que les règles complètes du combat (P8) résolvent.
Sur le blocage, l’embuscade et la capture, son effet est celui de la paix des flottes du déclarant, posture que le
dépôt ignore déjà (information cachée). Mesure (`tests/alliances_fuzz.py`) : chaque lot accepté est rejoué seul,
puis suivi de trois tours sans ordre, sur l’état tiré par `parite_fuzz` avec un registre aléatoire et des
déclarations aléatoires. Chaque levée est comparée au même lot, sans déclaration, sous `rapport-chargements-mp/1`, et
à la même base avec les flottes des autres joueurs en paix. Sur 300 galaxies d’Empereurs et 300 avec Pirate, aucune
levée n’est imputable aux alliances. Les levées héritées sont surtout `surpopulation_et_mine_hors_tranche`. Exemple :
une émigration acceptée vers une mine pleine que le blocage d’un ennemi en guerre empêchait de partir, et qui part
quand l’ennemi est en paix ou allié. `tests/parite_fuzz.py` tire le registre et les déclarations uniquement dans
`alliances/1` : les traces des profils existants sont identiques à `main`, octet pour octet (Empereurs et Pirates,
300 galaxies). `_stable_repr` retire `alliance_grants=None`.
Recommandation retenue selon la consigne du propriétaire du projet du 12 décembre 2026.

## NBL-D178 — Lot « Alliances » : hors tranche (acceptée le 14 décembre 2026)

Restent hors tranche :

- la publication du registre dans le compte rendu (rubrique « alliés, ennemis », § VIII p. 45) ;
- les alliances dans les familles Missionnaire (conversion, Jihad), Robotron et trésors, qui ont leurs propres chaînes ;
- l’effet sur les tirs conditionnels des protections (« VI M_m ? F_f »), que le moteur ne raccorde pas ;
- des scores liés aux alliances : les règles n’en prévoient pas.

Aucun de ces points ne peut être atteint dans `alliances/1`, ce qui rend inutile tout refus au dépôt.

## NBL-D179 — Lot « Martyrs » : profil `missionnaire-tirs/1` et partage N / C (acceptée le 14 décembre 2026)

Nouveau profil `missionnaire-tirs/1` sur `missionnaire-cargaison/1` (C5), prédicat chaîné
`missionary_world_fire_supported` (appelé par `missionary_population_cargo_supported`) et prédicat de mécanique
`world_fire_martyrs_supported` ; `world_fire_supported` devient vrai dans ce profil, qui raccorde « F_f * P » et
« F_f * I » du lot R9 avec le même plan (`_world_fire_turn.py`), les mêmes gardes et les mêmes refus motivés
(NBL-D145 à NBL-D152). R02 § VII.1.1 p. 36 tire « sans distinction de convertis et de non-convertis » et § VI.4.2
p. 30 réserve le tir sélectif aux VP : la perte de populations d’un monde qui porte des convertis d’une seule Foi au
poids 14 se partage au prorata N / C avec l’arrondi de NBL-D53 (`_split_cargo_loss`, demi-unité aux non-convertis),
comme une cargaison (NBL-D134). Plusieurs tireurs : D11 pour la perte commune, puis non-convertis et convertis
partagés séparément au prorata de la puissance exacte (NBL-D60). Les paramètres nouveaux (`converted` de
`plan_world_fire`, `faiths` et `jihads` de `world_fire_events`, champ `converts_lost` à zéro par défaut) sont
optionnels et transmis dans ce seul profil. La matrice des 102 profils existants est identique à `main`.
Recommandation retenue selon la consigne du propriétaire du projet.

## NBL-D180 — Lot « Martyrs » : martyrs d’un monde (acceptée le 14 décembre 2026)

« 2 points par martyr. Un martyr est une population convertie tuée par un autre joueur », « Sauf si la personne
tuant le converti est celle à qui le missionnaire a déclaré le Jihad » (§ VI.4 p. 29). Chaque converti tué par un
tir sur les populations rapporte 2 points à sa Foi (motif `martyrs`, commun avec la cargaison), sauf s’il est tué
par sa propre Foi ou par la cible du Jihad de sa Foi (registre du tour, comme NBL-D134). Évènements internes
`convertis_tues_par_tir` (monde, tireur, Foi, nombre) et `martyrs_tir_populations` (monde, Foi, tireur, nombre).

## NBL-D181 — Lot « Martyrs » : points des tireurs (acceptée le 14 décembre 2026)

Missionnaire : ses populations (converties ou non) et industries détruites rejoignent ses vaisseaux détruits
(`destructions`, avec le monde du tir) : −1 chacune (NBL-D59, « par vaisseau, population ou par industrie qu’il
détruit en combat »), +2 sans pénalité contre la cible de son Jihad (NBL-D64). Sur un monde corrompu par la cible
mais possédé par un tiers, le +2 ne vaut que pour « vaisseaux et populations » (§ VI.4.1 p. 29) : les populations
du tiers rapportent +2, ses industries détruites par « F_f * I » suivent la règle ordinaire, −1 chacune
(`destructions_en_combat`). Exemple : M en Jihad contre J, P0 de P corrompu par J, « F_f * I » qui détruit
5 industries : −5 (et non +10). Les VP et VI détruits restent des vaisseaux (NBL-D69). Empereur et Antiquaire : −1 par population, convertis compris
(§ VI.1, § VI.3 : « convertie ou non convertie »), rien pour une industrie (NBL-D150). Le point I2 (+4 en ATT aussi
contre les tiers d’un monde corrompu) n’est pas nécessaire au lot et reste ouvert : NBL-D63 s’applique (le +4 ne
vaut que contre le propriétaire du monde visé s’il est la cible).

## NBL-D182 — Lot « Martyrs » : monde vidé et registre des convertis (acceptée le 14 décembre 2026)

Les convertis restants d’un monde touché sont réduits des convertis tués ; un monde vidé devient neutre
(NBL-D149) et quitte le registre des convertis. Un monde dont il ne reste que des convertis passe à leur Foi à
l’étape de capture du même tour (NBL-D48) ; les convertis restants entrent dans la conversion du même tour, qui suit
le poids 14 (§ VIII.1 p. 47).

## NBL-D183 — Lot « Martyrs » : hors tranche (acceptée le 14 décembre 2026)

- **Plusieurs Foi sur le monde visé au poids 14** (conflit de Foi en attente après des émigrations du poids 5) : le
  partage entre Foi n’est pas tranché ; la résolution lève `martyrs_plusieurs_fois_hors_tranche`. Cas prévisible par
  l’auteur : « F_f * P » et une émigration de convertis (« E x C », « E x P ») du même lot vers le monde visé, refusés
  au dépôt (`tir_populations_et_emigration_convertis_hors_tranche`) ; entre joueurs, information cachée.
- Mines, tir sur les protections et sur le monde ensemble, tir sélectif des VP, bombe : comme NBL-D151 et NBL-D66.
- Le point I2 reste ouvert (NBL-D181).

## NBL-D184 — Lot « Martyrs » : point de reprise (acceptée le 14 décembre 2026)

Les convertis au poids 14 ne sont pas dans les cadres de phase : la résolution les écrit dans `convertis_avant_tir`
(monde, Foi, convertis). Le point de reprise contrôle chaque entrée (une par monde visé et appliqué, Foi de
Missionnaire, 1 à la population du cadre qui précède le poids 14 ; convertis de l’ouverture exacts si aucun
évènement antérieur — émigration, cargaison, déconversion, surpopulation — ne touche le monde), puis recalcule le
plan, le partage N / C, les parts des tireurs, les martyrs (motif `martyrs` avec ceux de la cargaison), le motif
`populations_detruites` de l’Empereur et de l’Antiquaire, les traces `destruction_en_jihad` des tirs du
Missionnaire contre sa cible et `destructions_en_jihad` ; `destructions_en_combat` d’un Missionnaire sans Jihad est
borné par ses destructions de ces tirs (ses vaisseaux détruits en combat ne sont pas recalculés par la base). En
Jihad, les industries d’un tiers (même sur un monde corrompu par la cible) entrent dans cette borne, et une trace
`destruction_en_jihad` de plus que les destructions du plan qui peuvent la porter est refusée (sauf si une flotte
porte l’identifiant du monde visé : la trace peut alors venir d’un tir de flotte).

Une entrée `convertis_avant_tir` est exigée pour chaque monde visé par un tir sur les populations appliqué qui
portait des convertis à l’ouverture, sauf si les départs tracés avant le poids 14 (`emigration_convertis`,
`chargement_convertis`, `deconversion`, `mortalite_convertis`) ou une `emigration_perdue` (vers un trou noir, sans
nombre de convertis) ont pu les épuiser ; ses convertis sont bornés par ceux de l’ouverture plus les arrivées du tour
(`emigration_convertis`, `dechargement_convertis`), quelle que soit leur Foi.

Reste non contrôlé : le registre final des convertis (`result.converts`) n’est pas recalculé par la base, pas plus
que dans les lots qui précèdent (conversion, émigration, cargaison) ; un registre final contrefait (par exemple
+5 convertis sur un monde, avec ou sans tir) est accepté à la reprise.

## NBL-D185 — Lot « Martyrs » : invariant NBL-D70 et différentiel (acceptée le 14 décembre 2026)

Mesure (`run_fuzz` de `tests/test_missionnaire_tirs.py`, `/tmp/mardev/run_fuzz.py`, graines 1 à 8, 400 parties
chacune) : états de C5 avec des convertis sur des mondes d’autrui où se tiennent des flottes, lots tirés pour chaque
joueur et déposés par `GameTurns.submit` sur le vrai rapport publié (second dépôt sans les ordres refusés), `close`,
`resolve`, `publish`, deux tours avec ordres puis un sans ; chaque lot accepté est rejoué seul puis suivi de trois
tours sans ordre ; levée « seul » réduite par ddmin ; chaque tour publié avec un tir est capturé et restauré
(point de reprise recalculé). Résultats en [missionnaire.md](missionnaire.md#mesures-du-lot--martyrs--nbl-d185) :
0 levée imputable au lot. Différentiel : `tests/parite_fuzz.py 150 --traces` et traces des modules des chaînes du
Missionnaire et du Robotron identiques à `main` (e0ed28c).

## NBL-D186 — Reprise croisée : chiffres du rapport publié recoupés avec le résultat (acceptée le 14 décembre 2026)

Le point de reprise stockait des rapports publiés que rien ne reliait au résultat : on pouvait y gonfler les VC d’une
flotte, la cargaison à bord ou la population d’un monde vu. La restauration (`_checkpoint._valid_report_figures`)
exige désormais, pour chaque rapport du tour, que :

- l’identité (partie, tour) soit celle du résultat ;
- chaque flotte propre existe à la fin du tour, au joueur, une seule fois, avec la même orbite, les mêmes VC, VT et
  MP, et autant de non-convertis, de convertis et de robots à bord que les registres `population_cargo`,
  `convert_cargo` et `robot_cargo` (0 si absent) ;
- chaque flotte d’autrui vue existe à la fin du tour, à un autre joueur (ou neutre), avec le même propriétaire, la
  même orbite et les mêmes VC et VT (vue détaillée) ou le même total VC + VT (vue en total) ;
- chaque monde vu ce tour avec des détails porte le propriétaire, la population, la limite, les industries, les MP,
  la capacité minière, les VP et les VI du monde final, et, s’il publie des convertis, ceux du registre
  `result.converts` (nombre et Foi).

Pourquoi pas une reprojection complète (`project_report`, qui est déterministe à partir du résultat et du rapport
précédent) : la recette durable (`tests/test_durable.py`, `tests/test_static_treasures_turn.py`) et
[reprise-durable.md](reprise-durable.md) exigent qu’une réouverture ou une publication répétée ne reprojette aucun
rapport (« Aucune reprojection ») ; le point de reprise sert les rapports écrits, figés même si la projection évolue
(NBL-D55). Changer cette exigence demande un arbitrage ; ce lot ne contourne pas ces tests. Le recoupement porte donc
sur les chiffres, pas sur la sélection (quels mondes et flottes sont vus), les souvenirs datés d’un tour antérieur, les
scores publiés, les noms ni les issues d’ordres (les issues MP et l’inventaire des trésors restent contrôlés comme
avant).

Format inchangé ; les 1 502 points de reprise capturés en exécutant 140 modules de test de `main` (6bbd4f6, 102
profils distincts, 1 901 tours, 1 945 rapports publiés) se restaurent tous à l’identique avec ce code.

## NBL-D187 — Reprise croisée : chargements et déchargements rattachés au lot gelé (acceptée le 14 décembre 2026)

Chaque évènement `dechargement_populations`, `dechargement_convertis`, `dechargement_robots` (poids 5),
`chargement_populations`, `chargement_convertis` ou `chargement_robots` (poids 13) doit venir d’un ordre du lot gelé
de même flotte et de même auteur, de nature compatible (« D x P » et « C x P » couvrent N et C), à la phase de
l’ordre ; l’auteur est le propriétaire de la flotte à l’ouverture ; la quantité est positive et, par flotte, auteur
et phase, la somme des évènements ne dépasse pas celle des quantités demandées quand toutes sont explicites
(`_checkpoint._valid_cargo_events_ordered`). Un déchargement inventé sur son propre monde (C1, R8) est refusé. Reste :
un ordre refusé par le moteur peut encore « porter » un évènement contrefait de même quantité.

## NBL-D188 — Reprise croisée : pertes de cargaison imputées au propriétaire de la flotte (acceptée le 14 décembre 2026)

`perte_n_combat`, `perte_c_combat` et `perte_r_combat` portent une flotte de l’ouverture, une quantité positive et
pour `player` son propriétaire, à l’ouverture ou à la fin du tour (flotte passée à d’autres mains), jamais un tiers
(`_checkpoint._valid_cargo_loss_players`). Les martyrs en cargaison suivent, puisque leur `player` est déjà lié à
celui de la perte de convertis (NBL-D134). Ferme le trou hérité de C2.

## NBL-D189 — Reprise croisée : orbite et robotisation des chargements et déchargements (acceptée le 14 décembre 2026)

Le monde d’un déchargement est le monde d’orbite de la flotte à l’ouverture ; celui d’un chargement, son monde
d’orbite dans le cadre du poids 13. Avec le registre des robots, aucun humain n’est déchargé sur un monde robotisé à
l’ouverture (le poids 5 lit l’ouverture) ni chargé sur un monde robotisé à l’ouverture et encore à la fin. Le
registre de fin seul ne suffit pas : une attaque de robots du poids 14 (R5) robotise un monde après un chargement
légitime du poids 13 ; la revue l’a montré par un faux refus de reprise (Robotron J charge 2 humains de J0 au
poids 13 puis l’attaque avec ses robots au poids 14), corrigé avant fusion. Reste non contrôlé : un monde robotisé
au poids 5 (« D x R », « E x R ») sur lequel des humains seraient chargés au poids 13.
Le contrôle est fait dans `_valid_cargo_events_ordered`, pour toutes les natures de cargaison, en plus des droits de
`_valid_result_population_rights` (C3, inchangé).

## NBL-D190 — Reprise croisée : ce qui reste ouvert (acceptée le 14 décembre 2026)

- Registre final des convertis (`result.converts`) : toujours non recalculé par la base (NBL-D184). Le recoupement de
  NBL-D186 lie seulement le rapport publié à ce registre : une contrefaçon cohérente du registre et des rapports passe.
- Rapport publié : sélection, souvenirs, scores, noms et issues non recoupés (voir NBL-D186) ; une reprojection
  complète demande de lever l’exigence « Aucune reprojection » de la recette durable.
- Un monde robotisé à l’ouverture qui perd ses robots au poids 5 puis reçoit des humains déchargés reste refusé par
  NBL-D189 comme par le moteur (qui lit l’ouverture) ; aucun cas légitime connu n’est touché.

## NBL-D191 — Lot G : garde du combat relâchée (destruction complète, cible vide, répartition mixte) (acceptée le 17 décembre 2026)

- **Périmètre** : garde du dépôt du Robotron (`_combat_guard.combat_guard`, `robotron-combat/1` et tous ses
  successeurs, cargaison des populations comprise) et garde du Jihad (`turns._jihad_overkill`, `missionnaire-jihad/1`,
  et sa variante C5 de `missionnaire-cargaison/1` et `missionnaire-tirs/1`, NBL-D134).
- **Règle** : là où la base applique les règles complètes du combat (`combat_fallback_supported`, P8), le dépôt ne
  refuse plus `tir_destruction_complete_hors_tranche`, `tir_en_jihad_destruction_complete_hors_tranche`,
  `combat_flotte_vide_hors_tranche` ni `repartition_protections_mixtes_hors_tranche`. Hors de ces profils (aucun
  aujourd’hui parmi ceux de la garde), les gardes restent telles quelles.
- **Classe** : refus prudent devenu excessif (classe (c) du classement des codes) ; aucune levée ajoutée.
- **Pourquoi la résolution sait traiter le cas** : depuis NBL-D163 (lot P8), une flotte vidée par un tir est retirée
  comme dans `flottes-videes/1`, la répartition D12 des protections mixtes s’applique, et depuis NBL-D164 un tir sur
  une enveloppe est sans effet (`cible_vide`). Les règles propres aux profils lisent les pertes : points du Robotron
  (NBL-D67, NBL-D69), points et pénalités du Jihad (NBL-D63 à NBL-D66), martyrs et cargaison (NBL-D134, NBL-D179 à
  NBL-D185), perte des robots à bord (`perte_r_combat`, R8) ; aucune ne suppose que la cible de l’auteur survit.
  Limite (revue du lot) : l’attaque de robots d’un autre joueur suppose encore que sa flotte attaquante survit aux
  tirs. Si un tir désormais accepté vide une flotte qui lance une attaque de robots (« F x R » au poids 14), le tour
  combiné lève `attaque_robots_flotte_videe_hors_tranche` (lot minimal : 20 VC de E tirent sur les 4 VC de J, qui
  attaque avec 2 robots ; chaque lot seul se résout, ainsi que les 3 tours suivants sans ordre). Cette levée dépend
  des ordres de l’autre joueur, donc de l’information cachée admise par NBL-D70 ; elle était inatteignable sur `main`,
  où le tir était refusé. Un tir partiel ne la déclenche pas (les VC perdus sont pris d’abord sur ceux qui devaient
  devenir des robots). À régler dans la base par un lot suivant : une attaque dont la flotte est vidée ne lance aucun
  robot, avec un motif d’issue, au lieu de lever. *Réglée par le lot H* (NBL-D198) : l’attaque est sans effet, motif
  `flotte_vide`.
- **Mesures** : voir NBL-D197 et `docs/parite-depot-resolution.md`, section « G — gardes relâchées ». Contournés un
  par un, ces refus n’ont jamais fait lever un lot seul ni les 3 tours suivants sans ordre (0 levée sur plus de
  4 000 lots refusés au départ de `main`), y compris sur une cible vidée portant robots, populations ou convertis.
- **Lien** : `tests/test_gardes_relachees.py`, `tests/test_robotron_combat.py` (`GuardTests`),
  `tests/test_missionnaire_jihad.py` (`JihadOverkillTests`), `tests/test_missionnaire_cargaison.py`.

## NBL-D192 — Lot G : deux tirs du même auteur sur les mêmes protections (acceptée le 17 décembre 2026)

- **Périmètre** : `knowledge.validate`, profils de la garde (`robotron_combat_supported`) et de la chaîne du Jihad
  (`missionary_jihad_supported`), dotés de `combat_fallback_supported`.
- **Règle** : le refus `tirs_concentres_protections_hors_tranche` n’est plus rendu dans ces profils. Les autres
  profils (sans l’invariant NBL-D70, dont les profils lançables v1, v6, v7, `rapport-chargements-mp/1`) le gardent :
  ce lot ne change aucun dépôt hors de la garde. *Étendu à tous les profils de `combat_fallback_supported` par le
  lot Q, bloc E (NBL-D254).*
- **Classe** : refus sûr devenu excessif (limite de P8).
- **Pourquoi** : NBL-D168 additionne les tirs sur les protections d’un même monde (D11, D12, puis prorata de
  NBL-D60), sans levée.
- **Lien** : `ConcentratedProtectionFireTests`, `EqualityWithM6Tests` (le dépôt de M7 n’en diffère plus de M6 que
  par ce code).

## NBL-D193 — Lot G : budget sous blocage, refus resserré aux lots dépendants (acceptée le 17 décembre 2026)

- **Périmètre** : `budget_sous_blocage_hors_tranche` de la garde du Robotron, profils dotés de
  `hidden_budget_supported` (P7).
- **Règle** : une dépense qui dépasse le budget du poids 1 au pire cas du blocage n’est plus refusée, sauf si le lot
  contient un ordre qui peut dépendre de ce qu’elle produit : émigration (y compris de robots) ou recherche parmi ces
  dépenses, ou tout autre ordre sur ce monde, sur une flotte de son orbite ou sur une flotte que la dépense renforce
  (`_combat_guard._budget_dependents`).
- **Classe** : refus prudent resserré.
- **Pourquoi** : depuis NBL-D160, la base exécute par poids ce que le budget couvre et refuse le reste d’un motif
  (`budget_du_poids_1_insuffisant`), sans lever. Mais un ordre qui consomme la production refusée lève : le fuzz du
  lot l’a montré (`vi_de_conversion_insuffisants` après « construire 19 VI » puis « convertir 1 industrie » sous
  blocage ; `monde_vide_apres_transformation_hors_tranche` après des robots construits puis transformés). Ces lots
  restent refusés.
- **Lien** : `BlockadeBudgetTests`, `GuardTests.test_orders_on_a_blockaded_orbit`.
- *Resserré encore par le lot Q, bloc E (NBL-D261) : les autres flottes de l’orbite ne dépendent plus de la dépense.*

## NBL-D194 — Lot G : départ d’une flotte vidée par son propre lot (acceptée le 17 décembre 2026)

- **Périmètre** : `deplacement_flotte_videe_hors_tranche`, profils de la capture complète (`capture_fallback_supported`).
- **Règle** : le départ (saut ou trajet) d’une flotte que les sondages ou transferts du lot vident n’est plus refusé.
  La garde la compte sur son orbite (capture), comme une flotte déjà vide.
- **Pourquoi** : la base laisse une flotte vide sur son orbite (`flotte_vide`, sans levée) ; depuis P3 (NBL-D105),
  l’enveloppe ainsi créée suit D15.
- **Lien** : `GuardTests.test_fleet_emptied_by_its_own_lot_does_not_leave`.

## NBL-D195 — Lot G : changement de camp d’un monde industriel (acceptée le 17 décembre 2026)

- **Périmètre** : contrôle de capture de la garde (`capture_en_orbite_hors_tranche`), profils de la capture complète.
- **Règle** : sous les règles complètes de capture, seule une levée de la capture (`CaptureOutsideSlice`) est
  refusée ; la prise ou la neutralisation d’un monde industriel ne l’est plus. Le refus couvrait aussi, par ce
  contrôle, la mise en guerre (« SET_WAR ») sur une mine industrielle, le tir sur les populations ou les industries
  d’un monde (NBL-D152) et l’arrivée d’une flotte en guerre sur un monde industriel d’autrui.
- **Pourquoi** : depuis P1 et P2 (NBL-D55, NBL-D103), la base relève le blocage IV.7 après chaque phase et relève
  une mine assiégée comme un monde ordinaire ; depuis P4 et P5 (NBL-D89, NBL-D106), la main-d’œuvre d’une mine suit
  D13. Le contrôle incrémental (sous l’hypothèse où la base lève déjà sans le lot, pas de refus) est inchangé.
- **Lien** : `GuardTests.test_taking_a_neutral_industrial_world`,
  `GuardTests.test_war_fleet_entering_an_enemy_industrial_world`.

## NBL-D196 — Lot G : main-d’œuvre minière resserrée aux mines robotisées (acceptée le 17 décembre 2026)

- **Périmètre** : `main_d_oeuvre_miniere_hors_tranche` de la garde du Robotron.
- **Règle** : le contrôle ne vaut plus que pour une mine propre robotisée, ou qu’un ordre de robots du lot touche
  (construction, transformation, émigration de robots vers elle). Une mine humaine propre, une mine neutre
  industrielle ou la mine d’un autre joueur recevant des émigrants humains ne sont plus refusées.
- **Pourquoi** : la base applique D13 à toute mine humaine (NBL-D89, NBL-D106). Une mine robotisée garde l’invariant
  de NBL-D76, que la base vérifie (`mine_robotisee_main_d_oeuvre_hors_tranche`) : la mesure trouve des levées réelles
  quand on contourne ce sous-cas ; il reste refusé.
- **Lien** : `MineWorkforceTests`, `GuardTests.test_own_mine_workforce`.

## NBL-D197 — Lot G : correction sur place, mesures et limites (acceptée le 17 décembre 2026)

- **Politique de version (NBL-D55, comme P6)** : seul le dépôt change, sur place. Aucun fichier de la résolution
  n’est touché ; aucun tour résolu, aucun format publié, aucun rejeu ne change. Un lot désormais accepté était
  refusé : il n’existe dans aucune partie jouée.
- **Outil de mesure** : `tests/gardes_mesure.py`. Pour chaque lot tiré en milieu de partie (générateurs de
  `robotron_mi_partie.py` et des fuzz du Missionnaire), le dépôt réel est rejoué jusqu’à ne garder que des refus de
  garde ; chaque code est alors contourné seul, et le sous-lot est résolu seul puis 3 tours sans ordre : « refus
  excessif » s’il passe, « levée » sinon (information cachée séparée).
- **Mesures** : sur `main` (`26f50a1`), graine 11 (60 parties par profil du Robotron, 240 galaxies par profil du Missionnaire),
  les sept codes supprimés refusaient 4 329 lots (comptés par code), dont 4 313 excessifs, sans aucune levée réelle une
  fois contournés (5 levées dues à un monde non observé, par d’autres ordres du lot ; 11 lots non isolables) ; sur la
  branche, aucun n’est plus rendu. Restent, resserrés, `budget_sous_blocage_hors_tranche` (43 lots avant, 30 après,
  dont 26 encore excessifs) et `main_d_oeuvre_miniere_hors_tranche` (153 avant, 139 après, 20 levées réelles quand on
  le contourne : mines robotisées). Lots acceptés : 13 380 sur `main`, 14 264 sur la
  branche, 0 levée réelle dans les deux cas. Simulation massive : 3 300 parties de mi-partie (`robotron_mi_partie.py`,
  graines 21 et 22, onze profils), 55 227 lots acceptés, 0 levée seule ; 2 760 galaxies de `gardes_mesure.py` (graine
  12), 28 551 lots acceptés, 0 levée réelle ; fuzz différentiel contre `main` (4 400 galaxies de `parite_fuzz.py`,
  dont 800 à Pirate) : traces identiques. Le fuzz court de NBL-D70 (`UnbiasedFuzzTests`, `FuzzTests` de R4) a trouvé
  deux levées pendant le lot, d’où le resserrement de NBL-D193.
- **Limites** : voir la section « G — gardes relâchées » de `docs/parite-depot-resolution.md`.

## NBL-D198 — Lot H : attaque de robots d’une flotte vidée par les tirs, sans effet (acceptée le 17 décembre 2026)

- **Périmètre** : résolution du poids 14 (`coloniser._resolve_robot_attacks`), tous les profils dotés de l’attaque de
  robots (`robotron_attack_supported` : `robotron-attaque/1` et ses successeurs, jusqu’à `robotron-tirs/1`, ainsi
  que `cargaison-populations/1` à `/3`).
- **Règle** : une attaque de robots (« F_f T x R ») dont la flotte n’a plus aucun vaisseau après les tirs du même
  poids, et qui ne lance donc aucun robot (les VC perdus sont pris d’abord sur ceux qui devaient se transformer,
  NBL-D85), est sans effet : une seule issue, non appliquée, au poids 14 et au nom du joueur de l’ordre, motif
  `flotte_vide` ; aucun évènement `attaque_robots`, aucun conflit sur le monde, aucun point. Elle remplace la levée
  `attaque_robots_flotte_videe_hors_tranche` de la résolution. L’attaque reste une agression notée avant les dégâts
  (§ VII.1.3 p. 39, § VIII.1 p. 47) : les tirs conditionnels qu’elle déclenche ne changent pas.
- **Classe** : information cachée entre joueurs (NBL-D70) devenue résolue ; la combinaison n’était atteignable que
  depuis le lot G (NBL-D191), qui accepte le tir qui vide sa cible.
- **Exemple** : J (Robotron), FJ à 4 VC sur E0, « FJ T 2 R » ; E, FE à 20 VC, « FE * FJ ». Chaque lot est accepté et se
  résout seul ; ensemble, FJ perd ses 4 VC, l’attaque porte `flotte_vide` et E0 n’est pas attaqué (mêmes mondes que le
  tir seul). Un tir partiel ne change rien : 1 VC perdu sur 4, « FJ T 4 R » lance encore 2 robots.
- **Sources R02** : § VI.5.1 pp. 31–32 (« il est donc possible que le nombre de robots largués sur le monde soit
  inférieur à celui indiqué ») ; § VIII.1 p. 47 (actes de combat notés avec leurs dégâts potentiels, puis
  « Résolution des déplacements (Reste-t-il des vaisseaux à la flotte ?) », puis « Résolution des conflits issus des
  attaques de robots »). Motif sur le modèle de NBL-D164 (`flotte_vide`) et NBL-D167.
- **Limite (inchangée, comportement de main)** : une attaque dont les VC à transformer sont tous détruits par les
  tirs du poids 14 mais dont la flotte garde des vaisseaux (VC non transformés ou VT) ne relève pas de la règle :
  l’issue reste publiée appliquée, sans motif, avec un évènement `attaque_robots` de montant 0 (aucun robot lancé,
  aucun conflit sur le monde). Exemple : FJ à 2 VC et 4 VT, « FJ T 4 R » ; FE à 3 VC tire
  sur FJ et détruit ses 2 VC : 0 robot, issue appliquée.
- **Hors règle (inchangé)** : une flotte vidée de ses VT par le feu après avoir transformé tous ses VC lance ses
  robots et lève toujours `attaque_robots_flotte_videe_hors_tranche` (non mesuré dans le lot) ; la sœur de
  `_check_orders` (attaque qui vide sa propre flotte) reste refusée au dépôt et levée à la résolution.
- **Lien** : `tests/test_tours_combines.py` (`EmptiedAttackTests`), `tests/tours_combines_mesure.py`.

## NBL-D199 — Lot H : tir sur les protections et tir sur le monde au même tour, protections d’abord (acceptée le 17 décembre 2026)

- **Périmètre** : résolution du poids 14 des profils dotés du tir sur un monde (`world_fire_supported` :
  `robotron-tirs/1`, `missionnaire-tirs/1`).
- **Règle** : quand un monde subit au même tour un tir sur ses protections (« F_f * M ») et un tir sur ses populations
  ou ses industries (« F_f * P », « F_f * I »), les tirs sur les protections sont appliqués d’abord (NBL-D163,
  NBL-D168 s’il y en a plusieurs) ; le tir sur le monde est calculé ensuite, comme NBL-D146 et NBL-D147, sur les VP
  ou VI restants : ses pertes prennent d’abord les VP (resp. VI) qui restent, puis les populations (resp. les
  industries). Chaque tireur garde ses destructions (points de NBL-D69 et NBL-D150). Remplace la levée
  `tir_monde_et_protections_hors_tranche` de la résolution (NBL-D151). Le dépôt refuse toujours les deux tirs dans
  un même lot (`knowledge.validate`) : aucune acceptation ne change.
- **Classe** : information cachée entre joueurs (NBL-D70, NBL-D151) devenue résolue ; NBL-D195 la rendait aussi
  atteignable sur un monde industriel.
- **Exemple** : J0 (J, 5 habitants, 3 VP). P, 4 VC, tire sur les protections : 2 VP. E, 3 VC, tire sur les populations :
  2 pertes, le dernier VP puis 1 habitant. Seul, le tir de E aurait détruit 2 VP et aucun habitant. Avec 1 VP, P le
  détruit et les 2 pertes de E tuent 2 habitants.
- **Sources R02** : § VIII.1 p. 47 (« On applique les dégâts : phase 1 : on détruit les vaisseaux de protection ;
  phase 2 : on fait le reste des dégâts ») ; § VII.1.1 p. 36 (« Les VP seront détruits avant les populations »,
  « Les VI seront détruits avant les industries »). Voisines : NBL-D146 (calcul « après les tirs sur protections »),
  NBL-D147, NBL-D166 (même lecture de la phase 1 pour les trajets), NBL-D168.
- **Lecture écartée** : deux tirs lus sur le même état d’avant les tirs, les VP comptés une fois au plus par les deux
  (somme plafonnée, part de chaque tireur au prorata) : elle gaspille la perte du tir sur le monde sur des VP déjà
  détruits, ce que la phase 1 de § VIII.1 exclut, et demande un partage que la règle ne donne pas.
- **Lien** : `tests/test_tours_combines.py` (`WorldAndProtectionFireTests`), `tests/test_robotron_tirs.py`
  (`OutsideSliceTests.test_protection_fire_on_the_same_world`).

## NBL-D200 — Lot H : correction sur place, point de reprise et mesures des tours combinés (acceptée le 17 décembre 2026)

- **Politique de version (NBL-D55, comme P8 et NBL-D169)** : NBL-D198 et NBL-D199 s’appliquent sur place, sans
  nouveau profil. (1) Chaque règle ne joue que dans un tour qui levait `attaque_robots_flotte_videe_hors_tranche` ou
  `tir_monde_et_protections_hors_tranche` : ailleurs, calcul et ordre des évènements sont inchangés. (2) Format publié
  identique : `flotte_vide` est un motif d’issue existant ; les évènements d’un tour nouvellement résolu sont de types
  existants (`tir_protections`, `tir_populations`, `perte_vp_combat`, …). (3) Rejeu et restauration identiques : un
  tour résolu avant H n’a ni attaque `flotte_vide` ni tir sur un monde dont les protections sont visées. Le dépôt
  n’est pas touché ; aucun prédicat de profil nouveau, aucun paramètre nouveau (les doubles de `BlockadeWindow`,
  `plan_piracy` et `_apply_piracy` ne sont pas concernés).
- **Point de reprise** (`_checkpoint._valid_result_world_fire`) : les pertes de VP et de VI publiées au poids 14 par
  les flottes qui tirent sur les protections sont retirées des mondes du cadre d’avant « 14 » avant de refaire le plan
  des tirs sur un monde ; elles sortent du décompte des pertes du plan. Un tour où le tir sur le monde serait publié
  comme lu avant les protections est refusé. L’issue de chaque attaque de robots est recalculée
  (`_checkpoint._valid_result_robot_attacks`, profils `robotron_attack_supported`, sur le modèle de
  `_valid_result_combat_fallback`, NBL-D169) : depuis les VC et VT de la flotte au cadre d’avant « 14 », moins ses
  pertes `perte_vc_combat` / `perte_vt_combat` (et d’embuscade s’il y en a) du poids 14, robots lancés
  = 2 × max(0, x // 2 − VC perdus), comme `_resolve_robot_attacks`. Sans robot et flotte vidée : une seule issue, non
  appliquée, `flotte_vide`, au poids et au joueur de l’ordre, sans `attaque_robots` de la flotte ; sinon une seule
  issue appliquée sans motif et un seul `attaque_robots` du montant recalculé (0 dans la limite de NBL-D198). Un motif
  retiré, posé à tort ou remplacé, une issue supprimée ou un montant faux sont refusés
  (`point_de_reprise_incoherent`). Les contrôles de R5 et R8 (robots lancés bornés par les ordres, ensemble
  robotisé) restent en place. Même limite que NBL-D162 : le recalcul fait confiance aux cadres stockés et aux pertes
  publiées du poids 14.
- **Outil de mesure** : `tests/tours_combines_mesure.py` (scènes d’orbite disputée des profils `robotron-combat/1`,
  `robotron-attaque/1`, `robotron-cargaison/1`, `robotron-tirs/1`, `cargaison-populations/1` à `/3`, paires et
  triplets de lots acceptés de joueurs différents, chacun résolu seul sans levée ; parties de mi-partie des onze
  modes de la garde). Chaque tour où joue une règle de H passe par un cycle réel et le point de reprise.
- **Mesures** : voir `docs/parite-depot-resolution.md`, section « H — tours combinés ».
- **Lien** : `tests/test_tours_combines.py`, [H — tours combinés](parite-depot-resolution.md#h--tours-combinés).

## NBL-D201 — Lot I : attaques de robots de plusieurs joueurs sur un même monde, conflit A4 d’abord (acceptée le 17 décembre 2026)

- **Périmètre** : résolution du poids 14 (`coloniser._resolve_robot_attacks`, `_concurrent_robot_attacks`,
  `robot_attack_clash`), tous les profils dotés de l’attaque de robots (`robotron_attack_supported` :
  `robotron-attaque/1` et ses successeurs jusqu’à `robotron-tirs/1`, `cargaison-populations/1` à `/3`). Le contrôle
  du lot (`_check_orders`) ne lève plus `attaques_robots_concurrentes_hors_tranche` (NBL-D86) ; les autres refus de
  l’attaque (bombe et attaque sur un même monde, NBL-D101, mines, cargaison) sont inchangés. Le dépôt n’est pas
  touché : un lot ne contient que les ordres d’un joueur.
- **Règle** : sur un monde où au moins deux joueurs lancent des robots au même tour (robots lancés après les tirs du
  poids 14, NBL-D85 ; flottes d’un même joueur additionnées, NBL-D86), les forces de robots s’affrontent d’abord entre
  elles, simultanément, selon le conflit multilatéral A4 (`conversion.clash_robots`) : la plus nombreuse garde sa
  force moins la somme des autres ; à égalité en tête ou sans survivant, aucune. Sur un monde robotisé, les robots du
  propriétaire sont une force de plus (ajoutée à ses robots lancés s’il attaque aussi, comme le renfort de § VI.5.1) :
  le vainqueur garde la différence et prend le monde avec ses protections ; sans vainqueur, le monde devient neutre et
  vide (A4), évènement `monde_vide_apres_attaque` au nom de la plus forte des forces lancées. Sur un monde humain ou
  vide, les robots survivants du vainqueur attaquent ensuite les populations exactement comme une attaque seule
  (`_robot_assault` : 1 robot tue 4 populations, 4 populations tuent 1 robot, NBL-D82, points de NBL-D84) ; sans
  survivant, il ne se passe rien. Les pertes du conflit entre robots sont publiées en évènements
  `robots_detruits` (monde, joueur dont les robots sont détruits, adversaire = la plus forte des autres forces, à
  égalité le premier nom, nombre), dans l’ordre des joueurs ; aucun point pour des robots détruits (NBL-D84).
  L’ordre de saisie et l’ordre des identifiants ne changent rien.
- **Classe** : information cachée entre joueurs (NBL-D70, NBL-D86) devenue résolue ; première levée combinée des
  scènes après le lot H (43 sur 14 904 tours, graine 7) ; sur un monde perturbé avant le conflit (condition ci-dessous),
  elle reste levée.
- **Exemple** : E0 (Empereur E, 10 habitants). M lance 4 robots depuis FM, J en lance 2 depuis FJ. Conflit A4 : M
  garde 4 − 2 = 2 robots (pertes : 2 robots de J, 2 de M). Ses 2 robots tuent 8 habitants et meurent
  (10 // 4 = 2) : E0 garde 2 habitants. Sur P0 (robotisé de P, 10 robots), M 20 et J 4 : M garde 20 − 14 = 6 et prend
  P0 ; M 12 et J 4 : 24 − 26 < 0, P0 neutre et vide. Sur M0 (robotisé de M, 10 robots), M renforce de 4 et J lance
  8 : M garde 14 − 8 = 6.
- **Sources R02** : § VI.5.1 p. 32 (« celui qui a le plus de robots l’emporte, tout simplement », le vainqueur
  garde la différence ; renfort de ses propres robots ; « Si ce sont les populations qui restent, il ne se passe
  rien ») ; § VI.5.1 p. 31 (échange 1 contre 4) ; § VIII.1 p. 47 (« Résolution des conflits issus des attaques de
  robots », un conflit par monde après tous les actes du poids 14). A4 de la référence (`reference-jeu-2002.md`) :
  forces de robots concurrentes, soustraction des forces ennemies, égalité sans capture et monde neutre et vide —
  choix du projet déjà appliqué par T07. Voisines : NBL-D86 (additions d’un même joueur), NBL-D85, NBL-D138 (robots
  déchargés « traités comme une attaque de robots »).
- **Lectures écartées** : (a) attaques traitées l’une après l’autre dans un ordre fixe (identifiants ou joueurs) :
  le résultat dépendrait de l’ordre, et le second attaquant, même plus faible, pourrait prendre un monde robotisé
  par le premier ; (b) chaque force contre les populations, au prorata des robots lancés (NBL-D60), puis conflit des
  survivants : R02 dit que les robots s’affrontent au plus grand nombre, et le prorata des populations entre
  attaquants n’a pas d’appui ; (c) conflit à trois voies où les populations comptent comme une force A4 : les
  populations ne suivent pas la « froide logique binaire » des robots (§ VI.5.1). Recommandation retenue : la plus
  simple et la plus neutre (traitement simultané, A4 déjà en place, puis la règle d’une attaque seule).
- **Condition (revue du lot I)** : la règle ne joue que si le monde visé n'a subi, avant le conflit, aucun changement
  de robots ou de possession (`coloniser.robot_clash_disturbed`, sur les évènements publiés avant le premier
  `attaque_robots` du poids 14) : aucun évènement d'un poids précédent dont il est le sujet ou la cible et dont le
  type contient « robot », commence par `capture` ou `monde_vide_apres`, ou vaut `populations_tuees` (robotisation,
  déchargement ou émigration de robots, capture de robots, NBL-D138) ; et aucun tir sur ses populations au poids 14
  (`tir_populations`, `robots_detruits_par_tir`, `populations_tuees_par_tir`, `monde_vide_apres_tir`, ni
  `robots_detruits_par_bombe`). Sinon la résolution lève encore `attaques_robots_concurrentes_hors_tranche`, comme
  avant I : la force du propriétaire et la robotisation du monde au moment du conflit ne seraient pas recalculables
  exactement à la reprise.
- **Politique de version (NBL-D55)** : correction sur place, sans nouveau profil ni paramètre. La règle ne joue que
  sur un monde où deux joueurs lancent des robots, tour qui levait avant I ; ailleurs, calcul et ordre des évènements
  sont inchangés (un seul joueur : même appel de `_robot_assault`). Types d’évènements existants
  (`robots_detruits`, `capture_robots`, `monde_vide_apres_attaque`, `populations_tuees`) : format publié identique.
- **Lien** : `tests/test_attaques_concurrentes.py` (dont `DisturbedWorldTests`), `tests/test_robotron_attaque.py`
  (`test_rule_refusals`).

## NBL-D202 — Lot I : point de reprise, durcissement de `flotte_vide` et mesures (acceptée le 17 décembre 2026)

- **Point de reprise** (`_checkpoint._valid_concurrent_robot_attacks`, appelé par `_valid_result_robot_attacks`) :
  les robots lancés de chaque ordre `ROBOT_ATTACK` sont déjà recalculés (NBL-D200) ; ils sont additionnés par monde
  et par joueur. Pour chaque monde où au moins deux joueurs lancent des robots (au moins un robot) :
  `robot_clash_disturbed` est recalculé sur les évènements publiés avant le premier `attaque_robots` du poids 14 et
  doit être faux (sinon le tour aurait levé) ; le monde est alors robotisé si et seulement s'il l'est dans
  l'instantané (`Snapshot.robots`), avec le propriétaire et la population du cadre qui précède « 14 ». Le point de
  reprise rejoue `_concurrent_robot_attacks` sur ce monde : ses évènements — pertes `robots_detruits` du conflit
  (`robot_attack_clash`), puis `capture_robots` du vainqueur ou `monde_vide_apres_attaque` (monde robotisé), ou
  l'assaut des survivants contre les populations (`populations_tuees`, `robots_detruits`, `capture_robots`,
  `monde_vide_apres_attaque` de `_robot_assault`, monde humain ou vide) — doivent figurer, dans l'ordre, en un seul
  bloc contigu d'évènements publiés ; le propriétaire et la population du monde au cadre « 14 » doivent être ceux du
  rejeu (vainqueur et survivants), et le monde doit figurer dans `robots` du résultat si et seulement s'il est
  robotisé après le rejeu. Une perte gonflée ou retirée, un vainqueur changé, une prise retirée ou réattribuée, des
  survivants modifiés, un monde retiré de `robots`, un `monde_vide_apres_attaque` ou des `populations_tuees` retirés
  sont refusés (`point_de_reprise_incoherent`). Non recalculé ici : les points du Robotron (contrôlés avec le score)
  et, pour l'attaque d'un seul joueur, la prise et les survivants (contrôles de R5 et R8 : robots bornés, ensemble
  robotisé ; lacune antérieure, hors de ce lot).
- **Durcissement (revue de contrôle du lot H)** : l’issue d’une attaque de robots porte `flotte_vide` si et
  seulement si la flotte est vide (ou absente) au cadre « 14 ». Une contrefaçon qui pose `flotte_vide`, retire
  `attaque_robots` et gonfle `perte_vc_combat` alors que le cadre « 14 » montre encore des VC est refusée. Aucun tour
  résolu légitime n’est touché : une flotte non vidée n’a jamais `flotte_vide`, une flotte vidée ne lance aucun
  robot (sinon le moteur lève `attaque_robots_flotte_videe_hors_tranche`).
- **Limites** : un monde visé par des attaques concurrentes et touché avant le conflit (robots changés aux poids
  précédents — robotisation, déchargement, émigration, capture — ou tir sur ses populations au poids 14) reste hors
  tranche (`attaques_robots_concurrentes_hors_tranche`, condition de NBL-D201) ; la condition est large : un
  évènement de robots sans effet sur la force (par exemple un ordre `construire_robots` du monde) suffit. Classes
  non traitées : `emigrations_robots_concurrentes_hors_tranche` et `emigration_robots_et_populations_hors_tranche`
  (NBL-D93, 3 à 7 cas : plusieurs chemins du poids 5, robots émigrés et déchargés, connaissance du dépôt), et
  `interaction_en_trajet_hors_tranche` (trajets croisés).
- **Mesures** (après la condition des mondes perturbés) : graine 7, 1 500 scènes,
  `attaques_robots_concurrentes_hors_tranche` 24 → 2 (les 2 restants, `tirs:7:32:E+J+M` et `tirs:7:32:J+M`, ont un
  tir sur les populations du monde visé), 22 tours nouvellement résolus, 7 522 identiques, 0 écart interdit
  (`--comparer` contre `main`) ; graine 11, 800 scènes (revue de contrôle) : 18 → 0, 4 094 identiques, 0 écart
  interdit ; reprises `--reprise-tous` : 1 961 (graine 7, 400 scènes) et 1 612 (graine 11, 300 scènes) exactes,
  aucun refus ; `parite_fuzz.py` (avec et sans `--pirates`) identique octet pour octet ; `parties 21 10`
  identique. Avant la condition, la mesure à 7 × 3 000 scènes donnait 43 → 0. Détail : `docs/parite-depot-resolution.md`, section « I — concurrences ».
- **Lien** : `tests/test_attaques_concurrentes.py` (`ConcurrentAttackCheckpointTests`,
  `ConcurrentAttackOutcomeForgeryTests`, `DisturbedWorldTests`, `EmptiedFleetFrameTests`),
  [I — concurrences](parite-depot-resolution.md#i--concurrences).

## NBL-D203 — Lot J : robots de plusieurs joueurs arrivés sur un même monde neutre au poids 5, conflit A4 d’abord (acceptée le 17 décembre 2026)

- **Périmètre** : résolution du poids 5 (`coloniser._resolve_robot_emigrations`, `robot_emigration_clash`,
  `_unload_robots`) et contrôle du lot (`_check_orders`), profils dotés de l’émigration de robots
  (`robotron-emigration/1` et successeurs, dont `robotron-cargaison/1` pour les robots déchargés de R8). Un lot ne
  contient que les ordres d’un joueur : le dépôt (`knowledge`, garde NBL-D70) n’est pas touché et refuse toujours, dans
  un même lot, robots et populations vers un même monde.
- **Règle** : sur un monde **neutre** (sans propriétaire ni robots au poids 5, avant les arrivées — le seul monde que
  deux joueurs puissent viser, puisque l’émigration de robots vers le monde d’autrui est hors tranche, NBL-D93), les
  robots arrivés de chaque joueur (émigrés « E x R » et déchargés « D x R », additionnés par joueur, NBL-D138)
  s’affrontent d’abord, simultanément, selon le conflit A4 déjà appliqué aux attaques concurrentes
  (`robot_attack_clash`, NBL-D201) : la plus nombreuse garde sa force moins la somme des autres ; à égalité en tête ou
  sans survivant, aucune, et il ne se passe rien d’autre. Les survivants du vainqueur sont ensuite traités exactement
  comme une émigration seule de ce joueur (NBL-D92 : 1 robot tue 4 populations, 4 populations tuent 1 robot ; s’il
  reste des robots, prise avec les protections, `capture_robots`). Pertes du conflit : évènements `robots_detruits` du
  poids 5 (monde, joueur, adversaire = la plus forte des autres forces, nombre), dans l’ordre des joueurs ; aucun point
  pour des robots détruits (NBL-D84). L’ordre de saisie ne change rien.
- **Classe** : information cachée entre joueurs (NBL-D70, NBL-D93, NBL-D140) devenue résolue :
  `emigrations_robots_concurrentes_hors_tranche` sur un monde neutre. Sur un monde possédé ou robotisé (par exemple le
  propriétaire qui renforce son monde robotisé et un déchargeur déclaré qui y décharge), la levée demeure.
- **Exemple** : N neutre et vide. M émigre 3 robots de M0, J décharge 1 robot de FJ : M garde 3 − 1 = 2 robots
  (pertes : 1 robot de J, 1 de M) et prend N avec 2 robots. M 2 et J 2 : égalité, N reste neutre et vide.
- **Sources R02** : § IV.2 p. 14 (« l’émigration de robots est traitée comme une attaque de robots sur le monde où ils
  arrivent ») ; § VII.4 p. 44 (même règle ; capture si tous les habitants sont tués et qu’un robot survit) ; § VIII.1
  p. 46 (« Pour chaque monde on regarde le nombre de populations/robots qui ont été émigrés et qui les a émigrés.
  L’éventuel nouveau propriétaire du monde est déterminé » ; robots déchargés « comptés comme des populations
  émigrées ») ; § VI.5.1 p. 32 (« celui qui a le plus de robots l’emporte », le vainqueur garde la différence). A4 de
  la référence 2002. Voisines : NBL-D29 et NBL-D60 (émigrations humaines concurrentes : le plus fort émigrant prend le
  monde, égalité neutre), NBL-D93, NBL-D125 et NBL-D138 (déchargements comptés comme des émigrations), NBL-D201
  (même conflit au poids 14).
- **Lectures écartées** : (a) arrivées traitées l’une après l’autre (ordre des joueurs ou des ordres) : le résultat
  dépendrait de l’ordre et le second arrivant attaquerait un monde déjà robotisé par le premier, cas hors tranche
  (NBL-D93) ; (b) chaque force contre les populations au prorata, puis conflit des survivants : sans appui, et
  écarté par NBL-D201 pour la même raison. La règle retenue est celle du poids 14, la plus simple et la plus neutre.
- **Politique de version (NBL-D55)** : correction sur place, sans nouveau profil. La règle ne joue que sur un monde où
  arrivent les robots de plusieurs joueurs, tour qui levait avant J ; ailleurs, le chemin d’un seul expéditeur est
  inchangé (mêmes évènements, même ordre). Paramètres nouveaux facultatifs (`forces`, `meetings`). Types
  d’évènements existants : format publié identique.
- **Point de reprise** : NBL-D205.
- **Lien** : `tests/test_emigrations_concurrentes.py` (`ConcurrentRobotArrivalTests`),
  `tests/test_robotron_cargaison.py` (`test_robots_of_two_players_on_one_world_stay_outside`).

## NBL-D204 — Lot J : robots et populations arrivés sur un même monde neutre, populations d’abord (acceptée le 17 décembre 2026)

- **Périmètre** : comme NBL-D203 (`coloniser._robot_meetings`, `_resolve_robot_emigrations`, `_check_orders`).
- **Règle** : sur un monde **neutre** (avant les arrivées) où arrivent au poids 5 des robots (d’un ou de plusieurs
  joueurs) et des populations humaines (émigrées « E x N/P » ou déchargées « D x N »), aucun joueur n’envoyant à la
  fois robots et populations et aucun converti n’arrivant : les populations arrivent d’abord et la capture par
  émigration de § IV.2 s’applique (le plus fort émigrant, seul en tête, prend le monde ; à égalité il reste neutre,
  NBL-D29) ; puis les robots (après le conflit A4 de NBL-D203 s’ils viennent de plusieurs joueurs) attaquent **toute**
  la population du monde comme une attaque de robots (`_robot_assault` : 1 robot tue 4 populations, 4 populations
  tuent 1 robot ; s’il reste des robots, le vainqueur prend le monde avec ses protections, `capture_robots` ; s’il ne
  reste ni robot ni population, `monde_vide_apres_emigration_de_robots` ; sinon « il ne se passe rien », le monde
  reste au plus fort émigrant). Points : 2 par population tuée au Robotron (NBL-D84) ; si le vainqueur a déchargé des
  robots sur ce monde, −1 par population tuée à l’Empereur et à l’Antiquaire (NBL-D142).
- **Classe** : `emigration_robots_et_populations_hors_tranche` (et `emigrations_robots_concurrentes_hors_tranche` du
  contrôle du lot quand l’émigrant humain est un autre joueur) devenue résolue sur un monde neutre. Restent levés : un
  même joueur qui envoie robots et populations (refusé au dépôt), des convertis arrivés, un monde possédé ou robotisé.
- **Exemple** : N neutre et vide ; P décharge 4 non-convertis et prend N (`capture_emigration`) ; M émigre 3 robots :
  ils tuent les 4 habitants, 4 // 4 = 1 robot meurt, M prend N avec 2 robots. Avec 1 robot contre 4 habitants, tous
  meurent : N redevient neutre et vide. N peuplé de 8 neutres, E y émigre 1 habitant (E prend N, 9 habitants), M y
  émigre 2 robots : 8 tués, 2 robots détruits, E garde N avec 1 habitant.
- **Sources R02** : § VII.4 p. 44 (« Le monde ne peut être capturé que si les robots émigrés détruisent **toute la
  population** et qu’au moins un robot survit ») ; § IV.2 p. 14 (les populations « vont augmenter la population du
  monde où elles arrivent » ; capture d’un monde neutre par le plus fort émigrant) ; § VIII.1 p. 46 (un seul bilan
  par monde des populations et robots émigrés) ; § VI.5.1 p. 32 (« Si ce sont les populations qui restent, il ne se
  passe rien »).
- **Lectures écartées** : (a) robots d’abord, puis populations : les populations arriveraient sur un monde robotisé
  d’autrui (cas hors tranche, NBL-D93) ou sur un monde vidé ; R02 parle de « toute la population » face aux robots ;
  (b) affrontement simultané où les populations arrivées comptent comme une force A4 : écarté par NBL-D201 (les
  populations ne suivent pas la « froide logique binaire » des robots) ; (c) répartir les pertes humaines entre
  émigrants au prorata : sans appui, inutile puisque la population est unique une fois arrivée.
- **Politique de version (NBL-D55)** : correction sur place ; ne joue que sur un monde où le tour levait. Un seul
  joueur sans populations arrivées : chemin inchangé.
- **Point de reprise** : NBL-D205.
- **Lien** : `tests/test_emigrations_concurrentes.py` (`RobotsAndPopulationsTests`), `tests/test_cargaison_capture.py`
  (`test_mines_and_robots_stay_outside`), `tests/test_robotron_emigration.py` (`test_concurrent_arrivals`).

## NBL-D205 — Lot J : point de reprise du poids 5 et de l’attaque de robots seule, mesures (acceptée le 17 décembre 2026)

- **Point de reprise, poids 5** (`_checkpoint._valid_robot_emigration_clashes`, appelé par
  `_valid_robot_rights_and_kills`) : les robots arrivés (`emigration_robots`, `dechargement_robots`) sont
  additionnés par monde et par joueur. Pour chaque monde où arrivent les robots d’au moins deux joueurs, ou des robots
  et des populations (`emigration`, `dechargement_populations`) : le monde doit être neutre et sans robots au cadre
  qui précède « 5 » et dans l’instantané, sans convertis arrivés ni joueur qui envoie à la fois robots et populations
  (sinon le tour aurait levé) ; la capture par émigration publiée (`capture_emigration`) doit être celle du plus fort
  émigrant seul en tête (ou absente) ; `_resolve_robot_emigrations` est rejoué sur ce monde depuis le cadre d’avant
  « 5 » et les populations arrivées : ses évènements (pertes du conflit, puis l’arrivée des survivants) forment, dans
  l’ordre, un seul bloc contigu, et le propriétaire et la population du monde au cadre « 5 » sont ceux du rejeu ; les
  populations tuées attendues (et leur part déchargée, NBL-D142) sont celles du vainqueur. Ailleurs (un seul
  expéditeur sans populations), contrôle inchangé (un seul expéditeur par monde, tués recalculés).
- **Attaque de robots seule (lacune relevée par la revue du lot I)** : `_valid_concurrent_robot_attacks` rejoue aussi
  l’attaque d’un seul joueur (`_robot_assault`) sur un monde que `robot_clash_disturbed` ne déclare pas touché :
  bloc contigu des évènements, propriétaire et population au cadre « 14 », appartenance à `robots`. Une prise retirée
  ou réattribuée, des survivants modifiés, un monde retiré de `robots`, un `monde_vide_apres_attaque` ou des
  `populations_tuees` retirés sont refusés (`point_de_reprise_incoherent`). Sur un monde touché avant l’attaque
  (robots changés aux poids précédents, tir sur ses populations), la robotisation au moment de l’attaque n’est pas lue
  de l’instantané : l’attaque seule y reste contrôlée par R5 et R8 seulement (aucune reprise légitime refusée).
- **Contrefaçons refusées** (poids 5) : perte du conflit gonflée ou retirée, prise retirée ou réattribuée,
  survivants modifiés, propriétaire du monde changé, populations tuées retirées, capture par émigration réattribuée.
- **Mesures** : mesurées après les dernières modifications du code, processus séparés contre `main` (`3db230a`). Graine 8,
  7 × 4 000 scènes (20 012 tours combinés) : `emigrations_robots_concurrentes_hors_tranche` 4 → 0,
  `emigration_robots_et_populations_hors_tranche` 3 → 0 ; 7 tours nouvellement résolus, 20 005 identiques, 0 écart
  interdit (`--comparer`). Graine 13, 7 × 3 000 scènes (15 051 tours) : 6 → 0 et 1 → 0, 7 nouvellement résolus,
  15 044 identiques, 0 écart interdit (reste 1 `attaques_robots_concurrentes_hors_tranche`, inchangé). Reprises
  `--reprise-tous`, aucun `REPRISE_*` : 1 961 (graine 7, 400 scènes), 2 029 (graine 8, 400), 2 090 (graine 11, 400),
  2 972 (graine 8, 4 000 scènes `cargaison`, dont les 7 tours nouvellement résolus) ; graine 13, 3 000 scènes
  `cargaison` : 20 reprises exactes des tours où joue une règle de H, I ou J. `parite_fuzz.py 300 --traces`, avec et
  sans `--pirates` : fichiers identiques octet pour octet ; `parties 21 10` : compteurs identiques. Suite complète :
  1 743 tests verts.
- **Lien** : `tests/test_emigrations_concurrentes.py` (`CheckpointTests`, `SingleAttackForgeryTests`),
  `tests/tours_combines_mesure.py` (`CODES_J`), [J — émigrations concurrentes](parite-depot-resolution.md#j--émigrations-concurrentes).

## NBL-D206 — Lot K : trajet par un monde où arrive, ou que traverse aussi, la flotte d’un autre joueur (acceptée le 18 décembre 2026)

- **Périmètre** : résolution du poids 14 (`_route_turn.transit_outside_slice`, paramètre facultatif `crossings`,
  appelé par `coloniser.resolve_turn`) dans les profils de la garde NBL-D70 (`robotron_combat_supported` :
  `robotron-combat/1` et successeurs, `cargaison-populations/1` à `/3`), sans embuscade. Le dépôt (`knowledge`,
  NBL-D156 ; `_combat_guard`, NBL-D70) n’est pas touché.
- **Règle** : sur un monde traversé par un trajet (« F_f MM m n … o », ni le départ ni l’arrivée), le mouvement d’une
  flotte d’un autre joueur — arrivée d’un saut (« F_f M_m »), d’un trajet ou d’une sortie de trou noir, ou traversée
  par un autre trajet — n’est pas une interaction : chaque trajet se résout comme s’il était seul (sauts
  `saut_trajet` publiés, flotte sur le dernier monde), et le rapport du joueur qui traverse décrit le monde traversé
  dans son état de fin de tour, comme tout monde traversé (`report_mentions`). Restent des interactions, et lèvent
  toujours : une flotte d’un autre camp présente sur le monde traversé avant les déplacements (même en paix, même si
  elle part), des VI ou VP d’un autre camp sur ce monde après les tirs.
- **Classe** : `interaction_en_trajet_hors_tranche` des tours combinés (information cachée entre joueurs, NBL-D70).
  Classement de `parties 21 60` (82 levées, `main`) par cause au monde traversé : arrivée d’un saut d’un autre joueur
  42, arrivée d’un trajet 14, traversée par un autre trajet 4, arrivées des deux sortes 1 — soit **61 (74 %)**,
  résolues par cette règle ; protections d’un autre joueur apparues au même tour sur le monde traversé (VI ou VP
  construits par son propriétaire, absents de l’instantané) 20, et 1 cas qui les cumule avec des arrivées — **21**,
  non traités. Sur quatre graines (21 à 24, 15 parties par mode, `main`) : 66 arrivées sur 84 (79 %), 18 protections.
  Aucune flotte tierce en mouvement (qui part du monde traversé) ni protection restante après un tir n’a été mesurée.
- **Exemple** : M0 à J, J0 – M0 – N, E0 – M0. FJ (3 VC de J) suit J0 → M0 → N ; FE (2 VC d’E) saute d’E0 à M0. Chaque
  lot est accepté et se résout seul ; ensemble, le tour levait. Désormais FJ arrive à N (sauts M0, N), FE à M0, et le
  résultat de FJ est celui de son lot seul ; l’ordre de saisie ne change rien. Si FE suit E0 → M0 → J0, même chose.
  Avec une flotte de M sur M0 au départ, ou 1 VI de M sur M0, le tour lève toujours.
- **Sources R02** : § VII.1.5 p. 40 (« Il y a embuscade lorsqu’un joueur traverse un monde où se trouvent des
  vaisseaux en guerre appartenant à un autre joueur et n’ayant pas eu d’ordre exclusif au même tour » ; les vaisseaux
  « ne doivent pas s’être déplacés s’ils sont sur une flotte. En bref ils ne doivent avoir rien fait ») ; § VIII
  p. 45 (poids 14 : tirs, attaques, bombes et « mouvements » simultanés et exclusifs ; le compte rendu décrit « tous
  les mondes et flottes que vous possédez ou que vous avez croisé ce tour-ci ») ; § VIII.1 p. 47 (« Résolution des
  déplacements (Reste-t-il des vaisseaux à la flotte ? Embuscades) », après les dégâts). Une flotte qui arrive, part ou
  traverse a reçu un ordre exclusif : elle ne fait pas d’embuscade, et R02 ne lui prête aucun autre effet sur une
  flotte qui passe. Voisines : NBL-D156 (refus au dépôt des trajets par un monde occupé ou protégé connu), NBL-D165
  (fuite : seul le monde de départ), NBL-D166 (le trajet lit l’état d’après les tirs), NBL-D167 (flotte vidée par
  l’embuscade immobilisée), NBL-D173 (alliés : « flottes tierces en mouvement » inchangées).
- **Lectures écartées** : (a) la flotte qui arrive sur le monde traversé y fait une embuscade, ou le traversant la
  « croise » et lui fait subir un combat : contraire à § VII.1.5 (ordre exclusif) ; (b) chronologie des sauts (la
  flotte qui arrive la première au monde voit l’autre) : R02 traite les mouvements du poids 14 simultanément, sans
  rang ; (c) publier au joueur qui arrive la flotte qui traverse son monde (« {F_73 … du M_54 vers M_247} » de
  l’exemple p. 40) : ce serait un format publié nouveau ; le moteur ne publie déjà pas les flottes de passage, comme
  pour une flotte en paix des profils à embuscade (limite). Pour la sous-classe des protections construites au même
  tour, l’embuscade des VI et VP (§ VII.1.5) n’existe dans aucun profil sans embuscade : la levée demeure.
- **Politique de version (NBL-D55)** : correction sur place, sans nouveau profil. La règle ne joue que là où le tour
  levait (un monde traversé n’avait alors, outre l’auteur, que des mouvements d’autres joueurs) ; un tour résolu avant
  K ne passe par aucun monde visé par le mouvement d’un autre joueur, et rien n’y change. `crossings` est facultatif
  (faux par défaut : comportement de `main`), hors des profils de la garde rien ne change (`trajet-ordinaire/1`,
  profils à embuscade, Missionnaire : limite). Évènements existants : format publié identique.
- **Point de reprise** : NBL-D207.
- **Lien** : `tests/test_trajets_croises.py` (`CrossedRouteTests`).

## NBL-D207 — Lot K : point de reprise des trajets croisés, dépôt et mesures (acceptée le 18 décembre 2026)

- **Point de reprise** (`_checkpoint._valid_crossed_routes`, profils `robotron_combat_supported`) : pour chaque
  trajet du lot gelé dont un monde traversé est visé par le mouvement d’un autre joueur (arrivée d’un saut, monde d’un
  autre trajet, sortie publiée d’un trou noir), et pour chacun de ces mouvements (hors sauts vers un trou noir) :
  (1) si la flotte du trajet garde des vaisseaux, aucun monde traversé n’a de flotte d’un autre joueur au cadre qui
  précède « 14 » (sinon le tour aurait levé) ; (2) vaisseaux du cadre qui précède « 14 » moins les pertes
  `perte_vc_combat` / `perte_vt_combat` du poids 14 : à zéro, une seule issue non appliquée `flotte_vide`, aucun saut
  ni déplacement, flotte restée sur place ; sinon une seule issue appliquée sans motif, des sauts `saut_trajet`
  exactement égaux aux mondes du trajet, dans l’ordre (un seul `deplacement` vers la cible pour un saut), et la flotte
  sur le dernier monde au cadre « 14 ». Ailleurs rien n’est contrôlé de plus qu’avant K.
- **Contrefaçons refusées** (`point_de_reprise_incoherent`) : saut retiré, saut déplacé vers un autre monde, trajet
  arrêté au monde traversé, arrivée de l’autre joueur déplacée, déplacement de l’autre joueur retiré (flotte restée au
  départ), trajet arrivé ailleurs, flotte tierce ajoutée aux cadres sur le monde traversé (tour qui aurait levé).
  Non recalculé : les protections du monde traversé (cadres et pertes de protections du poids 14 publiés) ; la
  sous-classe des protections levant toujours, une contrefaçon qui les ajouterait n’est contrôlée que par les
  contrôles existants.
- **Dépôt** : inchangé. Le refus `TRANSIT_CODE` de `knowledge` (NBL-D156) et celui de `_combat_guard` (NBL-D70) ne
  portent que sur des flottes publiées présentes sur le monde traversé et des protections publiées, qui lèvent
  toujours : aucun n’est rendu excessif par K. Les lots seuls qui lèvent (`lot_seul_leve`) sont les mêmes que sur
  `main` (mesure ci-dessous), en mode `parties … --traces` (la partie avance comme avant K, référence et candidat
  jouent les mêmes tours ; sans `--traces`, les parties divergent après un tour nouvellement résolu et les compteurs
  ne se comparent pas).
- **Outil** : `tests/tours_combines_mesure.py` : `CODES_K`, `k_rule_played` ; `parties … --traces` (empreinte de
  chaque tour combiné mesuré, la partie avançant comme avant K pour que référence et candidat se comparent tour par
  tour) ; `parties … --reprise` (cycle réel ouvert sur les rapports publiés du tour précédent, puis point de reprise,
  pour chaque tour où joue K).
- **Mesures** : voir [K — trajets croisés](parite-depot-resolution.md#k--trajets-croisés).
- **Lien** : `tests/test_trajets_croises.py` (`CrossedRouteCheckpointTests`), `tests/test_tours_combines.py`
  (`test_compare`).

## NBL-D208 — Lot L : trajets croisés dans les profils lançables (acceptée le 18 décembre 2026)

- **Périmètre** : résolution du poids 14 dans les profils de `crossed_routes_supported` : ceux de K (garde NBL-D70),
  la chaîne lançable sans embuscade (`trajet-ordinaire/1`, `fin-pilote-sans-tresors/1`, `capture-ordinaire/1`,
  `pilote-ordinaire/3`, `mines-conventions/1`, `pilote-ordinaire/4`, et `robotron-destructions/1`, qui reprend
  `trajet-ordinaire/1` ; `transit_outside_slice`, paramètre `crossings` de K) et tous les profils à embuscade (`fleet_ambush_supported` : v6, v7, `pilote-ordinaire/5` à `/7`,
  `mines-population-locale/1`, `neutralisation-mines/1`, `rapport-chargements-mp/1`, piratage, trésors, alliances… ;
  `plan_fleet_ambushes`, paramètre facultatif `crossings`). Le dépôt n’est pas touché.
- **Classement de départ** (`parite_fuzz.py 300`, `main`) : 167 levées `interaction_en_trajet_hors_tranche` « dues
  aux ordres » dans les 12 profils mesurés, 110 dans la variante `--pirates` (4 profils). L’écart avec les 35 du
  classement de K vient de l’outil : K n’instrumentait que `transit_outside_slice`, appelé seulement par les 6 profils
  sans embuscade (4 + 7 + 8 + 8 + 3 + 5 = 35, dont 34 arrivées d’un saut et 1 protection) ; les 132 autres levées
  viennent des 6 profils à embuscade, où le même code est levé par `plan_fleet_ambushes`. Classement de ces 167 par
  cause au monde traversé (outil hors dépôt `/tmp/devL/outils/classer_fuzz.py`, par tour) : arrivées ou traversées
  d’un autre joueur (avec ou sans départ) 85 ; départ seul d’une flotte d’un autre camp qui se trouvait sur le monde
  traversé (profils à embuscade) 65 ; flotte d’un autre camp immobile sur le monde traversé, avec un mouvement 15 ;
  protections 2. Variante `--pirates` (110) : 57, 38, 13 et 2.
- **Règle** : comme NBL-D206, le mouvement d’une flotte d’un autre joueur vers un monde traversé, ou à travers lui,
  n’est pas une interaction : chaque trajet se résout comme s’il était seul (sauts `saut_trajet`, flotte sur le dernier
  monde). Dans les profils à embuscade s’y ajoute le **départ** d’une flotte d’un autre camp qui se trouvait sur le
  monde traversé : elle a reçu un ordre exclusif, ne fait pas d’embuscade (R02 § VII.1.5 p. 40 : les vaisseaux qui
  embusquent « ne doivent pas s’être déplacés s’ils sont sur une flotte ») et R02 ne lui prête aucun autre effet. La
  règle ne joue que là où le tour levait (première levée du monde croisé, dans l’ordre d’examen de la base) ; elle est
  refusée, et le tour lève toujours `interaction_en_trajet_hors_tranche`, si le trajet croisé a, sur un de ses mondes
  traversés, une flotte d’un autre camp qui y reste (même en paix, alliée ou ayant un ordre exclusif), une annulation
  d’embuscade (`Z m`), ou des protections d’un autre camp ; s’il subit une embuscade ; si un des mouvements qui le
  croisent en subit une ; ou si l’examen des autres trajets lève ensuite un autre code (il lève alors
  `interaction_en_trajet_hors_tranche`, comme avant).
- **Spécificités** : **embuscades** — la base continue d’embusquer seule (une flotte immobile en guerre sans ordre
  exclusif) ; une embuscade sur le trajet croisé ou sur un mouvement qui le croise fait lever (recalcul au point de
  reprise non fait) ; un trajet vidé par une embuscade avant le monde croisé reste immobilisé sans examen de la suite
  (NBL-D167), inchangé. **Trous noirs** — la sortie tirée d’un trou noir (`plan_black_hole_passage`, avant l’examen)
  compte comme une arrivée sur le monde de sortie ; le saut par le trou noir lui-même n’est jamais un monde traversé.
  **Alliances** (`alliances/1`, NBL-D173) — une alliance ne rend pas immobile une flotte inoffensive pour L : toute
  flotte d’un autre camp qui reste sur le monde croisé fait lever ; aucune règle d’alliance n’est lue par L.
  **Missionnaire** — chaîne exclue (`missionnaire-possession/1` et successeurs) : la Jihad (`destruction_en_jihad` au
  poids 14), la conversion et les martyrs lisent les flottes présentes ; profils non lançables, aucun tour mesuré ;
  ils lèvent comme avant. Exclus aussi : les Explorateurs (découvertes d’un monde atteint par deux joueurs au même
  tour) et les maillons non lançables sans embuscade (`blocage-industriel/1`, `fuite-directe/1`,
  `flottes-videes/1`, `pilote-ordinaire/2`…).
- **Matrice** (`tests/test_trajets_lancables.py`, `test_matrix`) : changent les 12 profils de `parite_fuzz.py`, les 4
  de `--pirates`, `robotron-destructions/1` et tous les profils à embuscade ; déjà couverts par K et inchangés : `robotron-combat/1` et
  successeurs, `cargaison-populations/1` à `/3` ; inchangés : chaîne du Missionnaire, Explorateurs, maillons non
  lançables sans embuscade.
- **Politique de version (NBL-D55)** : correction sur place, sans nouveau profil ; `crossings` est facultatif (faux par
  défaut : comportement antérieur pour un double ou un appelant qui ne le passe pas). Un tour résolu avant L n’a
  rencontré aucun monde croisé examiné (sinon il levait) : rien n’y change (mesure). Format publié identique (aucun
  évènement ni motif nouveau).
- **Lectures écartées** : (a) la flotte qui part du monde traversé y fait l’embuscade avant de partir, ou « croise »
  le traversant : contraire à § VII.1.5 ; (b) résoudre aussi une flotte d’un autre camp qui reste en paix ou avec un
  ordre exclusif (≈ 40 des levées restantes) : le point de reprise devrait recalculer la posture et l’exclusivité de
  chaque flotte du monde traversé depuis les cadres, que rien ne contrôle aujourd’hui ; laissé en limite.
- **Point de reprise** : NBL-D209.
- **Lien** : `tests/test_trajets_lancables.py`, `tests/test_ambush_turn.py`, `tests/test_route_turn.py`,
  `tests/test_black_hole_traversal.py`.

## NBL-D209 — Lot L : point de reprise des trajets croisés lançables, auteur des tirs, outil et mesures (acceptée le 18 décembre 2026)

- **Point de reprise** (`_checkpoint._valid_crossed_routes`, profils de `crossed_routes_supported`) : la règle de
  NBL-D207 s’applique aux nouveaux profils. Dans les profils à embuscade, s’y ajoutent : un départ (flotte d’un autre
  camp sur un monde traversé au cadre qui précède « 14 », non vidée par les tirs, avec un ordre de mouvement) compte
  comme mouvement croisé ; seuls les mouvements de flottes non vidées par les tirs comptent (comme `eligible`) ; un
  trajet vidé par une embuscade n’est examiné que jusqu’au monde de l’embuscade ; un trajet croisé n’a, sur ses mondes
  traversés, aucune flotte d’un autre camp qui reste (non vidée, sans ordre de mouvement), ni annulation `Z m` du lot
  gelé ; les sauts publiés du trajet et de ses mouvements croisés ne comportent ni `embuscade` ni perte d’embuscade.
- **Durcissement (revue de K)** : pour chaque flotte contrôlée, une perte `perte_vc_combat` / `perte_vt_combat` exige
  au moins un `tir_flotte` publié sur elle, et l’auteur de chaque `tir_flotte` sur elle avait, au lot gelé, un ordre de
  tir (`COMBAT_ACTIONS`) sur elle et aucun ordre de mouvement.
- **Contrefaçons refusées** (`point_de_reprise_incoherent`) : celles de NBL-D207 ; dans un profil à embuscade
  (`rapport-chargements-mp/1`) : saut retiré, embuscade ajoutée au trajet croisé, trajet arrêté au monde traversé,
  flotte d’un autre camp ajoutée sur le monde traversé ; auteur d’une perte de combat ayant un ordre de mouvement, ou
  sans ordre de tir ; perte publiée sans tir.
- **Dépôt** : inchangé. Le refus `TRANSIT_CODE` (NBL-D156) porte sur des protections publiées et, sans embuscade, sur
  des flottes publiées présentes sur le monde traversé : ces cas lèvent toujours avec L (protections ; flotte présente
  avant les déplacements). Aucun n’est rendu excessif ; rien n’est relâché.
- **Outil** : `tests/parite_fuzz.py` : `L_CODES`, `before_l`, `l_rule_played`, `l_cases` ; `--comparer … --seul-l`
  (seul un refus `interaction_en_trajet_hors_tranche` de la référence peut changer) ; `--reprise-l` (cycle réel puis
  point de reprise de chaque tour où joue L, ouverture adaptée aux noms gelés et à l’amorce des trésors).
- **Mesures** : voir [L — trajets des profils lançables](parite-depot-resolution.md#l--trajets-des-profils-lançables).

## NBL-D210 — Lot L : protections construites au même tour sur un monde traversé, lecture de R02 (acceptée le 18 décembre 2026)

- **Question** : dans les profils de la garde NBL-D70, 21 levées sur 82 (`parties 21 60`) viennent de VI ou VP d’un
  autre joueur construits au même tour sur le monde traversé, absents de l’instantané et du rapport.
- **Lecture** : R02 § VIII.1 (p. 46 et 47) ordonne l’évaluation par poids : les constructions de VC, VT, **VI, VP**
  sont au poids 3, les combats et déplacements au poids 14. Les protections construites au même tour sont donc
  présentes quand le trajet traverse le monde. Selon § VII.1.5 p. 40, les protections d’un monde embusquent comme des
  vaisseaux (exemple : « Les VI du monde 463 ont fait une embuscade (**) à la flotte 73 »), sauf annulation (`Z m`,
  « VI, VP, VC et VT reçoivent l’ordre de laisser passer ») ou alliance.
- **Décision** : R02 ne permet pas de trancher simplement. Résoudre le cas demanderait l’embuscade des protections,
  qui n’existe dans aucun profil (même les profils à embuscade lèvent sur des protections publiées d’un autre camp,
  `plan_fleet_ambushes`), et un dépôt qui ne peut pas la prévoir (information cachée). Les traiter comme absentes
  contredirait le poids 3. La levée est maintenue ; limite documentée.

## NBL-D211 — Lot M : flotte en paix ou alliée restée sur un monde d’un trajet croisé (acceptée le 18 décembre 2026)

- **Question** : après L, `parite_fuzz.py 300` levait encore 46 `interaction_en_trajet_hors_tranche` dues aux ordres
  (34 avec `--pirates`). Classement (outil hors dépôt `/tmp/devM/outils/classer_m.py`, et
  `/tmp/devL/outils/classer_restes.py`) : flotte d’un autre camp immobile sur le monde croisé sans être prise en
  embuscade 23 (17 en `--pirates`), trajet croisé pris en embuscade par une flotte immobile 20 (15), mouvement croisant
  pris en embuscade 1 (0), protections 2 (2).
- **Lecture de R02** (vérifiée dans `Regles_Nebula.pdf`) : § VII.1.5 pp. 39-40 : « Il y a embuscade lorsqu’un joueur
  traverse un monde où se trouvent des vaisseaux en guerre appartenant à un autre joueur et n’ayant pas eu d’ordre
  exclusif au même tour » ; la règle ne prête aucun autre effet à la traversée. § VII.3.4 p. 43 : « Une flotte en paix
  ne fait pas d’embuscade. » § VII.3.1 p. 42 : « Vos vaisseaux ne lui feront plus d’embuscade. Il pourra donc se
  déplacer librement chez vous. » § VIII p. 45 : déplacements simultanés au poids 14. Un trajet traverse donc sans
  interaction une flotte en paix ou d’un joueur qui a déclaré le traversant allié.
- **Règle** (`_ambush_turn.plan_fleet_ambushes`, contrôle final des trajets croisés de L, prédicat `_tolerated`) :
  dans les profils à embuscade de `crossed_routes_supported`, une flotte d’un autre camp qui reste sur un monde
  traversé d’un trajet croisé ne fait plus lever si elle est en paix (posture de l’état au poids 14) ou si son
  propriétaire a déclaré allié le joueur du trajet (alliances de NBL-D173). Le trajet se résout comme seul.
- **Périmètre** : profils à embuscade seulement ; les profils sans embuscade (`transit_outside_slice`) ne comptaient
  aucune levée de ce type (leurs restes sont des protections) et ne changent pas. Missionnaire et Explorateurs restent
  exclus (`crossed_routes_supported` inchangé).
- **Point de reprise** (`_checkpoint._valid_crossed_routes`) : la flotte restée n’est admise que si elle est en paix au
  cadre qui précède « 14 », ou si `(propriétaire, joueur du trajet)` figure dans les alliances publiées du résultat
  (contrôlées par `_valid_result_alliances`). Toute autre flotte restée, non vidée, sans ordre de mouvement, fait
  refuser (sauf l’auteure d’une embuscade, NBL-D213).
- **Politique de version (NBL-D55)** : correction sur place ; la règle ne joue que là où le tour levait. Aucun
  paramètre nouveau ; format publié, rejeu et restauration inchangés.
- **Lien** : `tests/test_flottes_presentes.py`, `tests/test_trajets_lancables.py`.

## NBL-D212 — Lot M : flotte en guerre avec un ordre exclusif restée sur le monde croisé (acceptée le 18 décembre 2026)

- **Lecture** : selon § VII.1.5 p. 40, elle ne fait pas d’embuscade (« ils ne doivent pas avoir tiré ou avoir reçu
  d’ordre de tir conditionnel ») ; le trajet devrait la traverser sans interaction.
- **Décision** : levée maintenue. L’exclusivité du moteur porte sur les ordres restés après les refus du poids 1
  (`_check_orders`). Une issue non appliquée qui prouve que l’ordre est resté au lot, comme `condition_non_remplie`
  (tir conditionnel non déclenché), prouve l’exclusivité ; seul le refus au poids 1 reste indiscernable d’un ordre
  absent pour l’embuscade, car il retire l’ordre du lot. Le point de reprise (`_valid_crossed_routes`) reproduit la
  condition du moteur : une auteure d’embuscade dont un ordre exclusif du lot gelé n’a pas l’issue
  `budget_du_poids_1_insuffisant` (`HIDDEN_BUDGET_REFUSAL`, recalculée par `_valid_result_budget`) est refusée
  (revue du lot M, lot N). Restes : 3 sans pirates, 1 en `--pirates`.
- **Lien** : `tests/test_trajets_lancables.py` (`flotte_immobile_en_guerre_ordre_exclusif`),
  `tests/test_flottes_presentes.py` (`test_author_with_exclusive_order_left_in_batch_is_refused`).

## NBL-D213 — Lot M : embuscade ordinaire sur un trajet croisé, point de reprise, outil et mesures (acceptée le 18 décembre 2026)

- **Règle** : dans les profils à embuscade de `crossed_routes_supported`, un trajet croisé peut subir une embuscade
  ordinaire : le calcul existant s’applique tel quel, car les mouvements qui le croisent ne font que passer (NBL-D208)
  et n’entrent ni parmi les tireurs (ils se déplacent) ni dans le calcul (`resolve_ambush_attack` de l’auteure et de
  la victime seules). L’auteure est la seule flotte immobile d’un autre camp, en guerre, sans ordre exclusif, non
  alliée, des mondes traversés ; une flotte vidée est immobilisée au monde de l’embuscade (NBL-D167). Lèvent
  toujours : un mouvement croisant qui subit lui-même une embuscade, une seconde flotte en guerre (embuscade multiple,
  ou flotte avec un ordre exclusif, NBL-D212), une annulation `Z m`, des protections.
- **Point de reprise** (`_valid_crossed_routes`) : pour un trajet croisé publié avec une `embuscade` : une seule
  embuscade, sur un monde traversé ; exactement une flotte d’un autre camp restée en guerre, non alliée, non vidée, sur
  les mondes traversés, au monde de l’embuscade, d’un joueur (pas neutre), sans ordre exclusif appliqué ; trajectoire
  exacte (sauts jusqu’au monde, `embuscade`, pertes `perte_{vc,vt,mp}_embuscade` dans l’ordre du moteur, d’auteur
  cette flotte, montants entiers positifs, puis les sauts restants, ou aucun si la flotte est vidée : issue
  `flotte_vide` non appliquée et flotte sur le monde de l’embuscade) ; aucun mouvement croisant pris en embuscade. Les
  montants de l’embuscade ne sont pas recalculés ici, comme pour toute embuscade (niveau de contrôle existant) ; le
  calcul nouveau de M, l’absence d’interaction avec le croisement, l’est.
- **Contrefaçons refusées** (`point_de_reprise_incoherent`, `tests/test_flottes_presentes.py`) : flotte en paix
  passée en guerre (NBL-D211) ; auteure changée, embuscade retirée ou déplacée, perte négative, perte de MP avant celle
  de VC, auteure passée en paix, seconde flotte en guerre au monde de l’embuscade, trajet arrêté au monde de
  l’embuscade sans être vidé (NBL-D213) ; avec L : flotte en guerre plantée sur le monde traversé sans embuscade.
  Une flotte en paix plantée de même est admise (elle n’interagit pas).
- **Dépôt** : inchangé (NBL-D70 non touché) ; M ne lève rien de nouveau.
- **Outil** : `tests/parite_fuzz.py` : `M_CODES`, `before_m`, `m_rule_played` ; `--comparer … --seul-m` ;
  `--reprise-m` (cycle réel puis point de reprise de chaque tour où joue M, `l_cases(…, played=m_rule_played)`) ;
  `--base=<graine>` change la graine de base (20261213 par défaut) des galaxies, de `--traces`, des compteurs et des
  reprises.
- **Mesures** : voir [M — flottes présentes sur un monde croisé](parite-depot-resolution.md#m--flottes-présentes-sur-un-monde-croisé).

## NBL-D214 — Lot O : mouvement croisant pris lui-même en embuscade (acceptée le 18 décembre 2026)

- **Question** : après M et N, `parite_fuzz.py 300` levait encore 6 `interaction_en_trajet_hors_tranche` dues aux
  ordres (5 avec `--pirates`, 1 dans les profils à embuscade nommés). Classement sur deux bases
  (`--base=20261213` et `--base=7`, plus `--base=99` pour le classement seul ; outil hors dépôt
  `/tmp/devO/outils/classer_o.py`, par appel de `plan_fleet_ambushes`) : flotte en guerre avec un ordre exclusif
  (NBL-D212) 3 / 1 / 5 / 7 / 6 / 1 (bases 20261213, 20261213 `--pirates`, 7, 7 `--pirates`, 99, 99 `--pirates`) ;
  protections (NBL-D210) ou levée hors croisement 1 / 2 / 6 / 3 / 0 / 4 ; mouvement croisant pris en embuscade (le
  trajet croisé l’étant aussi) 1 / 2 / 1 / 2 / 0 / 1 (dont 1 + 1 avec aussi une flotte à ordre exclusif) ; deux flottes
  en guerre au même monde traversé (embuscade multiple) 0 / 0 / 0 / 1 / 0 / 1 ; sans embuscade 1 / 0 / 3 / 0 / 0 / 0.
- **Lecture de R02** (`Regles_Nebula.pdf`, § VII.1.5 pp. 39-40) : « Il y a embuscade lorsqu’un joueur traverse un monde
  où se trouvent des vaisseaux en guerre appartenant à un autre joueur et n’ayant pas eu d’ordre exclusif » ; « Les
  vaisseaux effectuant une embuscade ont le droit à un tir gratuit sur chaque flotte prise en embuscade […] surtout si
  plusieurs flottes sont prises en embuscade en même temps, puisque chacune se prendra les dégâts. » § VIII p. 45 :
  déplacements simultanés au poids 14. Chaque flotte traversante subit donc sa propre embuscade, calculée sur elle
  seule ; le croisement de deux mouvements n’est pas une interaction (NBL-D208).
- **Règle** (`_ambush_turn.plan_fleet_ambushes`, `_crossing_clear`, `_clear`) : dans les profils à embuscade de
  `crossed_routes_supported`, un mouvement qui croise un trajet croisé peut subir une embuscade ordinaire ; le calcul
  existant (`_plan`, `resolve_ambush_attack` de l’auteure et de la victime seules) s’applique tel quel, sans le trajet
  croisé. Condition, la même que NBL-D213 sur le trajet du mouvement : aucune annulation `Z m` sur ses mondes
  traversés, et aucune flotte immobile d’un autre camp autre que tolérée (en paix, alliée, ou son auteure). Une
  flotte vidée est immobilisée au monde de l’embuscade (NBL-D167). Sinon le tour lève toujours.
- **Point de reprise** (`_checkpoint._valid_crossed_routes`, `ambush_author`) : un mouvement croisant publié avec une
  `embuscade` doit être un trajet (`ROUTE`) ; son trajet est contrôlé comme celui de NBL-D213 (une seule embuscade,
  sur un monde traversé, une seule flotte d’un autre camp restée en guerre, non alliée, non vidée, d’un joueur, sans
  ordre exclusif resté au lot hors `HIDDEN_BUDGET_REFUSAL` (NBL-D212, lot N), au monde de l’embuscade ; aucune `Z m`
  sur ses mondes traversés ; trajectoire exacte : sauts, `embuscade`, pertes dans l’ordre du moteur, d’auteur cette
  flotte, montants entiers positifs, puis les sauts restants ou `flotte_vide`). Les montants de l’embuscade ne sont pas
  recalculés (niveau existant). L’annulation `Z m` est désormais contrôlée sur tous les mondes traversés du trajet
  croisé, comme dans le moteur (avant : jusqu’au monde où une embuscade le vide).
- **Contrefaçons refusées** (`point_de_reprise_incoherent`, `tests/test_embuscades_multiples.py`) : sur le mouvement
  croisant pris en embuscade : auteure changée, embuscade retirée, embuscade déplacée, perte négative, auteure passée
  en paix, seconde flotte en guerre au monde de l’embuscade, flotte vidée qui poursuit son trajet.
- **Politique de version (NBL-D55)** : correction sur place ; la règle ne joue que là où le tour levait (elle retire
  une condition de levée). Aucun paramètre nouveau ; format publié, rejeu et restauration inchangés. Dépôt inchangé
  (NBL-D70 non touché).
- **Lien** : `tests/test_embuscades_multiples.py`.

## NBL-D215 — Lot O : embuscade par plusieurs flottes d’un trajet croisé (acceptée le 18 décembre 2026)

- **Question** : plusieurs flottes en guerre (au même monde, ou sur plusieurs mondes traversés) peuvent embusquer le
  même trajet croisé (R02 § VII.1.5 p. 40 : « Si beaucoup de vaisseaux font une embuscade »).
- **Décision** : levée maintenue. Le calcul d’embuscade existant, hors croisement, ne traite pas plusieurs auteures :
  il lève `embuscade_multiple_ou_neutre_hors_tranche` (`_plan` : plus d’une tireuse au monde, ou seconde embuscade du
  même trajet). Il n’y a donc pas de calcul à appliquer tel quel ; en créer un (ordre des tirs, cumul, flotte vidée
  entre deux mondes) dépasse ce lot et ne serait pas recalculable par le point de reprise actuel. 2 cas mesurés sur
  six séries (`--pirates`, bases 7 et 99), tous à deux flottes sur un même monde.

## NBL-D216 — Lot O : outil et mesures (acceptée le 18 décembre 2026)

- **Outil** : `tests/parite_fuzz.py` : `before_o` (rétablit la levée d’un mouvement croisant pris en embuscade),
  `O_CODES`, `o_rule_played` ; `--comparer … --seul-o` ; `--reprise-o` (cycle réel puis point de reprise de chaque tour
  où joue O).
- **Mesures** : voir [O — embuscades multiples](parite-depot-resolution.md#o--embuscades-multiples).

## NBL-D217 — Lot Q (Q1) : le +4 en ATT du Jihad ne vaut pas contre un tiers d’un monde corrompu (acceptée le 19 décembre 2026)

- **Périmètre** : point I2 laissé ouvert par NBL-D181 et NBL-D183 ; profils du Jihad (`missionnaire-jihad/1` et
  successeurs). Aucun code changé.
- **Règle** : NBL-D63 est confirmée. Le +4 en ATT s’applique seulement au tir du Missionnaire sur une unité de sa cible
  de Jihad : une flotte de la cible, ou les VI et VP d’un monde dont la cible est propriétaire, propriétaires lus avant
  les tirs. Un tiers dont le monde est corrompu par la cible, ou dont la flotte est en orbite d’un monde corrompu, est
  tiré sans bonus. La corruption n’étend que les points (NBL-D64, NBL-D181).
- **Classe** : arbitrage de règle (lecture du texte).
- **Exemple chiffré** : M (ATT 10, Jihad contre E) tire avec 4 VC sur FP, 20 VC de P en orbite d’E0, monde d’E :
  4 × 118 / 100 = 4,72 → 5 VC détruits (et non 4 × 173 = 6,92 → 7) ; le monde étant corrompu, M gagne +10 et ne perd
  rien (NBL-D64).
- **Sources R02** : § VI.4.1 p. 29-30 : « il dispose de +4 en ATT contre son ennemi » ; « lorsqu’il tire sur son
  Jihad, il a une ATT de 14 » ; puis, dans un paragraphe distinct : « En Jihad le missionnaire gagne des points en
  détruisant des vaisseaux appartenant à son ennemi mais aussi en détruisant des vaisseaux et populations situés sur
  un monde ayant été corrompu par son ennemi ». Le texte attache l’ATT à l’ennemi et la corruption aux seuls points.
- **Lecture écartée** : +4 contre tout tiers d’un monde corrompu (le paragraphe de la corruption ne parle que de
  points ; un tiers sans lien avec la cible subirait le bonus du Jihad).
- **Politique de version** : aucune ; comportement de `main` inchangé.
- **Point de reprise** : inchangé (la puissance des tirs n’est pas recalculée, niveau existant).
- **Lien** : `tests/test_lot_q.py` (`JihadThirdPartyTests`), `tests/test_missionnaire_jihad.py`
  (`test_no_bonus_on_a_corrupted_world_of_another_owner`, `test_third_party_fleet_on_a_corrupted_world`).

## NBL-D218 — Lot Q (Q2) : monde non protégé dont seuls le propriétaire et ses alliés déclarés sont en guerre (acceptée le 19 décembre 2026)

- **Périmètre** : capture ordinaire de `alliances/1` (`ordinary_capture.classify_ordinary_capture`, paramètre
  `alliances`), seul profil qui transmet le registre. Révise le second paragraphe de NBL-D175.
- **Règle** : un monde peuplé et non protégé dont tous les camps en guerre sont son propriétaire ou des joueurs qui
  ont déclaré le propriétaire allié reste à son propriétaire (motif `aucun_adversaire_en_guerre`), que le
  propriétaire y soit lui-même en guerre ou non, et quel que soit le nombre de ces alliés. Dès qu’un camp en guerre
  n’a pas déclaré le propriétaire allié, la règle de NBL-D175 s’applique sans changement : les alliés comptent comme
  tout autre camp (deux camps en guerre neutralisent le monde). Seule compte la déclaration du camp envers le
  propriétaire (« A : B »), non l’inverse. Enveloppes : règle du profil (D15), inchangée.
- **Classe** : arbitrage de règle ; correction d’un comportement d’un profil jamais ouvert en partie réelle.
- **Exemple chiffré** : N, monde de B sans protections ; B y a 1 VC en guerre, A 5 VC en guerre, A a déclaré B allié :
  N reste à B (NBL-D175 : neutre). Sans la déclaration, ou si c’est B qui a déclaré A allié : N neutre. A et C, tous
  deux alliés déclarés de B, seuls en guerre sur N : N reste à B (avant : neutre). A allié de B et C ennemi, en guerre
  avec B : N neutre (inchangé).
- **Sources R02** : § VII.4 p. 44 : « Un monde non protégé reste à son propriétaire tant qu’aucun ennemi ne débarque
  avec des vaisseaux en guerre » ; « Un monde non protégé sur lequel débarquent deux ennemis avec des vaisseaux en
  guerre reste ou devient neutre » ; § VII.3.1 p. 42 : « Par défaut, tous les autres joueurs sont considérés comme
  ennemis » ; l’allié « ne lui capturera pas un monde lui appartenant, même si les conditions de capture sont
  respectées ». Un camp qui a déclaré le propriétaire allié n’est donc pas un « ennemi » qui débarque.
- **Lecture écartée** : celle de NBL-D175 (propriétaire en guerre et allié déclarant : deux camps, monde neutre). Elle
  fait perdre son monde au propriétaire qui y met une flotte en guerre, alors qu’il le garde en paix, et contredit
  l’exception explicite de § VII.4.
- **Politique de version (NBL-D55, précédent NBL-D114 / NBL-D154)** : correction sur place ; `alliances/1` n’a jamais
  été ouvert en partie réelle (aucun lanceur d’`examples/` ne le propose). Tours qui changent : seuls ceux où un monde
  remplit la condition ci-dessus avec au moins un allié en guerre (mesures ci-dessous). Format publié identique (motif
  existant) ; dépôt inchangé (NBL-D177 : une alliance n’ajoute aucun refus, NBL-D70 non touché). Un dossier de rejeu
  produit sur `main` pour un tel tour est refusé (`resultat_de_rejeu_different`), comme pour NBL-D154.
- **Point de reprise** (`_checkpoint._valid_allied_captures`, appelé par `_valid_result_alliances`) : sur le cadre
  qui précède « capture », chaque monde de la condition garde son propriétaire au cadre « capture » et ne porte ni
  `capture_ordinaire` ni `neutralisation_monde_dispute`. Contrefaçon refusée : la neutralisation de NBL-D175 (cadre et
  évènement). Les autres captures restent non recalculées (niveau existant).
- **Mesures** : `parite_fuzz.py 300 --traces --profils=alliances/1` contre `main` : 292 galaxies identiques, 8
  changent (graines 9, 69, 140, 204, 221, 228, 253, 290), aucun refus changé, 1 162 tours résolus des deux côtés.
  Outil hors dépôt `/tmp/q/tools/q2.py` (règle rejouée contre l’ancienne sur chaque tour) : 20 tours où la règle joue
  (10 avec ordres, 10 sans ordre), tous des mondes de E qu’un allié déclaré et E tenaient en guerre ensemble, tous
  neutralisés sur `main`. Les tours suivants de ces 8 galaxies changent par voie de conséquence.
- **Lien** : `tests/test_lot_q.py` (`AlliedCaptureTests`), `tests/test_alliances.py`.

## NBL-D219 — Lot Q (Q3) : robots émigrés d’un Empereur ou d’un Antiquaire, −1 par humain tué (acceptée le 19 décembre 2026)

- **Périmètre** : profils de l’émigration de robots (`robotron_emigration_supported` : `robotron-emigration/1`,
  `robotron-bombe/1`, `robotron-cargaison/1`, `robotron-tirs/1`), score de l’Empereur et de l’Antiquaire. Remplace la
  partie « robots seulement émigrés » de NBL-D94 et de NBL-D142.
- **Règle** : l’Empereur et l’Antiquaire perdent 1 point par population humaine tuée au poids 5 par leurs robots,
  qu’ils soient émigrés (« E x R ») ou déchargés (« D x R »), dans un seul conflit par monde (NBL-D138). Motif privé
  `populations_detruites`, publié seulement s’il n’est pas nul, cumulé avec la bombe (NBL-D99), la cargaison
  (NBL-D116) et les tirs (NBL-D150). Le Robotron garde 2 points par humain tué (NBL-D84). Les autres classes restent
  refusées à l’instantané de ces profils (R9 de l’inventaire).
- **Classe** : arbitrage de règle ; correction d’un écart connu dans des profils jamais ouverts en partie réelle.
- **Exemple chiffré** : P (Empereur) émigre 2 robots de P0 vers E0, neutre, 4 humains : 4 humains tués, P prend E0
  avec 1 robot et perd 4 points (avant : 0). M (Empereur) émigre 3 robots vers N (8 humains) : −8 ; un Antiquaire de
  même ; un Robotron : +16.
- **Sources R02** : § VI.1 p. 27 et § VI.3 p. 28 : « Il perd un point par population (convertie ou non convertie)
  détruite » ; § VIII.1 p. 46 : « Les populations et robots déchargés par les flottes sont comptées comme des
  populations émigrées » ; § IV.2 p. 14 : « l’émigration de robots est traitée comme une attaque de robots ». Robots
  émigrés et déchargés sont une seule et même arrivée : l’écart de NBL-D142 n’a pas d’appui dans le texte.
- **Lecture écartée** : garder NBL-D94 (aucun point hors Robotron pour des robots émigrés), qui rend le même massacre
  gratuit ou coûteux selon que les robots arrivent par émigration ou par déchargement.
- **Politique de version (NBL-D55, précédent NBL-D114 / NBL-D154)** : correction sur place ; aucun des quatre profils
  n’a été ouvert en partie réelle. Tours qui changent : ceux où des robots émigrés d’un Empereur ou d’un Antiquaire
  tuent des humains (score seulement : mondes, flottes, évènements et issues inchangés). Format publié identique
  (motif existant, désormais publié aussi dans `robotron-emigration/1`, comme dans les profils suivants).
- **Point de reprise** (`_valid_result_robot_cargo`, profils dotés de la cargaison de robots) : le −1 est recalculé
  depuis tous les `populations_tuees` du poids 5 de l’Empereur et de l’Antiquaire ; l’ancien score (sans ce −1) et un
  montant faux sont refusés. Dans `robotron-emigration/1` et `robotron-bombe/1`, le score n’est pas recalculé par le
  point de reprise (niveau existant).
- **Mesures** : voir [Lot Q — bloc A](parite-depot-resolution.md#lot-q--bloc-a).
- **Lien** : `tests/test_lot_q.py` (`EmigratedRobotKillsTests`), `tests/test_robotron_cargaison.py`,
  `tests/test_robotron_emigration.py`, `tests/test_robotron_bombe.py` (oracles des fuzz ajustés).

## NBL-D220 — Lot Q (Q4) : points du Robotron d’une perte commune dans `robotron-destructions/1` (acceptée le 19 décembre 2026)

- **Périmètre** : `robotron-destructions/1` (R1), score du Robotron (`vaisseaux_detruits`). Prolonge NBL-D68 et
  NBL-D69 à ce profil.
- **Règle** : depuis P8, la base de R1 résout les tirs concentrés (D11) et les tirs sur protections. Comme dans
  `robotron-combat/1`, la perte commune d’une flotte sous plusieurs tirs est répartie entre les tireurs au prorata de
  la puissance exacte (`split_grouped_loss`, NBL-D60), et chaque Robotron gagne 2 points par vaisseau de sa part ; les
  VI et VP qu’il détruit comptent comme vaisseaux. Trace interne `destruction_du_robotron` par part non nulle.
- **Classe** : arbitrage de règle (lacune de score) ; correction dans un profil jamais ouvert en partie réelle.
- **Exemple chiffré** : R et S, Robotrons, 6 VC d’ATT 1 chacun (puissance 300), tirent sur FE (20 VC) : 6 VC
  détruits, parts 3 et 3, +6 points chacun (avant : 0, la perte commune n’avait pas de tireur).
- **Sources R02** : § VI.5 p. 31 : « 2 points par vaisseau détruit » ; § VIII.1 p. 47 : les tirs d’un même poids sont
  simultanés et leurs dégâts appliqués ensemble. Une destruction collective est aussi une destruction du Robotron.
- **Lecture écartée** : ne compter que les tirs isolés (NBL-D67, rédigé quand la base n’avait pas de tir concentré) ;
  attribuer toute la perte à chaque tireur (NBL-D68 l’écarte déjà).
- **Politique de version** : correction sur place (`robotron-destructions/1` n’est proposé par aucun lanceur). Tours
  qui changent : ceux où un Robotron participe à un tir concentré qui détruit (ou détruit des VI ou VP) ; seuls le
  motif et le total du Robotron changent, puis le total des tours suivants. Format publié identique.
- **Point de reprise** : inchangé ; le motif `vaisseaux_detruits` n’est pas recalculé (niveau existant, R1 et R2).
- **Mesures** : générateur du fuzz à plusieurs tours de `test_robotron_destructions` (outil hors dépôt
  `/tmp/q/tools/diff_r1.py`, graine 20261213, 1 000 galaxies, 3 996 tours résolus des deux côtés) : 3 909 tours
  identiques, 25 changent de motif (tous avec un tir concentré auquel participe un Robotron, sur 36 tours à tir
  concentré), 62 tours suivants ne changent que par le total reporté ; aucun monde, flotte, évènement publié ou issue
  ne change, aucun refus ne change.
- **Lien** : `tests/test_lot_q.py` (`RobotronSharedLossTests`), `tests/test_robotron_destructions.py`.

## NBL-D221 — Lot Q (Q5) : « T x R I » de l’ancien propriétaire d’un monde pris au poids 5 (acceptée le 19 décembre 2026)

- **Périmètre** : poids 6 de `coloniser.resolve` (profils dotés de la transformation de robots et du déchargement de
  robots d’autrui : `robotron-cargaison/1`, `robotron-tirs/1`). Clôt la limite laissée par NBL-D154.
- **Règle** : si, au poids 6, le monde d’un « M_m T x R I » n’appartient plus à l’auteur de l’ordre (pris au poids 5
  par les robots déchargés d’un autre joueur) et garde assez de robots, la transformation ne s’exécute pas : issue non
  appliquée, motif existant `possession_requise`, sans évènement ni industrie. Ordre des contrôles : d’abord
  `robots_insuffisants_au_poids_6` (NBL-D154, inchangé), puis la possession.
- **Classe** : correction d’un comportement erroné dans des profils jamais ouverts en partie réelle.
- **Exemple chiffré** : M0, monde robotisé de M (20 robots, 10 industries), « DP : J » ; J y décharge 33 robots et
  prend M0 avec 13 robots ; M avait déposé « M0 T 12 R I » : refusé, `possession_requise` ; J garde 13 robots et M0
  10 industries (avant : les 12 robots de J devenaient 1 industrie, J gardait 1 robot).
- **Sources R02** : § VIII.1 p. 46 : la résolution des conflits de l’émigration précède le poids 6 et « Un monde
  capturé par émigration est immédiatement disponible pour les ordres qui suivent » ; § VI.5.1 p. 32 : « les Robots du
  Monde m se Transforment » ; § VIII.1 : « Les robots appartiennent au propriétaire du monde ». Un ordre ne dispose
  pas des robots d’un autre joueur.
- **Lecture écartée** : exécuter l’ordre sur les robots du nouveau propriétaire (comportement de `main`).
- **Politique de version (NBL-D55, précédent NBL-D154)** : correction sur place ; seuls changent les tours où le cas se
  produit. Format publié identique (motif existant). Dépôt inchangé (information cachée : cargaison et ordres
  d’autrui).
- **Point de reprise** (`_checkpoint._valid_result_robot_transforms`, nouveau, tous profils) : chaque « T x R I » dont
  l’issue est au poids 6 est recalculé depuis le cadre « 5 » (somme demandée contre la population, puis propriétaire) ;
  une issue appliquée, un motif faux ou un évènement du poids 6 ajouté ou retiré sont refusés. Le contrôle couvre
  aussi NBL-D154, jusque-là non recalculé.
- **Mesures** : voir [Lot Q — bloc A](parite-depot-resolution.md#lot-q--bloc-a).
- **Lien** : `tests/test_lot_q.py` (`TransformOnTakenWorldTests`), `tests/test_robotron_cargaison.py`
  (`WeightSixTests`).

## NBL-D222 — Lot Q (Q6) : attaque de robots dont tous les VC à transformer sont détruits (acceptée le 19 décembre 2026)

- **Périmètre** : poids 14 (`coloniser._resolve_robot_attacks`), profils dotés de l’attaque de robots
  (`robotron_attack_supported` : `robotron-attaque/1` à `robotron-tirs/1`, `cargaison-populations/1` à `/3`). Clôt la
  limite de NBL-D198.
- **Règle** : une attaque de robots qui ne lance aucun robot parce que tous ses VC à transformer sont détruits par les
  tirs du même poids (NBL-D85), alors que la flotte garde des vaisseaux, est sans effet : une seule issue, non
  appliquée, au poids 14 et au nom du joueur, motif existant `vc_d_attaque_insuffisants` (« Pas assez de VC sur la
  flotte à la phase 14 : deux robots par VC ») ; aucun évènement `attaque_robots`, aucun conflit sur le monde. Une
  flotte vidée garde `flotte_vide` (NBL-D198) ; une attaque qui lance au moins 2 robots est inchangée.
- **Classe** : correction de publication (issue appliquée sans effet) dans des profils jamais ouverts en partie
  réelle.
- **Exemple chiffré** : FJ (2 VC, 4 VT), « FJ T 4 R » ; FE (3 VC) tire sur FJ et détruit ses 2 VC : 0 robot, issue
  non appliquée `vc_d_attaque_insuffisants` (avant : appliquée, `attaque_robots` de 0).
- **Sources R02** : § VI.5.1 p. 32 : « ce sont les vaisseaux qui devaient se transformer en robots qui seront
  détruits en premier » ; « il est donc possible que le nombre de robots largués sur le monde soit inférieur à celui
  indiqué » ; § VIII.1 p. 47. Un ordre qui ne largue rien n’a pas été exécuté ; le motif nomme la cause.
- **Lecture écartée** : garder l’issue appliquée à 0 robot (comportement de `main`), ou `flotte_vide` (la flotte n’est
  pas vide).
- **Politique de version (NBL-D55, précédent NBL-D114 / NBL-D154 / NBL-D198)** : correction sur place ; seuls
  changent l’issue et l’évènement de l’attaque concernée. Format publié identique : le motif existe déjà (code du
  dépôt et du moteur, libellé du brouillon). Le registre des forces de NBL-D201 ne compte plus une force nulle (elle
  ne changeait pas le conflit).
- **Point de reprise** (`_valid_result_robot_attacks`) : sans robot et flotte non vide, une seule issue non appliquée
  `vc_d_attaque_insuffisants`, sans `attaque_robots` ; l’ancienne publication (appliquée, 0 robot), `flotte_vide` et
  un motif retiré sont refusés.
- **Mesures** : voir [Lot Q — bloc A](parite-depot-resolution.md#lot-q--bloc-a).
- **Lien** : `tests/test_tours_combines.py` (`test_transformed_vc_all_lost_fleet_left_is_refused_with_a_reason`).

## NBL-D223 — Lot Q : volet règle de Q16, Q19, Q21 et Q22 (acceptée le 19 décembre 2026)

Règles tranchées pour les blocs moteur suivants ; aucun code dans le bloc A, les levées restent en place.

- **Q16, humains arrivés sur un monde devenu robotisé** (`emigration_vers_monde_robotise_hors_tranche`) : les
  populations émigrées (ou déchargées) qui arrivent sur un monde robotisé affrontent ses robots comme une attaque :
  1 robot tue 4 populations, 4 populations tuent 1 robot, arrondis inférieurs (NBL-D82). S’il reste des robots, le
  monde reste robotisé à son propriétaire ; s’il reste des humains, le monde reste à son propriétaire (§ IV.2 : « il ne
  sera pas capturé, il restera à son ancien propriétaire »), avec ces humains, et quitte l’ensemble robotisé ; s’il
  ne reste rien, il devient neutre et vide (NBL-D83). Points : humains tués comptés au propriétaire des robots
  (Robotron +2, Empereur et Antiquaire −1, NBL-D219) ; robots détruits sans point (NBL-D84). Sources : R02 § V.3
  p. 24 (déchargement, remarques) : « Il en va de même si des populations humaines sont déchargées sur un monde robotisé » ;
  § VIII.1 p. 46 ; § IV.2 p. 14 ; § VI.5.1 p. 31.
- **Q19, bombe et attaque de robots de deux joueurs sur un même monde, bombes concurrentes** : la bombe est un acte de
  combat appliqué avec les dégâts du poids 14 ; les conflits des attaques de robots viennent après (§ VIII.1 p. 47 :
  « Résolution des combats », puis « Résolution des conflits issus des attaques de robots »). Les robots lancés
  arrivent donc sur le monde rasé (sans population ni robots) et le prennent comme un monde vide (§ VII.4, robots
  survivants) ; la limite de population nulle s’applique ensuite (surpopulation à l’initialisation suivante). Deux
  bombes sur un même monde : chacune est larguée (points ou pénalité par bombe, § VI.5 et § VII.1.4) ; les
  destructions, comptées une fois, se partagent à parts égales entre les largueurs (parties entières puis restes dans
  l’ordre des flottes, comme `split_grouped_loss` à puissances égales).
- **Q21, embuscade par plusieurs flottes** : sur un même monde traversé, toutes les flottes qui embusquent (d’un ou
  plusieurs joueurs) tirent ensemble sur la flotte traversante comme un tir concentré (D11 : puissances additionnées,
  CAtt doublé, un seul arrondi), avec parts de NBL-D60 pour les points ; sur plusieurs mondes traversés, les embuscades
  se suivent dans l’ordre du trajet, chacune sur la flotte laissée par la précédente ; une flotte vidée s’arrête au
  monde de l’embuscade (NBL-D167). Sources : § VII.1.5 p. 40 (« Si beaucoup de vaisseaux font une embuscade, les dégâts
  risquent d’être énormes »), § VII.1.2 (tir concentré).
- **Q22, protections d’un monde traversé** : les VI et VP d’un monde embusquent les flottes qui le traversent, comme
  des vaisseaux en guerre (§ VII.1.5 p. 40 : « tous les vaisseaux s’y trouvant, VI, VP, VC et VT reçoivent l’ordre de
  laisser passer » ; exemple « Les VI du monde 463 ont fait une embuscade »), sauf `Z m` ou `Z` de leur propriétaire,
  alliance déclarée par celui-ci envers le joueur traversant, ou ordre exclusif des protections au même tour (tir ou
  tir conditionnel des VI ou VP). Les protections construites au poids 3 du même tour embusquent (NBL-D210). Le dépôt
  ne peut pas les prévoir quand elles ne sont pas publiées (information cachée, NBL-D70).
- **Politique de version** : sans effet tant que le code n’existe pas ; chaque bloc moteur appliquera sa règle sur
  place, mesurée contre `main`.

## NBL-D224 — Lot Q, bloc A : outils et mesures (acceptée le 19 décembre 2026)

- **Outils** (hors dépôt, `/tmp/q/tools/`) : `q2.py` (règle de NBL-D218 rejouée contre l’ancienne sur les galaxies
  d’`alliances/1` de `parite_fuzz`, puis reprise), `diff_r1.py` (différentiel de `robotron-destructions/1`),
  `sc_q.py` (classement et reprise des tours combinés de `tours_combines_mesure.py scenes` qui changent contre `main`).
- **Mesures** : voir [Lot Q — bloc A](parite-depot-resolution.md#lot-q--bloc-a).
- **Reporté** : aucun point du bloc A n’exige un nouveau format publié.

## NBL-D225 — Lot Q, bloc B (Q7) : embuscade de tout trajet recalculée à la reprise (acceptée le 19 décembre 2026)

- **Trou** : `_checkpoint._valid_crossed_routes` ne contrôlait l’embuscade que sur un trajet croisé par le mouvement
  d’un autre joueur (« Ailleurs, rien n’est contrôlé ici »). Une contrefaçon qui retirait l’`embuscade` et ses pertes
  d’un trajet ordinaire, les cadres suivants rendant ses vaisseaux à la flotte, était acceptée (`neutralisation-mines/1`,
  graine 23 : F5 perd 11 VC ; `pilote-ordinaire/6`, graine 0 : F1 vidée et immobilisée, NBL-D167).
- **Décision** : nouveau contrôle `_checkpoint._valid_result_routes`, tous profils, tout tour où le lot gelé a un
  trajet. Il refait l’état de la résolution juste avant les déplacements du poids 14 (flottes du cadre qui précède
  « 14 » moins leurs pertes de combat publiées ; mondes du même cadre moins les VI et VP perdus au poids 14, neutres si
  un tir sur les populations les vide), puis appelle la fonction de la résolution : `plan_fleet_ambushes` dans les
  profils à embuscade (mêmes paramètres : ordres exclusifs restés au lot, `Z m`, repli P8, alliances, croisements),
  `transit_outside_slice` ailleurs. Le plan ne doit pas lever ; chaque trajet d’une flotte non vide publie exactement
  ses sauts, son `embuscade` et ses pertes, son issue (appliquée, ou `flotte_vide` si l’embuscade la vide) et finit,
  au cadre « 14 », sur le monde et avec les VC, VT et MP du plan ; aucun autre évènement d’embuscade n’est admis, et
  aucun hors des profils à embuscade. Le trajet d’une flotte vidée par les tirs ne publie aucun saut.
- **Contrefaçons refusées** (`point_de_reprise_incoherent`, `tests/test_lot_q_reprise.py`,
  `AmbushCheckpointTests`) : embuscade retirée d’un trajet qui continue ; embuscade retirée d’un trajet vidé.
- **Niveau de confiance** : les pertes de combat du poids 14 et les VI et VP perdus restent lus des évènements publiés
  (le combat n’est pas recalculé, NBL-D226).
- **Politique de version (NBL-D55)** : aucun changement de résolution, de format publié ni de dépôt ; un point de
  reprise légitime se reprend exactement (mesures de NBL-D233).

## NBL-D226 — Lot Q, bloc B (Q8) : montants des embuscades recalculés ; combat non recalculé (acceptée le 19 décembre 2026)

- **Trou** : les montants d’une embuscade (`perte_{vc,vt,mp}_embuscade`) n’étaient jamais recalculés (NBL-D213 :
  « comme pour toute embuscade ») ; une perte changée d’une unité, cadres accordés, était acceptée.
- **Décision** : les montants viennent du plan de NBL-D225 (`resolve_ambush_attack` de l’auteure et de la victime,
  ATT, DEF et CAR des fiches du résultat, cargaison de MP d’après les tirs) ; l’auteure est celle du plan.
- **Contrefaçons refusées** (`AmbushCheckpointTests.test_q8_amounts_are_recalculated`) : perte de VC −1 et +1.
- **Limite (combat)** : le combat du poids 14 (tirs de flotte, chaînes, tirs concentrés, fuites, cargaison) n’est pas
  recalculé. Il faudrait refaire les agressions des tirs sur les protections et sur les mondes, la cargaison au
  poids 14 (populations, convertis, robots) et les règles de repli P8, pour tous les profils : effort L, laissé à un
  lot dédié. Les montants du combat restent lus des évènements (contrôles existants : partage N / C / R, motifs `cible_vide`
  et `tireur_vide`, NBL-D162 à NBL-D167, NBL-D209).

## NBL-D227 — Lot Q, bloc B (Q9) : motif `populations_detruites` recalculé hors cargaison de robots (acceptée le 19 décembre 2026)

- **Trou** : le motif n’était recalculé qu’avec le registre `robot_cargo` (`robotron-cargaison/1`, `robotron-tirs/1`).
  Dans `robotron-attaque/1`, `robotron-emigration/1`, `robotron-bombe/1` et `cargaison-populations/1` à `/3`, un motif
  du Robotron changé de ±2 était accepté.
- **Décision** : `_checkpoint._valid_destroyed_populations`, mêmes règles que la résolution : au Robotron, publié à
  chaque tour, 2 points par population humaine tuée par ses robots (poids 5 et 14), sa bombe, ses tirs sur une
  cargaison ou sur un monde ; à l’Empereur et à l’Antiquaire, −1 par population détruite par sa bombe, ses tirs ou ses
  robots du poids 5 (NBL-D219), publié seulement s’il n’est pas nul ; aucun autre joueur. Dans les profils de
  l’émigration de robots, les populations tuées au poids 5 sont recalculées par `_valid_robot_rights_and_kills` (celui
  de R8, désormais aussi sans registre de cargaison) ; celles du poids 14, par le rejeu de l’attaque (NBL-D228).
- **Contrefaçons refusées** (`SingleRobotAttackTests.test_score_outside_robot_cargo_is_recalculated`) : motif −2, +2.

## NBL-D228 — Lot Q, bloc B (Q9) : attaque de robots d’un seul joueur, doublon et monde touché (acceptée le 19 décembre 2026)

- **Trous** : (b) le rejeu (`_valid_concurrent_robot_attacks`) exigeait un bloc contigu, pas l’absence de doublon :
  une copie d’un évènement du bloc placée juste avant lui était acceptée ; (c) sur un monde touché avant l’attaque
  (`robot_clash_disturbed` : robots changés au poids 5, tir sur ses populations au poids 14), l’attaque seule n’était
  contrôlée que par R5 et R8 : survivants, propriétaire ou capture contrefaits étaient acceptés.
- **Décision** : (b) pour tout monde rejoué, les évènements du conflit publiés au poids 14 sur ce monde
  (`renfort_robots`, `robots_detruits`, `populations_tuees`, `capture_robots`, `monde_vide_apres_attaque`) sont
  exactement le bloc rejoué ; de même au poids 5 pour les arrivées de robots rejouées du lot J (évènements qui suivent
  les captures par émigration). (c) l’attaque seule d’un monde touché est rejouée (`_robot_assault`) sur l’état du
  moment (`_world_at_attack`) : cadre qui précède « 14 », moins les populations ou robots tués par les tirs du poids
  14, neutre si un tir le vide ; robotisation de l’ouverture, des prises et vidages du poids 5 et des tirs. Les attaques
  concurrentes sur un monde touché lèvent toujours à la résolution (NBL-D201) et restent refusées.
- **Contrefaçons refusées** (`SingleRobotAttackTests`) : doublon de `populations_tuees`, `robots_detruits` ou
  `capture_robots` juste avant le bloc (avec ou sans motif accordé) ; sur un monde touché par un tir (`robotron-tirs/1`) :
  survivants, propriétaire, capture retirée, populations tuées réduites.

## NBL-D229 — Lot Q, bloc B (Q10) : place de `capture_emigration` au poids 5 (acceptée le 19 décembre 2026)

- **Trou** : au rejeu du lot J (`_valid_robot_emigration_clashes`), la liste des captures du monde était comparée, pas
  leur place : une `capture_emigration` déplacée après le conflit des robots, ou avant le déchargement qui la cause,
  était acceptée.
- **Décision** : `_checkpoint._valid_emigration_captures_ordered`, tous profils : comme la résolution, les
  `capture_emigration` du poids 5 sont publiées ensemble, dans l’ordre des mondes, après toutes les arrivées et avant
  les conflits des robots arrivés et l’arrivée des robots construits, qui suivent seuls.
- **Contrefaçons refusées** (`EmigrationCapturePositionTests`) : capture déplacée après le bloc rejoué ; avant le
  déchargement.

## NBL-D230 — Lot Q, bloc B (Q11) : registre final des convertis recalculé (acceptée le 19 décembre 2026)

- **Trou** : `result.converts` n’était pas recalculé (NBL-D184, NBL-D190) ; un registre contrefait (+5 convertis, un
  monde ajouté ou retiré) était accepté.
- **Décision** : `_checkpoint._valid_result_converts`, profils à convertis. Les convertis de chaque monde, Foi par
  Foi, partent de l’instantané et suivent les évènements publiés dans l’ordre de la résolution (surpopulation,
  émigration, déchargement et chargement de convertis, déconversion, tirs sur les populations) ; l’étape
  « Conversion » est rejouée par `_apply_conversion`, la fonction de la résolution, sur les mondes et flottes du cadre
  « 14 » et les tirages publiés (eux-mêmes contrôlés par le plan) : ses évènements doivent être ceux du rejeu. À la mise
  au point, un monde entièrement converti avant la croissance le reste. Le registre final doit être ce recalcul.
- **Limite** : une émigration vers un trou noir (`emigration_perdue`) ne publie pas les convertis partis ; pour ce
  monde, le registre est seulement encadré (au plus le recalcul, au moins le recalcul moins le nombre émigré), et
  l’étape « Conversion » n’est pas rejouée (ses évènements sont lus). La déconversion (tirages du poids 9) et la
  mortalité par surpopulation sont lues de leurs évènements, non rejouées.
- **Contrefaçons refusées** (`ConvertsRegisterTests`) : +5, −1, monde ajouté, monde retiré, conversion gonflée avec
  registre accordé.

## NBL-D231 — Lot Q, bloc B (Q13) : protections des mondes traversés recalculées (acceptée le 19 décembre 2026)

- **Trou** : les VI et VP d’un monde traversé étaient lus des cadres publiés, et aucun contrôle ne les reliait à la
  traversée hors trajet croisé : un résultat qui traverse un monde protégé d’un autre joueur (la résolution lève
  `interaction_en_trajet_hors_tranche`) était accepté, cadres accordés ou non à l’instantané.
- **Décision** : dans `_valid_result_routes` (NBL-D225), les VI et VP de chaque monde traversé au cadre qui précède
  « 14 » doivent être ceux que donnent l’instantané et le lot gelé (`_protections_before_fourteen`) : sondages du
  poids 2 (−1), constructions du poids 3 (+x), robots transformés en VI ou VP (+x/2), VI transformés en industries
  (− coût de la classe), transferts du poids 11 (lus sur les évènements, chacun rattaché à un ordre appliqué de même
  sujet, joueur et montant). Les tirs du poids 14 sur les protections sont ensuite déduits (évènements publiés) et
  `plan_fleet_ambushes` ou `transit_outside_slice` décide, comme la résolution.
- **Contrefaçons refusées** (`TraversedProtectionsTests`, `pilote-ordinaire/6`, graine 11, trajet d’A par W3, monde de
  P) : instantané avec 2 VI de P sur W3, cadres accordés (la résolution lève) ; même instantané, cadres sans les VI ;
  cadres avec 2 VI que l’instantané n’a pas.
- **Limite** : seuls les mondes traversés sont recalculés ; les pertes du poids 14 sur les protections restent lues
  des évènements (tirs sur les protections non recalculés, comme le combat).

## NBL-D232 — Lot Q, bloc B (Q12) : martyrs en cargaison, borne basse et tir isolé exact (acceptée le 19 décembre 2026)

- **Trou** : les martyrs d’une flotte étaient seulement bornés par le haut (`martyred <= lost_c`) : retirer
  `martyrs_en_cargaison` et le motif `martyrs` était accepté.
- **Décision** : `_checkpoint._valid_cargo_martyrs`, comme `cargo_casualties` de la résolution (NBL-D134) : un tireur
  fait des martyrs sauf s’il est le propriétaire de la flotte ou la cible de son Jihad. Une perte de convertis d’un tir
  isolé porte la flotte tireuse, dont l’auteur est celui de `populations_detruites_en_cargaison` : sans perte d’un tir
  concentré sur la flotte, les martyrs de chaque auteur sont exactement ses convertis tués (aucun pour un tireur qui
  n’en fait pas). Avec un tir concentré, les martyrs d’un auteur sont au plus sa part publiée, au moins ceux de ses tirs
  isolés, et leur somme au moins les convertis perdus moins les parts des tireurs qui ne font pas de martyrs.
- **Limite** : le partage N / C d’un tir concentré entre les tireurs (au prorata des puissances, NBL-D60) n’est pas
  refait : borne basse et borne haute seulement.
- **Contrefaçons refusées** (`CargoMartyrsTests`) : martyrs et motif retirés ; martyr imputé au propriétaire.

## NBL-D233 — Lot Q, bloc B : outils et mesures (acceptée le 19 décembre 2026)

- **Outils** : `tests/parite_fuzz.py` : `--reprise-embuscades` (chaque tour avec ordres qui publie une embuscade) et
  `--reprise-tous` (chaque tour avec ordres qui se résout), cycle réel puis point de reprise, comme `--reprise-l` ;
  `tests/tours_combines_mesure.py parties … --reprise-tous` (chaque tour combiné résolu) ;
  `tests/robotron_mi_partie.py … --reprise` (toute la partie reprise après chaque tour publié) ;
  `tests/reprise_lot_q_mesure.py` (parties de la chaîne du Missionnaire : conversion, émigration, déconversion, Jihad) ;
  `fuzz_game(…, restore=True)` de `test_missionnaire_cargaison` et `fuzz_game(…, restore_all=True)` de
  `test_missionnaire_tirs`. Paramètres nouveaux tous optionnels ; aucun double de test touché.
- **Mesures** : voir [Lot Q — bloc B](parite-depot-resolution.md#lot-q--bloc-b).

## NBL-D234 — Lot Q, bloc C (Q14) : robots de plusieurs joueurs arrivés sur un monde possédé ou robotisé, conflit A4 au poids 5 (acceptée le 19 décembre 2026)

- **Périmètre** : résolution du poids 5 (`coloniser._resolve_robot_emigrations`, `_robot_meetings`, `_unload_robots`,
  `_check_orders`), profils de l’émigration de robots (`robotron-emigration/1` et successeurs : `robotron-bombe/1`,
  `cargaison-populations/1` à `/3`, `robotron-cargaison/1`, `robotron-tirs/1`). Le dépôt n’est pas touché (un lot ne
  contient que les ordres d’un joueur ; il refuse toujours robots et populations d’un même joueur vers un même monde).
- **Règle** : les règles du lot J (NBL-D203, NBL-D204) valent sur **tout** monde, pas seulement sur un monde neutre.
  Robots de plusieurs joueurs (émigrés « E x R » ou déchargés « D x R », additionnés par joueur) arrivés sur un monde
  possédé ou robotisé : ils s’affrontent selon le conflit A4 des attaques concurrentes (`_concurrent_robot_attacks`,
  NBL-D201), joué au poids 5. Sur un monde robotisé, ses robots (avec ceux construits au poids 3 du même tour, qui
  arrivent au poids 5, § VIII.1 p. 46) sont la force de son propriétaire, additionnée à ses robots arrivés : le
  vainqueur garde la différence et prend le monde avec ses protections ; sans vainqueur, le monde devient neutre et
  vide (`monde_vide_apres_dechargement_de_robots` ou `monde_vide_apres_emigration_de_robots`, selon que des robots y
  ont été déchargés). Sur un monde humain, les survivants du vainqueur attaquent ensuite **toute** sa population
  (`_robot_assault`, 1 robot tue 4 populations, 4 populations tuent 1 robot). Robots et populations d’autres joueurs
  arrivés sur un monde possédé : les populations arrivent d’abord et le monde reste à son propriétaire (§ IV.2 p. 14),
  puis les robots attaquent toute la population (NBL-D204). Points : NBL-D84, NBL-D142 et NBL-D219 inchangés (le
  vainqueur qui a déchargé des robots sur ce monde porte −1 par population tuée s’il est Empereur ou Antiquaire).
- **Classe** : information cachée entre joueurs (NBL-D70, NBL-D93) devenue résolue :
  `emigrations_robots_concurrentes_hors_tranche` et `emigration_robots_et_populations_hors_tranche` sur un monde
  possédé ou robotisé. Restent levés : un même joueur qui envoie robots et populations vers un même monde (refusé au
  dépôt), des convertis arrivés avec des robots (Q15, NBL-D235).
- **Exemples** (`tests/test_lot_q_robots.py`, `Q14OwnedWorldTests`) : M0, robotisé de M (10 robots) ; M y décharge 2
  robots, P (déchargeur déclaré) 3 : M garde 12 − 3 = 9. M0 à 2 robots, M 2, P 9 : P garde 5 et prend M0 ; P 4 :
  égalité, M0 neutre et vide. E0 (Empereur, 10 habitants), J décharge 6 robots, K 2 : J garde 4, tue les 10 habitants,
  perd 2 robots, prend E0 avec 2 robots (20 points).
- **Sources R02** : § IV.2 p. 15 (« l’émigration de robots est traitée comme une attaque de robots sur le monde où ils
  arrivent ») ; § VI.5.1 p. 32 (attaque d’un monde robotisé d’autrui : « celui qui a le plus de robots l’emporte, tout
  simplement » ; le vainqueur garde la différence) ; § VII.4 p. 44 (capture si toute la population est tuée et qu’un
  robot survit) ; § VIII.1 p. 46 (un seul bilan par monde des populations et robots émigrés ; robots construits
  arrivés au poids 5). Voisines : NBL-D201 (même conflit au poids 14), NBL-D203, NBL-D204.
- **Lectures écartées** : (a) arrivées l’une après l’autre : dépend de l’ordre, écartée par NBL-D201 et NBL-D203 ;
  (b) robots du monde hors du conflit (seuls les arrivants s’affrontent, puis le vainqueur attaque le monde) : R02
  traite l’émigration comme une attaque, et l’attaque d’un monde robotisé oppose ses robots aux robots largués.
- **Politique de version (NBL-D55)** : correction sur place ; ne joue que sur un monde où le tour levait. Paramètres
  nouveaux facultatifs (`neutral`, `built` de `_resolve_robot_emigrations` ; `phase`, `emptied` de
  `_concurrent_robot_attacks`). Types d’évènements existants ; format publié identique. NBL-D114 non utilisée.

## NBL-D235 — Lot Q, bloc C (Q15) : convertis arrivés avec des robots, règle seulement (acceptée le 19 décembre 2026 ; codée par NBL-D334 le 23 décembre 2026)

- **Règle** : les convertis sont des populations (§ IV.2 p. 15 : « Il est possible d’émigrer tous les types de
  populations, aussi bien des populations normales que des convertis ou des robots ») ; arrivés au même tour que des
  robots d’autres joueurs, ils arrivent d’abord avec les autres populations (NBL-D204), puis les robots attaquent toute
  la population ; les pertes se partagent entre non-convertis et convertis au prorata, avec l’arrondi de NBL-D53
  (`_split_cargo_loss`, demi-unité aux non-convertis), comme les pertes de populations des tirs (NBL-D179) ; un
  converti tué par des robots d’un autre joueur est un martyr (NBL-D180).
- **Non codé (limite assumée)** : aucun profil n’admet à la fois l’émigration de robots et les convertis (chaîne du
  Robotron sans Missionnaire, chaîne du Missionnaire sans robots ; `Q15ConvertsTests.test_no_profile_has_both_converts_and_robots`) :
  le cas est inatteignable. `_robot_meetings` lève toujours `emigration_robots_et_populations_hors_tranche` si des
  convertis arrivent (`test_converts_with_robots_still_raise`). Le code viendra avec un profil qui combine les deux
  classes (profil 7 classes).

## NBL-D236 — Lot Q, bloc C (Q16) : humains arrivés sur un monde robotisé (acceptée le 19 décembre 2026)

- **Règle** : celle de NBL-D223. Code : `coloniser._humans_on_robots`, appelé au poids 5 après les arrivées
  d’humains (émigrés « E x N/P ») sur un monde robotisé, avant les robots arrivés (Q14) : les humains de tous les
  émigrants s’additionnent ; les robots du monde (avec ceux construits au poids 3, publiés
  `arrivee_robots_construits`) les affrontent : 1 robot tue 4 humains, 4 humains tuent 1 robot. Évènements existants
  `populations_tuees` puis `robots_detruits` du poids 5 (monde, propriétaire des robots, sans cible). Robots restants :
  le monde reste robotisé ; humains restants : il reste à son propriétaire, avec ces humains, quitte l’ensemble
  robotisé (contrôle de surpopulation à l’arrivée comme une émigration ordinaire) ; rien : neutre et vide. Points :
  +2 par humain tué au Robotron, −1 à l’Empereur et à l’Antiquaire (NBL-D219). Un « M T x R I » du poids 6 sur un monde
  qui n’est plus robotisé n’est pas appliqué (`robots_insuffisants_au_poids_6`).
- **Classe** : `emigration_vers_monde_robotise_hors_tranche`, première levée « lot seul » du Robotron (monde vu non
  robotisé, devenu robotisé), devenue résolue dans les profils de l’émigration de robots (R6 et suivants). Le dépôt
  refuse toujours une émigration vers un monde que le rapport montre robotisé (NBL-D76).
- **Limites** : (a) profils R3 à R5 (`robotron-robots/1`, `robotron-construction/1`, `robotron-attaque/1`) : la levée
  demeure ; leur point de reprise n’a pas de rejeu du poids 5 pour les robots (il faudrait l’ajouter avec un contrôle de
  l’ensemble robotisé de ces profils) ; (b) mine robotisée (main-d’œuvre et compteurs de NBL-D76, D08, D13 non
  tranchés) : la levée demeure ; (c) déchargement d’humains « D x N » sur un monde robotisé
  (`dechargement_sur_monde_robotise_hors_tranche`) : inchangé.
- **Exemples** (`Q16HumansOnRobotsTests`) : 8 humains de E contre 10 robots de M sur M0 : 8 tués, 2 robots détruits,
  M0 reste robotisé à M avec 8 robots, +16 pour M ; mêmes humains contre des robots d’un Empereur P : −6. 9 humains
  contre 2 robots : M0 reste à M avec 1 humain, hors des robotisés ; 8 contre 2 : neutre et vide.
- **Politique de version (NBL-D55)** : correction sur place ; ne joue que sur un tour qui levait. Paramètres
  facultatifs ; aucun type d’évènement nouveau. NBL-D114 non utilisée.

## NBL-D237 — Lot Q, bloc C (Q17) : attaques concurrentes sur un monde touché, sans condition (acceptée le 19 décembre 2026)

- **Décision** : la condition de NBL-D201 (`robot_clash_disturbed`) ne fait plus lever la résolution. Le conflit A4
  des attaques concurrentes (et l’attaque seule) se joue sur le monde **tel qu’il est au moment du conflit** :
  propriétaire, population et robotisation après le poids 5 (robots construits arrivés, émigrations, déchargements,
  captures) et après les tirs du poids 14 sur ses populations (« Résolution des conflits issus des attaques de robots »
  après tous les actes du poids 14, § VIII.1 p. 47). Code : `coloniser._robot_attack_conflict` (partagé avec le point
  de reprise) ; `robot_clash_disturbed` reste comme diagnostic, la résolution ne l’appelle plus.
- **Justification** : la condition protégeait le point de reprise, qui lisait la force du propriétaire à l’instantané ;
  le point de reprise recalcule désormais l’état du moment (NBL-D240), la condition n’a plus d’objet. R02 ne donne
  aucune exception pour un monde modifié plus tôt dans le tour.
- **Exemple** (`Q17DisturbedWorldTests`) : M construit 4 robots sur M0 (10 + 4 au poids 5), J en lance 20, K 4 : J
  garde 20 − 18 = 2 et prend M0. Avant : `attaques_robots_concurrentes_hors_tranche`.
- **Politique de version (NBL-D55)** : ne joue que sur un tour qui levait ; ailleurs, même calcul et même ordre.

## NBL-D238 — Lot Q, bloc C (Q18) : flotte vidée de ses VT après la transformation de tous ses VC (acceptée le 19 décembre 2026)

- **Décision** : la flotte lance ses robots (les VC transformés le sont « simultanément » aux tirs, § VI.5.1 p. 31)
  et reste vide (`flotte_vide` de son issue, NBL-D202) ; `attaque_robots_flotte_videe_hors_tranche` n’est plus levée
  par `_resolve_robot_attacks`. Le point de reprise admet `flotte_vide` avec des robots lancés si la flotte a perdu
  tous ses VT et si ses vaisseaux restants avant les pertes de VT sont exactement les VC transformés.
- **Atteignabilité** : aucune. R02 § VI.5.1 p. 31 : « ce sont les vaisseaux qui devaient se transformer en robots qui
  seront détruits en premier » ; la résolution détruit les VC avant les VT (`duel._damage_for_strength`) : une flotte
  dont les VT sont détruits a d’abord perdu tous ses VC, donc ne lance aucun robot. Le cas n’est atteint qu’en appel
  direct (`Q18EmptiedFleetTests`), aucune mesure ne le rencontre.

## NBL-D239 — Lot Q, bloc C (Q19) : bombe puis robots ; bombes concurrentes (acceptée le 19 décembre 2026)

- **Règle** : celle de NBL-D223. Code : `_check_orders` ne lève plus `bombes_concurrentes_hors_tranche`, ni
  `bombe_et_attaque_robots_hors_tranche` pour la bombe d’un joueur et l’attaque d’un autre (NBL-D101 : un même joueur
  lève toujours, refusé au dépôt). Les conflits des attaques de robots d’un monde bombé au même tour sont différés
  (`_resolve_robot_attacks(…, deferred=…)`, facultatif) et joués après `_resolve_bombs`
  (`_resolve_deferred_attacks`) sur le monde rasé : les robots survivants le prennent (`capture_robots`, limite de
  population 0, surpopulation au tour suivant). Bombes de plusieurs joueurs : chaque bombe est larguée et compte
  (`bombes_larguees`) ; `monde_bombe` une fois, au nom du joueur de la première flotte (ordre des identifiants) ; les
  destructions (populations, robots, industries, protections, MP) se partagent à parts égales entre les flottes
  (`bomb_shares` : `split_grouped_loss` à puissances égales, parties entières puis restes dans l’ordre des flottes),
  additionnées par joueur ; un groupe d’évènements `*_par_bombe` par joueur, de sa part ; points (Robotron +2,
  Empereur et Antiquaire −1) sur sa part.
- **Exemples** (`Q19BombTests`) : M bombe E0 (10 habitants), K y lance 8 robots : `monde_bombe` puis `capture_robots`
  de K, E0 à K avec 8 robots, limite 0. E0 (10 habitants, 5 VP, 3 industries, 20 MP) bombé par FK (K) et FM (M) :
  5 / 5 habitants, 3 / 2 VP, 2 / 1 industries, 10 / 10 MP ; 200 points de bombe chacun.
- **Politique de version (NBL-D55)** : un seul joueur sur le monde : chemin inchangé. Types d’évènements existants
  (plusieurs groupes `*_par_bombe` sur un même monde) ; format publié identique. NBL-D114 non utilisée.

## NBL-D240 — Lot Q, bloc C : point de reprise des points Q14 à Q19 (acceptée le 19 décembre 2026)

- **Poids 5** (`_checkpoint._valid_robot_emigration_clashes`, réécrit) : mondes rejoués = robots de plusieurs joueurs,
  robots et populations, humains arrivés sur un monde robotisé, sur tout monde. La capture par émigration n’est
  contrôlée que sur un monde neutre et sans robots ; le rejeu appelle `_humans_on_robots` puis
  `_resolve_robot_emigrations` (avec `neutral`, `meetings` et les robots construits, `_built_robots`) depuis le cadre
  qui précède « 5 » ; propriétaire et population au cadre « 5 », évènements filtrés exactement égaux aux blocs
  rejoués, chacun contigu et unique ; les populations tuées et leur part déchargée sont rendues au contrôle des points.
  `_derobotized_at_five` retire de la robotisation d’avant « 14 » les mondes vidés de leurs robots au poids 5. Un monde
  dont la robotisation change au poids 5 et que rien ne vise au poids 14 garde cette appartenance dans `robots`.
- **Poids 14** : `_world_at_attack` lit un monde bombé comme rasé ; `_valid_concurrent_robot_attacks` rejoue
  `_robot_attack_conflict` sur l’état du moment pour tout monde (sans condition), et exige le bloc du conflit après le
  dernier évènement de bombe ; `_valid_result_robot_attacks` admet `flotte_vide` avec robots lancés seulement si
  les vaisseaux restants sont les VC transformés (Q18) ; `_valid_result_robot_transforms` exige `robots_insuffisants_au_poids_6` sur un
  monde qui n’est plus robotisé ; `_valid_result_bombs` (nouveau) : sur un monde bombé par plusieurs joueurs, un seul
  `monde_bombe` (joueur de la première flotte, population d’avant « 14 » moins les tirs), et des évènements
  `*_par_bombe` exactement ceux de `bomb_shares`.
- **Contrefaçons refusées** (`point_de_reprise_incoherent`, `tests/test_lot_q_robots.py`) : Q14 : population sans
  les pertes du conflit, lecture séquentielle, perte retirée ou changée, monde vidé et retiré de `robots`, prise
  retirée ou réattribuée, propriétaire changé, populations tuées retirées ou réduites ; Q16 : tués et robots détruits
  changés, monde laissé dans `robots` après la victoire des humains, propriétaire changé ; Q17 : conflit lu sur les
  robots de l’ouverture, perte du propriétaire changée ; Q19 : conflit publié avant la bombe, monde laissé rasé et
  neutre, destructions toutes au premier largueur, partage inégal.
- **Niveau de confiance** : le combat du poids 14 reste lu (NBL-D226) ; les tirs sur les populations d’un monde visé
  sont lus de leurs évènements, comme en NBL-D228.

## NBL-D241 — Lot Q, bloc C : outils et mesures (acceptée le 19 décembre 2026)

- **Outils** (hors dépôt, `/tmp/q/ctools/`) : `run.sh` (mesures de résolution d’un côté), `fire_fuzz.py` (fuzz R9 de
  `test_robotron_tirs.run_fire_fuzz`), `fire_diff.py` (enregistre les tours du fuzz R9 sur la référence, les rejoue sur
  le candidat, et les reprend), `pa_trace.py` et `mi_trace.py` (première divergence d’une partie et levée de la
  référence qui la cause), `reprise.sh`. Aucun outil du dépôt modifié ; aucun double de test touché.
- **Mesures** : voir [Lot Q — bloc C](parite-depot-resolution.md#lot-q--bloc-c).

## NBL-D242 — Lot Q, bloc D (Q20) : flotte en guerre avec un ordre exclusif restée sur un monde croisé (acceptée le 19 décembre 2026)

- **Question** : NBL-D212 maintenait la levée d’un trajet croisé quand une flotte d’un autre camp, en guerre, restait
  sur un monde traversé avec un ordre exclusif (tir, tir conditionnel), parce que l’exclusivité d’un ordre refusé au
  poids 1 n’était pas lisible au point de reprise.
- **Lecture de R02** : § VII.1.5 p. 40 : les vaisseaux qui embusquent « ne doivent pas avoir eu d’ordre exclusif au
  même tour […] ne doivent pas avoir tiré ou avoir reçu d’ordre de tir conditionnel » ; la règle ne prête aucun autre
  effet à la traversée. Une telle flotte laisse donc passer le trajet.
- **Décision** : dans les profils à embuscade (`plan_fleet_ambushes`, paramètre facultatif `extended`, `_clear`), une
  flotte immobile dont un ordre exclusif est resté au lot après le poids 1 est tolérée sur un monde d’un trajet
  croisé, comme une flotte en paix (NBL-D211). L’exclusivité est celle du moteur : un ordre refusé au poids 1
  (`budget_du_poids_1_insuffisant`, publié comme issue et recalculé par `_valid_result_budget`, NBL-D160) est retiré
  du lot ; la flotte embusque alors comme une flotte sans ordre. Le refus est donc déjà publié de façon lisible :
  aucune donnée nouvelle.
- **Point de reprise** : `_valid_result_routes` rejoue `plan_fleet_ambushes` avec les ordres exclusifs du lot gelé
  moins ceux dont l’issue porte `budget_du_poids_1_insuffisant` (NBL-D249).
- **Contrefaçons refusées** : embuscade ajoutée par la flotte à ordre exclusif ; refus du poids 1 publié à tort pour
  son ordre (elle aurait alors embusqué).
- **Lien** : `tests/test_lot_q_trajets.py` (`ExclusiveOrderTests`), `tests/test_flottes_presentes.py`,
  `tests/test_trajets_lancables.py`.

## NBL-D243 — Lot Q, bloc D (Q21) : embuscade par plusieurs flottes (acceptée le 19 décembre 2026)

- **Règle** : celle de NBL-D223. Sur un monde traversé, toutes les auteures (flottes d’un ou plusieurs joueurs, et
  protections, NBL-D244) tirent ensemble sur la flotte traversante comme un tir concentré : puissances exactes
  additionnées, CAtt doublé, un seul arrondi, une seule défense (`duel.resolve_concentrated_ambush`) ; avec une seule
  auteure, le calcul est exactement `resolve_ambush_attack`. Sur plusieurs mondes traversés, les embuscades se
  suivent dans l’ordre du trajet, chacune sur la flotte laissée par la précédente ; une flotte vidée s’arrête au monde
  de l’embuscade (NBL-D167, profils de `combat_fallback_supported`), sinon `embuscade_flotte_detruite_hors_tranche`.
- **Publication** : types d’évènements existants. Pour chaque embuscade : `embuscade` au monde, puis les pertes VC, VT
  et MP, chacune partagée entre les auteures au prorata de leur puissance exacte (`split_grouped_loss`, NBL-D60),
  un évènement `perte_*_embuscade` par auteure dont la part n’est pas nulle, dans l’ordre des identifiants ; l’auteure
  d’une perte est une flotte ou, pour des protections, le monde (NBL-D244). Un trajet peut publier plusieurs
  `embuscade`. L’embuscade d’une seule flotte sur un seul monde garde exactement son format.
- **Points** : aucun profil ne compte les vaisseaux détruits par une embuscade de flotte (inchangé) ; la part de
  NBL-D60 ne sert qu’à la publication. Exception : les protections d’un Robotron (NBL-D244).
- **Restent levés** : flotte neutre parmi les auteures (`embuscade_multiple_ou_neutre_hors_tranche` : le joueur
  neutre n’a pas de niveau d’ATT), trajet qui revisite son départ ou son arrivée
  (`embuscade_revisite_extremite_hors_tranche`), flotte vidée sans `combat_fallback_supported`.
- **Limite (rédaction corrigée après la revue du lot Q)** : la levée de l’embuscade neutre n’est pas une règle de
  R02 mais une limite de la tranche. R02 § VII.2 p. 41 dit au contraire que le joueur neutre « ne se défend jamais.
  Cependant, il fera des embuscades avec ses vaisseaux » : une flotte neutre embusque. La levée est maintenue (aucun
  niveau d’ATT du joueur neutre n’est fixé par R02 ni tranché ici) ; l’embuscade neutre reste à faire dans un futur
  profil, avec l’arbitrage de ce niveau.
- **Code** : `_ambush_turn._plan` (avec `extended`), `_strike`, `AmbushLeg`, `Ambush.legs`, `route_trail` (évènements
  du trajet, partagés par la résolution et le point de reprise).
- **Contrefaçons refusées** (`tests/test_lot_q_trajets.py`, `ConcentratedAmbushTests`) : toute la perte imputée à une
  seule auteure, part réduite ou augmentée d’une unité, auteure passée en paix, embuscade retirée, auteures de deux
  mondes échangées.

## NBL-D244 — Lot Q, bloc D (Q22) : protections d’un monde traversé (acceptée le 19 décembre 2026)

- **Règle** : celle de NBL-D223. Les VI et VP d’un monde traversé, d’un autre joueur que la flotte traversante,
  embusquent comme des vaisseaux en guerre (R02 § VII.1.5 p. 40 : « Les VI du monde 463 ont fait une embuscade » ;
  § III.5.1 p. 10 : « Il n’existe aucune différence (mise à part leur dénomination) entre les VI, VP et VC ») : force
  d’un VC par protection, au niveau ATT de leur propriétaire, sans cargaison ; avec les flottes du monde, un seul tir
  concentré (NBL-D243). Sauf `Z m` de leur propriétaire, alliance déclarée par lui envers le joueur traversant, ou
  ordre exclusif des protections (aucun ordre de tir des VI ou VP n’existe dans les profils : cas vide). Les
  protections comptées sont celles d’après les tirs du poids 14, donc celles construites au poids 3 du même tour
  (NBL-D210).
- **Profils** : à embuscade (`plan_fleet_ambushes`, `extended`) ; et, nouveau, les profils sans embuscade de flotte de
  `crossed_routes_supported` (garde NBL-D70 `robotron-combat/1` et successeurs, `cargaison-populations/1` à `/3` ;
  chaîne `trajet-ordinaire/1` à `pilote-ordinaire/4`, `robotron-destructions/1`) : `transit_outside_slice`
  (paramètre facultatif `exclusive`) ne compte plus ces protections et `_ambush_turn.plan_shield_ambushes` les fait
  embusquer. Une protection d’un Robotron (profils de `robotron_destructions_supported`) lui rapporte 2 points par VC
  ou VT détruit (R02 § VI.5 p. 31, comme NBL-D67 et NBL-D69 ; trace interne `destruction_du_robotron`, d’unité le
  monde).
- **Restent levés** : protections d’un monde neutre (`interaction_en_trajet_hors_tranche`) ; hors de
  `crossed_routes_supported` (Missionnaire, Explorateurs, maillons non lançables) ; trajet qui revisite le monde
  protégé à son départ ou à son arrivée.
- **Limite (rédaction corrigée après la revue du lot Q)** : la première rédaction justifiait la levée sur un monde
  neutre par « le joueur neutre ne se défend jamais » (§ VII.2 p. 41). C’est une lecture partielle : la même phrase
  poursuit « Cependant, il fera des embuscades avec ses vaisseaux », et les VI et VP sont des vaisseaux (§ III.5.1
  p. 10). La levée n’est donc pas une règle mais une limite de la tranche (le joueur neutre n’a pas de niveau d’ATT
  tranché) ; elle est maintenue, et l’embuscade neutre (flottes et protections) reste à faire dans un futur profil
  (même limite que NBL-D243).
- **Portée dans les profils sans embuscade de flotte** : dans les profils de `crossed_routes_supported` qui n’ont pas
  `fleet_ambush_supported` (garde NBL-D70, `cargaison-populations/1` à `/3`, chaîne `trajet-ordinaire/1` à
  `pilote-ordinaire/4`, `robotron-destructions/1`), la règle n’est appliquée qu’aux protections
  (`plan_shield_ambushes`) : une flotte en guerre d’un autre camp sur un monde traversé n’y embusque pas, le trajet
  lève comme avant (`transit_outside_slice`, flotte en paix tolérée, NBL-D211).
- **Dépôt** : inchangé. Les protections publiées d’un autre camp restent refusées au dépôt (NBL-D156) ; ce refus
  devient excessif dans les profils de la règle (limite, bloc E).
- **Point de reprise** : `_valid_result_routes` rejoue `plan_fleet_ambushes` ou `plan_shield_ambushes` sur les
  protections recalculées depuis l’instantané et le lot gelé (Q13, NBL-D231).
- **Contrefaçons refusées** : embuscade des protections retirée, perte imputée à une flotte au lieu du monde, VI et VP
  effacés des cadres, perte des protections retirée d’une embuscade concertée.

## NBL-D245 — Lot Q, bloc D (Q24) : annulation d’embuscade `Z m` sur un monde d’un trajet croisé (acceptée le 19 décembre 2026)

- **Question** : `_clear` (lots M et O) faisait lever tout trajet croisé dont un monde traversé portait une `Z m`
  (NBL-D208, NBL-D213, NBL-D214).
- **Lecture de R02** : § VII.1.5 p. 40 et § VII.3.5 p. 43 : « tous les vaisseaux s’y trouvant, VI, VP, VC et VT
  reçoivent l’ordre de laisser passer tout le monde ». Le croisement n’est pas une interaction (NBL-D208).
- **Décision** : avec `extended`, un monde annulé d’un trajet croisé se traite comme hors croisement : `_plan` y
  applique la règle existante de `Z m` (possession au poids 14, sinon
  `annulation_embuscade_possession_changee_hors_tranche` ; une flotte d’un tiers en guerre, sans ordre exclusif ni
  alliance, lève `annulation_embuscade_forces_tierces_hors_tranche`, inchangé), et les flottes du déclarant y sont
  tolérées par `_clear`.
- **Contrefaçon refusée** : embuscade ajoutée sur le monde annulé.

## NBL-D246 — Lot Q, bloc D (Q25) : flotte d’un autre camp présente sur un monde traversé, profils sans embuscade (acceptée le 19 décembre 2026)

- **Question** : dans les profils sans embuscade de flotte de `crossed_routes_supported`, une flotte d’un autre camp
  présente sur le monde traversé avant les déplacements faisait lever, même en paix, vide ou sur le départ (Limites
  de K).
- **Lecture de R02** : seule une flotte en guerre, immobile, sans ordre exclusif embusque (§ VII.1.5 p. 40 ; § VII.3.4
  p. 43 : « Une flotte en paix ne fait pas d’embuscade ») ; R02 ne prête aucun autre effet à la traversée ; une
  flotte sans vaisseau ne tire pas.
- **Décision** : `transit_outside_slice` (paramètre facultatif `exclusive`, passé seulement dans ces profils) ne compte
  plus une flotte sans vaisseau après les tirs, en paix (posture du poids 14), qui part (mouvement), ou dont un ordre
  exclusif est resté au lot. Une flotte en guerre, immobile, sans ordre exclusif lève toujours : elle ferait
  l’embuscade que ces profils n’ont pas (introduire l’embuscade de flotte dans ces profils est hors du bloc).
- **Point de reprise** : `_valid_result_routes` rejoue `transit_outside_slice` avec les mêmes paramètres ;
  `_valid_crossed_routes` ne refuse plus, sur un trajet croisé, que la flotte qui aurait fait lever.
- **Contrefaçons refusées** : flotte en paix ou partie passée en guerre et restée aux cadres.
- **Dépôt** : inchangé ; le refus au dépôt d’un trajet par un monde où une flotte d’un autre camp est publiée
  (NBL-D156) devient excessif pour une flotte en paix ou vide (limite, bloc E).

## NBL-D247 — Lot Q, bloc D (Q26) : porteur de trésor pris en embuscade (acceptée le 19 décembre 2026)

- **Question** : `advance_treasure_orbit` refusait toute embuscade d’une flotte qui porte un trésor
  (`contenant_de_tresor_non_statique`, Limites de P8).
- **Lecture** : l’embuscade est un tir gratuit (§ VII.1.5 p. 40) ; les profils des trésors traitent déjà la perte de
  coques sous le feu (`accept_treasure_fleet_depletion`) : les pièces n’occupent aucune place (D14), restent à bord, et
  une flotte vidée devient une enveloppe attribuable selon D15.
- **Décision** : là où le trajet d’un porteur est admis (`treasure_ambush_supported`, égal à
  `treasure_route_supported`), l’embuscade avance le repère du support (propriétaire, monde d’arrivée ou de
  l’embuscade, VC et VT survivants) ; un porteur vidé, immobilisé au monde de l’embuscade (NBL-D167), est ajouté aux
  enveloppes attribuables (tous ces profils ont `treasure_fleet_depletion_supported`).
- **Point de reprise** : l’embuscade est recalculée par `_valid_result_routes` ; le catalogue et les porteurs par
  `_valid_result_treasures` (inchangé).
- **Contrefaçon refusée** : embuscade retirée du trajet du porteur.

## NBL-D248 — Lot Q, bloc D (Q23) : tir sur des protections absentes (acceptée le 19 décembre 2026)

- **Question** : un tir sur les protections d’un monde qui n’en a plus aucune au poids 14 (retirées par transfert ou
  conversion, ou prises par un autre tir) levait `protections_absentes_hors_tranche` (combinaison observée en
  mi-partie, revue du lot K).
- **Décision** : comme NBL-D164, le tir est sans effet : issue non appliquée, motif existant `cible_vide`, aucun
  `tir_protections` ni perte ; l’agression demeure (tirs conditionnels déclenchés, § VII.1.3). Dans un groupe de tirs
  concentrés sur un monde vide, chaque tir est `cible_vide`. Tous profils dotés du tir sur protections
  (`plan_protection_shots`, paramètre facultatif `idle`). Un tir sans effet ne rend pas le monde « visé » pour
  `traversee_monde_vise_hors_tranche`.
- **Point de reprise** (`_checkpoint._valid_protection_fire_idle`, nouveau) : monde du tireur au cadre qui précède
  « 14 » (et à l’instantané) ; ses VI et VP à ce cadre égaux à ceux que donnent l’instantané et le lot gelé
  (`_protections_before_fourteen`) ; `cible_vide` si et seulement si ils sont nuls ; issue unique, non appliquée,
  au joueur et au poids de l’ordre, sans `tir_protections` ni perte de ce tireur.
- **Contrefaçons refusées** : VI ajoutés aux cadres d’un monde vide ; issue `cible_vide` passée appliquée ;
  `cible_vide` publié pour un tir réel.

## NBL-D249 — Lot Q, bloc D : point de reprise commun, politique de version, outils et mesures (acceptée le 19 décembre 2026)

- **Point de reprise** : `_valid_result_routes` (NBL-D225) appelle les fonctions de la résolution avec les mêmes
  paramètres (`extended`, `exclusive`, `plan_shield_ambushes`) et compare la trajectoire de `route_trail` ; il exige
  en outre qu’une flotte armée d’un monde traversé, au cadre qui précède « 14 », vienne de l’instantané ou d’un ordre
  du lot gelé qui la nomme (une flotte plantée dans les cadres pouvait sinon devenir une auteure muette d’une
  embuscade concertée, ou une flotte tolérée). `_valid_crossed_routes` délègue désormais à `_valid_result_routes` les
  flottes restées, les `Z m` et les embuscades des trajets croisés (contrôles de NBL-D211 à NBL-D214 retirés, car
  refaits par la fonction de la résolution) et garde les issues, les sauts des mouvements non pris en embuscade et
  l’auteur des tirs (NBL-D209).
- **Politique de version (NBL-D55)** : correction sur place. Chaque règle ne joue que là où le profil levait
  (`interaction_en_trajet_hors_tranche`, `embuscade_multiple_ou_neutre_hors_tranche`,
  `protections_absentes_hors_tranche`, `contenant_de_tresor_non_statique`) ; un tour résolu avant le bloc ne change
  pas (différentiel). NBL-D114 n’est pas utilisée. Paramètres nouveaux tous facultatifs (`extended`, `exclusive`,
  `idle`), transmis seulement dans leurs profils ; aucun double de `BlockadeWindow`, `plan_piracy` ou `_apply_piracy`
  n’est touché. Format publié : types d’évènements et motifs existants ; nouveautés de contenu documentées en
  NBL-D243 (plusieurs pertes d’embuscade par genre, auteure monde, plusieurs embuscades par trajet), NBL-D244
  (embuscades dans des profils sans embuscade de flotte) et NBL-D248 (`cible_vide` sur un tir de protections).
  Dépôt inchangé (NBL-D70 : aucun lot accepté ne lève de plus, la résolution ne fait que lever moins).
- **Outils** : `tests/parite_fuzz.py` : `before_d` (retiré aussi par `before_p8` et la chaîne du lot P), `D_CODES`,
  `d_rule_played`, `--seul-d`, `--reprise-d` ;
  `tests/tours_combines_mesure.py` : `CODES_D`, et `parties … --traces` fait avancer la partie sous `before_d` (seuls
  les tours mesurés suivent le bloc), pour que référence et candidat jouent les mêmes parties ; hors dépôt (`/tmp/q/tools/`) : `classer_d.py` (classement des
  levées de trajet par cause), `compter_levees.py` (levées par motif d’un outil), `find_d.py` (cas du bloc D dans les
  galaxies de `parite_fuzz`).
- **Mesures** : voir [Lot Q — bloc D](parite-depot-resolution.md#lot-q--bloc-d).

## NBL-D250 — Lot Q, bloc E : dépôt, politique de relâchement et mesures (acceptée le 19 décembre 2026)

- **Périmètre** : points Q27 à Q39 de l’inventaire (refus excessifs et fuites du dépôt) et le relâchement de NBL-D156
  rendu possible par le bloc D (NBL-D242 à NBL-D249), qui rejoint Q37. Seul le dépôt change (`knowledge.validate`,
  donc l’aperçu ; `GameTurns.submit` ; garde `_combat_guard.combat_guard`) ; aucun fichier de la résolution ni du
  point de reprise n’est touché.
- **Règle de relâchement (NBL-D70)** : un refus n’est relâché que pour un sous-cas isolé où la résolution ne lève
  jamais seule, au tour du lot comme aux trois tours suivants sans ordre ; l’information cachée (ordres d’autrui,
  mondes non observés, posture et alliances des flottes d’autrui) reste l’exception connue. Chaque relâchement est
  mesuré par `tests/gardes_mesure.py` : lots nouvellement acceptés (lignes « (nouveau) code », dépôt d’avant rétabli
  par `parite_fuzz.before_e`) et leurs levées, qui restent à 0 hors information cachée. Pour une fuite (Q33, Q34,
  Q36, Q39), le dépôt refuse ce que la résolution lèverait.
- **Décisions** : Q37 et NBL-D156 relâchés en partie, deux fuites de NBL-D156 fermées (NBL-D251) ; fuites Q33 et Q34 fermées hors garde (NBL-D252,
  NBL-D253) ; Q29 relâché (NBL-D254) ; Q35 : écart accepté (NBL-D255) ; Q38 (NBL-D256) ; Q36 (NBL-D257) ; Q30
  (NBL-D258) ; Q28 (NBL-D259) ; Q27 relâché pour les conflits de chargement de la garde seulement (NBL-D260) ; Q31
  (NBL-D261) ; Q39 : fuite déjà fermée depuis P8, constat et test (NBL-D253).
- **Q32 (main-d’œuvre d’une mine robotisée) : laissé en l’état.** La garde (NBL-D196) protège l’invariant de
  l’instantané NBL-D76 (`mine_robotisee_main_d_oeuvre_hors_tranche`). Contournée, elle lève réellement (mesure
  `tout 11 60` : 96 refus, 76 excessifs, 18 levées réelles ; candidat : 105, 84, 18) ; les levées et les refus
  excessifs passent par les mêmes formes de lot (industries ou robots construits, transformés ou émigrés sur la
  mine), et l’invariant porte sur la capacité minière des tours suivants (jusqu’à 10) : aucun sous-cas sûr n’a été
  isolé par la mesure dans le bloc. Un refus excessif vaut mieux qu’une levée ; à reprendre avec une mesure dédiée.
- **Politique de version (NBL-D55)** : correction sur place du dépôt, comme P6 et le lot G. Un lot désormais accepté
  était refusé : il n’existe dans aucune partie jouée ; un lot désormais refusé
  levait à la résolution (Q33, Q34, monde propre protégé, émigration bloquable). La résolution des tours acceptés est
  identique (différentiel). Format publié inchangé :
  codes de refus existants (`interaction_en_trajet_hors_tranche`, `up_au_dela_du_plafond`,
  `niveau_ali_hors_tranche`, `dep_insuffisant`) ; `PlayerTurn` gagne deux champs facultatifs internes
  (`fiche_role`, `fiche_car`, NBL-D257). Paramètres nouveaux tous facultatifs (`preview(own_role=, own_car=)`,
  `render_draft(fiche_role=, fiche_car=)`) ; les doubles de `BlockadeWindow`, `plan_piracy` et `_apply_piracy` ne
  sont pas touchés.
- **Outils** : `tests/parite_fuzz.py` : `before_e` (dépôt d’avant le bloc, par fonctions auxiliaires remplacées) ;
  `tests/gardes_mesure.py` : familles `parite` et `parite-pirates` (galaxies de `parite_fuzz`, dépôt par le vrai
  `GameTurns.submit`, codes de P6 contournables), `dxr` (galaxies de `test_robotron_cargaison.robot_state`, « D x R »
  chez autrui), option `--avant-e`, lignes « (nouveau) code ». Hors dépôt : `/tmp/q/e_tools/fuzz_diff.py` (galaxies
  de `parite_fuzz` jouées avec et sans `before_e`, taux de refus par ordre).
- **Mesures** : voir [Lot Q — bloc E](parite-depot-resolution.md#lot-q--bloc-e).

## NBL-D251 — Lot Q, bloc E (Q37, NBL-D156) : trajet par un monde protégé ou occupé, relâché là où la résolution résout (acceptée le 19 décembre 2026)

- **Question** : depuis le bloc D, les VI et VP d’un autre joueur non neutre embusquent la flotte qui traverse leur
  monde (NBL-D244), une flotte vidée s’arrête (NBL-D167), et une flotte vide, en paix, partante ou à ordre exclusif
  ne fait plus lever dans les profils sans embuscade de flotte (NBL-D246). Le dépôt refusait encore ces trajets
  (NBL-D156), et la traversée concertée (Q37 : « Z m » ou protections retirées au même tour).
- **Relâché (protections)**, `knowledge.shield_transit_tolerated`, au dépôt (`_author_parity`) et dans la garde :
  profil de `crossed_routes_supported` et de `combat_fallback_supported` ; monde observé au tour, à un autre joueur
  (jamais neutre), que l’ouverture ne peut pas vider (`lowest_population` positive : il reste à son propriétaire au
  poids 14 sans ordre d’autrui) ; trajet qui ne revisite ni son départ ni son arrivée ; flotte sans population, robot,
  converti ni bombe publiés et sans autre ordre propre que le trajet et sa posture (seuls des apports de vaisseaux
  peuvent la viser) ; aucun autre ordre du lot sur ce monde (sujet, cible, arrivée, flotte propre en orbite). Q37 est
  couvert dans ce sous-cas : « Z m » (NBL-D245), retrait des protections ou embuscade, la résolution résout.
- **Relâché (flotte publiée vide)** : dans les profils de `crossed_routes_supported` sans embuscade de flotte, une
  flotte d’un autre camp publiée sans vaisseau, qu’aucun ordre du lot ne vise, ne fait plus refuser
  (`knowledge.transit_fleet_armed`) ; un ordre d’autrui qui la renforce est une information cachée.
- **Reste refusé** : monde neutre protégé (lève toujours) ; monde que l’ouverture peut vider ; profils hors des
  trajets croisés (chaîne du Missionnaire, Explorateurs, maillons non lançables) ; trajet qui revisite une extrémité
  (`embuscade_revisite_extremite_hors_tranche` : le premier candidat, sans cette condition, a fait lever un lot sur
  93) ; flotte qui transporte des populations ou une bombe (`cargaison_populations_et_perte_de_vaisseaux_hors_tranche`,
  `bombe_flotte_videe_hors_tranche` si l’embuscade la vide) ; autre ordre sur le monde ou sur la flotte ; flotte
  d’un autre camp publiée armée, en paix ou alliée comprise : posture et alliances d’autrui ne sont pas publiées, le
  dépôt ne peut pas distinguer une flotte en paix (tolérée) d’une flotte en guerre immobile (lève, NBL-D246).
- **Fuite fermée** : un monde propre protégé que l’ouverture peut vider redevient neutre ; ses protections font alors
  lever la traversée. Le dépôt hors garde ne le refusait pas (la garde le faisait déjà) ; il le refuse désormais
  (`knowledge.own_shield_may_turn_neutral`, même code).
- **Fuite fermée (exception de NBL-D156)** : un monde neutre protégé où l’auteur émigre n’était pas compté, l’auteur
  devant le prendre au poids 5. Dans un profil à posture de guerre, une flotte d’un autre camp publiée avec des
  vaisseaux sur le monde de départ peut le bloquer au poids 1 (posture non publiée) : l’émigration est refusée d’un
  motif, le monde reste neutre et le trajet lève. Trouvé par le différentiel du fuzz (galaxie 221 de
  `parite_fuzz.py --base=99`, `mines-conventions/1`), où seule une flotte vide relâchée masquait la fuite. L’exception
  exige désormais une émigration que le blocage ne peut pas refuser (`knowledge.emigration_may_be_blocked`) ; le
  déchargement de populations, sans budget, garde l’exception.
- **Lien** : `ShieldTransitTests`, `EmptyForeignFleetTests` (`tests/test_lot_q_depot.py`).

## NBL-D252 — Lot Q, bloc E (Q33) : plafond de recherche d’après la fiche, hors garde (acceptée le 19 décembre 2026)

- **Question** : hors garde, `knowledge.validate` ne refusait que le plafond DEP, d’après le niveau publié ; ATT,
  DEF, RAD, CAR et ALI n’avaient qu’une condition, et la base lève `up_au_dela_du_plafond` (`_research_turn._allocate`)
  quand le total investi dépasse la tranche (fuite).
- **Décision** : `GameTurns.submit` appelle, dans tout profil de `research_supported` hors garde (la garde le fait
  déjà), `_combat_guard.fiche_research_refusals` : la règle de la base (`_allocate`) sur la fiche du joueur (niveau
  et crédit), pour toutes les technologies raccordées ; et `dep_insuffisant` pour un trajet plus long que le DEP
  atteint après la recherche du lot (le contrôle de `validate` n’utilisait que le niveau publié, sans le crédit).
  Mêmes codes que la base. La recherche est supposée exécutée en entier : une dépense refusée au poids 1 ne peut que
  rendre le refus excessif.
- **Aperçu** : inchangé (il ne lit pas la fiche) ; ces refus n’apparaissent qu’au dépôt.
- **Lien** : `ResearchFicheTests`.

## NBL-D253 — Lot Q, bloc E (Q34, Q39) : ALI au-delà du niveau 1 refusé partout ; protections mixtes hors garde (acceptée le 19 décembre 2026)

- **Q34, question** : sans `ali_intelligence_supported`, la base lève `niveau_ali_hors_tranche` dès que la recherche
  porte l’ALI au-delà du niveau 1 (`_research_turn.advance_research`) ; seule la garde le refusait au dépôt.
- **Options** : refuser partout ; ou rendre l’ALI au-delà de 1 sans effet. R02 § IV.3.6 p. 18 donne un effet à chaque
  niveau (défense au niveau 2, attaque au niveau 3, contre-espionnage à partir du niveau 4) : un niveau « sans effet »
  inventerait une règle et changerait la résolution (NBL-D55).
- **Décision** : refuser partout, au dépôt, avec le code de la base (`fiche_research_refusals`, NBL-D252). Fuite
  mesurée fermée : 4 lots acceptés levaient (`parite 11 400`), 3 avec le Pirate ; 0 après.
- **Q39, constat** : depuis P8 (NBL-D163, NBL-D168), tous les profils dotés du tir sur les protections ont
  `combat_fallback_supported` : la base répartit les VI et VP versés par le lot selon D12, sans lever
  (`repartition_protections_mixtes_hors_tranche` ne peut plus être levée dans ces profils). La limite « protections
  mixtes créées par le lot » est sans objet ; aucun code ne change. Test : `LotMadeMixedProtectionsTests` (lot qui
  verse des VI et des VP puis tire, résolu sur quatre tours sans levée).

## NBL-D254 — Lot Q, bloc E (Q29) : tirs concentrés sur les protections dans les profils lançables (acceptée le 19 décembre 2026)

- **Question** : depuis NBL-D168, la base additionne plusieurs tirs sur les protections d’un même monde dans tous
  les profils de `combat_fallback_supported` ; le dépôt ne les acceptait que dans les profils de la garde (NBL-D192).
- **Décision** : `tirs_concentres_protections_hors_tranche` n’est plus refusé que hors de `combat_fallback_supported`
  (`knowledge.concentrated_protection_fire_refused` ; aucun profil doté du tir aujourd’hui). Profils lançables
  concernés : v1, v6, v7, `rapport-chargements-mp/1`, `missionnaire-penalites/1` et antérieurs.
- **Différentiel des profils lançables** : un lot nouvellement accepté contient deux tirs sur les mêmes protections ;
  il était refusé, donc absent de toute partie jouée ; sa résolution est celle de NBL-D168, déjà en place.
- **Lien** : `ConcentratedProtectionFireTests` ; `test_gardes_relachees.ConcentratedProtectionFireTests` adapté.

## NBL-D255 — Lot Q, bloc E (Q35) : crédit de recherche non publié, écart accepté (acceptée le 19 décembre 2026)

- **Question** : un refus `up_au_dela_du_plafond` ou `dep_insuffisant`, suivi d’une acceptation, encadre pour le
  joueur son propre crédit de recherche, que le rapport ne publie pas.
- **Options** : accepter l’écart ; ou publier le crédit.
- **Décision** : accepter l’écart. Le crédit est une donnée propre du joueur, qu’il peut recalculer de ses propres
  ordres ; aucun autre joueur n’apprend rien. R02 § IV.3 p. 15 publie d’ailleurs le crédit (« DEPlacement : 4
  (+4/10) ») : sa publication est la cible, mais c’est un nouveau format publié, reporté avec R4 (profil 7 classes).
  Les refus fondés sur la fiche ajoutés par NBL-D252 et NBL-D253 étendent l’écart aux autres technologies, au même
  titre.

## NBL-D256 — Lot Q, bloc E (Q38) : MEVA du poids 12 déduite avant un trajet (acceptée le 19 décembre 2026)

- **Question** : le contrôle de trajet de NBL-D156 ne déduisait pas les VC qu’une MEVA du poids 12 retire à la flotte
  avant son déplacement du poids 14 (`explorateur-meva/1`) : refus excessif d’un ordre sans effet (la flotte vidée
  reste en orbite).
- **Décision** : là où les VC de la flotte au poids 12 sont exacts (profils sans posture de guerre,
  `certain_builds`), les MEVA de la flotte (`knowledge.meva_before_route`) sont déduites quand leur total tient dans
  ces VC au plus bas (R02 § VI.6.2 p. 33-34 : « On peut réaliser toutes les MEVA possibles en un seul tour » ; la
  résolution n’exécute une MEVA que si les VC suffisent). Sinon, rien n’est déduit, comme avant.
- **Lien** : `MevaRouteTests`.

## NBL-D257 — Lot Q, bloc E (Q36) : le brouillon web lit la classe et la CAR de la fiche (acceptée le 19 décembre 2026)

- **Question** : l’aperçu du brouillon, qui ne lisait que le rapport, gardait au tour 1 la condition
  `cout_classe_non_publie` et le bas de la fourchette du coût des industries (NBL-D104), et la place des VT sans la
  CAR (NBL-D157) : il acceptait un lot que le dépôt refusait.
- **Décision** : `PlayerTurn` porte `fiche_role` et `fiche_car` (fiche du joueur, données propres, dans tout
  profil ; `own_role` reste limité aux profils qui l’offraient) ; `knowledge.preview(own_role=, own_car=)` les passe à
  `validate`, comme le dépôt ; le brouillon (`_draft_html.render_draft`, `_draft_web`, `web.py`, `_deposit_web.py`)
  les transmet. Aucun affichage nouveau.
- **Reste** : l’aperçu ne lit toujours pas le crédit de recherche (NBL-D252, NBL-D255) : ces refus n’apparaissent
  qu’au dépôt.
- **Lien** : `DraftFicheTests`.

## NBL-D258 — Lot Q, bloc E (Q30) : bombe impossible au poids 15, sans refus (acceptée le 19 décembre 2026)

- **Question** : la garde refusait `vc_de_bombe_insuffisants` (VC au pire cas sous 25) alors que la base, quand les VC
  manquent au poids 15, refuse la construction d’un motif d’issue (`vc_insuffisants_au_poids_15`), sans lever.
- **Décision** : quand même au plus haut (VC publiés et tous les apports propres du lot : constructions, transformations,
  transferts entrants ; sans aucun retrait) la flotte n’atteint pas 25 VC (`_combat_guard.bomb_build_idle`), l’ordre
  est sans effet et n’est plus refusé. Entre les deux bornes (VC au plus haut ≥ 25, au plus bas < 25), le refus demeure :
  la construction peut réussir et vider la flotte (`bombe_flotte_videe_hors_tranche`) ou partir chargée.
- **Lien** : `BombBuildTests`.

## NBL-D259 — Lot Q, bloc E (Q28) : monde pris à coup sûr par un « D x R » (acceptée le 19 décembre 2026)

- **Question** : NBL-D144 refusait les transferts de VC vers les VP ou les VI d’un monde disputé par un « D x R »,
  même quand la prise est certaine (« un resserrement reste possible plus tard »).
- **Décision** : `knowledge.robot_landing_certain` : la prise est certaine quand R dépasse les robots publiés (monde
  robotisé) ou 4 R la population publiée (monde humain), R au plus bas : quantité explicite bornée par les robots
  portés, flotte sans autre ordre que le « D x R » et les transferts admis, aucun autre ordre du lot qui vise ce monde
  (émigration, déchargement, autre flotte). Le monde est alors à l’auteur au poids 11 : « F_f T x VC VP » et
  « F_f T x VC VI » (`ROBOT_LANDING_SAFE_IF_TAKEN`) ne sont plus refusés. Le tir sur ses protections reste refusé
  (son propre monde : `protections_non_admissibles_au_poids_14`).
- **Lien** : `test_robotron_cargaison` adapté ; mesure `dxr`.
- **Corrigée par NBL-D265** (revue du lot Q) : l’hypothèse « les ordres cachés du propriétaire ne peuvent que
  réduire » est fausse depuis le bloc C (NBL-D234) : une arrivée d’un autre joueur au poids 5 (émigration de robots
  ou de populations, déchargement), ou des robots construits au poids 3 par le propriétaire (NBL-D266), rejoint le
  conflit. La prise n’est plus tenue pour certaine que si aucune arrivée de ce type n’est possible d’après le rapport
  publié ; le relâchement ne vaut plus que pour de rares lots (`dxr 4242 3000` : 242 → 1 lot nouvellement accepté
  par rapport au dépôt d’avant le bloc E).

## NBL-D260 — Lot Q, bloc E (Q27) : bornes de P6 ; conflits de chargement de MP de la garde (acceptée le 19 décembre 2026)

- **Mesure des bornes de P6 hors garde** (`parite 11 400`, dépôt réel, contournement) : `quantite_chargement_mp_hors_tranche`
  (NBL-D157) 184 refus, 0 excessif ; `surpopulation_a_l_arrivee` (NBL-D158) 62 refus, 0 excessif. Aucun sous-cas
  excessif : rien n’est relâché dans `knowledge.validate`.
- **Garde** : `quantite_chargement_mp_hors_tranche` 1 472 refus, 89 excessifs, 1 297 levées réelles : laissé.
  `conflit_chargement_mp_hors_tranche` (plusieurs chargements sur un même monde, sans partage) : relâché dans le
  sous-cas `_combat_guard.loads_share_stock` : quantités toutes explicites et positives, chacune dans la place au
  plus bas de sa flotte, et total dans le stock au plus bas (MP publiées moins toutes les dépenses du lot sur ce
  monde). `plan_mp` ne lève que si le total dépasse le stock. Un chargement sans quantité reste refusé.
- **Reste** : les autres bornes de P6 (VC et VT reçus au poids 11 ignorés, CAR investie non comptée, émigrants que P7
  peut retenir) ; leurs refus excessifs sont rares au regard des levées réelles.
- **Lien** : `SharedMpLoadTests`.

## NBL-D261 — Lot Q, bloc E (Q31) : budget sous blocage, dépendance resserrée (acceptée le 19 décembre 2026)

- **Question** : NBL-D193 tenait pour dépendant d’une dépense refusée au poids 1 tout ordre d’une flotte de l’orbite.
- **Décision** : `_combat_guard._budget_dependents` ne retient plus que les ordres dont le sujet ou la cible est le
  monde (conversion des VI, transferts et sondages de ses VI et VP, robots, arrivées), les ordres sur une flotte
  qu’une dépense renforce ou qui y reçoit des vaisseaux, et, comme avant, toute émigration ou recherche parmi les
  dépenses. Les ordres des autres flottes de l’orbite (posture, tir, déplacement, chargement) ne lisent ni les VI, VP,
  robots ou industries construits, ni les vaisseaux d’une flotte renforcée ; une dépense refusée ne laisse que plus de
  MP au monde. `_combat_guard.budget_dependents_narrowed` (rendu faux par `before_e`) garde l’ancien critère pour la
  mesure.
- **Lien** : `BlockadeBudgetDependentsTests`.

## NBL-D262 — Lot Q, bloc F (Q40) : le brouillon propose tous les ordres du moteur (acceptée le 19 décembre 2026)

- **Constat (inventaire)** : sept actions du moteur n’étaient pas admises par le brouillon (`drafts.DRAFT_ACTIONS`) et
  ne se déposaient qu’en ordres structurés : `SUPPRESS_AMBUSH` (« Z m », M10d), `DECLARE_JIHAD` (« J:j », M7),
  `EMIGRATE_CONVERTS` et `EMIGRATE_POPULATIONS` (« E x C », « E x P », M4), `UNLOAD_PC` (« F_f D (x) PC », M5),
  `FIRE_POPULATIONS` et `FIRE_INDUSTRIES` (« F_f * P », « F_f * I », R9). Quatre autres (« C x C », « D x C »,
  « C x P », « D x P », C5) étaient admises au formulaire sans jamais être proposées par `drafts.choices`. Les
  libellés de « Z m » et « J:j » manquaient, et six conditions de l’aperçu n’avaient pas de texte : un aperçu
  contenant « Z m », « J:j », « E x C » ou « E x P » échouait (`KeyError`).
- **Décision** : `drafts.choices` propose ces onze ordres d’après le seul rapport publié, avec les mêmes prédicats de
  profil que le dépôt (`action_supported`) : « E x C » (convertis publiés) et « E x P » depuis son monde non robotisé
  vers un monde lié ; « Z m » sur son propre monde ; « F_f D (x) PC » pour une flotte qui porte des MP, sur tout
  monde ordinaire (NBL-D56) ; « F_f * P » et « F_f * I » d’une flotte non vide en orbite du monde d’un autre
  joueur, vu au tour et non minier, et pour le Missionnaire seulement là où ses tirs sont admis (M6) ; la cargaison
  du lot C5 sur son propre monde ordinaire et humain (« C x C » au seul Missionnaire, ses propres convertis) ;
  « J:j » au Missionnaire, vers un joueur rencontré (NBL-D62). Ce sont des propositions : le serveur confronte
  chaque saisie aux choix (`_draft_web._order`), puis `knowledge.validate` juge le lot, comme au dépôt
  (`GameTurns.submit`). Aucun ordre ne contourne le dépôt ; ni la résolution ni le format publié ne changent.
- **Ordres généraux** : `drafts.GENERAL_ORDERS` (déclarations directionnelles et Jihad) sont les seuls ordres sans
  monde ni flotte. Ils sont regroupés sous « Ordres généraux ». Règle du propriétaire pour la refonte : tous les
  autres ordres se créeront sur l’écran de la carte.
- **Rappel avant envoi** : « F_f D (x) PC » compte comme un ordre de flotte (`_send_checks`).
- **Lien** : `tests/test_lot_q_interface.py` (`Q40InventoryTests`).

## NBL-D263 — Lot Q, bloc F (Q41) : refus possible au poids 1 signalé par le brouillon (acceptée le 19 décembre 2026)

- **Question** : depuis P7 (NBL-D160), un ordre de production peut être refusé quand le budget du poids 1 (blocage
  par une flotte dont la posture est cachée, pertes de la surpopulation d’ouverture) tombe sous le budget publié.
  L’aperçu ne le disait pas.
- **Décision** : `knowledge.weight_one_exposure` calcule, dans les profils de `hidden_budget_supported`, le budget au
  pire de chaque monde propre : population au plus bas après l’ouverture (`population_supported`), puis blocage
  (`hidden_blockade_supported`) par toutes les flottes d’un autre camp publiées en orbite, supposées en guerre et non
  alliées (registre non publié) ; une flotte vue en total compte tous ses vaisseaux comme VC ; défense
  2 × VI + VP + VC propres en orbite (NBL-D07). Si les dépenses du lot dépassent ce budget sans dépasser le budget
  publié, il rejoue la règle de NBL-D160 (par phase, puis dans l’ordre de saisie du brouillon) et désigne les ordres
  refusés dans ce pire cas. Mêmes coûts que `production_claims`, avec le coût le plus haut des industries quand la
  classe n’est pas publiée.
- **Affichage** : condition `refus_possible_au_poids_1` sur ces ordres, dans la liste du brouillon (sans attendre
  l’aperçu), dans l’aperçu (avec le budget au pire par monde) et dans le rappel avant envoi. Le pire cas n’est
  qu’une possibilité : avec une flotte en paix ou alliée, rien n’est refusé. Le dépôt ne change pas
  (l’auteur ignore la posture adverse, lecture écartée de NBL-D160).
- **Contrôle** : sous une flotte réellement en guerre, les ordres signalés sont exactement ceux que la résolution
  refuse (`budget_du_poids_1_insuffisant`) dans les galaxies des recettes de P7.
- **Lien** : `Q41WeightOneTests`, `Q41DepositDialogTests`, `tests/browser/recette_lot_q_interface.test.cjs`.

## NBL-D264 — Lot Q, bloc F (Q42) : formulaire d’alliances du brouillon (acceptée le 19 décembre 2026)

- **Décision** : dans `alliances/1`, « A : j » et « E : j » forment un seul formulaire « Alliances » parmi les ordres
  généraux : choix de la déclaration (`action`) et du joueur connu dans le rapport (`cible`), aide sur la durée, la
  non-réciprocité et les effets (NBL-D170 à NBL-D178). La modification d’une déclaration réutilise ce formulaire,
  présélectionné. Le serveur traite la déclaration choisie comme toute action du brouillon (`_draft_web._order`,
  puis `validate` : `declarations_contradictoires`, noms connus).
- **Limite** : le registre des alliances n’est pas publié (R5) : le brouillon ne montre pas les alliances en cours.
- **Maquette** : aucune. Selon la consigne du propriétaire du projet, l’interface reste fonctionnelle et sobre, dans
  le style du brouillon, en attendant la refonte de fin de projet ; la déclaration d’alliance, ordre général, pourra
  rester hors de l’écran de la carte.
- **Lien** : `Q42AllianceFormTests`.

## NBL-D265 — Lot Q, correction de la revue (Q28) : prise « certaine » d’un « D x R » et arrivées d’autrui (acceptée le 19 décembre 2026)

- **Défaut (revue du lot Q, majeur)** : NBL-D259 tenait la prise d’un monde par un « D x R » pour certaine dès que
  R dépassait les robots publiés (monde robotisé) ou 4 R la population publiée (monde humain), en supposant que
  « les ordres cachés du propriétaire ne peuvent que réduire ». Depuis le bloc C (NBL-D234), une arrivée de poids 5
  d’un autre joueur rejoint le conflit. Reproductions : monde robotisé de P, « D x R » et « F_f T 1 VC VP » de M,
  émigration de robots de P depuis E0 vers P0 ; monde humain de E, E y émigre 4 populations depuis un voisin. Chaque
  lot est accepté seul ; ensemble, ils lèvent `protection_de_monde_neutre_hors_tranche`.
- **Décision** : `knowledge.robot_landing_certain` (paramètre facultatif `foreign_fleets`, transmis par
  `validate`, l’aperçu et `robot_landing_diagnostics`) ne tient la prise pour certaine que si, en plus des
  conditions de NBL-D259 :
  - aucune flotte d’un autre joueur n’est publiée en orbite du monde (déchargement de populations ou de robots au
    poids 5 ; les déplacements sont au poids 14 et les cessions après le poids 13) ;
  - chaque voisin du monde (toutes les émigrations, « E x N », « E x C », « E x P », « E x R », vont d’un monde à un
    monde relié, liens symétriques) est vu au tour, neutre ou à l’auteur : un voisin d’autrui ou non vu au tour peut
    émigrer ;
  - sur un monde robotisé, R dépasse les robots publiés plus le budget publié du monde, `min(industries, population,
    MP)`, borne des robots que son propriétaire peut construire au poids 3 et qui défendent le monde (NBL-D266).
  Sans `foreign_fleets`, aucune prise n’est certaine. Sinon, le refus de NBL-D144 s’applique comme avant. Le code de
  refus ne change pas.
- **Classe** : fuite fermée (information cachée d’autrui, NBL-D70) ; le dépôt seul change (NBL-D55), seulement plus
  strict.
- **Mesure** (`tests/gardes_mesure.py`, HEAD `5d4b8d2` puis candidat ; la ligne « (nouveau) » compte les lots
  acceptés que le dépôt d’avant le bloc E refusait) :
  - `dxr 4242 3000` : refus `ordre_sur_monde_dispute…` 527 → 774 lots ; nouvellement acceptés par rapport à
    avant le bloc E 242 → 1, 0 levée ; levées des lots acceptés 1 → 1 (inchangée, antérieure) ;
  - `dxr 11 3000` : 508 → 802 ; 268 → 2, 0 levée ; levées des lots acceptés 3 → 3 ;
  - `tout 11 60` : sortie identique (le code n’y joue presque pas : 1 refus avant et après).
  Aucun lot nouvellement accepté par rapport à `5d4b8d2` (le changement ne fait que refuser).
- **Limite** : les voisins non vus au tour sont nombreux ; le relâchement de Q28 devient rare. Un voisin vu neutre
  ne peut pas émigrer au poids 5 (aucune capture avant ce poids). Une flotte d’autrui vide publiée compte aussi.
- **Lien** : `tests/test_lot_q_depot.py`, `RobotLandingArrivalsTests` ; `test_robotron_cargaison` adapté.

## NBL-D266 — Lot Q, correction de la revue : robots construits au même tour contre un seul « D x R » (acceptée le 19 décembre 2026)

- **Question** : des robots construits au poids 3 (« M_m C x R ») par le propriétaire d’un monde robotisé que prend
  un seul « D x R » ne combattaient pas, puis étaient remis au NOUVEAU propriétaire (`arrivee_robots_construits`
  après le conflit) ; NBL-D234 ne les comptait dans la force du propriétaire qu’à partir de deux attaquants. Exemple de
  la revue : P (Robotron) construit 5 robots sur P0 (10 robots), M y décharge 11 robots : P0 passait à M avec 6 robots.
- **Lecture de R02** (§ VIII.1 p. 46, étape 5) : « Les robots qui ont été construits en 3. sont également comptés
  comme étant émigrés » ; « Résolution des conflits issus de l’émigration : pour chaque monde on regarde le nombre de
  populations/robots qui ont été émigrés et qui les a émigrés. L’éventuel nouveau propriétaire du monde est
  déterminé. » Les robots construits sont donc des arrivées du propriétaire, comptées dans le conflit, quel que soit
  le nombre d’attaquants.
- **Décision** (recommandation de la revue, retenue) : `coloniser._resolve_robot_emigrations` ajoute les robots
  construits au monde robotisé avant le conflit d’un seul joueur qui y décharge des robots
  (`arrivee_robots_construits` publiée avant `robots_detruits`), comme NBL-D234 le fait pour plusieurs. Exemple : P
  garde P0 avec 15 − 11 = 4 robots. Sans construction, rien ne change.
- **Profils touchés** : ceux du déchargement de robots, `robotron-cargaison/1` et `robotron-tirs/1`, aucun
  lançable (`examples/` et lanceur : v1, v6, v7, trésors et MP seulement). C’est NBL-D114 qui s’applique (profils
  jamais ouverts en partie réelle, modifiés sur place), pas NBL-D55 (le profil ne levait pas : il donnait une autre
  issue).
- **Point de reprise** : `_valid_robot_emigration_clashes` rejoue aussi un monde robotisé d’un autre propriétaire où
  un seul joueur décharge des robots (robots construits compris) : propriétaire, population et bloc d’évènements
  exacts. Contrefaçons refusées : robots construits remis après le conflit (ancienne issue), robots construits
  oubliés, monde laissé à l’attaquant, pertes changées, arrivée des robots construits retirée.
- **Dépôt** : NBL-D265 compte ces robots dans la force du propriétaire.
- **Mesure** : reprises exactes inchangées (voir NBL-D267) ; aucun écart dans `gardes_mesure tout 11 60`.
- **Lien** : `tests/test_lot_q_robots.py`, `BuiltRobotsDefendTests`.

## NBL-D267 — Lot Q, correction de la revue : ordre global des étapes au point de reprise (acceptée le 19 décembre 2026)

- **Défaut (revue du lot Q, mineur)** : `_valid_emigration_captures_ordered` et `_valid_result_routes` ne
  contrôlaient l’ordre qu’à l’intérieur de listes filtrées ; une `capture_emigration` déplacée après un évènement du
  poids 14 ou de la mise au point (`pilote-ordinaire/6`, base 31337, graine 6, tour 4), ou des robots du poids 5
  déplacés après le poids 14, étaient acceptés.
- **Invariant vérifié** : la résolution publie ses évènements au fil des étapes : initialisation, poids 1 à 15,
  conversion, capture, poids 16, piratage, poids 17, mise au point (`_PHASE_RANK`). Sonde sur chaque résultat de
  `resolve_turn` des mesures de reprise (parite_fuzz ×4, tours combinés scènes et parties, onze modes de
  `robotron_mi_partie`) : 0 recul sur 371 362 résultats ; mise au point et évènements narratifs suivent
  aussi l’ordre.
- **Décision** : `_checkpoint._valid_event_phases_ordered` : la phase de chaque évènement publié est connue et de rang
  au moins égal à celle du précédent. Contrôle global, en plus des contrôles d’ordre dans une étape.
- **Mesure** (0 faux refus) : `parite_fuzz.py 300 --reprise-tous`, bases 4242 / 31337 : 6 900 / 6 924 ; `--pirates`
  2 333 / 2 315 ; `tours_combines_mesure.py scenes 4242 1500 --reprise-tous` : 7 471 ; `parties 21 60 --reprise-tous` :
  13 237 ; `robotron_mi_partie.py 11 40 -1 5 <mode> --reprise`, onze modes : 493, 501, 503, 477, 516, 493, 497, 503,
  509, 482, 505 ; aucun `REPRISE_*`.
- **Limite** : un déplacement à l’intérieur d’une même étape n’est contrôlé que là où un contrôle d’étape existe
  (captures par émigration, blocs rejoués du poids 5 et du poids 14, trajets).
- **Lien** : `tests/test_lot_q_reprise.py`, `EventPhaseOrderTests`.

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

## NBL-D269 — Lot S1, PC2 : régime du dépôt de `complet/1` (acceptée le 19 décembre 2026)

- **Décision** (recommandation du plan) : la garde NBL-D70 et la politique de relâchement NBL-D250 valent sur tout
  `complet/1` : un lot accepté ne lève jamais seul (le lot, puis trois tours sans ordre). Seules restent admises les
  levées dues à une information cachée au dépôt.
- **État au lot S1-a** : `robotron_combat_supported` étant vrai, `GameTurns.submit` appelle déjà `combat_guard` pour
  chaque joueur de `complet/1`, quelle que soit sa classe ; la garde n’a été écrite que pour Robotron, Empereur et
  Antiquaire. Son extension aux sept classes est le bloc 7 (lot S1-c). Le générateur mesure les levées des lots
  seuls qu’elle laisse passer (NBL-D281).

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
- **Lien** : `test_partie_complete.ProfileTests.test_native_rules`.

## NBL-D271 — Lot S1, PC4 : embuscades du Robotron et du Missionnaire (acceptée le 19 décembre 2026)

- **Décision** (recommandation du plan) : règle ordinaire de l’embuscade pour toutes les classes (NBL-D71 levée dans
  `complet/1`). Points : Robotron +2 par vaisseau détruit (NBL-D67, part de NBL-D243) ; Missionnaire −1 par vaisseau
  détruit (NBL-D59, part de NBL-D60), +2 contre la cible de son Jihad (NBL-D64). L’embuscade est un combat (§ VI.4
  p. 29 : « en combat »).
- **Contrôle R02** : § VII.1.5 pp. 39–40 (aucune classe exclue de l’embuscade) ; § VI.4 p. 29 ; § VI.5 p. 31.
  Aucune contradiction.
- **État** : à réaliser au bloc 5 (lot S1-b). Dans `complet/1`, `fleet_ambush_supported` est déjà vrai : les flottes
  de toutes les classes embusquent dès S1-a ; les points de l’embuscade suivent le barème du bloc 6.

## NBL-D272 — Lot S1, PC5 : Explorateur en guerre ; observation d’une flotte piratée (acceptée le 19 décembre 2026)

- **Décision** (recommandation du plan) : postures, captures et combat pour l’Explorateur comme pour toute classe ;
  −1 par population détruite (§ VI.6 p. 33). L’observation et le PE sont crédités au propriétaire de la flotte à la
  mise au point, donc après piratage et cadeaux (§ VI.6.1 p. 33 : « un de ses vaisseaux est présent … à la fin d’un
  tour » ; § VIII.1 p. 47).
- **Contrôle R02** : la liste des points de l’Explorateur porte bien « Il perd un point par population (convertie ou
  non convertie) détruite ». Aucune contradiction.
- **État** : postures et captures déjà admises dans `complet/1` (S1-a) ; points au bloc 6 (S1-b) ; flotte piratée au
  lot S3 (I12).

## NBL-D273 — Lot S1, PC6 : barème croisé des destructions (acceptée le 19 décembre 2026)

- **Décision** (recommandation du plan) : pour tout moyen (tir de flotte ou de protections, tir sur un monde,
  embuscade, robots lancés, émigrés ou déchargés, bombe, cargaison détruite) : Empereur, Pirate, Antiquaire,
  Explorateur, Marchand −1 par population humaine (N ou C) détruite ; Missionnaire −1 par vaisseau, population ou
  industrie détruit, +2 si la victime est la cible de son Jihad ou sur un monde corrompu par elle (NBL-D64, D181) ;
  Robotron +2 par population humaine, industrie, vaisseau (VC, VT, VI, VP) détruit. Un robot détruit ne rapporte ni
  ne coûte rien. Les populations disparues par pillage, surpopulation, trou noir ou excédent de cargaison ne sont pas
  des destructions.
- **Contrôle R02** : § VI.1 p. 27, § VI.2 p. 27, § VI.3 p. 28, § VI.6 p. 33, § VI.7 p. 35 (« Il perd un point par
  population (convertie ou non convertie) détruite ») ; § VI.4 p. 29 ; § VI.5 p. 31 ; § VI.2.1 p. 27 (« Les robots
  ne comptent pas comme des populations »). Interprétation du projet : le Missionnaire perd ses points « en combat »
  (§ VI.4) ; le plan range tout moyen de destruction du poids 14 (tirs, embuscade, robots, bombe) dans le combat.
  Aucune contradiction.
- **État** : bloc 6 (S1-b). Dans `complet/1`, les levées « autres classes » (`populations_tuees_par_tir_hors_tranche`,
  `industries_detruites_par_tir_hors_tranche`, `populations_tuees_par_robots_decharges_hors_tranche`,
  `populations_detruites_en_cargaison_hors_tranche`) restent ; elles sont classées « structurel (S1-b) ».

## NBL-D274 — Lot S1, PC7 : bombe du Missionnaire (acceptée le 19 décembre 2026, recommandation corrigée ; confirmée par le propriétaire le 23 décembre 2026)

> **Amendée par NBL-D456** dans `complet/1`, le 26 décembre 2026.

- **Recommandation du plan** : pas de pénalité de 100 points sur un monde possédé par la cible de son Jihad au moment
  du largage ; +2 par population et industrie de la cible détruites. Sur tout autre monde, −100 et −1 par population
  (NBL-D99).
- **Contradiction relevée** : § VI.4 p. 29 fait perdre au Missionnaire « un point par vaisseau, population ou par
  industrie qu’il détruit en combat », et PC6 (NBL-D273) range la bombe parmi les moyens de destruction. Retenir
  seulement −1 par population (la règle de NBL-D99, écrite pour l’Empereur et l’Antiquaire) contredirait § VI.4 pour
  les industries, les VI et les VP que la bombe détruit (§ VII.1.4 p. 39 : « les industries retombent à zéro, les VP
  et VI disparaissent »).
- **Décision (corrigée)** : sur un monde possédé par la cible de son Jihad au moment du largage, aucune perte de
  points (§ VI.4 : « Larguer la bombe sur un des mondes de cet ennemi ne lui fait plus perdre de points ») et +2 par
  population, industrie et VI ou VP de la cible détruits (§ VI.4 : « 2 points par population ou vaisseau ennemi ou
  industrie détruit »). Sur tout autre monde : −100 (§ VII.1.4) et le barème du Missionnaire de NBL-D273 : −1 par
  population, industrie, VI et VP détruits, sauf +2 pour ceux d’un monde corrompu par la cible de son Jihad
  (NBL-D181), la pénalité de 100 restant due (le monde n’est pas « un des mondes de cet ennemi »).
- **Arbitrage du projet, signalé au propriétaire (revue de S1, m2)** : cette décision tranche entre deux textes de
  R02 qui ne disent pas la même chose, et R02 ne les départage pas. § VII.1.4 p. 39 : « tout joueur non robotron
  utilisant la bombe se verra pénalisé de 100 points. La seule exception à cette règle est le missionnaire en
  Jihad » (exception attachée à l’état du Missionnaire). § VI.4 p. 29 : « Larguer la bombe sur un des mondes de cet
  ennemi ne lui fait plus perdre de points » (exception attachée au monde visé). La lecture retenue est celle de
  § VI.4, la plus étroite : la pénalité n’est levée que sur un monde possédé par la cible du Jihad au moment du
  largage. **Lecture alternative, non retenue** : celle de § VII.1.4 prise à la lettre, où tout Missionnaire qui a un
  Jihad en cours largue sa bombe sans la pénalité de 100 points, quel que soit le propriétaire du monde bombé (ses
  destructions y suivant le barème ordinaire : −1, ou +2 sur un monde corrompu par la cible).
- **Confirmée par le propriétaire le 23 décembre 2026** : la pénalité de 100 points n’est levée que sur un monde de la
  cible du Jihad (p. 29). La lecture alternative est écartée ; la condition de
  `destruction_scores.destruction_motives` et la scène
  `test_partie_complete_revue.CheckpointReviewTests.test_bombe_du_missionnaire_en_jihad` ne changent pas.
- **État** : bloc 6 (S1-b) et lot S2 (I7).

## NBL-D275 — Lot S1, PC8 : classes répétées et nombre de joueurs (acceptée le 19 décembre 2026)

- **Décision** (recommandation du plan) : chaque classe de 0 à n fois ; de 7 à 24 joueurs ; l’arbitre retient l’un des
  trois choix (§ VIII p. 48).
- **Contrôle R02** : aucune limite du nombre de joueurs ni d’unicité des classes (§ II pp. 5–6, § VIII p. 48 ;
  classement d’espionnage jusqu’au joueur 16, p. 19). Aucune contradiction.
- **État** : `_check_snapshot` admet toute combinaison des sept classes dans `complet/1` (S1-a) ; le générateur tire 7
  à 10 joueurs, chaque classe au moins une fois, les autres répétées au hasard.
- **Constat de mesure** : `MIN_HOME_JUMPS = 6` interdit le « petit format » de 20 à 40 mondes du § 5.7 : il faut au
  moins 40 mondes pour 7 joueurs et environ 60 pour 10 (densité 0 à 10). Le générateur tire donc 40 à 70 mondes.

## NBL-D276 — Lot S1, PC9 : finale (acceptée le 19 décembre 2026)

- **Décision** (recommandation du plan) : tour terminal pour toutes les classes ; bonus finaux des trésors (p. 13), des
  musées (1 000 points par musée, p. 28) et des familles (p. 29) ; aucun autre bonus ; ex æquo à égalité ; rapport final
  publié après le dernier tour.
- **Contrôle R02** : § VIII p. 48 (« est déclaré vainqueur le joueur qui possède le plus de points à la fin du dernier
  tour ») ; § VI.3 p. 28 ; § III.6 p. 13. Aucune contradiction.
- **État** : `terminal_turn_supported(complet/1)` est vrai dès S1-a (chaîne des trésors) : le tour final ne lève plus
  `fin_de_partie`. Contenu de la finale à sept classes : S1-d (bloc 9).

## NBL-D277 — Lot S1-a, bloc 2 : profil et admission (acceptée le 19 décembre 2026)

- **Décision** : `complet/1` (NBL-D268). `_check_snapshot` admet les sept classes sans code nouveau : chaque classe y
  est admise par le prédicat de sa chaîne, tous vrais. `local_pilot.provision_pilot` est découpé, sans changement de
  comportement, en `pilot_snapshot` (instantané du premier tour, registres amorcés prédicat par prédicat) et
  `pilot_reports` (rubrique des noms, indicateur E) ; dans `complet/1` seulement, sans inventaire fourni, celui des
  trésors part vide (`()`, aucun trésor placé), au lieu d’un instantané invalide. Le registre d’exploration est un
  `MevaMinesLedger`. `terminal_turn_supported` est vrai (NBL-D276).
- **Lien** : `test_partie_complete.AdmissionTests`.

## NBL-D278 — Lot S1-a, bloc 3 : projection du rapport dans `complet/1` (acceptée le 19 décembre 2026)

- **Constat (générateur)** : la projection du rapport supposait une seule chaîne : l’indicateur E de l’Explorateur
  (`MevaWorldDetails`) n’existe que sur les détails de base, et `project_report` levait `indicateur_meva_hors_tranche`
  dès qu’un joueur de `complet/1` possédait un monde (détails industriels) ; un monde bombé nommé levait
  `monde_bombe_publie_hors_tranche` ; une mine robotisée du propriétaire (activité D13 publiée, `ActiveIndustryMineDetails`)
  levait `robots_publies_hors_tranche`.
- **Décision** (dans `complet/1` seulement) : l’indicateur E est publié sur les détails de base (monde ou mine vus de
  l’extérieur, sans convertis ni robots) et omis ailleurs (détails industriels du propriétaire, convertis, robots) ;
  un monde bombé publie la marque `M#` sans son nom ; une mine robotisée publie ses détails industriels sans
  l’activité, comme dans la chaîne du Robotron. Formats complets : lot S3 (PC32).
- **Limite** : l’Explorateur ne voit pas E sur ses propres mondes, et le brouillon ne lui propose la MEVA que sur un
  monde dont E est publié.
- **Lien** : `test_partie_complete.CumulativeBranchTests.test_report_projection_after_a_turn`.

## NBL-D279 — Lot S1-a, bloc 3 : point de reprise des registres réunis (acceptée le 19 décembre 2026)

- **Constat (générateur, `--reprise`)** : 98 % des reprises refusées (`point_de_reprise_incoherent`) par deux contrôles
  écrits pour une seule chaîne : `_valid_result_mp_loads` attendait un seul cadre « 12 » (le poids 12 publie deux
  cadres quand trésors et MEVA coexistent) et des mondes inchangés au poids 13 hors MP (les chargements de
  populations, de convertis et de robots y changent aussi la population) ; `_replayed_conversion` rejouait la
  conversion sur les flottes du cadre « 14 », avant la construction des bombes du poids 15.
- **Décision** (dans `complet/1` seulement) : le chargement de MP part du dernier cadre « 12 » et compare les mondes
  hors population (recalculée par les contrôles des cargaisons) ; la conversion rejouée retire 25 VC à chaque flotte
  qui construit une bombe au poids 15 (évènement `construction_bombe`).
- **Mesure** (fin de S1-a, NBL-D281) : 3 690 reprises identiques sur 3 695 ; restent 5 faux refus (0,14 %), tous dus
  au barème : `_valid_result_world_fire` (via `_valid_missionary_world_fire`) et `_valid_result_robot_cargo`
  recalculent chacun le motif `populations_detruites` depuis les seules sources de leur chaîne (tirs, ou bombes et
  cargaisons), alors que le moteur les cumule (Empereur qui tire et bombarde dans le même tour ; Missionnaire qui tire
  sur les populations). Le contrôle unique suivra le barème unique (bloc 6, S1-b) ; le bloc 8 (S1-c) le reprend.

## NBL-D280 — Lot S1-a, bloc 3 : cargaisons cumulatives (acceptée le 19 décembre 2026)

- **Constat (générateur, puis lecture)** : au poids 5 et au poids 13, `resolve_turn` choisissait une seule règle de
  cargaison (`if convert_enabled … elif cargo_enabled`) : dans `complet/1`, la règle du Missionnaire (C5) traitait
  « C x R » comme « C x P » et « D x R » comme « D x P », ignorait les droits « CP »/« DP » et la prise d’un monde
  vide (C3, C4) ; au combat, la perte d’une flotte portant des robots se partageait entre N et C seulement.
- **Décision** (dans `complet/1` seulement) : `_load_complete_cargo` et `_unload_complete_cargo` appliquent chacune
  des règles : « C x N » sur un monde sans convertis selon C1 à C3 (droits, partage), « C x C », « C x P » et « C x N »
  sur son propre monde où vivent des convertis selon C5, puis « C x R » selon R8 ; « D x C » et « D x P » selon C5,
  « D x N » selon C1 à C4, « D x R » selon R8. Même place commune : chaque règle retire les trois cargaisons à bord
  (paramètres optionnels `robots` et `robotized` de `_load_missionary_cargo`, défaut inchangé). Au combat, une flotte
  qui porte des robots suit le partage N / R de R8. Trois codes nouveaux, levés dans `complet/1` seulement :
  `cargaison_mixte_perte_hors_tranche` (convertis et robots à bord d’une flotte qui perd des populations, lot S2,
  PC13), `chargement_populations_convertis_chez_autrui_hors_tranche` (« C x N » avec droit « CP » sur un monde
  d’autrui où vivent des convertis, lot S3, PC29) et `convertis_sur_monde_robotise_hors_tranche` (convertis restés sur
  un monde robotisé à la fin du tour, lot S2, PC10 et PC11, au lieu d’un registre que le rapport ne sait pas publier).
- **Depuis** : NBL-D342 retire `cargaison_mixte_perte_hors_tranche`.
- **Lien** : `CumulativeBranchTests.test_robot_load_and_unload_follow_r8`,
  `test_population_load_on_robotized_world_refused`, `test_mixed_cargo_loss` (NBL-D342).

## NBL-D281 — Lot S1-a, blocs 3, 4 et 10 : audit, classement des levées et générateur (acceptée le 19 décembre 2026)

- **Audit** : appels aux prédicats de classe et négations relus ; liste de ce qui est rendu cumulatif et de ce qui
  reste dans `docs/partie-complete.md` § 5.8.
- **Classement** : les 139 codes `UnsupportedScenario` du moteur (136 de `main`, dont ceux des exceptions
  `*OutsideSlice` relevées, et les 3 de NBL-D280) sont rangés dans `complet/1` en structurel, interaction S2,
  interaction S3 ou information cachée (§ 5.8) ; `test_partie_complete.CodeTableTests` vérifie que chaque code levé par
  le moteur y figure.
- **Générateur** : `tests/partie_complete_mesure.py` (§ 5.7), petit format ; mesures et comptes par code au § 5.8.
- **Contrôles** : `tests/partie_complete_matrice.py` (matrice identique à `main`) et différentiels octet pour octet
  (§ 5.8).

## NBL-D282 — Lot S1-b, bloc 6 : barème croisé unique des destructions (acceptée le 19 décembre 2026)

- **Question** (PC6, PC7 ; NBL-D273, NBL-D274) : dans `complet/1`, chaque chaîne calculait les points de ses seules
  destructions (`robotron_kills`, `human_losses`, `industry_kills`, `destructions` du Missionnaire…) et levait pour les
  « autres classes » (`populations_tuees_par_tir_hors_tranche`, `industries_detruites_par_tir_hors_tranche`,
  `populations_tuees_par_robots_decharges_hors_tranche`, `populations_detruites_en_cargaison_hors_tranche`).
- **Décision** : un seul module, `nebula.destruction_scores`, appelé dans `complet/1` seulement. La résolution y verse
  chaque destruction (`Destruction` : auteur, moyen, nature, nombre, victime, monde) : tir de flotte (`tir`), tir sur
  les protections (`tir_protections`), tir sur un monde (`tir_monde` : VP, VI, populations, industries), embuscade
  (`embuscade`, NBL-D283), robots lancés, émigrés ou déchargés (`robots`, évènements `populations_tuees` des poids 5 et
  14), bombe (`bombe` : populations, industries, VI et VP) et populations détruites en cargaison (`cargaison`).
  Natures : vaisseaux (VC, VT, VI, VP), populations humaines (N et C), industries ; un robot détruit, le pillage, la
  surpopulation, les trous noirs et l'excédent de cargaison n'ont pas d'entrée. Barème de NBL-D273 et NBL-D274 :
  Robotron +2 par vaisseau, population ou industrie et 200 par bombe ; Missionnaire −1 par destruction, +2 si la
  victime est la cible de son Jihad ou, pour un vaisseau ou une population, sur un monde corrompu par elle (NBL-D64,
  NBL-D181), −100 par bombe sauf sur un monde possédé par sa cible au largage ; Empereur, Pirate, Antiquaire,
  Explorateur, Marchand −1 par population et −100 par bombe. Les motifs gardent leurs noms publiés
  (`vaisseaux_detruits`, `populations_detruites`, `industries_detruites`, `bombes_larguees` ; `destructions_en_combat`,
  `destructions_en_jihad`) ; la bombe du Missionnaire passe de `populations_detruites` (NBL-D99) à ces deux derniers.
  Une trace interne non publiée par destruction, `bareme:<moyen>:<nature>[:jihad]` (monde, auteur, victime, nombre),
  remplace dans `complet/1` les traces `destruction_du_missionnaire` et `destruction_en_jihad` (la bombe du Robotron
  garde sa trace `destruction_du_robotron`, sans effet). Les quatre levées « autres classes » ne jouent plus dans
  `complet/1` ; elles restent, à l'octet près, dans les autres profils.
- **Interprétations du projet** : les humains tués en défense par les robots d'un monde robotisé (émigrants de
  plusieurs joueurs mêlés, Q16) n'ont pas de victime nommée, donc pas de +2 de Jihad ; le monde corrompu est lu, pour
  toutes les destructions du tour (poids 5 compris), sur les compteurs d'ouverture et les propriétaires du poids 14,
  comme les tirs (NBL-D64).
- **Lien** : `tests/test_partie_complete_bareme.py` (`ModuleTests`, `SceneTests`).

## NBL-D283 — Lot S1-b, bloc 5 : points des embuscades (acceptée le 19 décembre 2026)

- **Décision** (PC4, NBL-D271) : chaque part de VC et VT détruite par une embuscade (`AmbushLeg.losses`, parts de
  NBL-D60) est une destruction de moyen `embuscade`, à l'auteure de la part : propriétaire de la flotte présente sur
  le monde de l'embuscade, ou du monde pour ses protections (Q22) ; victime, le propriétaire de la flotte prise ;
  monde, celui de l'embuscade. Robotron +2 par vaisseau (NBL-D67, part de NBL-D243) ; Missionnaire −1 (NBL-D59), +2
  contre la cible de son Jihad (NBL-D64) ; les autres classes ne paient pas un vaisseau. Les MP perdues ne comptent
  pas.
- **Lien** : `SceneTests.test_ambush_points`.

## NBL-D284 — Lot S1-b : contrôle unique des destructions au point de reprise (acceptée le 19 décembre 2026)

- **Constat (S1-a, NBL-D279)** : 5 faux refus de reprise sur 3 695, dus à des recalculs partiels du motif
  `populations_detruites` (`_valid_result_robot_cargo`, `_valid_missionary_world_fire`) qui ignoraient l'autre source
  du même tour (tir sur des populations et bombe, par exemple).
- **Décision** (dans `complet/1` seulement) : `_checkpoint._valid_complete_destructions` remplace les contrôles de
  motifs de `_valid_result_world_fire` (`industries_detruites`), `_valid_missionary_world_fire`,
  `_valid_result_robot_cargo` (`populations_detruites` et refus des robots déchargés d'une autre classe) et
  `_valid_destroyed_populations`, qui restent inchangés ailleurs. Il recoupe les traces du barème, moyen par moyen, avec
  les évènements publiés (auteur et victime lus sur l'état qui précède le poids 14) : exactement pour les tirs sur
  protections et sur un monde, les robots, les bombes, les cargaisons et les embuscades ; pour les tirs de flotte,
  exactement pour un tir isolé et par victime et par monde pour un tir concentré, chaque part portée par un tireur
  publié de cette victime. Il recalcule la décision de Jihad de chaque trace, puis tous les motifs du barème, comparés
  à ceux de chaque joueur. Hors de `complet/1`, une trace du barème est refusée.
- **Mesure** : 0 faux refus (§ 5.8 de `docs/partie-complete.md`).
- **Lien** : `SceneTests.test_checkpoint_refuses_counterfeits`, `SceneTests.test_fire_and_bomb_in_one_turn`.

## NBL-D285 — Lot S1-b : oracle de points du générateur (acceptée le 19 décembre 2026)

- **Décision** : `tests/partie_complete_mesure.py` recalcule, après chaque tour résolu, les motifs du barème de chaque
  joueur (`oracle_points`) depuis les seuls évènements publiés, l'état qui précède le poids 14 et le registre du
  Jihad, sans le module du moteur ni ses traces (parts d'un tir concentré refaites au prorata de la puissance exacte
  des tireurs publiés), et compte les écarts par classe (`ORACLE_POINTS`, `--- ORACLE_ECART`). Les traces `bareme:`
  comptent parmi les motifs internes dont la fuite est cherchée dans les rapports publiés.

## NBL-D286 — Lot S1-b : Explorateur en guerre (acceptée le 19 décembre 2026)

- **Vérification** (PC5, NBL-D272) : dans `complet/1`, aucun contrôle ne réserve les postures, les tirs ni les
  captures à une classe : l'Explorateur se met en guerre, prend un monde neutre (capture ordinaire) et tire. Ses
  points de destruction relèvent du barème (−1 par population, NBL-D282), publiés avec ses motifs d'Explorateur.
  L'observation et le PE sont crédités sur l'état final (`settle_explorers` lit `result.final`), donc après le piratage
  et les cadeaux de la mise au point ; rien à coder. La flotte piratée d'un Explorateur reste au lot S3 (I12).
- **Lien** : `ExplorerAtWarTests.test_explorer_war_capture_and_points`.

## NBL-D287 — Lot S1-c, bloc 7 : MEVA d'une flotte chargée refusée au dépôt (acceptée le 19 décembre 2026)

- **Constat (générateur, fin de S1-b)** : 869 des 939 levées SEUL du générateur viennent d'une MEVA de l'Explorateur
  sur une flotte chargée : au poids 12, la flotte perd les VC sacrifiés et sa cargaison ne tient plus. Avec des MP, la
  résolution lève `cargaison_et_meva_hors_tranche` ; avec des non-convertis, des convertis ou des robots, la garde
  interne `_follow_population_cargo` lève `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` au cadre
  suivant. Le contrôle du dépôt ne comptait que les MP d'une seule MEVA (`vc_meva_au_dela_des_vc_connus`, simple
  condition), et pas la place.
- **Choix entre les deux voies** : (a) résoudre dans `complet/1` (excédent perdu, MP d'abord, comme NBL-D115 et la
  recommandation de PC25) ; (b) refuser au dépôt. R02 § VI.6.2 pp. 33–35 ne dit rien d'une flotte chargée qui
  sacrifie des VC ; NBL-D115 ne règle que la défense au combat (§ VII.1.2 p. 37). La voie (a) est donc un arbitrage
  de règle (PC25, lot S3), et une perte de populations y demanderait aussi le partage d'une cargaison mixte (PC13,
  lot S2) et un contrôle de reprise. **Décision : refus au dépôt** (voie b), comme le refus des sondages et des
  cessions d'une flotte chargée (NBL-D117), jusqu'à l'arbitrage de PC25 en S3.
- **Règle** (`_complete_guard.meva_cargo_diagnostics`, `complet/1` seulement) : place au plus bas au poids 12 = VC et
  VT publiés, moins les sondages, les VC et VT cédés ou transformés au poids 11 et tous les VC des MEVA de la flotte,
  VT à la CAR de la fiche (avant recherche) ; apports du lot ignorés. Cargaison au plus haut = MP et populations
  publiées (déchargements des poids 5, 8 et 9 ignorés, ils peuvent être refusés ; aucun chargement avant le poids 13).
  Si la cargaison dépasse la place, toutes les MEVA de la flotte sont refusées, code
  `cargaison_et_meva_hors_tranche` (le refus du dépôt annonce celui de la résolution). Sans la CAR (aperçu sans
  fiche) : refus si la cargaison ne tient pas même à CAR égale à la cargaison, sinon condition
  `place_apres_meva_a_verifier` si elle ne tient pas à CAR 1.
- **Lien** : `test_partie_complete_garde.MevaCargoTests`, `DepositTests.test_meva_of_loaded_fleet_refused_and_raises_without_guard`.

## NBL-D288 — Lot S1-c, bloc 7 : humains déchargés sur un monde robotisé (acceptée le 19 décembre 2026)

- **Constat** : « D x N », « D x C » et « D x P » d'une flotte en orbite d'un monde robotisé levaient au poids 5
  (`dechargement_sur_monde_robotise_hors_tranche`, I29, lot S2, PC22) ; l'aperçu de `complet/1` passe par la règle
  des convertis (`_convert_cargo_code`), qui ne le refusait pas.
- **Décision** : refus au dépôt, même code, si le monde d'orbite publié au tour est robotisé. Refus exact : aucune
  règle ne robotise ni ne libère un monde avant les déchargements humains du poids 5.

## NBL-D289 — Lot S1-c, bloc 7 : flotte en guerre du Missionnaire sur un monde robotisé (acceptée le 19 décembre 2026 ; **remplacée par NBL-D335** le 23 décembre 2026)

- **Constat** : chaque VC en guerre d'un Missionnaire convertit 0,25 population (§ VI.4.2 p. 30) ; sur un monde
  robotisé, la résolution lève à la mise au point `convertis_sur_monde_robotise_hors_tranche` (robots et Foi, PC10 et
  PC11, lot S2), parfois un tour plus tard (arrondi tiré au sort).
- **Décision** (classe Missionnaire de la fiche) : refus des ordres qui créent la situation (posture, déplacement,
  apport de VC : construction, transfert, VI versés à la flotte) quand la flotte finit le tour en guerre, avec des
  VC au plus haut, sur un monde publié robotisé. Une flotte déjà en guerre sur ce monde sans le lot relève de la base
  sans ordre. Un monde robotisé au cours du tour par autrui reste une information cachée.

## NBL-D290 — Lot S1-c, bloc 7 : bombe sur un monde où vivent des convertis (acceptée le 19 décembre 2026 ; **remplacée par NBL-D336** le 23 décembre 2026)

- **Constat** : la bombe tue toute la population sans toucher au registre des convertis ; la résolution lève à la
  mise au point `convertis_au_dela_de_la_population` (I6, bombes et convertis, martyrs : lot S2).
- **Décision** : refus au dépôt, même code, d'un largage sur un monde publié avec des convertis ou vers lequel le lot
  émigre ou décharge des convertis au poids 5. Des convertis d'autrui arrivés au poids 5 restent une information
  cachée.

## NBL-D291 — Lot S1-c, bloc 7 : livraison du Marchand sur un marché dont la possession peut changer (acceptée le 19 décembre 2026)

> **Retirée par NBL-D357.**

- **Constat** : `trade_points` lève `propriete_du_marche_hors_tranche` si un monde où le Marchand a livré des MP, avec
  des industries, est neutre ou change de propriétaire au cours du tour.
- **Décision** (classe Marchand) : refus de « F_f D x MP » sur un monde avec des industries (publiées ou construites
  par le lot) neutre dans un cas d'ouverture (publié neutre, ou plafond qui peut le vider) ou dont le lot peut changer
  le propriétaire (bombe, tir sur les populations, attaque ou déchargement de robots depuis son orbite). Une prise par
  autrui reste une information cachée.

## NBL-D292 — Lot S1-c, bloc 7 : cessions du poids 11 d'une flotte chargée de MP, à la CAR de la fiche (acceptée le 19 décembre 2026)

- **Constat** : `plan_vessel_transfers` compte la place à CAR 1 pour une flotte sans transformation marchande, à la CAR
  de l'auteur (VT transformés compris) pour une flotte qui en fait une ; l'aperçu, sans la CAR, posait une simple
  condition (`cargaison_conversion_vt_a_verifier`) et comptait les constructions du lot, qui peuvent être refusées.
- **Décision** (`complet/1`, CAR de la fiche connue) : même calcul que la résolution, au pire cas (sondages retirés,
  constructions et apports ignorés, MP déchargées comptées seulement sur un monde propre dans tous les cas
  d'ouverture) ; refus `cargaison_transfert_hors_tranche` des cessions de la flotte.

## NBL-D293 — Lot S1-c, bloc 7 : cadeau d'une flotte qui porte ou charge des populations (acceptée le 19 décembre 2026)

> **Retirée par NBL-D341** : la cargaison suit la flotte, il n'y a plus rien à refuser.

- **Constat** : le cadeau d'une flotte chargée de non-convertis, de convertis ou de robots change le propriétaire de
  la cargaison ; la résolution lève au cadre du poids 17 (I18, PC24, lot S3).
- **Décision** : refus de « F_f G j », code `cargaison_cadeau_hors_tranche`, d'une flotte publiée avec une cargaison de
  populations ou qui en charge au poids 13. Le cadeau d'une flotte chargée de MP seules reste résolu (D19).

## NBL-D294 — Lot S1-c, bloc 7 : MEVA CM sur un monde surpeuplé (acceptée le 19 décembre 2026)

- **Constat** : l'avance d'une MEVA CM peut ouvrir une mine dès les tours suivants sans ordre ; un monde minier
  au-dessus de son plafond lève à l'ouverture (`surpopulation_et_mine_hors_tranche`, invariant de l'instantané, PC19).
- **Décision** : refus d'une MEVA CM, même code, sur un monde non minier dont la population au plus haut (publiée,
  plus les arrivées du lot, moins ses départs) dépasse le plafond publié.
- **Limite** : une arrivée sur un monde dont l'avance minière vient d'une MEVA d'un tour précédent (registre
  `exploration.mining`, non publié, NBL-D278) reste classée « avance minière non publiée » par le générateur ; la
  publication du compteur relève de S3 (PC25, PC32).

## NBL-D295 — Lot S1-c, bloc 7 : chargement de MP après une MEVA de la même flotte (acceptée le 19 décembre 2026)

- **Décision** : dans `complet/1`, la garde des quantités de MP (`combat_guard`, NBL-D157) retire de la place au plus bas
  les VC des MEVA du lot, sacrifiés au poids 12, avant le chargement du poids 13.

## NBL-D296 — Lot S1-c, bloc 7 : garde des sept classes, aperçu, outil et relâchements (acceptée le 19 décembre 2026)

- **Placement** : `combat_guard` s'applique déjà à toutes les classes de `complet/1` (NBL-D269). Les refus propres aux
  ordres du Marchand, du Pirate, de l'Explorateur et du Missionnaire et aux cargaisons réunies (NBL-D287 à NBL-D294)
  sont dans `nebula._complete_guard`, appelé par `knowledge.validate` dans `complet/1` seulement : l'aperçu
  (`knowledge.preview`) et le brouillon les publient comme le dépôt, à la classe et à la CAR de la fiche quand elles
  sont passées (NBL-D257). Aucun paramètre nouveau ; les doubles de `BlockadeWindow`, `plan_piracy` et `_apply_piracy`
  ne sont pas touchés. Messages du brouillon ajoutés pour les codes repris.
- **Outil** : `tests/gardes_mesure.py complet <graine> <parties>` : parties 7 classes du générateur, codes de la garde
  de `complet/1` contournables (`COMPLETE_CODES`, dans cette famille seulement), lot seul puis 3 tours sans ordre,
  classement du générateur.
- **Relâchements (NBL-D250)** : voir § 5.8.7 de `docs/partie-complete.md` (mesure par code).

## NBL-D297 — Lot S1-c, bloc 8 : point de reprise des registres réunis (acceptée le 19 décembre 2026)

- **Vérification** : `_restore_turn` appelle tous les `_valid_*` sans condition ; chacun se règle sur les prédicats du
  profil, tous vrais dans `complet/1` : ils s'appliquent donc ensemble.
- **Contrefaçons croisées** (`partie_complete_mesure.py --contrefacons`) : sur chaque tour réel, une contrefaçon par
  registre (convertis, robots ajoutés ou retirés, monde bombé, cargaisons N, C, R, compteur E, croissance et avance
  minière de l'Explorateur, propriétaire final d'une flotte, motif de score) est résolue, publiée puis reprise. Trois
  familles passaient : propriétaire final d'une flotte, motifs lus sur l'état final (`flottes_possedees`,
  `mondes_possedes`…), registre de l'Explorateur.
- **Décision** (`_valid_complete_registers`, `complet/1` seulement) : une flotte de l'ouverture ne change de propriétaire
  que par un évènement publié (piratage, cadeau, capture ou neutralisation d'une flotte vide) ; motifs d'état recalculés
  (Empereur, Pirate, Missionnaire, Robotron) et total = score précédent + motifs ; compteurs E (ouverture + mises en
  valeur + observations recalculées par `settle_explorers`), croissance (VC P lus sur le plafond du cadre du poids 12),
  mémoire des Explorateurs, potentiels et leurs motifs ; avance minière recalculée (`_valid_meva_mining` : NBL-D37,
  D41, D42, D44, exemple M_55).
- **Limite (NBL-D226)** : le combat du poids 14 n'est toujours pas recalculé (lot dédié, § 7).

## NBL-D298 — Lot S1-c : division par zéro du partage d'une cargaison au combat (acceptée le 19 décembre 2026)

- **Constat (générateur)** : dans `complet/1`, la résolution calculait pour chaque flotte touchée les deux partages
  (N / C et N / R) ; pour une flotte qui ne porte que des robots, le partage N / C divisait par zéro
  (`ZeroDivisionError`, plantage du moteur au lieu d'un résultat).
- **Décision** : dans `complet/1`, chaque flotte ne calcule que le partage qu'elle suit (`cargo_split` : N / R si elle
  porte des robots, N / C sinon) ; ailleurs, inchangé.

## NBL-D299 — Lot S1-c, bloc 7 : MEVA CM sur un monde robotisé à industries (acceptée le 19 décembre 2026)

- **Constat (générateur, 3 × 100 parties)** : la dernière levée SEUL réelle venait d'une MEVA de recherche minière
  (« F MEVA 15 CM ») sur un monde robotisé à industries ; l'avance donne une capacité minière et l'invariant NBL-D76
  (industries + 10 robots, `check_robots`) lève au tour même (`mine_robotisee_main_d_oeuvre_hors_tranche`).
- **Décision** : dans `complet/1`, refus au dépôt au pire cas (même code) si les robots publiés, moins les robots qui
  partent par le lot (émigrations, transformations), ne couvrent pas les industries publiées et construites par le
  lot plus 10 ; quel que soit le propriétaire du monde, l'invariant étant global. Les autres profils sont inchangés.

## NBL-D300 — Lot S1-c, bloc 7 : chargements de MP partagés dans `complet/1` (relâchement NBL-D250) (acceptée le 19 décembre 2026)

- **Constat (`gardes_mesure.py complet`)** : `conflit_chargement_mp_hors_tranche` refusait au dépôt 12 lots, dont 11
  sans levée une fois contourné. Dans `complet/1`, le poids 13 partage le stock d'un monde entre les chargements
  (`allocate`, Q27, `mp_contention_supported`) : `plan_mp` ne lève jamais le conflit ; seule une quantité explicite
  au-delà de la place de la flotte lève (`quantite_chargement_mp_hors_tranche`).
- **Décision** : dans `complet/1`, la garde ne contrôle plus, pour chaque chargement de MP (seul ou à plusieurs sur un
  monde), que la quantité explicite contre la place au plus bas de la flotte (VC après sondages, pertes et MEVA, VT à
  la CAR de la fiche, moins cargaisons) ; ni le stock du monde ni le nombre de chargements ne comptent plus. Les autres
  profils gardent NBL-D260 à l'identique. Aucun autre relâchement : les autres refus excessifs mesurés reposent sur
  une information cachée (monde non observé, ordres d'autrui) ou un pire cas que l'échantillon ne réfute pas.

## NBL-D301 — Lot S1-c, bloc 7 : flotte chargée de populations exposée au piratage (acceptée le 19 décembre 2026)

> **Retirée par NBL-D341** : la cargaison suit la flotte, il n'y a plus rien à refuser.

- **Constat (`gardes_mesure.py complet`, graine 2)** : un lot accepté réduit à « F_f P » (mise en paix d'une flotte en
  guerre qui porte 3 populations, sur une orbite où une flotte pirate de 5 VC est en guerre) levait seul au piratage
  (`cargaison_populations_et_perte_de_vaisseaux_hors_tranche`) : sans les 3 VC en guerre, le Pirate atteint le triple
  des défenseurs et prend toute l'orbite. Après une première correction, deux lots réduits à « E : j » (rupture d'une
  alliance protectrice) levaient de même.
- **Décision** : dans `complet/1`, refus au dépôt au pire cas (`cargaison_et_piratage_hors_tranche`) quand une flotte
  propre porte ou charge des populations sur une orbite où une flotte d'un autre joueur est publiée et que le lot rend
  la prise possible : toute flotte d'autrui est supposée pirate et en guerre, de VC au plus son total publié ; forces
  propres au plus bas (flottes qui restent, en guerre après le lot, moins sondages, MEVA et cessions hors de ces
  flottes ; protections et arrivées propres non comptées). Ordres refusés : mise en paix, départ d'une flotte en guerre,
  sondages, MEVA et cessions de vaisseaux, arrivée de la flotte chargée, chargement de populations, « E : j » envers un
  joueur présent. Les arrivées et renforts du Pirate (ordres d'autrui) restent une information cachée ; le piratage
  d'une cargaison d'autrui par un Pirate (cargaison non publiée, `[?]`) aussi (PC24, lot S3). Le générateur range
  désormais la rupture d'alliance d'un Pirate avec ses ordres de piratage cachés (`piracy_secret`).
- **Coût** : environ 74 % de ces refus sont excessifs dans l'échantillon (pire cas sur la classe et la posture
  d'autrui) ; un relâchement par la classe publiée relève de S1-d ou S3.

## NBL-D302 — Lot S1-d, PC9 : finale de `complet/1`, tour terminal et classement (acceptée le 19 décembre 2026)

- **Sources** : R02 § VIII p. 48 (« est déclaré vainqueur le joueur qui possède le plus de points à la fin du dernier
  tour de jeu » ; dernier tour connu d'aucun joueur) ; référence A11 (ex æquo) ; NBL-D06, NBL-D276 (PC9).
- **Vérification** : la chaîne principale porte déjà la finale (lots 14c, T09c.5 et T09c.6 : `terminal_turn_supported`,
  `collection_motives(final=…)`, `GamePublication.own_archive`, `local_pilot.next_snapshot`, `runner`). `complet/1` en
  hérite par `treasure_collections_supported` : `terminal_turn_supported(COMPLETE_PROFILE)` est vrai depuis S1-a, sans
  code propre. Le moteur n'est pas modifié par ce lot.
- **Décision** : dans `complet/1`, le dernier tour (`turn == final_turn`) se résout comme tout autre tour pour les sept
  classes ; les registres des nouvelles classes y sont mis au point comme à chaque tour (compteurs de possession et de
  corruption du Missionnaire, mondes robotisés, compteurs E, mémoire et PE de l'Explorateur). Aucun tour ne s'ouvre
  après lui (`fin_de_partie` à l'instantané, `partie_terminee` à l'ouverture, `tour_final_hors_tranche` au pilote).
- **Classement** : il n'est pas conservé ; l'archive privée le déduit des totaux du dernier tour publié : place =
  nombre de totaux strictement supérieurs plus un ; égalité = ex æquo, sans départage (deux premiers ex æquo, puis un
  troisième). Chaque joueur ne lit que son pseudonyme, sa place, son total et la liste de ses rapports
  (`show_foreign_scores` faux).
- **Rapport final** : c'est le rapport du dernier tour, publié par la même étape que les autres ; l'archive n'existe
  qu'après cette publication (rien après la seule résolution). La publication n'envoie aucun avis : les avis restent
  l'étape séparée de `reconcile_publication_notices`. Après la fin, dépôts, ouvertures et échanges sont refusés.

## NBL-D303 — Lot S1-d, PC9 : bonus finaux de `complet/1` (acceptée le 19 décembre 2026)

- **Sources** : R02 § III.6 p. 13 (tableau des bonus de fin de partie : 500, ou 1 500 à l'Antiquaire, pour « tous les
  trésors d'une catégorie recherchée » ; 500 à 3 500 pour 3 à 9 tomes magiques) ; § VI.3 p. 28 (« 1000 points par musée
  possédé en fin de partie ») ; § VI.3.1 p. 29 (tableau « Bonus de fin de partie » des familles, 100 à 2 350) ; A11 ;
  NBL-D22 à NBL-D25.
- **Constat** : R02 ne donne de bonus de fin de partie dans aucun autre paragraphe de classe (§ VI.1, VI.2, VI.4 à
  VI.7) : ni les mondes robotisés ou les destructions du Robotron, ni les convertis, les martyrs ou les compteurs de
  corruption du Missionnaire, ni les PE restants ou les compteurs E de l'Explorateur, ni les marchés du Marchand, ni les
  flottes du Pirate n'en ouvrent.
- **Décision** : au dernier tour de `complet/1`, les seuls motifs ajoutés sont `bonus_final_musees`,
  `bonus_final_familles` (Antiquaire, sur un monde), `bonus_final_tomes` et `bonus_final_collections` (toutes les
  classes), en plus des motifs ordinaires du tour. Les PE non crédités d'un monde de départ, les compteurs du Jihad et
  les avances minières sont perdus à la fin : ils ne se convertissent pas en points. Aucun bonus hors du dernier tour.
- **Tests** : `test_partie_complete_finale.FinaleMoteurTests` (musée 100 et 1 000, famille de cinq 10 et 100, trois
  tomes 500, seule croix du catalogue 500 ; même tour hors du dernier : le reste du score des sept classes est
  identique).

## NBL-D304 — Lot S1-d : point de reprise de la finale, contrefaçons du classement et des bonus (acceptée le 19 décembre 2026)

- **Constat** (`partie_complete_mesure.py --contrefacons --jusqu-a-la-finale`, familles nouvelles de
  `final_forgeries`, le total restant cohérent avec les motifs) : avant ce lot, la reprise acceptait un bonus final
  inventé (au dernier tour comme avant), un motif de trésor, de musée ou de bonus augmenté ou retiré, un motif d'état
  retiré (`flottes_possedees`, `industries`, `mondes_possedes`, `mondes_robotises`…), un motif inconnu ou doublé, un
  compteur de possession ou un premier propriétaire changé dans le registre du Jihad, et des points de mises en valeur
  augmentés. Le classement lui-même n'est pas conservé (NBL-D302) : l'échange de deux totaux et le décalage de tous
  les totaux étaient déjà refusés (total = score d'ouverture + motifs, NBL-D297).
- **Décision** (`_checkpoint._valid_complete_final_scores` et `_valid_complete_registers`, `complet/1` seulement) :
  vocabulaire fermé des motifs, un motif au plus par nom, motifs de classe réservés à leur classe (`pillages` vaut pour
  toutes : −40 au pilleur qui n'est pas Pirate) ; points des trésors, des musées, des familles et bonus finaux
  recalculés sur l'inventaire et l'état final, les bonus au dernier tour seulement ; motifs d'état exigés à chaque
  tour, même à zéro ; registre du Jihad refait par `settle_counters` sur le registre d'ouverture, l'état final et les
  captures publiées ; points des mises en valeur repartagés (`_meva_points`) depuis les évènements `sacrifice_meva` et
  `mise_en_valeur` et les tirages du résultat.
- **Limites** (formule corrigée par la revue de S1) : à ce lot, `livraisons_mp` et `pillages` n'étaient recalculés par
  aucun contrôle : ni leur chaîne (les profils du Marchand et du Pirate ne recalculent pas ces motifs à la reprise) ni
  `complet/1` ne les bornaient au-delà de leur classe, et un motif inventé ou gonflé changeait le classement final.
  NBL-D309 les recalcule. `martyrs` est recalculé depuis les évènements (`martyrs_tir_populations`, refaits par le plan
  des tirs sur un monde ; `martyrs_en_cargaison`, bornés par les convertis perdus de la flotte). Le combat du poids 14
  n'était pas recalculé (NBL-D226) : voir NBL-D310 à NBL-D312 pour ce qui l'est depuis et ce qui reste.
- **Tests** : `test_partie_complete_finale.FinaleContrefaconsTests` (au dernier tour et à l'avant-dernier, témoin réel
  repris).

## NBL-D305 — Lot S1-d : générateur jusqu'à la finale, format moyen et trésors (acceptée le 19 décembre 2026)

- **Outil** (`tests/partie_complete_mesure.py`) : `--jusqu-a-la-finale` fixe le dernier tour au dernier tour joué, pose
  des trésors, joue la partie, puis vérifie : rien de lisible entre la résolution et la publication du dernier tour ;
  archive de chaque joueur égale au classement recalculé depuis le cumul des seuls scores publiés (place, total,
  ex æquo) ; reprise de la partie finie identique ; ouverture et instantané suivants refusés ; oracle des trésors
  (`oracle_treasures` : barèmes de R02 réécrits, sans `treasure_inventory` ni `treasure_scores`) en plus de l'oracle
  de points des destructions. `--moyen` : 12 à 16 joueurs, 150 à 300 mondes (grille 20 × 18). `--tresors=mondes` ou
  `--tresors=flottes` : inventaire tiré d'un aléa séparé (20 à 60 trésors ordinaires, tomes, diamants, mangeurs ;
  parfois un musée et une famille chez un Antiquaire, des tomes ou une catégorie complète chez un joueur).
- **Trésors des nouvelles classes (PC31, lot S3)** : la prise d'un monde à trésor par émigration, conversion ou
  robots, et toute variation des coques d'une flotte porteuse hors des cas de la chaîne des trésors, lèvent
  `contenant_de_tresor_non_statique` : interaction déjà classée S3, seulement comptée. Le générateur pose donc les
  trésors sur des mondes par défaut ; un lot seul qui lève par un trésor que le rapport du joueur ne publie pas est
  rangé `tresor_non_publie` (inventaire propre seulement, T09d), sinon `SEUL`.
- **Sans trésors** (mesures de S1-a à S1-c et 300 parties de fin de lot) : tirage inchangé, inventaire vide.

## NBL-D306 — Revue de S1, B1 : cargaison vivante et trou noir connu (acceptée le 19 décembre 2026)

- **Sources** : R02 § III.3 p. 9 (trous noirs) ; D14 (sortie et pertes de coques tirées au sort) ; § V.3 p. 23
  (encombrement des populations) ; NBL-D70, NBL-D115, NBL-D280 ; PC30 (lot S3).
- **Défaut** (revue indépendante, bloquant) : un lot accepté qui envoie par un saut direct une flotte chargée de
  non-convertis, de convertis ou de robots dans un trou noir que le joueur connaît levait seul
  `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` dès que la traversée détruisait une coque
  (`plan_black_hole_passage`). Aucune règle de `_complete_guard` ne le voyait, et le générateur rangeait la levée parmi
  les « mondes non observés » (un `BlackHoleIntel` n'a jamais de `details`). Cas de la revue : pc-2010029 tour 11,
  pc-2010022 tour 10.
- **Décision** (`_complete_guard.black_hole_cargo_diagnostics`, `complet/1` seulement) : refus au dépôt, code
  `cargaison_populations_et_trou_noir_hors_tranche`, du saut direct (`MOVE`) vers un trou noir connu de la vue
  (`BlackHoleIntel`, quel que soit le tour de l'identification), et du trajet (`ROUTE`) qui en traverse un (déjà refusé
  par `trajet_non_autorise`), quand la flotte porte une cargaison vivante au rapport ou que le lot lui en fait charger
  au poids 13. Pire cas : toutes les coques perdues ; un déchargement du poids 5 peut être refusé et ne lève pas le
  refus. Les ordres cités sont le déplacement et les chargements.
- **MP** : déjà couvertes. La traversée perd l'excédent de MP sans levée (`mp = min(cargo_mp, place)`, D14) ; une
  flotte porteuse d'une bombe traverse aussi sans levée (40 tirages rejoués). Aucun refus n'est ajouté pour elles.
- **Générateur** : `robotron_mi_partie.entering_unobserved` reçoit un paramètre optionnel `known_black_holes` (défaut
  inchangé : les mesures existantes ne changent pas) ; `partie_complete_mesure.classify_alone` l'active. Un saut vers
  un trou noir connu dont seule la sortie (tirée parmi tous les mondes ordinaires) explique la levée est rangé
  `sortie_de_trou_noir`, jamais pour le code de cargaison vivante.
- **Limites** : un trou noir que la vue ne connaît pas reste une information cachée ; la règle complète (perte de
  l'excédent de populations, NBL-D115) reste au lot S3 (PC30).
- **Tests** : `test_partie_complete_revue.BlackHoleCargoTests` (règle, chargements, MP, dépôt réel refusé, levée sans
  la garde, classement du générateur).

## NBL-D307 — Revue de S1, M1 : arrivées sur un monde dont l'avance minière attend au registre (acceptée le 19 décembre 2026)

- **Sources** : R02 § VI.6.2 pp. 33–35 (MEVA CM) ; § IV.6 p. 21 (surpopulation) ; NBL-D37, NBL-D53, NBL-D278,
  NBL-D294 ; PC19 (lot S2).
- **Défaut** (majeur) : un Explorateur dont une MEVA CM passée a avancé le compteur d'un monde sans capacité minière
  pouvait y faire arriver des populations au-dessus du plafond (tolérance de dix d'un monde ordinaire) ; la mine
  s'ouvrait à un tour suivant sans ordre et le lot levait seul `surpopulation_et_mine_hors_tranche`. Le générateur
  l'excusait (« avance minière non publiée »). Cas de la revue : graine 203, tour 10, émigration du monde 30 vers le
  monde 28.
- **Décision** : le registre des avances est celui du joueur lui-même (ses MEVA sur ses mondes). Le dépôt
  (`GameTurns.submit`) le lit sur l'instantané, comme la CAR de la fiche (NBL-D157), et passe à `knowledge.validate` le
  paramètre optionnel `own_pending_mines`. Dans `complet/1` seulement
  (`_complete_guard.pending_mine_crowding_diagnostics`), ces mondes ont pour limite d'arrivée leur plafond publié,
  sans tolérance, comme une mine : refus `surpopulation_et_mine_hors_tranche` des émigrations et des déchargements
  d'humains du lot si la population publiée, plus les arrivées du lot, moins ses départs, dépasse le plafond. Sans
  arrivée du lot, rien n'est refusé. L'excuse `avance_miniere_non_publiee` est retirée du générateur.
- **Limites** : l'aperçu du brouillon ne reçoit pas encore le registre (la page ne le lit pas) : il peut accepter un
  lot que le dépôt refuse, le dépôt restant seul juge (NBL-D263) ; la publication du compteur minier dans le rapport
  (PC32, lot S3) le donnera à la vue. Les arrivées d'autrui restent une information cachée.
- **Tests** : `test_partie_complete_revue.PendingMineTests`.

## NBL-D308 — Revue de S1, M2 : lots des tours d'amorce mesurés seuls (acceptée le 19 décembre 2026)

- **Défaut** (majeur) : le générateur ne résolvait seuls que les lots des tours de fuzz ; les lots des joueurs
  scriptés de l'amorce n'étaient jamais mesurés contre l'invariant NBL-D70.
- **Décision** (`partie_complete_mesure.py --amorces-seules`, activée dans les mesures de fin de lot) : chaque lot
  d'amorce accepté est résolu seul puis suivi de trois tours sans ordre, et classé par `classify_alone` dans
  `AMORCES_SEULES` : `bot|levee_reelle|…` s'il n'a aucune excuse, sinon `bot|<excuse>|…`. Le classement des tours
  combinés (`COMBINES_CLASSES`) ne compte plus `levee_reelle` que si un lot seul lève sans excuse ; sinon il porte
  l'excuse du lot. Sans l'option, la partie jouée est la même.
- **Classement précisé par la mesure de fin** (générateur seulement) : (1) un tour combiné qui lève alors que la
  partie lève déjà sans aucun ordre est classé `base_sans_ordre` ; (2) un lot qui lève pour deux causes indépendantes
  (les ordres vers un monde non observé lèvent seuls le code mesuré, le reste lève un autre code) n'est excusé que si
  le reste l'est aussi ; (3) `hidden_mission` : attaque de robots sur un monde où le rapport publie la flotte d'un
  autre joueur, qui est dans l'état réel celle d'un Missionnaire en guerre avec des VC. Ni la classe ni la posture
  d'autrui ne sont publiées ; le monde pris au poids 14 est converti au poids 15 sans ordre d'autrui et lève
  `convertis_sur_monde_robotise_hors_tranche` (PC10, PC11, lot S2) : information cachée, miroir de la limite de
  NBL-D289. Lecture alternative non retenue, signalée au propriétaire : refuser au pire cas toute attaque de robots
  sur un monde où une flotte d'autrui est publiée.
- **Tests** : `test_partie_complete_revue.GeneratorReviewTests`.

## NBL-D309 — Revue de S1, B2 a à d : piratage, pillages, livraisons et Jihad rejoués à la reprise (acceptée le 19 décembre 2026)

- **Sources** : R02 § VI.2 pp. 27–28 (pillage, piratage), § VI.7 p. 35 (livraisons), § VI.4.1 pp. 29–30 (Jihad) ; D16,
  D18, NBL-D62, NBL-D176, NBL-D297, NBL-D304.
- **Défaut** (bloquant) : dans `complet/1`, la reprise acceptait un `piratage_flotte` inventé (propriétaire final
  changé, +5 de `flottes_possedees`), des motifs `pillages` ou `livraisons_mp` inventés ou gonflés (classement final
  changé), et une cible du Jihad changée dans le registre du résultat pour sanctifier des destructions. La chaîne
  principale ne rejoue pas non plus le piratage à la reprise : rien n'était à reprendre d'elle.
- **Décision** (`_checkpoint._valid_complete_replays`, `complet/1` seulement) :
  - *Piratage* : `plan_piracy` est rejoué sur le cadre qui précède « piratage », avec les fiches et les alliances du
    résultat ; les évènements `piratage_flotte` (ordre compris) et le propriétaire de chaque flotte au cadre
    « piratage » sont ceux du plan.
  - *Pillages* : les `pillage_monde` sont exactement les ordres de pillage appliqués du lot gelé, un par monde ; la
    perte est le tiers de la population du cadre précédent (D16), le rang du pillage du monde avance d'un ; le motif
    `pillages` vaut le barème du Pirate à ce rang (80, 50, 40, 30, 20) ou −40 hors Pirate, publié seulement non nul.
  - *Livraisons* : `trade_points` est rejoué sur les évènements, les cadres (marchés du cadre « 8 », stocks du cadre
    précédent) et les tirages du résultat ; le motif `livraisons_mp` vaut ce calcul, publié seulement non nul.
  - *Jihad* : les Jihad du résultat sont ceux de l'ouverture après les « J:j » du lot gelé, tous appliqués
    (`_jihad_turn.declare`).
- **Limites** : les déchargements de MP eux-mêmes (`dechargement_mp`) et les cadres sont lus du résultat, comme dans
  les chaînes existantes (NBL-D162).
- **Tests** : `test_partie_complete_revue.CheckpointReviewTests` (`test_piratage_reel_et_efface`,
  `test_pillage_et_livraison_reels`, `test_tir_isole_montant_et_trace`, `test_bombe_du_missionnaire_en_jihad`).

## NBL-D310 — Revue de S1, B2 e, f : largages et mondes bombés recalculés à la reprise (acceptée le 19 décembre 2026)

- **Sources** : R02 § VII.1.4 p. 39 ; NBL-D97 à NBL-D99, NBL-D239, NBL-D274.
- **Défaut** : un `largage_bombe` pouvait être effacé ou réattribué (pénalité de 100 points effacée, ou 200 points au
  Robotron), et le propriétaire du `monde_bombe` remplacé par la cible d'un Jihad.
- **Décision** (`_checkpoint._valid_complete_bombs`, `complet/1` seulement) : les largages sont exactement les
  `DROP_BOMB` du lot gelé, à leur auteur, sur le monde d'orbite de la flotte au cadre « 14 » (comparés en
  multi-ensemble, un largage par flotte : le moteur les publie dans son ordre, pas dans celui du lot gelé ; un premier
  contrôle par liste ordonnée refusait à tort deux bombes d'un joueur sur un même monde, faux refus trouvé à la mesure
  et couvert par `test_deux_bombes_d_un_joueur_dans_tout_ordre_de_lot`). Chaque monde bombé porte
  un seul `monde_bombe`, au nom du premier largueur, dont la cible est le propriétaire du monde au moment du largage
  et le montant sa population d'alors : état du cadre qui précède « 14 », après les tirs du même poids (populations ou
  robots tués, industries détruites, VP et VI perdus, monde vidé donc neutre). Les totaux détruits par nature (humains
  ou robots, industries, protections, MP) sont ceux de ce monde.
- **Tests** : `test_partie_complete_revue.CheckpointReviewTests.test_bombe_du_missionnaire_en_jihad` et
  `test_bombe_de_l_empereur`.

## NBL-D311 — Revue de S1, B2 g, h : tirs de flotte recalculés pour les tirs publiés (acceptée le 19 décembre 2026)

- **Sources** : R02 § VII.1.2 p. 37, § VII.1.6 ; D11, NBL-D60, NBL-D63, NBL-D68, NBL-D115, NBL-D116, NBL-D134,
  NBL-D165, NBL-D226, NBL-D284.
- **Défaut** : la part d'un tir concentré pouvait passer d'un tireur à un autre (seul le total par victime était
  contrôlé), et la perte d'un tir de flotte pouvait être changée avec sa trace.
- **Décision** (`_checkpoint._valid_complete_fleet_fire`, `complet/1` seulement) : pour chaque cible d'un `tir_flotte`
  publié, rattaché à un ordre de tir du lot gelé, la perte est recalculée par les fonctions du moteur
  (`resolve_exchange`, `resolve_concentrated`) sur les flottes du cadre qui précède « 14 », les fiches du résultat, le
  +4 du Jihad, la cargaison de la cible et sa fuite. Sont exactement ceux du calcul : VC, VT, MP et populations
  perdus, `tir_concentre`, VC et VT de la cible au cadre « 14 » (si elle ne se déplace pas), les traces du barème par
  (auteur, victime, monde), où un tir concentré se partage par `split_grouped_loss`, et les populations
  transportées détruites par tireur.
- **Limite restante (NBL-D226, précisée)** : le *déclenchement* des tirs n'est pas refait. La liste des tirs partis
  est lue des `tir_flotte` publiés : un tir conditionnel dont le déclenchement serait inventé ou effacé avec toutes
  ses conséquences cohérentes (pertes, traces, cadres) n'est pas détecté. Les embuscades et les tirs sur les
  protections gardent les contrôles de leurs chaînes (plans rejoués par `_valid_result_routes`,
  `_valid_crossed_routes` ; pertes de VI et VP des tirs sur protections lues des évènements).
- **Tests** : `test_partie_complete_revue.CheckpointReviewTests.test_tir_concentre_parts_deplacees` et
  `test_tir_isole_montant_et_trace`.

## NBL-D312 — Revue de S1, B2 i : population et industries finales bornées par la mise au point (acceptée le 19 décembre 2026)

- **Sources** : R02 § III.1.5 pp. 7–8 (croissance), § VI.6.2 (MEVA P), § VIII.1 p. 47 (mise au point) ; NBL-D226.
- **Défaut** : la population ou les industries finales d'un monde pouvaient être changées avec le motif de
  l'Empereur ajusté (`populations`, `industries`).
- **Décision** (`_checkpoint._valid_complete_final_frame`, `complet/1` seulement) :
  - du cadre précédent au cadre final, chaque monde garde propriétaire, industries, plafond, VI et VP ;
  - la population finale est celle du cadre précédent plus la `croissance` publiée ; une croissance est recalculée
    (10 %, ou 10 % + 2,5 % par VC de MEVA P, arrondi par le tirage du résultat, plafond) et refusée sur un monde
    robotisé, pillé ce tour ou à son plafond ; si le tirage de croissance du monde figure au résultat, la croissance
    vaut exactement ce calcul ;
  - un monde que rien ne touche dans le tour (ni sujet, ni cible, ni étape d'un ordre du lot gelé, ni orbite
    d'ouverture d'une flotte qu'un ordre nomme, ni sortie d'un trou noir) garde ses industries d'ouverture dans tous
    les cadres et, jusqu'à la mise au point, sa population d'ouverture moins la mortalité de surpopulation publiée.
- **Limites restantes, précises** : (1) une croissance retirée d'un monde dont l'arrondi ne demande aucun tirage
  (le monde serait donné pour capturé) n'est pas détectée ; (2) sur un monde touché par un ordre, population et
  industries des cadres intermédiaires restent lues du résultat, hors des étapes déjà recalculées (budget du poids 1,
  tirs sur un monde, bombes, robots, cargaisons) ; (3) `industries_actives` et `capacite_miniere` de l'Empereur sont
  recalculés sur l'état final, dont l'activité (blocage) et la mine ne sont pas refaites ; (4) la mortalité de
  surpopulation est lue de son évènement. Ce sont des prolongements de NBL-D226 (résolution non rejouée en entier à
  la reprise) ; le rejeu complet du tour reste un lot distinct.
- **Trace `bareme:` hors de `complet/1` (revue, m1)** : `_valid_complete_destructions` refuse, dans tout profil hors
  de `complet/1`, un évènement dont le type commence par `bareme:`. Ce contrôle n'est pas gardé par le profil, à
  dessein : le moteur n'écrit ces traces que dans `_complete_destruction_scores`, appelé seulement quand
  `complete_supported` est vrai (`bareme is not None`), et aucun autre module ne construit de type d'évènement par
  ce préfixe (recherche de `bareme:` et de `trace_kind` dans `src/`). Aucun profil existant ne peut donc en produire :
  le contrôle est sans effet sur une reprise réelle et refuse seulement une trace injectée.
- **Tests** : `test_partie_complete_revue.CheckpointReviewTests.test_tir_isole_montant_et_trace` (population,
  industries, croissance) et `test_autres_profils_inchanges` (m1).

## NBL-D313 — Revue de S1, M2 : bombe d'une flotte sans VT qui sacrifie des VC en MEVA (acceptée le 19 décembre 2026)

- **Sources** : R02 § VII.1.4 p. 39 (construction de la bombe, 25 VC), § VI.6.2 (MEVA), § VIII.1 p. 47 (poids 12 et
  15) ; NBL-D40, NBL-D96, NBL-D258, NBL-D308.
- **Défaut** (levée réelle d'un lot seul, trouvée par la mesure des lots d'amorce de NBL-D308 : graine 201,
  partie 2010098, étape 3 de l'amorce, Explorateur) : « F C BOMBE » et « F E 1 VC P » sur une flotte de 26 VC sans VT, lot accepté ;
  la MEVA du poids 12 laisse 25 VC, la construction du poids 15 viderait la flotte et `_build_bombs` lève
  `bombe_flotte_videe_hors_tranche`. `combat_guard`, écrit pour `robotron-combat/1` où la MEVA n'existe pas, compte
  les VC au plus bas sans les MEVA.
- **Décision** (`_complete_guard.bomb_meva_diagnostics`, `complet/1` seulement) : refus au pire cas, sous le code
  existant `bombe_flotte_videe_hors_tranche`, de la construction et des MEVA de la flotte, quand la flotte peut
  n'avoir aucun VT (VT publiés moins transferts sortants du lot) et que ses VC au plus bas (publiés, apports certains,
  moins sondages, transferts sortants et attaque de robots, comme `combat_guard`) comptent plus de 25 sans les MEVA
  et 25 ou moins toutes MEVA appliquées. Chaque MEVA peut s'appliquer ou être refusée sans perte (NBL-D40) : toute
  valeur intermédiaire est tenue pour possible. À 25 VC ou moins sans les MEVA, `combat_guard` refuse déjà.
- **Refus excessif connu** : une MEVA unique qui laisse strictement moins de 25 VC (la construction échouerait sans
  lever) est refusée aussi, parce qu'un refus de la MEVA au poids 12 n'est pas exclu au dépôt.
- **Tests** : `test_partie_complete_revue.BombMevaTests`.

## NBL-D314 — Seconde revue de S1, B-1 : robots sur un monde où vivent des convertis (acceptée le 20 décembre 2026 ; **remplacée par NBL-D334** le 23 décembre 2026)

- **Sources** : R02 § VI.5.1 pp. 31–32 (attaque de robots : « 1 robot tue 4 populations »), § IV.2 p. 15 et § VII.4
  p. 44 (robots émigrés ou déchargés « traités comme une attaque de robots »), § VI.4.2 p. 30 (convertis) ; NBL-D70,
  NBL-D280, NBL-D289, NBL-D290, NBL-D308 ; PC10 et PC11 (robots et Foi, lot S2).
- **Défaut** (revue de contrôle, bloquant) : NBL-D289 ne refusait que le côté du Missionnaire (sa flotte en guerre sur
  un monde robotisé). Une attaque de robots sur un monde que le rapport du Robotron publie avec des convertis était
  acceptée au dépôt, puis le lot levait seul `convertis_sur_monde_robotise_hors_tranche` : les robots tuent les
  populations sans toucher au registre des convertis. Le générateur excusait la levée (`hidden_mission`) dès qu'une
  flotte en guerre d'un Missionnaire était en orbite, même quand la levée ne dépendait pas d'elle (flotte partie ou
  mise en paix : levée identique). Reproduction : `mission2.py 11` du réviseur (trois scènes, 8 tirages sur 8).
- **Décision** (`_complete_guard.robots_on_converts_diagnostics`, `complet/1` seulement, toutes classes) : refus au
  dépôt, code nouveau `robots_sur_monde_converti_hors_tranche`, de toute arrivée de robots du lot sur un monde que la
  vue publie au tour avec des convertis (`ConvertedWorldDetails` et variantes), ou vers lequel le lot amène lui-même
  des convertis au poids 5 (« E x C », « E x P », « D x C », « D x P ») :
  - attaque de robots « F_f T x R » (poids 14) depuis l'orbite du monde ;
  - déchargement de robots « F_f D x R » (poids 5) sur le monde d'orbite ;
  - émigration de robots « M_m E x R M_n » (poids 5) vers le monde.
  « Bombe puis robots » : la bombe sur un monde à convertis est déjà refusée (NBL-D290) et une bombe avec une attaque
  de robots sur le même monde l'est aussi (`bombe_et_attaque_robots_hors_tranche`) ; aucun ordre du lot ne retire donc
  les convertis publiés avant ses robots. Les humains convertis vers un monde robotisé restent refusés par NBL-D288 et
  `emigration_vers_monde_robotise_hors_tranche`. Le code est nouveau parce que le message du brouillon de
  `convertis_sur_monde_robotise_hors_tranche` décrit la flotte du Missionnaire.
- **Générateur** : `hidden_mission` ne retient plus un monde dont la vue publie des convertis, rend les flottes en
  cause, et `classify_alone` n'excuse le lot que si la levée disparaît (1) sans les attaques et (2) avec le même lot
  quand ces flottes de Missionnaires sont mises en paix dans l'état. Les trois scènes du réviseur sont classées
  « SEUL » sans la garde, et refusées au dépôt avec elle.
- **Limites** : des convertis arrivés au poids 5 par les ordres d'autrui, et la conversion du poids 15 par la flotte
  en guerre d'un Missionnaire dont le rapport ne publie ni la classe ni la posture (monde sans converti publié),
  restent une information cachée. La règle elle-même (robots et Foi) reste au lot S2.
- **Tests** : `test_partie_complete_revue.RobotsOnConvertsTests`.

## NBL-D315 — Seconde revue de S1, B-2 : déchargements, chargements de MP et pillages rejoués à la reprise (acceptée le 20 décembre 2026)

- **Sources** : R02 § V.3 pp. 23–24 et § VIII.1 pp. 46–47 (poids 8 et 13), § VI.7 p. 35 (livraisons du Marchand),
  § VI.2 pp. 27–28 (pillage) ; D16, NBL-D05, NBL-D162, NBL-D226, NBL-D300, NBL-D309.
- **Défaut** (revue de contrôle, bloquant) : NBL-D309 rejouait `trade_points` sur des `dechargement_mp` lus du
  résultat. Aucun contrôle, dans aucune chaîne, ne rattachait un `dechargement_mp` à un ordre : la reprise acceptait
  une livraison inventée (42 points sans ordre), déplacée vers un autre Marchand ou une autre flotte, effacée, ou aux
  montants échangés entre deux Marchands, y compris au dernier tour (classement final changé). Reproductions :
  `b2.py`, `b2c.py`, `b2d.py`, `classement2.py` du réviseur.
- **Même faiblesse ailleurs** (cherchée, trouvée, corrigée) : la quantité d'un chargement de MP n'était que bornée
  (`_valid_result_mp_loads` : place, stock, quantité de l'ordre) : un chargement réduit ou effacé avec son issue, son
  évènement et ses cadres était accepté, et un rechargement effacé rend des points de livraison. Un pillage se lisait
  des issues du résultat (`applied`) : le motif de refus d'un pillage pouvait être changé.
- **Décision** (`_checkpoint._valid_complete_cargo_flows`, appelé par `_valid_complete_replays`, `complet/1`
  seulement) :
  - *Déchargements* : `plan_mp` (fonction du moteur) est rejoué sur le cadre qui précède « 8 » avec les « D x MP » du
    lot gelé. Chaque `dechargement_mp` est exactement un ordre appliqué (flotte, joueur, monde d'orbite, quantité) et
    chaque ordre appliqué a son évènement (multi-ensembles égaux) ; l'issue de chaque ordre est celle du plan ; du
    cadre précédent au cadre « 8 », seules changent la cargaison de MP des flottes qui déchargent (baisse de la
    quantité) et le stock des mondes livrés.
  - *Chargements* : `plan_mp` est rejoué sur le dernier cadre « 12 », avec les fiches, les droits de chargement et
    les tirages de partage du résultat ; la place prise par les populations transportées est celle de l'ouverture
    moins les déchargements du poids 5 (identités déjà contrôlées des registres de cargaison). Quantité et motif de
    chaque issue `MpLoadOutcome` sont ceux du plan ; `_valid_result_mp_loads` en déduit déjà évènements et cadres.
  - *Pillages* : `_apply_world_plunder` est rejoué sur le cadre qui précède « 16 » (propriétaires de l'ouverture,
    droits de pillage et tirage de priorité du résultat) ; issues, évènements et pertes sont ceux du rejeu. *Précision
    de la troisième revue* : ce rejeu part d'un cadre du résultat ; le rang et le délai `Pi` de ce cadre n'étaient
    pas ancrés à l'instantané, et un pillage se falsifiait par ce cadre (NBL-D325).
  - *Traces du barème* (`_valid_complete_destructions`) : une destruction par les robots ou par la bombe porte une
    trace par évènement publié ; les traces sont comparées une à une, et non par leur somme. La contrefaçon « part
    partagée 7/7 avec le second » de `b2.py` scindait la trace d'un largueur en deux traces du même auteur (motifs
    inchangés) : refusée depuis. La part passée d'un largueur à l'autre était déjà refusée.
- **Limites** : les cadres qui précèdent chaque étape rejouée restent lus du résultat (NBL-D226) ; le rejeu complet du
  tour reste un lot distinct (proposé en tête du lot S2, NBL-D328). Sans ordre de chargement dans le lot gelé, le
  passage du cadre « 12 » au cadre « 13 » n'était pas contrôlé du tout (`if loads:`) : corrigé par NBL-D326. Les
  autres profils gardent NBL-D162 à l'identique.
- **Mesure des pillages** : les ordres tirés par le générateur ne contenaient aucun pillage valide (le Pirate y
  nommait une flotte, refus du dépôt) ; option nouvelle `--pillages` (pillage d'un monde possédé, toutes classes ;
  sans elle la partie jouée ne change pas). Graines 701 à 703 : 3 329 reprises, 0 faux refus, 29 328 ordres de
  pillage rejoués. La même mesure a montré trois défauts antérieurs, hors de cette décision (pillage d'un monde dont
  l'avance minière attend, pillage d'un monde à convertis, ouverture refusée
  `bombes_publiees_differentes_de_l_instantane`) : corrigés par NBL-D319 à NBL-D321, `docs/partie-complete.md`
  § 5.8.11. Le pillage est tiré par défaut depuis NBL-D322 (`--sans-pillages` rend les tirages antérieurs).
- **Tests** : `test_partie_complete_revue.CheckpointReviewTests` (`test_livraison_deplacee_gonflee_effacee`,
  `test_livraison_inventee`, `test_chargement_de_mp_reduit`, `test_issue_d_un_pillage_rejouee`,
  `test_trace_de_bombe_scindee`).

## NBL-D316 — Seconde revue de S1, B-3 : monde « touché » par l'effet d'un ordre seulement (acceptée le 20 décembre 2026)

- **Sources** : R02 § VIII.1 pp. 46–47 (ordre de résolution) ; NBL-D226, NBL-D312.
- **Défaut** (revue de contrôle, bloquant) : NBL-D312 tenait pour « touché » tout monde sujet, cible ou étape d'un
  ordre, et l'orbite d'ouverture de toute flotte qu'un ordre nomme. Une mise en paix (« F_f P ») ou un nom de monde
  suffisait : la reprise acceptait alors une industrie de plus sur ce monde, avec le motif `industries` ajusté.
  Reproduction : `b2e.py` du réviseur (8 contrefaçons acceptées).
- **Décision** (`_checkpoint._complete_touched_worlds`, `complet/1` seulement) : la liste est dressée par l'effet de
  chaque action dans la résolution (recherche de tous les sites qui changent `population` ou `industries` d'un
  monde) :
  - *population avant la mise au point*, monde sujet : « C x R » (robots construits, arrivés au poids 5),
    transformations de robots (VC, VI, VP, industries), pillage ; monde sujet et monde cible : émigrations « E x N »,
    « E x C », « E x P », « E x R » ; monde d'orbite de la flotte : déchargements de populations, de convertis et de
    robots (poids 5), chargements (poids 13), tir sur les populations, attaque de robots, bombe (poids 14) ;
  - *industries gagnées* : au plus la somme des « C x I » et des VI convertis du lot sur ce monde, plus un douzième
    des robots transformés en industries ;
  - *industries détruites* : tir sur les industries et bombe, sur le monde d'orbite de la flotte.
  Le monde d'orbite d'une flotte est celui de l'ouverture et de tout cadre du résultat (déplacement ou sortie de trou
  noir du poids 14). Ne touchent ni la population ni les industries : postures, noms, déclarations, Jihad, sondages,
  recherches, constructions de vaisseaux, plafond, transferts de vaisseaux et de protections, MP, PC, trésors,
  déplacements (capture, conversion et blocage changent le propriétaire, les convertis ou l'activité), tirs sur une
  flotte ou sur des protections, cadeaux, mises en valeur (plafond et avance ; la croissance attend la mise au point).
- **Contrôle** (`_valid_complete_final_frame`) : un monde dont aucun ordre ne peut changer la population garde,
  jusqu'à la mise au point, sa population d'ouverture moins la mortalité de surpopulation publiée ; dans tous les
  cadres, les industries de tout monde valent au plus celles de l'ouverture plus les industries que le lot y
  construit, et au moins celles de l'ouverture si aucun tir sur les industries ni aucune bombe ne part de son orbite.
  La borne haute vaut aussi pour un monde touché : une industrie de plus que celles du lot est refusée.
- **Limites** (NBL-D312, resserrées ; rédaction corrigée par la troisième revue) : **l'effet d'un ordre touchant
  reste falsifiable dans les cadres intermédiaires.** Sur un monde réellement touché, la population de tous les cadres
  qui précèdent la mise au point se lit du résultat : l'arrivée ou le départ d'une émigration, un déchargement ou un
  chargement de populations peuvent être gonflés ou réduits, hors des étapes déjà recalculées. Dans les bornes du
  lot, les industries aussi : une industrie construite par le lot peut être retirée avec son motif, une industrie
  refusée au poids 4 (budget) ajoutée. La perte d'un pillage l'était de même ; elle ne l'est plus (NBL-D327). Le
  reste est gardé comme limite (NBL-D328).
- **Tests** : `CheckpointReviewTests.test_monde_touche_par_un_ordre_anodin` et `test_mondes_touches_par_effet`.

## NBL-D317 — Seconde revue de S1, M-1 : robots détruits par le lot sur un monde dont la mine s'ouvre (acceptée le 20 décembre 2026)

- **Sources** : R02 § VI.6.2 pp. 33–35 (MEVA CM, exemple M_55), § VI.5.1 p. 32 ; NBL-D37, NBL-D42, NBL-D70, NBL-D76,
  NBL-D299, NBL-D307, NBL-D308.
- **Défaut** (revue de contrôle, majeur) : `meva_robot_mine_diagnostics` (NBL-D299) ne retirait des robots publiés
  que ceux qui partent (émigrations, transformations). Un Explorateur qui met en valeur (« F MEVA 1 CM ») le monde
  robotisé à industries d'un Robotron et tire sur ses robots (« F * P ») dans le même lot était accepté ; la mine
  s'ouvre quatre tours plus tard (avance 3, puis un tour par mise au point jusqu'à 7) et la partie lève sans ordre
  `mine_robotisee_main_d_oeuvre_hors_tranche`. L'horizon de trois tours du générateur ne voyait rien, puis classait
  l'arrêt `base_sans_ordre`. Reproduction : `deep39.py pc-4010039 401 40 -1 5 --amorces-seules`.
- **Décision, garde** (`complet/1` seulement) : robots au plus bas = robots publiés, moins ceux qui partent
  (émigrations, transformations, chargements « C x R »), moins ceux que des robots lancés ou déchargés par le lot sur
  le monde robotisé d'un autre joueur détruisent (autant qu'eux, § VI.5.1), et zéro si un tir sur les populations part
  de l'orbite (au pire cas, tous détruits) ; industries au plus haut = publiées, construites et obtenues de robots
  transformés. Refus (`mine_robotisee_main_d_oeuvre_hors_tranche`) des MEVA CM et, si le monde couvrait ses
  industries plus 10 sans eux, des ordres qui retirent les robots.
- **Bombe** : non comptée, à dessein. La bombe vide le monde, qui devient neutre ; l'avance du propriétaire disparaît
  (NBL-D42) et aucune mine ne s'ouvre : MEVA CM et bombe sur le même monde robotisé, huit tours sans ordre, quatre
  tirages, aucune levée (`test_bombe_sans_levee`). La refuser serait un refus sans objet.
- **Tours suivants** : `own_pending_mines` (NBL-D307) étend le contrôle au propriétaire du monde : sur son monde
  robotisé dont une avance attend, les ordres du lot qui retirent des robots ou ajoutent des industries sont refusés
  s'ils font passer le monde sous industries plus 10 (rien si le monde y était déjà : levée de la base sans ordre).
- **Générateur** : `chain` étend l'horizon sans ordre jusqu'au tour qui suit l'ouverture de toute mine dont l'avance
  attend (`pending_mines`, au plus six tours après la MEVA) ; un tour combiné ou un arrêt qui lève une ouverture de
  mine alors qu'une avance attend est classé `avance_miniere_en_cours`, jamais `base_sans_ordre` (compteurs
  `base_sans_ordre_leve:avance_miniere_en_cours`, `parties_arretees:avance_miniere_en_cours`). Excuse nouvelle
  `avance_miniere_d_autrui` : le lot lève une ouverture de mine et la levée disparaît quand les avances des mondes
  d'autres propriétaires sont retirées de l'état (registre du propriétaire, non publié : NBL-D278, PC32).
- **Limites** : l'avance d'un monde d'autrui n'est publiée à personne d'autre que son propriétaire ; un joueur qui
  détruit les robots d'un tel monde à un tour suivant (y compris l'Explorateur auteur de la MEVA, le registre ne
  gardant pas l'auteur) reste une information cachée jusqu'à la publication du compteur (PC32, lot S3). `C x R`
  (robots construits) reste compté comme un départ (NBL-D299, refus excessif connu).
- **Tests** : `test_partie_complete_revue.RobotMineDestructionTests`.

## NBL-D318 — Seconde revue de S1, mineur : le registre minier propre dans l'aperçu du brouillon (acceptée le 20 décembre 2026)

- **Constat** : NBL-D307 laissait une limite : l'aperçu du brouillon ne recevait pas `own_pending_mines` et pouvait
  accepter un lot que le dépôt refuse.
- **Décision** : `PlayerTurn` porte un champ optionnel `fiche_pending_mines` (vide par défaut et hors de
  `complet/1`), lu sur l'instantané par la même fonction que le dépôt (`turns._own_pending_mines`) ; la page du
  brouillon et la page de dépôt le passent à `render_draft` (paramètre optionnel), qui le donne à `preview` et à
  `validate`. Donnée propre du joueur, comme sa CAR (NBL-D257) ; rien n'est publié à autrui.
- **Tests** : `test_partie_complete_revue.DraftPendingMinesTests`.

## NBL-D319 — Pillages de S1, défaut 3 : un monde bombé est « vierge de pillage » (acceptée le 20 décembre 2026)

- **Sources** : R02 § VII.1.4 p. 39 (« Un monde bombé est considéré comme vierge de pillage » ; exemple `M_51 …
  Pi=2` devenu `M#51 (8,541,26) P=0{-351}(0)`), notations p. 49 (`M#28`, `Pi=2/4`) ; NBL-D98, NBL-D100, NBL-D102,
  NBL-D278, NBL-D310.
- **Défaut** (trouvé par `--pillages`, 91 parties arrêtées sur 300, graines 701 à 703) : après la bombe d'un monde
  déjà pillé, l'ouverture du tour suivant était refusée, `bombes_publiees_differentes_de_l_instantane`.
- **Cause racine** : deux chaînes jamais réunies avant `complet/1`. (1) `_resolve_bombs` gardait au monde bombé sa
  classe `PlunderedWorld` (rang et délai `Pi`) : la règle « vierge de pillage » était restée hors de la chaîne du
  Robotron, qui n'a pas de pillage (`docs/robotron.md`, limites de R7). (2) `player_report` publie d'abord l'historique
  de pillage (`PlunderedWorldIntel`), ensuite seulement la marque `M#` (`BombedWorldIntel`) : le monde bombé était
  publié sans sa marque, et `bombs_report_matches` (NBL-D100, NBL-D102) refusait à bon droit l'instantané suivant. Le
  contrôle n'est pas en cause et n'est pas modifié.
- **Décision** (`complet/1` seulement) :
  - la bombe retire l'historique de pillage du monde (`_unplundered`, paramètre facultatif `virgin` de
    `_resolve_bombs`) : le monde redevient `World`, `MiningWorld` ou `NamedWorld` ; s'il est repeuplé, son prochain
    pillage est le premier (80 points au Pirate) et la marque `Pi` ne reparaît qu'alors ;
  - un monde bombé puis pillé de nouveau publie les deux marques : classe nouvelle `PlunderedBombedWorldIntel`
    (`M#` et `Pi`), connue du point de reprise ; comme pour tout monde bombé de `complet/1`, le nom est omis
    (NBL-D278, PC32) ;
  - reprise (`_valid_complete_bombs`) : un monde bombé qui garde un historique de pillage au cadre « 14 » est refusé.
    Ce contrôle ne regarde que ce cadre : l'historique rétabli à partir d'un cadre suivant était accepté ; les cadres
    suivants, cadre final compris, sont tenus depuis NBL-D324.
- **Limites** : le format texte `M#… Pi=…` relève des formats publiés (PC32, lot S3). Hors de `complet/1`, bombe et
  pillage ne se rencontrent dans aucun profil : rien ne change.
- **Tests** : `test_partie_complete_revue.PlunderReviewTests` (`test_monde_pille_puis_bombe`,
  `test_monde_bombe_puis_pille`, `test_reprise_refuse_un_monde_bombe_reste_pille`).

## NBL-D320 — Pillages de S1, défaut 2 : convertis au prorata, robots épargnés (PC23 avancé) (acceptée le 20 décembre 2026 ; confirmée par le propriétaire le 23 décembre 2026)

- **Sources** : R02 § V.2 pp. 22–23 (« Il est possible à tout joueur de piller un ou plusieurs de ses mondes » ;
  « Tout joueur d'une autre classe pillant un de ses mondes sera pénalisé de 40 points »), § VI.2.1 pp. 27–28 (« Les
  robots ne comptent pas comme des populations dans ce cas et ne disparaissent donc pas suite à un pillage » ; « Sur
  un monde possédant des convertis, la disparition des populations se fait au prorata du rapport entre les convertis
  et les non-convertis. Il est donc possible qu'un monde pillé devienne entièrement converti […]. A la fin du tour,
  ce monde, bien qu'entièrement converti, n'appartiendra pas au missionnaire propriétaire des convertis » ; NOTE sur
  « PI »), § VI.4.2 p. 30 ; D16, D17, NBL-D16, NBL-D20, NBL-D48, NBL-D53, NBL-D134, NBL-D230, NBL-D309, NBL-D315 ;
  PC6, PC23 (I17).
- **Qui pille** : tout joueur pille ses propres mondes (§ V.2) ; seuls les points diffèrent (barème du Pirate, −40
  aux autres classes). Refuser le pillage aux autres classes serait contraire à R02 : le dépôt ne refuse rien de plus.
- **Défaut** : dans `complet/1`, le pillage retirait un tiers de la population sans toucher au registre des
  convertis ni distinguer les robots. Un Missionnaire qui pillait son monde à convertis était accepté, puis le lot
  levait seul `convertis_au_dela_de_la_population` (35 lots « SEUL ») ; sous ce seuil, le registre restait faux sans
  levée (seuls des non-convertis disparaissaient) ; un monde robotisé pillé perdait un tiers de ses robots.
- **Décision** : la règle attestée est appliquée dans `complet/1` (paramètres facultatifs `converts` et `robotized`
  de `_apply_world_plunder` ; sans eux, les autres profils gardent leur pillage à l'identique) :
  - *robots* : un monde robotisé est pillé (rang, délai de 4 tours, mines bloquées, points) sans aucune perte ;
    l'évènement `pillage_monde` porte un montant nul ;
  - *convertis* : la part convertie de la perte vaut `perte × C / P` arrondie au plus proche, la demi-unité aux
    non-convertis : même fonction (`_split_cargo_loss`) et même arrondi que NBL-D53, NBL-D134 et NBL-D179, sans
    tirage. Aucun évènement nouveau : le registre se déduit du montant publié ;
  - *monde rendu entièrement converti* : avec cet arrondi, le seul cas est un monde de 2 habitants dont 1 converti
    (le non-converti disparaît). Il reste à son propriétaire à la fin du tour ; `check_converts` (paramètre
    facultatif `plunder_exception`) admet un monde entièrement converti hors de sa Foi si, et seulement si, il a été
    pillé au tour même (délai `Pi` de 4). L'étape de capture du tour suivant le donne à sa Foi (NBL-D48) ;
  - *points* : inchangés (80, 50, 40, 30, 20 au Pirate ; −40 aux autres), dus aussi sur un monde à convertis ou
    robotisé. Le pillage n'est pas une destruction (PC6) : ni pénalité par population, ni martyr ;
  - *« PI » du Missionnaire* : la règle existante suffit (`WorldAtWeight16.may_plunder` : monde possédé à
    l'ouverture, pilleur déclaré par le nouveau propriétaire) ; le monde du Pirate pris par conversion au tour même
    est pillé s'il est déclaré pilleur.
- **Reprise** : `_valid_result_converts` applique le même partage aux `pillage_monde`, sur la population du cadre
  qui précède « 16 » (bornes d'un monde incertain comprises) ; `_valid_complete_replays` et le rejeu de
  `_apply_world_plunder` attendent une perte nulle sur un monde du registre final des robots (aucune règle ne
  robotise ni ne libère un monde après le poids 14) ; un monde final entièrement converti hors de sa Foi n'est admis
  que s'il porte un `pillage_monde` du tour. Contrefaçons refusées : convertis épargnés ou trop retirés, tiers des
  robots retiré.
- **Choix du projet, confirmés par le propriétaire le 23 décembre 2026** : l'arrondi au plus proche sans tirage (R02
  ne le fixe pas ; l'exemple de R02 n'a pas de convertis) et la prise par la Foi au tour suivant (R02 ne dit que « A la
  fin du tour »).
- **Limites** : convertis sur un monde robotisé : toujours `convertis_sur_monde_robotise_hors_tranche` (PC10, PC11,
  lot S2). Format texte d'un monde pillé à convertis ou robotisé : PC32.
- **Tests** : `PlunderReviewTests` (`test_regle_pure_du_prorata`, `test_missionnaire_pille_son_monde_a_convertis`,
  `test_pirate_pille_un_monde_a_convertis`, `test_monde_rendu_entierement_converti_par_le_pillage`,
  `test_pilleur_declare_par_le_missionnaire_qui_prend_le_monde`,
  `test_reprise_refuse_des_convertis_epargnes_par_le_pillage`, `test_robotron_pille_son_monde_robotise`,
  `test_autres_profils_inchanges`).

## NBL-D321 — Pillages de S1, défaut 1 : avance minière d'un monde pillé (acceptée le 20 décembre 2026)

- **Sources** : R02 § V.2 pp. 22–23 (« tant que le monde n'a pas récupéré du pillage, les mines ne pourront plus
  produire. Donc le monde aura une capacité minière de 0 pendant 4 tours »), § VI.6.2 pp. 33–35 (MEVA CM, exemple
  M_55) ; D17 (« le pillage bloque l'extraction, pas le palier d'ancienneté »), NBL-D37, NBL-D42, NBL-D44, NBL-D307.
- **Défaut** : un Explorateur qui pillait son monde dont une avance minière attend était accepté, puis le lot levait
  seul `avance_miniere_meva_hors_tranche` (304 lots de fuzz « SEUL » et 306 lots d'amorce sur 300 parties). La mise
  au point de la chaîne de l'Explorateur n'admettait que les classes `World` et `MiningWorld` : cette chaîne n'a pas
  de pillage, et un monde pillé (`PlunderedWorld`) y était inconnu.
- **Décision** (`complet/1` seulement) : la règle est déjà fixée par D17. Un monde pillé garde son avance : le
  compteur avance et franchit ses paliers pendant la récupération, seule l'extraction est bloquée (délai supérieur
  à 1, tour du pillage compris). Une mine qui s'ouvre sur un monde pillé garde son rang et son délai `Pi`
  (`PlunderedMiningWorld`). Hors de `complet/1`, la levée reste en place.
- **Limites** : un monde nommé : NBL-D323. Avance d'un monde d'autrui, non publiée : inchangé (PC32).
- **Tests** : `PlunderReviewTests.test_explorateur_pille_son_monde_dont_l_avance_attend`, `test_mine_pillee`.

## NBL-D322 — Pillages de S1 : pillage tiré par défaut et oracle des pillages (acceptée le 20 décembre 2026)

- **Constat** : jusqu'à l'option `--pillages` (NBL-D315), aucune mesure de `complet/1` ne contenait un pillage
  valide ; les trois défauts de NBL-D319 à NBL-D321 dataient du lot S1-a.
- **Décision** (`tests/partie_complete_mesure.py` seulement) : le pillage d'un monde possédé est tiré par défaut,
  pour toutes les classes ; `--sans-pillages` rend les tirages antérieurs (mesures des § 5.8.1 à 5.8.10, graines 201
  à 603) ; `--pillages` reste accepté, sans effet. `gardes_mesure.py complet`, qui tire les ordres du même
  générateur, mesure donc aussi les pillages ; ses autres familles ne changent pas.
- **Oracle** (`oracle_pillages`, compté dans `ORACLE_POINTS`) : points de chaque pillage recalculés depuis les seuls
  évènements publiés et les cadres du résultat, sans les fonctions du moteur (rang du pillage du monde, barème du
  Pirate, −40 aux autres classes, motif `pillages` publié seulement s'il n'est pas nul) ; perte (un tiers, D16 ;
  nulle sur un monde robotisé), population, rang et délai du monde après « 16 » ; convertis restants quand seule la
  conversion du poids 15 touche les convertis du monde au tour. *Rédaction corrigée par la troisième revue* : le
  rang n'était pas recalculé, il était lu du cadre du résultat qui précède « 16 » (rang de ce cadre plus un) ; un
  rang falsifié dans ce cadre passait l'oracle. Depuis NBL-D325, l'oracle prend le rang à l'instantané (premier rang
  sur un monde bombé au tour) ; la population d'avant le pillage reste celle du cadre qui précède « 16 ». Compteurs par famille : `pillage:ordinaire`,
  `:robotise`, `:convertis`, `:mine`, `:avance_miniere`, `:bombe`, `:tresor`.
- **Limites** : le nom des mondes (« M_m = nom ») n'est pas tiré par le générateur (NBL-D323 : tests seulement).
- **Tests** : `PlunderReviewTests` (oracle joué à chaque tour des scènes) ; `test_partie_complete.GeneratorSampleTests`
  joue désormais des pillages.

## NBL-D323 — Pillages de S1, cas voisin : nom d'un monde dont l'avance minière attend (acceptée le 20 décembre 2026 ; **remplacée par NBL-D333** le 23 décembre 2026)

- **Sources** : R02 § VIII.1 p. 47 (poids 16, « Pillages et nommages des mondes »), § VI.6.2 pp. 33–35 ; NBL-D70,
  NBL-D294, NBL-D307, NBL-D321 ; PC32.
- **Défaut** (cherché à côté du défaut 1, même site, même levée) : un monde nommé (`NamedWorld`, « monde ordinaire
  non minier ») n'a pas de mine dans les tranches. Nommer son monde dont une avance minière attend, ou mettre en
  valeur (MEVA CM) un monde nommé, était accepté, puis le lot levait seul `avance_miniere_meva_hors_tranche`. Le
  générateur ne tire pas de nom : jamais mesuré.
- **Décision** (`_complete_guard.named_mine_diagnostics`, `complet/1` seulement) : refus au dépôt, code nouveau
  `nom_et_avance_miniere_hors_tranche`, du nom d'un monde propre dont l'avance attend au registre du joueur
  (`own_pending_mines`, NBL-D307), de la MEVA CM d'une flotte en orbite d'un monde publié avec un nom, et, dans un
  même lot, du nom et de la MEVA CM du même monde. Aucune règle n'est inventée : le nom d'une mine relève des formats
  publiés (PC32, lot S3).
- **Limites** : un autre joueur qui nomme son monde au tour même d'une MEVA CM d'un Explorateur reste une
  information cachée.
- **Remplacée** : le propriétaire a décidé le 23 décembre 2026 qu'on peut nommer tout monde qu'on possède, mines
  comprises (NBL-D333). Le refus, son code et ses tests sont retirés.

## NBL-D324 — Troisième revue de S1, B1 : un monde bombé ne garde aucun historique de pillage après le cadre « 14 » (acceptée le 20 décembre 2026)

- **Sources** : R02 § VII.1.4 p. 39 (« Un monde bombé est considéré comme vierge de pillage ») ; NBL-D310, NBL-D319.
- **Défaut** (revue de contrôle, bloquant) : `_valid_complete_bombs` ne regardait que le cadre « 14 ». Un monde bombé
  dont l'historique (`PlunderedWorld`, rang et délai `Pi`) était rétabli à partir du cadre « capture », « 16 »,
  « 17 » ou au seul cadre final était repris : le monde repartait pillé au tour suivant. Reproduction : `vb.py 11 b3`
  du réviseur (12 contrefaçons acceptées sur 16).
- **Décision** (`_checkpoint._complete_anchor_fault`, `complet/1` seulement) : un monde qui porte un `monde_bombe`
  n'a aucun historique de pillage dans les cadres à partir de « 14 », cadre final compris. Seule exception : un
  `pillage_monde` du tour sur ce monde, qui donne alors le rang 1 et le délai 4 à partir du cadre « 16 ». Cette
  exception est écrite par symétrie avec la règle générale de NBL-D325 ; elle ne se produit pas dans la résolution
  (le monde bombé n'a plus de propriétaire : le pillage du même tour est refusé, `pillage_monde_non_possede`).
- **Tests** : `test_partie_complete_revue.AnchorReviewTests` (`test_monde_bombe_sans_historique_apres_le_cadre_14`,
  25 contrefaçons ; `test_monde_bombe_et_pille_au_meme_tour`).

## NBL-D325 — Troisième revue de S1, M1 : rang et délai `Pi` ancrés à l'instantané (acceptée le 20 décembre 2026)

- **Sources** : R02 § V.2 pp. 22–23, § VI.2 p. 27 (barème du Pirate par rang) ; D16, D17, NBL-D309, NBL-D315,
  NBL-D319, NBL-D321.
- **Défaut** (revue de contrôle, majeur) : le rejeu du pillage (NBL-D315) part du cadre du résultat qui précède
  « 16 », et le rang se lisait de ce même cadre. Rien n'ancrait ce cadre à l'instantané : effacer l'historique d'un
  monde pillé trois fois dans les cadres d'avant « 16 » donnait le premier rang (80 points au lieu de 30) ; ramener à
  1 le délai d'un monde en récupération faisait passer pour appliqué un pillage refusé en vrai. Au cadre final, le
  délai et l'historique se lisaient du résultat : historique effacé sans bombe, rang changé, délai non décrémenté,
  historique inventé sur un monde jamais pillé. Reproductions : `vc.py 11` (scènes R et R'), `vb.py 11 b1 b2 b5`.
- **Vérifié d'abord sur la résolution réelle** (lecture de `coloniser.resolve_turn`, puis sonde sur 1 173 tours réels
  de trois séries du générateur, § 5.8.12) : l'historique de pillage d'un monde ne change qu'à trois étapes. La bombe
  le retire au poids 14 (`_unplundered`, 22 cas). Le pillage l'avance au poids 16 (rang + 1, délai 4 ; 1 888 cas). La
  mise au point baisse de 1 le délai de tout monde pillé qui n'est pas pillé au tour, plancher 0 (5 507 cas). Les
  changements de type le gardent : mine prise à l'émigration du poids 5 ou prise ou neutralisée à l'étape de
  capture (`_start_mine_possession`, `_remove_mine_possession` : 159 cas), mine ouverte à la mise au point sur un
  monde pillé (NBL-D321, 45 cas), nom du poids 16 (`PlunderedNamedWorld`, lu dans le code : le générateur ne tire
  pas de nom), don d'un monde. Ni capture, ni
  conversion, ni neutralisation, ni tir, ni attaque de robots ne le touchent.
- **Décision** (`_checkpoint._complete_anchor_fault`, `complet/1` seulement) : dans tout cadre, l'historique d'un
  monde est celui de l'instantané, corrigé de ces trois seules étapes : absent à partir du cadre « 14 » sur un monde
  bombé ; rang suivant (1 sans historique) et délai 4 à partir du cadre « 16 » sur un monde qui porte un
  `pillage_monde` (évènement lui-même rejoué, NBL-D315) ; au cadre final, délai baissé de 1 (plancher 0) sur tout
  autre monde pillé. Il s'ensuit : rang et délai attendus, aucun historique inventé, aucun historique effacé hors de
  la bombe. La suite des cadres est fixée (`_COMPLETE_FRAMES` : elle ne dépend que du profil) ; un cadre ajouté,
  retiré ou renommé est refusé, ce dont dépendent les règles par cadre de cette décision et de NBL-D326.
- **Oracle** (`partie_complete_mesure.oracle_pillages`) : le rang d'un pillage est pris à l'instantané (premier rang
  sur un monde bombé au tour), et non plus au cadre du résultat qui précède « 16 » (rédaction de NBL-D322 corrigée).
- **Limites** : le propriétaire du monde au cadre qui précède « 16 », dont dépend le refus
  `pillage_monde_non_possede`, reste lu du résultat (NBL-D328).
- **Tests** : `AnchorReviewTests` (`test_rang_ancre_a_l_instantane`, `test_pillage_d_un_monde_en_recuperation`,
  `test_delai_decremente_a_la_mise_au_point`, `test_suite_des_cadres`).

## NBL-D326 — Troisième revue de S1, M3 : stock de MP des mondes et cargaison de MP des flottes suivis de cadre en cadre (acceptée le 20 décembre 2026)

- **Sources** : R02 § V.3 pp. 23–24 et § VIII.1 pp. 46–47 (poids 8, 9 et 13), § III.1.6 p. 8 (extraction) ; D10, D17,
  D19, NBL-D56, NBL-D162, NBL-D300, NBL-D315.
- **Défaut** (revue de contrôle, majeur) : `_valid_complete_cargo_flows` ne rejouait les chargements que si le lot
  gelé en portait (`if loads:`), et `_valid_result_mp_loads` rendait la main dès qu'aucun ordre de chargement
  n'existait. Avec un ordre, seule la flotte de l'ordre était comparée. Une cargaison de MP s'inventait donc sans
  évènement, sur une flotte sans ordre, à partir de tout cadre ou au seul cadre final, au-delà même de la place de la
  flotte ; le stock d'un monde se gonflait au cadre final. Reproductions : `vc.py 11` (scène L), `vb.py 11 c1`.
- **Vérifié d'abord sur la résolution réelle** (même lecture, même sonde) : la cargaison de MP d'une flotte ne monte
  qu'au poids 13 (`chargement_mp`, 2 106 cas) ; elle baisse au poids 2 (sondage, D10 : 303 cas), au poids 8
  (livraisons, 1 441), au poids 9 (PC, 101), au poids 14 (combat, embuscade, trou noir : 4), au piratage et au cadeau
  (excédent sur la capacité du nouveau propriétaire, D19). Le stock d'un monde ne monte qu'au poids 8 (1 403 cas) et
  à la mise au point (extraction, 1 089) ; il baisse aux poids 3 (constructions, recherches : 2 238), 4 (plafond :
  492), 5 (émigrations : 612), 6 (industries : 57), 13 (chargements : 1 821) et 14 (bombe : 85). Aucune flotte n'est
  créée ni retirée pendant un tour ; la mise au point ne change aucune flotte.
- **Décision** (`_checkpoint._complete_anchor_fault`, `complet/1` seulement), du cadre « initialisation », comparé à
  l'instantané, au cadre final, chaque cadre comparé au précédent :
  - *flottes* : chaque cadre porte les flottes de l'instantané ; la cargaison de MP monte au cadre « 13 » seulement,
    de la somme des `chargement_mp` de la flotte, et rien d'autre de la flotte ne change à ce cadre, **même sans ordre
    de chargement** ; elle baisse au cadre « 2 » de son `perte_mp_sondage`, au cadre « 9 » de ses `dechargement_pc`,
    aux cadres « piratage » et « 17 » de l'excédent sur la capacité du Pirate ou du destinataire
    (`cargaison − max(0, cargaison − (VC + VT × CAR))`, fiches du résultat) si elle est piratée ou donnée ; elle peut
    baisser aux cadres « 8 » (montant exact par NBL-D315) et « 14 » ; elle ne change dans aucun autre cadre. La mise au
    point ne change aucune flotte : la cargaison finale est celle du cadre « 17 » ;
  - *mondes* : le stock monte au cadre « 8 » seulement (montant exact par NBL-D315) et au cadre final, de la somme des
    `extraction_mp` du monde, qui doit alors être une mine, extraire au plus sa capacité finale, n'être pas pillée au
    tour et n'avoir pas eu un délai `Pi` supérieur à 1 (D17) ; il baisse au cadre « 13 » de la somme des
    `chargement_mp` pris sur lui ; au cadre « 14 » il tombe à zéro sur un monde bombé et ne change pas ailleurs ; il
    peut baisser aux cadres « 3 » à « 6 » ; il ne change dans aucun autre cadre ;
  - les `chargement_mp`, `perte_mp_sondage`, `dechargement_pc` et `extraction_mp` portent une quantité entière
    positive et la phase de leur étape.
- **Reste lu du résultat, précisément** : (1) le montant des baisses de stock des cadres « 3 » à « 6 » (coût des
  constructions, des recherches, du plafond, des émigrations et des industries : une baisse peut être gonflée, pas
  réduite au-dessous de zéro ni changée en hausse) ; (2) la baisse de cargaison du cadre « 14 » (combat non recalculé,
  NBL-D226) ; (3) les `perte_mp_sondage`, `dechargement_pc` et `extraction_mp` eux-mêmes : les cadres leur sont liés,
  mais l'évènement n'est pas recalculé depuis le lot gelé (une extraction peut être réduite, ou gonflée jusqu'à la
  capacité finale de la mine ; un `dechargement_pc` inventé retire des MP à une flotte).
- **Tests** : `AnchorReviewTests` (`test_chargement_de_mp_invente_sans_ordre`, trois lots, 14 contrefaçons chacun ;
  `test_cargaison_et_stock_avec_un_chargement_reel` ; `test_cargaison_d_une_flotte_piratee`).

## NBL-D327 — Troisième revue de S1, M2 : population d'un monde dont le seul ordre touchant est un pillage (acceptée le 20 décembre 2026)

- **Sources** : D16 (perte d'un tiers) ; NBL-D312, NBL-D315, NBL-D316, NBL-D320.
- **Défaut** (revue de contrôle, majeur) : NBL-D316 rangeait le pillage parmi les ordres qui « touchent » un monde.
  La population d'un monde pillé se lisait alors du résultat dans tous les cadres : décalée d'un montant constant
  avant et après le pillage, ou changée au seul cadre d'ouverture, elle était reprise. Reproduction : `vb.py 11 d4`.
- **Décision** (`_checkpoint._complete_touched_worlds` et `_valid_complete_final_frame`, `complet/1` seulement) : le
  pillage ne « touche » plus. Un monde qu'aucun autre ordre ne touche garde sa population d'ouverture, moins la
  mortalité de surpopulation publiée, jusqu'au cadre « capture » ; du cadre « 16 » à la mise au point, cette
  population moins la perte du `pillage_monde`, elle-même rejouée (NBL-D315 ; nulle sur un monde robotisé, NBL-D320).
  Le cadre final suit par la croissance (NBL-D312 : nulle sur un monde pillé au tour).
- **Sans faux refus** : la règle étend celle des mondes non touchés (NBL-D316), mesurée sans faux refus depuis le
  § 5.8.10, de la seule perte que le poids 16 retire (`new.population == old.population − perte`, déjà contrôlé).
- **Limite gardée** : un monde pillé *et* touché par un autre ordre du lot reste dans la limite de NBL-D328.
- **Tests** : `AnchorReviewTests.test_population_du_monde_pille` (10 contrefaçons) ;
  `CheckpointReviewTests.test_mondes_touches_par_effet` (liste corrigée).

## NBL-D328 — Troisième revue de S1 : le point de reprise n'est pas un rejeu complet du tour (acceptée le 20 décembre 2026)

- **Sources** : NBL-D226, NBL-D309 à NBL-D312, NBL-D315, NBL-D316, NBL-D324 à NBL-D327.
- **Constat** : la reprise de `complet/1` ne rejoue pas le tour. Elle recalcule ou rejoue des étapes, chacune à partir
  d'un cadre du résultat, et borne le reste. Trois revues ont chacune trouvé des contrefaçons acceptées dans ce qui
  n'était pas encore recoupé ; chaque correction ferme une famille, aucune ne ferme la classe. Des rédactions
  antérieures le laissaient mal voir (« un pillage ne se lit plus des issues du résultat », « rangs recalculés »,
  « la reprise refuse un monde bombé qui garde son historique ») : corrigées.
- **Limite générale** : un résultat stocké peut différer de la résolution réelle sur tout ce que la liste ci-dessous
  nomme, et être repris. Reste lu du résultat :
  1. *monde touché par un ordre* (robots construits ou transformés, émigration, déchargement ou chargement de
     populations, tir sur les populations, attaque de robots, bombe) : sa population dans tous les cadres qui
     précèdent la mise au point, hors des étapes recalculées ; l'arrivée ou le départ d'une émigration y est
     falsifiable (`vb.py 11 d3` : 7 contrefaçons acceptées) ;
  2. *industries* de tout monde, entre l'ouverture et l'ouverture plus les industries du lot : une industrie
     construite retirée avec son motif, une industrie refusée au budget ajoutée (`vb.py 11 d1` : 3 acceptées) ;
  3. *MP* : montant des baisses de stock des cadres « 3 » à « 6 », baisse de cargaison du cadre « 14 »,
     `perte_mp_sondage`, `dechargement_pc` et `extraction_mp` (NBL-D326) ;
  4. *combat du poids 14* : non recalculé hors des tirs publiés (NBL-D226, NBL-D311) ;
  5. *mise au point* : croissance retirée sans tirage, mortalité de surpopulation lue de son évènement, activité
     (blocage) et mine (capacité, compteur) de l'état final non refaites (NBL-D312) ;
  6. *cadre de départ de chaque rejeu* (déchargements : cadre qui précède « 8 » ; chargements : dernier cadre « 12 » ;
     pillages : cadre qui précède « 16 » ; piratage : cadre qui précède « piratage ») pour tout ce que les points 1 à
     5 laissent libre, dont le propriétaire d'un monde au moment du pillage.
  Cette liste réunit ce que les revues ont établi ; elle n'est pas donnée pour complète. Seul un rejeu complet la
  ferme : c'est la vérification de NBL-D329, hors de la reprise.
- **Suite donnée au lot S2, bloc 0** : la proposition d'origine (rejeu complet par `resolve_turn` *à la reprise*) est
  **écartée**. `docs/reprise-durable.md` interdit tout calcul du moteur sur un tour déjà commité, et
  `FinaleDurableTests.test_cycle_planifie_du_dernier_tour` fixe cette interdiction. Le rejeu devient une vérification
  explicite, hors reprise (NBL-D329). La limite ci-dessus reste donc vraie à la réouverture : les contrôles par étape
  sont gardés, et la vérification détecte ce qu'ils laissent passer (NBL-D331).
- **Non retenu dans ce lot** : égalité exacte des industries et de la population d'un monde touché. Elle demande de
  refaire l'émigration, les déchargements et le budget, soit le rejeu lui-même ; une borne plus étroite posée à la
  main risquait un faux refus, contre l'exigence du lot.
- **Note du réviseur sur NBL-D321, à traiter au lot S3** (formats publiés, PC32) : affichage et points de capacité
  d'une mine pendant le blocage par pillage. État constaté dans le code, non modifié ici : pendant la récupération,
  l'extraction est bloquée tant que le délai dépasse 1 à l'entrée de la mise au point ; le motif `capacite_miniere`
  de l'Empereur ne compte que les mondes dont le délai final est nul (D17) ; le rapport affiche « Capacité minière
  acquise » tant que le délai publié est positif. Avec NBL-D321, une mine peut s'ouvrir ou franchir un palier sur un
  monde pillé pendant ce blocage : ce que le rapport montre alors au propriétaire et ce que l'Empereur marque sont à
  arrêter avec les formats de S3.
- **Tests** : `AnchorReviewTests.test_limite_connue_monde_touche_par_une_emigration` fixe les points 1 et 2 : deux
  contrefaçons acceptées à la reprise, toutes deux détectées par la vérification (NBL-D329).

## NBL-D329 — Lot S2, bloc 0 : vérification d'une partie par rejeu, hors reprise (acceptée le 23 décembre 2026)

- **Sources** : `docs/reprise-durable.md` (Résolution : « S'il a été commité, aucun calcul du moteur et aucun tirage
  supplémentaire ne sont exécutés » ; « L'empreinte détecte la corruption ordinaire, pas une réécriture délibérée ») ;
  AGENTS.md (rejeu à entrées et aléa identiques) ; `docs/dossier-rejeu.md` ; NBL-D328.
- **Décision** : `restore`, `_read`, `_apply` et toute lecture n'exécutent jamais le moteur, comme avant. Une opération
  séparée, `replay_verification.verify_game(partie)`, lancée à la demande par l'exploitation ou les tests, refait
  chaque tour résolu, publié ou non, depuis l'instantané, le lot gelé et le plan de tirages (injecté ou graine), et
  compare le résultat entier au résultat stocké : mêmes classes, mêmes champs, tuples dans le même ordre.
- **Compte rendu** : par tour, `conforme`, `divergent` (`resultat_different` ou `levee_du_moteur`) ou `non_resolu`.
  Ni graine, ni ordre, ni identifiant d'objet ou de joueur, ni message du moteur.
- **Lecture seule** : un `SELECT` du dernier état commité ; aucun verrou d'écriture, rien n'est écrit, publié ni
  notifié. Aucun autre module n'importe celui-ci : ni reprise, ni runner, ni web, ni lanceur.
- **Tous les profils** : l'opération ne change ni n'enregistre rien ; un verdict faux ne pourrait bloquer aucune partie.
  Mesuré sans divergence sur 93 profils (NBL-D331).
- **`arbitration_replay` non réutilisé** : un dossier ne prend qu'un tour publié et compare une empreinte JSON, qui ne
  distingue pas deux classes aux mêmes champs. La vérification lit l'état déjà validé par la reprise. Elle appelle le
  moteur par `publication.resolve_turn`, le nom que remplacent les tests qui interdisent tout recalcul.
- **Lecture écartée : rejeu à la réouverture** (proposition de NBL-D328). Il relancerait le moteur sur des tours
  commités, contre le contrat de reprise et contre `FinaleDurableTests.test_cycle_planifie_du_dernier_tour`. Une partie
  honnête deviendrait aussi illisible dès que le moteur changerait.
- **Limites** : le verdict vaut pour le moteur qui vérifie. Un tour résolu par une version dont une règle a été corrigée
  sur place (NBL-D55) sortira divergent sans fraude ; le fichier ne garde pas la version du code. Une vérification lit
  toute la partie. Un état que la reprise refuse lève `DurabilityError`, sans compte rendu. Le reste : NBL-D331.
- **Tests** : `test_partie_complete_rejeu.CompleteGameTests` (partie réelle, lecture seule, absence d'appel, contrefaçon,
  ordre, levée du moteur, état refusé), `OtherProfileTests.test_plan_injecte_et_graine`.

## NBL-D330 — Lot S2, bloc 0 : l'instantané suivant est celui que le résultat dérive (acceptée le 23 décembre 2026)

- **Sources** : NBL-D171, T09z, lots M2, M7, R3 (registres déjà tenus de suivre « exactement le résultat officiel ») ;
  `docs/reprise-durable.md` (« liens incohérents entre étapes » refusés).
- **Défaut** : `GameTurns.open`, par où passent l'ouverture et la reprise, comparait au résultat N les registres de
  l'instantané N+1, mais ni les mondes, ni les flottes, ni les joueurs. Six falsifications sur six acceptées à la
  reprise : MP +5, VP +3, ordre des mondes, VC +5, score +100, ATT +1.
- **Décision** (`complet/1` seulement) : l'instantané N+1 doit être égal à `publication.following_snapshot(instantané N,
  résultat N, révision)`, ordre compris ; sinon `instantane_different_du_resultat` (à la reprise : `etat_corrompu`).
  `local_pilot.next_snapshot` appelle la même fonction, extraite sans changement. C'est une copie de champs : le moteur
  n'est pas lancé (vérifié par un test qui le remplace).
- **Instantanés légitimes différents** (établi par lecture du code) : la révision et l'échéance, choisies par
  l'orchestrateur, restent libres. La première ouverture n'a pas de résultat antérieur : aucun contrôle. Après le
  dernier tour, rien ne s'ouvre (`partie_terminee`). `run_scheduled_cycle` et `open_next` passent par `next_snapshot`.
  `DurableGame.open` accepte un instantané fourni par l'appelant, mais aucune opération d'arbitre ne modifie l'état
  entre deux tours. Si une telle correction est un jour voulue dans `complet/1`, elle devra être enregistrée et tracée :
  l'ouverture la refuse aujourd'hui.
- **Autres profils : même faille, non corrigée** (consigne : profils existants inchangés). Mesure dans la suite
  existante, sur les 76 ouvertures suivantes de 48 profils : les 76 instantanés réels sont égaux à la dérivation ; 442
  falsifications sur 447 sont acceptées à la reprise. Les 5 refus portent sur les VC d'une flotte, dans trois profils à
  trésors (`contenants_de_tresors_differents_du_resultat`, lu dans le code). Étendre le contrôle reste une décision à prendre.
- **Tests** : `CompleteGameTests.test_instantane_suivant_falsifie` (huit falsifications, deux tours),
  `test_ouverture_d_un_instantane_non_derive`, `test_resultat_sans_le_score_d_un_joueur`,
  `OtherProfileTests` (ouverture inchangée hors de `complet/1`).

## NBL-D331 — Lot S2, bloc 0 : ce que voient la reprise et la vérification (acceptée le 23 décembre 2026)

> **Modifiée par NBL-D340** : la réouverture ne refait plus les contrôles par étape. Tout résultat bien formé est repris ; seule
> la vérification trouve un écart aux règles.

- **Sources** : NBL-D186, NBL-D190, NBL-D328 à NBL-D330.
- **Falsifiable à la réouverture, détecté par la vérification** : tout écart du résultat stocké que les contrôles par
  étape laissent passer, soit la liste de NBL-D328 (population d'un monde touché, industries dans leurs bornes,
  montants de MP, combat du poids 14, mise au point) et l'ordre des mondes et des flottes d'un cadre.
- **Vu par ni l'une ni l'autre** :
  1. l'instantané du premier tour tant que ce tour est ouvert ; une fois gelé, l'empreinte du lot refuse qu'on le
     change seul ;
  2. une chaîne refaite : instantané, dépôt, échéance ou graine changés, puis gel, résultats, rapports et instantanés
     recalculés jusqu'au dernier tour ;
  3. un fichier amputé de ses derniers tours, ou de ses premiers si les rapports initiaux sont remplacés ;
  4. dans un rapport publié, ce que NBL-D186 ne recoupe pas : score, issues, noms, souvenirs. Ni la reprise ni la
     vérification ne reprojettent un rapport ;
  5. les dépôts du tour encore ouvert, les comptes, les horodatages et le motif d'un accord ;
  6. hors de `complet/1`, un instantané N+1 falsifié avant le gel du tour N+1 (NBL-D330).
  Les points 1, 2, 3 (derniers tours), 4 (score) et 6 sont exécutés par des tests ; le reste est déduit du code. Seule une preuve gardée hors du
  fichier (copie, empreinte conservée ailleurs) les fermerait ; aucune n'est proposée ici.
- **Générateur** : `--reprise` vérifie chaque tour repris, puis chaque partie finie, installée dans un fichier SQLite et
  rouverte. `--contrefacons` compte à part `refusee` (reprise), `verification_seule` et `ACCEPTEE` (ni l'une ni l'autre),
  avec deux familles nouvelles : `limite:` (NBL-D328) et `instantane:` (NBL-D330).
- **Tests** : `CompleteGameTests.test_limites_communes` ; `test_partie_complete_garde.CheckpointTests` ;
  `test_partie_complete.GeneratorSampleTests`. Mesures : `docs/partie-complete.md` § 5.9.

## NBL-D332 — Lot S2, bloc 0 : faux refus d'un monde entièrement converti sous un allié en guerre (acceptée le 23 décembre 2026)

- **Sources** : R02 § VI.4.2 p. 30 et § VII.4 p. 44 ; NBL-D48 (un monde entièrement converti passe à sa Foi, quelles que
  soient les flottes en guerre) ; NBL-D175, NBL-D218 (on ne prend pas le monde d'un allié déclaré).
- **Défaut** (antérieur au lot, reproduit à 56d9a98) : `_valid_allied_captures` exigeait qu'un monde non protégé où seuls
  des alliés déclarés sont en guerre garde son propriétaire, même si la conversion le donne à sa Foi. La reprise refusait
  alors une partie réelle. Dans une partie durable, le résultat n'aurait pas pu être commité et le tour serait resté
  bloqué (déduit du code : `_payload` refuse un état non restaurable). Trouvé avec la graine 1001 : partie 52, tour 13 ; le propriétaire charge 12 habitants et laisse un seul
  converti.
- **Décision** (`complet/1`, seul profil à réunir convertis et alliances) : la règle ne s'applique pas à un monde que le
  registre final donne entièrement converti à une Foi, qui en est propriétaire au cadre « capture » par une
  `capture_conversion`. Ce registre est déjà recalculé (`_valid_result_converts`). Le moteur ne change pas.
- **Tests** : `ConvertedAlliedWorldTests` : monde entièrement converti repris, le même sans son évènement refusé ; monde
  partiellement converti gardé, sa prise inventée refusée.

## NBL-D333 — Lot S2, bloc 1 : tout monde possédé se nomme, mines comprises (décision du propriétaire, 23 décembre 2026)

- **Remplace** NBL-D323.
- **Sources** : R02 § III.1.1 (« Seul le propriétaire d'un monde peut le nommer » ; « Chaque ordre de ce type annule et
  remplace le précédent »), sans exclusion des mines ; § VIII.1 p. 47 (poids 16) ; I26, PC32 pour le seul nom.
- **Décision** (`complet/1` seulement) : le propriétaire d'un monde le nomme quel que soit son état : mine, avance de
  MEVA en attente, monde pillé, robotisé ou à convertis. Une mine s'ouvre sur un monde nommé. Le code
  `nom_et_avance_miniere_hors_tranche` est retiré.
- **Le nom suit le monde** dans tous ses changements : pillage et fin d'historique, prise, neutralisation, ouverture d'une
  mine, bombe. Seul un nouveau nom donné par le propriétaire le change. Un monde bombé garde la règle existante : le
  rapport publie `M#` sans son nom, que le monde garde dans l'instantané.
- **Moteur** : classes `NamedMiningWorld` et `PlunderedNamedMiningWorld`. `retyped_world` change une seule qualité (mine
  possédée, nom, pillage) et garde les autres ; il remplace les conversions écrites à la main. `_apply_world_names` reçoit
  le paramètre facultatif `mines`.
- **Rapport** : nom et données de la mine publiés ensemble (`NamedWorldIntel`, `PlunderedNamedWorldIntel`), avec la
  visibilité existante. Le brouillon propose le nom d'une mine.
- **Reprise** (`_checkpoint._valid_complete_names`) : `_apply_world_names` est rejouée sur le cadre qui précède « 16 »
  (issues, évènements, noms) ; dans chaque cadre, le nom et la classe de chaque monde doivent suivre. Le tour n'est pas
  recalculé.
- **Générateur** : noms tirés par défaut, mines favorisées ; `--sans-noms` rend les tirages antérieurs. Oracle
  `oracle_noms`, contrefaçons `nom:*`.
- **Limite** : le format texte d'un monde minier nommé relève de PC32 (lot S3).
- **Tests** : `tests/test_partie_complete_noms.py`.

## NBL-D334 — Lot S2, bloc 1 : robots contre une population qui compte des convertis (acceptée le 23 décembre 2026)

- **Remplace** NBL-D314 ; code la règle de NBL-D235 (Q15).
- **Sources** : R02 § VI.5.1 pp. 31–32 (un robot tue quatre populations, quatre populations tuent un robot), § IV.2 p. 15
  (« tous les types de populations »), § VII.4 p. 44, § VI.4 p. 29 (2 points par martyr, « sauf s'ils sont tués par la
  cible de son Jihad »), § VIII.1 pp. 46–47 ; I1, I2, I5 ; PC10, PC12, PC14 ; NBL-D53, NBL-D82, NBL-D204, NBL-D236.
- **Décision** (`complet/1` seulement) : une attaque de robots, des robots émigrés ou déchargés et les robots d'un monde
  où arrivent des humains affrontent toute la population, convertis compris.
  - Convertis tués : part au prorata de la population avant les tués, demi-unité aux non-convertis (NBL-D53).
  - Plusieurs Foi présentes avant la conversion : partage aux plus forts restes ; à égalité, la Foi qui a le plus de
    convertis, puis l'ordre des joueurs. PC14 est un choix du projet, pas une règle attestée.
  - Chaque converti tué par un autre joueur est un martyr (+2 à sa Foi), sauf si ce joueur est la cible du Jihad de cette
    Foi. Les robots d'un Missionnaire qui tuent ses propres convertis ne font pas de martyrs.
  - Points du propriétaire des robots : barème unique (`destruction_scores`). Les robots d'un Missionnaire lui coûtent
    1 point par population, ou lui en rapportent 2 si elle est à la cible de son Jihad (PC12).
- **Moteur** : `faith_death_events` donne les évènements `convertis_tues_par_robots` (monde, auteur, Foi) et
  `martyrs_robots` (monde, Foi, auteur) ; `_apply_faith_deaths` les applique après chaque étape qui tue. Les convertis
  arrivés rejoignent le registre avant l'étape des robots. `_robot_meetings` les admet.
- **Reste levé** : un même joueur qui envoie robots et populations sur un monde (PC20). Le dépôt refuse aussi ses robots
  avec ses propres « D x C » ou « D x P » sur ce monde.
- **Reprise** (`_checkpoint._FaithWalk`) : la population humaine est suivie depuis le cadre précédent, les morts et les
  martyrs attendus sont recalculés à la fin de chaque étape et comparés aux évènements, à leur place. Les convertis partis
  vers un trou noir sont recalculés du lot gelé : plus aucun monde n'est « incertain » dans ce profil. Le tour n'est pas
  recalculé.
- **Générateur** : l'excuse `hidden_mission` est retirée, sans objet. Oracle `oracle_foi`, option `--foi` (rencontres
  dirigées), contrefaçons `foi:*`.
- **Limite** : les humains arrivés sur un monde robotisé sont tués sans victime désignée (émigrants mêlés, NBL-D236,
  NBL-D282). Les robots d'un Missionnaire y perdent donc 1 point par population, même si elle vient de la cible du Jihad.
- **Tests** : `tests/test_partie_complete_foi_robots.py`.

## NBL-D335 — Lot S2, bloc 1 : aucune conversion sur un monde robotisé (acceptée le 23 décembre 2026)

- **Remplace** NBL-D289.
- **Sources** : R02 § III.1.5 pp. 7–8, § VI.4.2 p. 30 (la conversion porte sur une « population n'ayant pas encore trouvé la
  Foi ») ; I3 ; PC11.
- **Décision** (`complet/1` seulement) : un robot n'est ni converti ni convertisseur. Les VC en guerre d'un Missionnaire
  sur un monde robotisé au poids 15 sont sans effet, sans tirage. Les refus et la levée
  `convertis_sur_monde_robotise_hors_tranche` disparaissent. Un instantané qui réunit robots et convertis sur un même monde
  est invalide (`convertis_sur_monde_robotise`).
- **Reprise** : la conversion est rejouée avec les mondes robotisés du résultat.
- **Tests** : `tests/test_partie_complete_foi_robots.py`.

## NBL-D336 — Lot S2, bloc 1 : bombe sur un monde où vivent des convertis (acceptée le 23 décembre 2026)

- **Remplace** NBL-D290.
- **Sources** : R02 § VII.1.4 p. 39 (« Toute vie qui s'y trouvait est entièrement et instantanément tuée »), § VI.4 p. 29
  (martyrs, Jihad) ; I6, I7 ; PC6, PC10 ; NBL-D98, NBL-D99, NBL-D239, NBL-D274.
- **Décision** (`complet/1` seulement) : la bombe tue tous les convertis du monde. Entre plusieurs largueurs, les convertis
  se partagent à parts égales entre les flottes, comme les autres destructions (NBL-D239), puis entre Foi (NBL-D334).
  Chaque part tuée par un autre joueur que le Missionnaire fait des martyrs, sauf si ce joueur est la cible de son Jihad.
  Les points du largueur ne changent pas : barème unique et NBL-D274.
- **Ordre** : tirs, bombes, puis attaques de robots qui attendaient la bombe (NBL-D239). Les robots ne trouvent plus de
  converti.
- **Moteur et reprise** : mêmes fonctions que NBL-D334, évènements `convertis_tues_par_bombe` et `martyrs_bombe`.
- **Dépôt** : le refus `convertis_au_dela_de_la_population` est retiré de la garde. La levée de même nom reste dans le
  moteur comme contrôle de cohérence à la mise au point.
- **Tests** : `tests/test_partie_complete_bombes.py`.

## NBL-D337 — Lot S2, bloc 1 : bombe sur une mine (acceptée le 23 décembre 2026)

> **Amendée dans `complet/1` par NBL-D388.**

- **Sources** : R02 § VII.1.4 p. 39 (population, industries, VI, VP et limite de population disparaissent, « le monde
  devient forcément neutre ») ; I26, PC18 pour la seule bombe ; NBL-D98, NBL-D101, NBL-D106.
- **Décision** (`complet/1` seulement) : la bombe se largue sur une mine comme sur un autre monde. Le monde devient neutre
  comme une mine neutralisée : son compteur de possession disparaît, ses MP sont détruits (NBL-D98). La capacité minière
  demeure, car R02 ne la cite pas parmi ce qui disparaît ; c'est un choix du projet (PC18). Le nom demeure (NBL-D333).
- **Suite** : un monde sans population ne se prend pas au poids 15, même sous une flotte en guerre. La mine bombée reste
  neutre tant qu'elle n'est pas repeuplée.
- **Reprise** (`_checkpoint._valid_complete_capacity`) : la capacité de chaque monde ne change dans aucun cadre avant la
  mise au point ; elle y gagne la seule `augmentation_capacite_miniere` publiée.
- **Limite antérieure, mesurée** : le compteur de possession d'une mine (`possession_turns`), falsifié dans les cadres,
  passe la reprise ; seule la vérification par rejeu le voit (NBL-D331).
- **Dépôt et brouillon** : `bombe_mine_hors_tranche` ne s'applique plus à ce profil ; le brouillon propose l'ordre et
  rappelle les trois règles (mine, martyrs, Jihad).
- **Reste levé** : tirs sur le monde, robots et cargaisons de populations sur une mine (PC18) ; bombe et attaque de robots
  du même joueur sur un même monde (PC20).
- **Tests** : `tests/test_partie_complete_bombes.py`.

## NBL-D338 — Trésors de `complet/1` : la pièce suit toujours son support (acceptée le 23 décembre 2026)

- **Source** : R02 § III.6 pp. 12–13 (un trésor est sur un monde ou dans une flotte, ses points vont au propriétaire).
- **Décision** (`complet/1` seulement) : un trésor reste sur son monde ou dans sa flotte, quel que soit l'ordre ou l'étape
  qui en change le propriétaire, l'orbite ou les vaisseaux : émigration, conversion, robots, bombe, cession,
  construction, combat. Seuls un chargement, un déchargement ou un transfert de trésor le déplacent. C'est une
  interprétation du projet : R02 ne cite aucun autre cas de déplacement ou de perte.
- **Effet** : `contenant_de_tresor_non_statique` ne se lève plus dans ce profil. Les profils antérieurs gardent leurs repères.
- **Remplace** la partie de PC31 qui prévoyait de traiter ces cas un par un.
- **Tests** : `tests/test_partie_complete_supports_tresors.py` ; oracle `oracle_treasures` de `partie_complete_mesure.py`.

## NBL-D339 — Un cas non prévu rend un ordre sans effet, il n'arrête plus le tour (acceptée le 23 décembre 2026)

- **Origine** : plan simplifié validé par le propriétaire le 23 décembre 2026. Choix du projet, sans source dans R02.
- **Décision** (`complet/1` seulement) : quand la résolution lève sur une combinaison qu'aucune règle codée ne traite,
  un ordre est retiré, publié « sans effet », et le tour est refait sans lui, jusqu'à ce qu'il se résolve
  (`nebula.fallback.resolve_turn`). Le tour suivant doit aussi pouvoir s'ouvrir.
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
- **Tests** : `tests/test_ordre_sans_effet.py`. **Mesure** (`tests/parties_entieres_mesure.py`, après
  NBL-D341) : 300 parties avec trésors (270 petites, 30 moyennes), 6 000 tours, 363 553 ordres déposés : 300 terminées,
  0 arrêtée ; 148 tours avec un ordre sans effet (2,5 %) ; rejeux identiques, oracles sans écart.

## NBL-D340 — Reprise allégée : intégrité du fichier, sans recalcul des règles (acceptée le 23 décembre 2026)

- **Origine** : plan simplifié validé par le propriétaire, qui a aussi validé le retrait des tests correspondants.
- **Décision** (tous les profils) : la reprise ne recalcule plus aucune règle du jeu et ne cherche plus à reconnaître un
  résultat falsifié par quelqu'un qui aurait réécrit la base et son empreinte. Ce cas n'est pas une menace retenue : qui
  peut réécrire la base du serveur peut aussi réécrire le programme.
- **Restent contrôlés** : empreinte et version du fichier, schéma fermé de types, dépôts et reçus, gel du lot, accord,
  plan de tirages, identité du résultat (partie, tour, révision, profil, joueurs), concordance des tirages, type et
  rattachement des rapports, instantané suivant (NBL-D330).
- **Demeure** : un tour enregistré n'est jamais recalculé par une lecture ou une reprise. La vérification par rejeu
  (NBL-D329) refait la partie à la demande et détecte un résultat qui s'écarte des règles.
- **Remplace** les parties « point de reprise » des décisions antérieures qui citent une fonction `_valid_*` de
  `_checkpoint.py`, dont NBL-D162, NBL-D186 à D190, NBL-D225 à D232, NBL-D249, NBL-D267, NBL-D297, NBL-D309 à D312, NBL-D324
  à D328, NBL-D331 et NBL-D332, et la part « reprise » de NBL-D333, NBL-D334 et NBL-D337. Leurs règles de jeu ne changent pas.
- **Tests** : `tests/test_durable.py`, `tests/test_partie_complete_rejeu.py`, `tests/test_partie_complete_garde.py`.

## NBL-D341 — Les populations à bord suivent la flotte piratée ou offerte (acceptée le 23 décembre 2026)

> **Amendée par NBL-D464** dans `complet/1`, le 26 décembre 2026.

- **Sources** : R02 § VI.2.2 p. 28 (« Le pirate capture alors toutes les flottes présentes sur le monde avec leur contenu ») ;
  § V.3 p. 23 (« Un missionnaire est le seul à pouvoir charger ses convertis ») ; NBL-D19, NBL-D115, PC13, PC24.
- **Défaut** (trouvé en revue) : une flotte chargée prise par un Pirate levait, même sans aucun ordre ; NBL-D339 ne pouvait
  donc pas terminer le tour.
- **Décision** (`complet/1` seulement) : non-convertis et robots passent au preneur avec les MP. Ce qui dépasse sa place (VC,
  VT et CAR du preneur) est perdu : les MP d'abord, puis non-convertis et robots au prorata, la demi-unité aux
  non-convertis. Cette perte ne compte pas comme une destruction : ni points, ni martyrs.
- **Convertis à bord** : ils redeviennent non convertis, avant ce partage. PC24 prévoyait qu'ils gardent leur Foi ; choix
  du projet, sans source, car une flotte ne porte que la Foi de son propriétaire (NBL-D131).
- **Dépôt** : les refus de NBL-D293 et NBL-D301 (cadeau et piratage d'une flotte chargée) sont retirés, faute d'objet.
- **Tests** : `tests/test_cargaison_change_de_proprietaire.py`.

## NBL-D342 — Une flotte peut porter à la fois convertis et robots (acceptée le 23 décembre 2026)

- **Sources** : R02 § V.3 p. 23 (`[2,7N,3C,2R]`) ; PC13.
- **Défaut** (trouvé en revue) : un Missionnaire qui recevait une flotte chargée de robots pouvait y charger ses convertis.
  Le rapport ne publiait que les convertis, et le tour suivant ne s'ouvrait plus.
- **Décision** (`complet/1` seulement) : le rapport du propriétaire publie les trois cargaisons (`OwnMixedFleet`).
- **Perte au combat** : la levée `cargaison_mixte_perte_hors_tranche` de NBL-D280 disparaît, car elle rendait tout tir sans
  effet sur cette flotte. Les MP sont perdus d'abord, puis non-convertis, convertis et robots au prorata, aux plus forts
  restes ; à égalité, dans cet ordre (PC13, choix du projet). Points et martyrs suivent NBL-D116, D134 et D139.
- **Tests** : `tests/test_cargaison_change_de_proprietaire.py`, `test_partie_complete.test_mixed_cargo_loss`.

## NBL-D343 — Connexion par lien reçu par courriel, sans mot de passe (acceptée le 24 décembre 2026)

- **Origine** : étape 2 du plan simplifié. Choix du projet.
- **Compte** : l'exploitant invite une adresse ; elle reçoit un numéro de compte privé. Pas d'inscription libre, sauf sur un site à
  inscriptions (NBL-D404).
- **Connexion** : un lien à usage unique, valable 30 minutes, cinq demandes par heure au plus. Une demande répétée
  dans la minute, comme un double clic, n'envoie pas de second courriel. Ouvrir le lien ne suffit pas : le
  joueur appuie sur « Entrer », car certaines messageries visitent les liens. La session dure 30 jours sur l'appareil.
- **Discrétion** : la page répond la même chose pour une adresse invitée ou non. La base ne garde que l'empreinte des liens
  et des sessions ; le lien en clair n'existe que dans le courriel en attente, effacé après l'envoi.
- **Barrière** : `nebula._access_web.with_access` retire tout `REMOTE_USER` reçu et pose celui de la session.
- **Courriels** (`nebula.courier`) : lien de connexion, rapport disponible, rappel d'ordres. Ni contenu de partie, ni nom de
  joueur. Un refus certain du serveur est réessayé ; un envoi dont l'issue est inconnue ne l'est pas, pour éviter un
  doublon. Un rappel ne part plus après la clôture. Aucun envoi réel sans l'accord du propriétaire.
- **Tests** : `tests/test_access.py`, `tests/test_courier.py`.

## NBL-D344 — Départ d'une partie à sept classes (acceptée le 24 décembre 2026)

- **Origine** : étape 2 du plan simplifié ; R02 § III.1 à III.6 (pp. 6 à 13). Choix du projet pour ce que R02 laisse à l'arbitre.
- **Partie** : 7 à 9 joueurs, chaque classe présente au moins une fois, 60 mondes dont 2 trous noirs, profil `complet/1`,
  sans arbitre. Le tour final est la moyenne arrondie des souhaits, entre 10 et 40 tours (NBL-D06).
- **Monde de départ** : l'exemple de R02 p. 9, soit 30 industries, 50 habitants sur 100, 1 VI et 1 VP. Le stock passe de 30 à
  60 MP et la petite mine (+2) disparaît : plusieurs ordres ne sont pas encore écrits sur une mine.
- **Autres mondes** : habitants, plafond, stock et mines variés ; industries et protections rares. Un monde sur trois environ
  porte une flotte neutre, armée une fois sur quatre.
- **Équité** : six sauts au moins entre deux départs et deux sorties par départ. De 40 cartes tirées, le lanceur garde celle où
  les richesses à moins de quatre sauts diffèrent le moins entre les joueurs.
- **Secret** : les numéros des mondes et des flottes sont tirés au sort, pour ne révéler ni trou noir, ni départ.
- **Trésors** : 31, soit trois par famille recherchée, trois maudits, deux diamants, deux mangeurs et trois tomes, posés par le
  placement `placement-tresors/1`.
- **Mesure** : 48 parties jouées au hasard jusqu'au dernier tour, aucune arrêtée. Un tour sur cinq a eu au moins un ordre sans
  effet, surtout des émigrations au-dessus du plafond d'une mine : premier cas à écrire à l'étape 4.
- **Tests** : `tests/test_service.py`, classe `LaunchTests`.

## NBL-D345 — Service d'une partie (acceptée le 24 décembre 2026)

- **Origine** : étape 2 du plan simplifié ; hébergement sur PRGDS001 choisi par le propriétaire le 23 décembre 2026.
- **Dossier** : une partie est un dossier (partie, avis, comptes, brouillons, conversations, réglages), créé en entier ou pas.
- **Horloge** : chaque minute, le service clôt, résout, publie et ouvre ce qui est dû. Après une panne, l'échéance suivante
  laisse toujours au moins un demi-tour pour jouer.
- **Lecture** : les pages partagent l'état déjà contrôlé tant que l'empreinte enregistrée n'a pas changé ; un dépôt relit
  toujours le fichier. Le décodeur du point de reprise est préparé une fois par type, avec les mêmes contrôles.
- **Courriels** : si le serveur est injoignable ou refuse le compte d'envoi, tout attend cinq minutes. Un refus passager ne retarde
  que son courriel ; un refus définitif l'abandonne. Aucun courriel ne part
  plus de sept jours après sa mise en file.
- **Exploitation** : `docs/hebergement.md`. Aucun déploiement ni envoi réel sans l'accord du propriétaire.
- **Tests** : `tests/test_service.py`.

## NBL-D346 — Les VC du neutre bloquent un monde industriel (acceptée le 24 décembre 2026)

- **Sources** : R02 § IV.7 p. 22 (blocage par les VC ennemis) ; § VII.2 p. 41 (le neutre est en guerre avec tous).
- **Défaut** : une flotte neutre armée sur un monde industriel possédé arrêtait la partie, même sans aucun ordre.
- **Décision** : ses VC comptent comme ceux d'un ennemi, quelle que soit la posture publiée ; les VI, VP et VC propres couvrent.
  Tous les profils : seule une levée disparaît.
- **Tests** : `tests/test_industry_blockade.py`, `tests/test_regles_neutre_mines_robots.py`.

## NBL-D347 — Le neutre combat, au niveau 1 (acceptée le 24 décembre 2026)

- **Sources** : R02 § VII.1.1 p. 36 (tirs sur les mondes et les flottes) ; § VII.1.5 p. 40 (embuscade) ; § VII.2 p. 41.
- **Décision** (`complet/1`) : on peut tirer sur les VI, VP, populations, industries et flottes du neutre, sans l'avoir d'abord
  attaqué par un autre moyen. Ses VI, VP et VC embusquent un trajet. R02 ne donne pas ses niveaux : ATT et DEF 1 (choix du
  projet, le niveau de départ des joueurs). Il ne marque aucun point ; ceux du tireur suivent le barème ordinaire de sa classe.
- **Ordre des effets** : un monde vidé par un tir du poids 14 est neutre quand ses protections embusquent ensuite.
- **Dépôt** : une flotte en guerre peut partir vers un monde inconnu et traverser un monde occupé. Ces refus prudents, sans
  source, retiraient des coups que R02 permet.
- **Tests** : `tests/test_regles_neutre_mines_robots.py`.

## NBL-D348 — Une mine suit les règles des autres mondes (acceptée le 24 décembre 2026)

- **Sources** : R02 § III.1.6 p. 8 ; § V.3 pp. 23-24 ; § VI.5.1 pp. 31-32 ; § VII.1.1 p. 36. Aucune n'excepte les mondes miniers.
- **Décision** (`complet/1`) : tirs, attaque et émigration de robots, chargement et déchargement de populations y sont admis. Le
  compteur suit le propriétaire : supprimé si le monde devient neutre, reparti à 1 s'il est pris (NBL-D09).
- **Mine robotisée** : la réserve de NBL-D76 (industries plus dix robots) disparaît ; NBL-D13 partage les robots comme des
  habitants. Les refus de NBL-D299, D307 et D317 et la lecture du registre minier par le dépôt (NBL-D318) sont retirés. Le
  rapport publie au propriétaire l'activité de sa mine robotisée, comme pour une mine humaine, et le dépôt la lit.
- **Remplace** pour ce profil les parties « mine hors tranche » de NBL-D83, D93, D113, D127, D151 et D236.
- **Tests** : `tests/test_regles_neutre_mines_robots.py`, `tests/test_partie_complete_revue.py`.

## NBL-D349 — Une mine peut être surpeuplée (acceptée le 24 décembre 2026)

- **Source** : R02 § IV.6 p. 21 (dix habitants au-dessus du plafond, chacun meurt une fois sur deux au tour suivant).
- **Décision** (`complet/1`) : la même tolérance de dix vaut pour une mine. C'était le premier cas d'ordre sans effet.
- **Tests** : `tests/test_regles_neutre_mines_robots.py`, `tests/test_partie_complete_revue.py`.

## NBL-D350 — Robots chez autrui, flotte entière en robots ou en bombe (acceptée le 24 décembre 2026)

> **Amendée par NBL-D464** dans `complet/1`, le 26 décembre 2026.

- **Sources** : R02 § IV.2 p. 15 et § VII.4 p. 44 (robots émigrés « traités comme une attaque de robots ») ; § VI.5.1
  pp. 31-32 ; § VII.1.4 p. 39 (bombe portée par « une flotte vide (sans vaisseaux) »).
- **Décision** (`complet/1`) : des robots émigrent vers le monde d'un autre joueur, ou vers son propre monde humain, et y
  attaquent. Une flotte peut se transformer en entier en robots, ou garder sa seule bombe après l'avoir payée de 25 VC ;
  vide, elle suit l'étape de capture (NBL-D15).
- **MP à bord** : ce qui ne tient plus est perdu, comme au sondage (NBL-D10) ; choix du projet.
- **Remplace** pour ce profil la partie hors tranche de NBL-D93, D96 et D102, et NBL-D313.
- **Tests** : `tests/test_regles_neutre_mines_robots.py`, `test_partie_complete_revue.BombMevaTests`.

## NBL-D351 — Un monde vidé par son propriétaire devient neutre (acceptée le 24 décembre 2026)

> **Amendée dans `complet/1` par NBL-D392.**

- **Source** : R02 § VII.4 p. 44 (un monde sans population est neutre).
- **Décision** (`complet/1`) : émigrer toute sa population, ou transformer tous ses robots, est permis. Le monde devient neutre
  aussitôt ; les ordres suivants de l'ancien propriétaire sur lui restent sans effet, avec un motif de possession. Des
  vaisseaux versés aux VI ou VP d'un monde neutre le restent aussi (`possession_requise`). L'aperçu prévient que le monde
  deviendra neutre.
- **Remplace** pour ce profil NBL-D80 et NBL-D91.
- **Tests** : `tests/test_regles_neutre_mines_robots.py`.

## NBL-D352 — « Z m » vaut pour tous les vaisseaux du monde et pour tout le tour (acceptée le 24 décembre 2026)

> **Remplacée par NBL-D437** dans `complet/1`, le 26 décembre 2026.

- **Source** : R02 § VII.1.5 p. 40 et § VII.3.5 p. 43 (« tous les vaisseaux s'y trouvant (VI, VP, VC et VT) reçoivent l'ordre
  de laisser passer tout le monde » ; la désactivation dure le tour).
- **Décision** (`complet/1`) : l'ordre reste acquis si le monde change ensuite de propriétaire, et il retient aussi les flottes
  des autres joueurs et du neutre. Ces deux cas levaient, et le repli annulait alors le trajet d'un tiers.
- **Tests** : `tests/test_regles_neutre_mines_robots.py`.

## NBL-D353 — Un largage de bombe est une agression (acceptée le 24 décembre 2026)

- **Sources** : R02 § VII.1.3 p. 39 cite le tir et l'attaque de robots. FAQ I05 : « Seul le tir direct, une attaque de robots ou
  un largage de bombe […] est considéré comme une agression » ; J02 dit de même. La FAQ (2003) suit R02 (2002) et le précise.
- **Décision** (`complet/1`) : larguer une bombe sur le monde d'un joueur déclenche ses tirs conditionnels contre l'auteur, et ceux
  de qui l'a déclaré allié. La bombe tombe quand même (NBL-D97).
- **Remplace** pour ce profil l'interprétation A7. **Tests** : `tests/test_regles_faq_marchand.py`.

## NBL-D354 — Populations tuées à bord : ni pénalité ni martyr (acceptée le 24 décembre 2026)

> **Étendue par NBL-D441** dans `complet/1`, le 26 décembre 2026.

- **Sources** : FAQ N02 (pas de points de martyrs) et N03 (le tireur ne perd rien, « sauf Robotron bien sûr » : « Il ne pouvait
  pas savoir »).
- **Décision** (`complet/1`) : aucune classe ne perd de point pour une population tuée à bord d'une flotte, aucun martyr n'est
  compté. Le Robotron garde ses 2 points, le Missionnaire ceux de son Jihad : la FAQ n'écarte que la perte (choix du projet).
- **Remplace** pour ce profil les points de NBL-D116 et NBL-D134. **Tests** : `tests/test_regles_faq_marchand.py`, `tests/test_partie_complete_bareme.py`.

## NBL-D355 — Flotte offerte et VP du Missionnaire (acceptée le 24 décembre 2026)

> **Amendée par NBL-D463** dans `complet/1`, le 26 décembre 2026.

- **Flotte offerte** (`complet/1`) : elle embusque au tour du cadeau, avant de changer de mains et de passer en paix. R02 p. 45 :
  « une flotte offerte en cadeau peut au tour où elle est offerte faire une embuscade ».
- **VP du Missionnaire** (`complet/1`) : les VP de ses mondes convertissent comme ses VC. R02 § VI.4.2 p. 30 : « chaque VC en
  guerre (sauf les VI) » ; n'exclure que les VI n'a de sens que si les VP comptent (texte ambigu, choix du projet).
- **Tests** : `tests/test_regles_faq_marchand.py`.

## NBL-D356 — Embuscade : Jihad et cargaison vivante (acceptée le 24 décembre 2026)

- **Sources** : R02 § VI.4.1 (bonus de 4 en attaque contre la cible du Jihad) ; § VII.1.2 p. 37 (MP et populations transportées
  dans la défense) ; § VII.1.5 p. 40.
- **Décision** (`complet/1`) : une embuscade se calcule comme un tir. Le bonus du Jihad vaut pour les VC, VI et VP du Missionnaire ;
  les populations et robots à bord défendent, et ce qui ne tient plus est perdu après les MP, au prorata (NBL-D115, NBL-D342).
  Points : NBL-D354. Ce cas rendait un trajet sans effet.
- **Tests** : `tests/test_regles_faq_marchand.py`.

## NBL-D357 — Points du Marchand : tout marché, et les PC (acceptée le 24 décembre 2026)

- **Source** : R02 § VI.7 p. 35 : 7 points par MP « sur un monde industrialisé ne lui appartenant pas », dans la limite du double
  des industries ; 1 point par PC, 15 s'il déconvertit une population.
- **Décision** (`complet/1`) : le marché peut être neutre, ou changer de propriétaire dans le tour ; seul compte son propriétaire au
  déchargement (poids 8). Les PC marquent sur tout monde (motif `dechargements_pc`). Le refus de NBL-D291 est retiré.
- **Tests** : `tests/test_regles_faq_marchand.py`, `tests/test_partie_complete_garde.py`.

## NBL-D358 — Transferts de trésors réservés aux Antiquaires (acceptée le 24 décembre 2026)

> **Amendée par NBL-D450** dans `complet/1`, le 26 décembre 2026.

- **Sources** : R02 § V.3 pp. 24-25 ; FAQ F01.
- **Décision** (`complet/1`) : un joueur charge un trésor de son monde sur sa flotte, ou l'envoie d'un de ses mondes ou d'une de ses
  flottes vers la flotte d'un Antiquaire. Seul l'Antiquaire le fait passer d'une de ses flottes à toute autre. Le formulaire et le
  dépôt n'offrent plus aux autres leurs propres flottes ; la classe d'autrui n'étant pas publiée, un envoi vers un autre joueur
  reste accepté et n'a pas d'effet s'il n'est pas Antiquaire (`transfert_reserve_aux_antiquaires`).
- **Remplace** pour ce profil NBL-D26. **Tests** : `tests/test_regles_faq_marchand.py`.

## NBL-D359 — Tirs des VI et des VP sur une flotte (acceptée le 24 décembre 2026)

- **Sources** : R02 § VII.1.1 p. 36, § VII.1.3 p. 39 ; annexe p. 51 (`VI M_m * F_f`, `VP M_m * F_f` et leurs formes `?`).
- **Décision** (`complet/1`) : les VI ou les VP d'un monde tirent comme une flotte de VC du propriétaire, de même effectif et
  avec ses coefficients ; les tirs contre une même flotte sont concentrés (NBL-D11). L'effectif et la possession du monde sont
  lus au début du poids 14, avant tout tir. Chaque groupe (VI, VP) reçoit un seul ordre exclusif. Un groupe qui a reçu un ordre
  de tir, même conditionnel ou sans effet, n'embusque pas ce tour ; l'ordre d'un joueur qui a perdu le monde avant les tirs
  n'engage pas les protections du nouveau propriétaire. Un groupe vide ne tire pas (`flotte_vide`) et n'agresse
  personne.
- **Remplace** pour ce profil la limite de NBL-D178 et de NBL-D244. **Tests** : `tests/test_regles_tactique_espionnage.py`.

## NBL-D360 — Tirs conditionnels d'une flotte sur un monde (acceptée le 24 décembre 2026)

- **Sources** : R02 § VII.1.3 p. 39, § VII.3.1 p. 42 ; annexe (`F_f ? M`, `F_f ? P`, `F_f ? I`).
- **Décision** (`complet/1`) : le tir part si le propriétaire du monde agresse directement, ce tour, l'auteur ou un joueur que
  l'auteur a déclaré allié : tir direct, attaque de robots ou bombe. Il a alors les effets du tir direct correspondant, sans
  compter comme une agression : un tir conditionnel n'en déclenche pas un autre (A7). Sinon, `condition_non_remplie`.
- **Tests** : `tests/test_regles_tactique_espionnage.py`.

## NBL-D361 — Tirs des VP sur leur propre population (acceptée le 24 décembre 2026)

- **Sources** : R02 § III.5.1 p. 10, § VI.4.2 p. 30, § VII.1.1 p. 36 ; annexe p. 51 (`VP M_m * N`, `VP M_m * C`).
- **Décision** (`complet/1`) : les VP visent les non-convertis ou les convertis de leur monde. Aucune protection ne s'interpose,
  la défense est celle du propriétaire et le tir passe après ceux des flottes ennemies. L'auteur marque le barème des populations
  détruites, à la lettre : +2 par population pour un Robotron, et pour un Missionnaire en Jihad sur un monde qu'il possède
  mais que sa cible a corrompu (§ VI.4.1 p. 29, « populations situés sur un monde ayant été corrompu »). Avant leur conflit de fin
  de tour, les convertis de plusieurs Foi se partagent les pertes au prorata (NBL-D334). Les convertis d'une autre Foi sont des martyrs, et tirer sur eux agresse le Missionnaire concerné. `VP M_m ? C` part si cette Foi agresse l'auteur ou
  un allié. Un monde vidé devient neutre. L'ordre est refusé sur un monde robotisé.
- **Écart voulu** : `VP M_m ? N` n'est pas proposé, car les non-convertis n'appartiennent à aucun autre joueur et le tir ne
  partirait jamais.
- **Remplace** pour ce profil la limite de NBL-D61. **Tests** : `tests/test_regles_tactique_espionnage.py`.

## NBL-D362 — `Z` général (acceptée le 24 décembre 2026)

> **Amendée par NBL-D437** dans `complet/1`, le 26 décembre 2026.

- **Sources** : R02 § VII.1.5 p. 40 ; annexe p. 49 (`Z`, `Z M_m`).
- **Décision** (`complet/1`) : `Z` vaut `Z M_m` sur tous les mondes de l'auteur au poids 1. De plus, ses flottes n'embusquent nulle
  part ce tour. C'est un ordre général, sans monde.
- **Tests** : `tests/test_regles_tactique_espionnage.py`.

## NBL-D363 — Statistiques du rapport (acceptée le 24 décembre 2026)

- **Source** : R02 § IV.4 pp. 18-20.
- **Décision** (`complet/1`) : chaque rapport publie les statistiques exactes de son joueur en fin de tour. Vaisseaux : VC, VT, VI
  et VP. Populations : humains seulement, les robots ont leur ligne. Convertis : ceux de ses mondes, ou tous ceux de sa Foi pour
  un Missionnaire. Cargaison : MP et populations à bord. Industries actives : celles que ses MP et ses populations font tourner.
- **Tests** : `tests/test_regles_tactique_espionnage.py`.

## NBL-D364 — Espionnage (acceptée le 24 décembre 2026)

- **Sources** : R02 § IV.4 pp. 18-20 ; annexe p. 49 (`M_m C x E y`).
- **Décision** (`complet/1`) : l'ordre se paie au poids 3 sur un monde possédé. Les espions d'une même catégorie s'additionnent,
  quel que soit le monde. La marge passe de 50 à 30, 20, 10, 5, 2 puis 0 %. Chaque valeur d'un autre joueur est tirée
  uniformément dans cette marge par le plan de tirages versionné ; celle de l'auteur est exacte. Le classement et la moyenne se
  calculent sur ces estimations. Seuls les joueurs rencontrés sont nommés ; le premier et le dernier restent anonymes s'ils sont
  inconnus. Le relevé décrit la fin du tour et ne vaut que pour ce tour.
- **Tests** : `tests/test_regles_tactique_espionnage.py`.

## NBL-D365 — Traces des flottes observées (acceptée le 24 décembre 2026)

- **Source** : R02 p. 53 (origine et destination des flottes au compte rendu).
- **Décision** (`complet/1`) : le rapport cite, pour les mondes qu'il décrit, les flottes des autres joueurs qui en sont parties,
  l'ont traversé ou y sont arrivées, avec la provenance et la destination immédiates. L'origine d'une flotte sortie d'un trou noir
  reste inconnue. Une trace ne crée pas de rencontre.
- **Tests** : `tests/test_regles_tactique_espionnage.py`.

## NBL-D366 — Trajet qui repasse à son départ ou à son arrivée (acceptée le 24 décembre 2026)

> **Amendée par NBL-D436** dans `complet/1`, le 26 décembre 2026.

- **Source** : R02 § VII.1.5 p. 40 : un monde est traversé si la flotte y passe « et qu'il n'est ni au départ ni à l'arrivée du
  déplacement ». § VII.1.5 : seule une flotte sans ordre exclusif embusque.
- **Décision** (`complet/1`) : aucune embuscade sur le monde de départ ni sur celui d'arrivée, même si le trajet y repasse. Les
  flottes qui se croisent sont en mouvement et ne s'embusquent pas ; plus aucun trajet croisé n'est refusé.
- **Remplace** pour ce profil `embuscade_revisite_extremite_hors_tranche` et `interaction_en_trajet_hors_tranche`.
- **Tests** : `tests/test_regles_trous_noirs_cargaisons.py`.

## NBL-D367 — Trou noir sur un trajet, et cargaison vivante (acceptée le 24 décembre 2026)

- **Sources** : R02 § III.3 p. 9 ; § V.3 p. 23 ; FAQ H01 et H02 ; NBL-D14, NBL-D115, NBL-D342.
- **Décision** (`complet/1`) : un trajet s'arrête au premier trou noir, connu ou non. Les embuscades des mondes traversés avant lui
  se calculent d'abord ; la flotte qui y survit perd de 0 à 100 % de ses vaisseaux et sort sur un monde tiré au hasard. La suite
  du trajet est perdue, car la sortie n'a pas de lien avec le trou noir. Un trou noir connu peut terminer un trajet au dépôt et
  dans le formulaire. Ce qui ne tient plus à bord est perdu : les MP d'abord, puis les populations et les robots au prorata. Ces
  morts ne donnent ni points ni martyrs, faute d'auteur.
- **Remplace** pour ce profil `traversee_trou_noir_hors_tranche` et le refus de NBL-D306.
- **Tests** : `tests/test_regles_trous_noirs_cargaisons.py`.

## NBL-D368 — Cargaison vivante, robots lancés et bombe sur une même flotte (acceptée le 24 décembre 2026)

- **Sources** : R02 § V.3 p. 23 (« plusieurs types de cargaison sur la même flotte ; et ceci même si elles sont incompatibles ») ;
  § VI.5.1 ; § VII.1.4 p. 39.
- **Décision** (`complet/1`) : une flotte chargée lance des robots ou construit la bombe, et une flotte qui porte la bombe charge
  des populations. Les VC transformés libèrent leur place : l'excédent est perdu comme dans NBL-D367. La bombe n'occupe aucune
  place. Le rapport du propriétaire montre la bombe et la cargaison (`OwnLoadedBombFleet`).
- **Gardé alors, levé par NBL-D376** : le dépôt refusait une cession, un sondage ou une MEVA qui ne laisserait pas la place de la
  cargaison.
- **Remplace** pour ce profil une partie de NBL-D113. **Tests** : `tests/test_regles_trous_noirs_cargaisons.py`.

## NBL-D369 — Ordres d'un monde vidé à l'ouverture du tour (acceptée le 24 décembre 2026)

- **Sources** : R02 § VII.4 p. 44 (« Un monde sans population est toujours neutre ») ; § VIII.1 p. 46.
- **Décision** (`complet/1`) : si la surpopulation vide un monde avant le poids 1, ses ordres (`Z M_m`, sondages, constructions,
  recherche, espions, émigrations, tirs) sont sans effet avec le motif `possession_requise`, au lieu d'un cas non prévu.
- **Tests** : `tests/test_regles_trous_noirs_cargaisons.py`.

## NBL-D370 — Un seul écran de jeu, autour de la carte (acceptée le 24 décembre 2026)

- **Sources** : consignes du propriétaire du 14 décembre (« Les ordres doivent […] être créés sur l'écran où se trouve la carte, sauf
  éventuellement pour les ordres généraux ») et du 15 décembre (étude de Nebutil validée) ; Nebutil pour l'ergonomie.
- **Décision** (service en ligne) : `/carte` réunit la carte, la fiche du monde, ses ordres, les flottes, le brouillon et le compte
  rendu. Un ordre naît du monde ou de la flotte choisis, un déplacement se trace sur la carte et le monde visé par un ordre
  se choisit d'un clic. Seuls les déclarations et les cadeaux de confiance, qui visent un joueur, se préparent dans « Joueurs ». L'envoi reste
  un acte séparé, avec la liste complète et les refus.
- **Carte** : cinq modes (général, économique, militaire, exploration, trésors), toujours doublés d'un signe ou d'un texte ;
  mondes à portée, trajets prévus et trajets du tour précédent. Le tore est déroulé là où la carte connue est vide, à partir des
  seules coordonnées publiées ou notées par le joueur.
- **Remplace**, pour le service, les pages séparées rapport, ordres, dépôt, diplomatie et archive : leurs adresses redirigent. Sans
  carnet (`create_app` sans `annexes`), les anciens profils de recette gardent leurs pages.
- **Tests** : `tests/test_board_web.py`, `tests/browser/recette_ecran_de_jeu.test.cjs`.

## NBL-D371 — Script de confort et carnet du joueur (acceptée le 24 décembre 2026)

- **Décision** : tout le jeu fonctionne sans script. Un script unique, autorisé par son empreinte dans la politique de contenu,
  ajoute le zoom, le glissement, le choix de cible sur la carte et la mise à jour sans rechargement. Aucun fichier ni service
  extérieur n'est appelé.
- Les notes privées sur les mondes et les joueurs, les rappels écartés, les fichiers chargés et les messages anonymes vivent dans
  `carnets.sqlite3`, à part de la partie. La base est créée à la première ouverture : une partie en cours n'est pas recréée. Une note
  n'entre ni dans les connaissances officielles, ni dans la validation, ni dans l'arbitrage.
- **Tests** : `tests/test_board_web.py`.

## NBL-D372 — Consulter les fichiers NBT et NBA (acceptée le 24 décembre 2026)

- **Sources** : demande du propriétaire du 15 décembre ; [formats NBT/NBA](https://nebula.ludimail.net/nebutil-beta/fichier_NBT_NBA.html).
- **Décision** : un joueur charge un fichier NBT ou NBA et le lit, monde par monde. Le fichier n'est visible que de lui, les adresses
  de courriel, noms réels et mots de passe en sont retirés, sa taille et son nombre de mondes sont bornés, et rien n'en passe dans la carte ou les ordres d'une partie en cours. L'import d'ordres, l'AVD et
  l'export ne sont pas promis.
- **Remplace** « Aucune compatibilité de fichiers n'est promise » pour la seule lecture. **Tests** : `tests/test_board_web.py`, sur un
  extrait inventé.

## NBL-D373 — Messages anonymes (acceptée le 24 décembre 2026)

- **Source** : choix du propriétaire du 15 décembre (« Autoriser les messages anonymes »).
- **Décision** : un joueur peut écrire sans signer à un joueur de son annuaire diplomatique, dix fois par 24 heures. Le destinataire
  sait que le message est anonyme et ne peut pas y répondre. L'auteur est gardé sur le serveur pour la limite d'envoi et n'est
  jamais rendu par le site.
- **Tests** : `tests/test_board_web.py`.

## NBL-D374 — Danger et chemin conseillé (acceptée le 24 décembre 2026)

- **Décision** : le tracé propose le chemin le plus court ou le plus sûr dans la limite du DEP. Le danger d'un monde vient du dernier
  rapport du joueur et de sa confiance notée envers les autres joueurs ; il est affiché en toutes lettres et ne prédit rien. Le
  simulateur de combat emploie les nombres saisis et les règles du moteur, sans renseignement caché.
- **Tests** : `tests/test_board_web.py`.

## NBL-D375 — Suggestions d'ordres (acceptée le 24 décembre 2026)

- **Décision** : l'écran propose des ordres utiles d'après le rapport et le brouillon. Aucun n'est ajouté sans clic du joueur, et un
  ordre ajouté passe la même validation que les autres. Les rappels avant l'envoi mènent au monde concerné et peuvent être écartés.
- **Tests** : `tests/test_board_web.py`.

## NBL-D376 — Cargaison excédentaire d'une flotte qui se sépare de vaisseaux (acceptée le 24 décembre 2026)

> **Amendée par NBL-D464** dans `complet/1`, le 26 décembre 2026.

- **Sources** : R02 § V.1 p. 22, § V.3 p. 23, § V.4 p. 25 (« tous les transferts sont simultanés »), § VI.6.2 p. 33 ; NBL-D10
  (sondage : excédent de MP perdu), NBL-D350, NBL-D367. R02 ne dit pas ce que devient la cargaison qui n'a plus de place.
- **Décision** (`complet/1`) : une flotte chargée sonde (poids 2), cède ou transforme des vaisseaux (poids 11) et fait une MEVA
  (poids 12) sans condition de place. La cargaison qui ne tient plus est perdue : les MP d'abord, puis non-convertis, convertis
  et robots au prorata. La place se mesure une fois tous les transferts faits, vaisseaux reçus compris, à la CAR du moment. Ces
  pertes ne donnent ni points ni martyrs, faute d'auteur.
- **Déchargement après un sondage** : un ordre qui demande plus que ce qui reste à bord décharge le reste.
- **Dépôt** : l'ordre est accepté et l'aperçu prévient (`cargaison_excedentaire_perdue`) quand l'excédent serait perdu.
- **Remplace** pour ce profil NBL-D117, NBL-D287, NBL-D292 et le refus gardé par NBL-D368.
- **Tests** : `CargoLossTests` de `tests/test_regles_cadeau_converti_et_place.py` et de `tests/test_partie_complete_garde.py`.

## NBL-D377 — Cadeau d'un monde entièrement converti (acceptée le 24 décembre 2026)

- **Sources** : R02 § VII.3.6 pp. 43–44 (tout monde s'offre, avec ce qu'il porte) ; § VII.4 p. 44 (« Un monde où la population est
  entièrement convertie est automatiquement capturé par le missionnaire ») ; § VIII.1 p. 47 (capture au poids 15, cadeaux au
  poids 17) ; NBL-D48, NBL-D320.
- **Décision** (`complet/1`) : le cadeau s'applique. Le destinataire possède le monde jusqu'à la capture du tour suivant, qui le rend
  à sa Foi, comme un monde rendu entièrement converti par un pillage. Il le garde s'il en déconvertit une partie avant.
- **Contrôle** : le résultat d'un tour n'admet un monde entièrement converti hors de sa Foi que s'il vient d'être pillé ou offert ;
  l'instantané, qui ne dit pas lequel a été offert, admet tout monde possédé. Un monde neutre reste refusé.
- **Aperçu** : le Missionnaire est prévenu que le monde lui reviendra (`monde_converti_offert_repris_par_sa_foi`).
- **Tests** : `ConvertedGiftTests` de `tests/test_regles_cadeau_converti_et_place.py`.

## NBL-D378 — L'écran montre au joueur sa classe et son crédit de recherche (acceptée le 24 décembre 2026)

- **Sources** : remarques du propriétaire en jouant (24 décembre) ; R02 § IV.3 p. 15 (« DEPlacement : 4 (+4/10) »).
- **Décision** : la condition `cout_classe_non_publie` disparaît quand la classe vient de la fiche, déjà employée pour le coût
  (NBL-D257). `PlayerTurn.fiche_research` porte le niveau et le crédit propres du joueur ; la carte les affiche et annonce le niveau
  après les ordres préparés, ou le refus au plafond. La garde du dépôt n'arrête plus
  l'ALI au niveau 1 là où les renseignements militaires existent (`ali_intelligence_supported`), comme NBL-D253 le prévoyait. Le rapport publié ne change pas : le format complet reste celui prévu par NBL-D255.
- **Tests** : `tests/test_board_web.py`, `tests/test_industry_population_web.py`.

## NBL-D379 — Ordre confirmé et jamais répété pour rien (acceptée le 24 décembre 2026)

- **Décision** : après un ajout, l'écran nomme l'ordre et reste au même endroit. Un ordre sans quantité identique à un ordre préparé
  (trésor, posture, déclaration, cadeau) n'est pas ajouté une seconde fois : l'écran dit qu'il est déjà dans la liste. Les ordres avec
  quantité s'additionnent toujours. « Émigrer » (E x N) devient « Émigrer des non-convertis » et E x P « Émigrer des populations,
  converties ou non ».
- **Tests** : `tests/test_board_web.py`, `tests/browser/recette_ecran_de_jeu.test.cjs`.

## NBL-D380 — Déplacer les mondes sur sa carte (acceptée le 24 décembre 2026)

- **Source** : demande du propriétaire du 24 décembre (glisser-déposer, seulement dans un mode choisi).
- **Décision** : le mode « Déplacer les mondes » montre les cases libres. Un monde sans coordonnées publiées s'y glisse, ou se choisit
  puis se pose d'un clic, aussi sans script. La place est privée et toute la carte affichée est gardée avec elle, pour que rien d'autre
  ne bouge. Des coordonnées publiées passent avant, et chaque place suit alors
  le monde publié le plus proche.
- **Précision** (24 décembre, demande du propriétaire) : pendant le glissement, les liaisons du monde porté le suivent ; ce mode ne
  montre aucun trajet de flotte, seulement les liaisons entre les mondes.
- **Tests** : `tests/test_board_web.py`, `tests/browser/recette_ecran_de_jeu.test.cjs`.

## NBL-D381 — Entrer les coordonnées d'un monde (acceptée le 24 décembre 2026)

- **Source** : demande du propriétaire du 24 décembre (« en entrant les coordonnées, si la place cible est libre »).
- **Décision** : dans le mode « Déplacer les mondes », chaque case montre sa colonne et sa ligne, celles du rapport quand il les publie.
  Le monde choisi se place aussi en entrant ces deux nombres, de −99 à 99. Une case prise par un autre monde est refusée avec un message,
  selon la même règle que le glisser-déposer. Sur un tore dont la taille est déduite, une coordonnée au-delà du bord revient de l'autre côté.
- **Tests** : `tests/test_board_web.py`, `tests/browser/recette_ecran_de_jeu.test.cjs`.

## NBL-D382 — Placement automatique des mondes (acceptée le 24 décembre 2026)

- **Source** : demande du propriétaire du 24 décembre : liaisons verticales, horizontales ou en diagonale, aucune à travers un monde,
  la meilleure solution possible même si ce n'est pas la vraie position.
- **Décision** : dans le mode « Déplacer les mondes », un bouton calcule une proposition pour tous les mondes sans coordonnées publiées.
  Elle réduit d'abord le nombre de liaisons imparfaites, puis la longueur des liaisons. Les mondes publiés ne bougent pas. Rien n'est
  enregistré avant « Garder cette proposition » ; l'écran prévient qu'elle remplace aussi les places choisies à la main, et nomme les
  liaisons qui restent imparfaites. La même carte donne toujours la même proposition.
- **Limite** : tant que le rapport ne révèle pas la taille du tore, une liaison qui passe par un bord peut rester en biais. Le calcul
  n'emploie que le rapport du joueur.
- **Tests** : `tests/test_board_web.py`, `tests/browser/recette_ecran_de_jeu.test.cjs`.

## NBL-D383 — Tirs de plusieurs flottes sur une même cible (acceptée le 24 décembre 2026)

- **Sources des décisions D383 à D395** : notre moteur comparé à l'original sur sept parties archivées (2000 à 2003) et une partie de
  2022. Le propriétaire a choisi le 24 décembre de corriger les écarts prouvés, sauf la répartition des pertes entre VI et VP : NBL-D12 et la
  FAQ R-J04 restent. La conversion du Missionnaire ne change pas non plus : sa règle a changé en 2002 et la nôtre est la nouvelle. Ces
  décisions ne valent que dans `complet/1` ; les autres profils gardent leurs règles.
- **Décision** : chaque tir est arrondi au supérieur, puis les pertes s'ajoutent, sans dépasser la cible (28 cas sur 28). Vaut pour les tirs
  sur une flotte, un monde et ses protections. En embuscade aussi, où les VI et les VP d'un monde font chacun un tir : la règle y rapproche
  les résultats de l'original, sans preuve aussi directe.
- **Amende** NBL-D11, NBL-D168 et NBL-D243. Le partage des points entre tireurs reste celui de NBL-D60.
- **Tests** des décisions D383 à D395 : `tests/test_regles_moteur_original.py`.

## NBL-D384 — Construire sur la flotte d'un autre joueur (acceptée le 24 décembre 2026)

- **Sources** : R02 § IV.1 p. 13, sans restriction ; 616 ordres exécutés par l'original, aucun refus.
- **Décision** : un monde construit des VC ou des VT sur toute flotte en orbite, celle d'un autre joueur ou du neutre comprise. De même les
  VC issus de robots. Les vaisseaux appartiennent au propriétaire de la flotte. Le formulaire propose d'abord ses propres flottes.

## NBL-D385 — Un monde neutre ne croît pas (acceptée le 24 décembre 2026)

- **Source** : environ 5 650 cas contre 15 ; R02 n'en dit rien.
- **Décision** : la population d'un monde neutre reste stable, même mis en valeur.

## NBL-D386 — Compteur d'une mine prise, et monde offert (acceptée le 24 décembre 2026)

- **Décision** : le compteur de possession d'une mine prise repart de 0. Un monde offert extrait ses MP au tour du cadeau ; son compteur
  repart de 0 comme avant.
- **Amende** NBL-D09 et NBL-D50 (compteur à 1).

## NBL-D387 — Extraction avant les naissances, industries actives (acceptée le 24 décembre 2026)

- **Décision** : les habitants nés pendant le tour n'extraient pas (24 cas contre 2). En fin de tour, les industries actives d'une mine
  valent le plus petit nombre entre industries, population et MP, comme sur un autre monde (environ 97 % des cas). Le blocage s'en retire toujours.
- **Amende** NBL-D08, NBL-D13 et NBL-D89.

## NBL-D388 — La bombe rase la capacité minière (acceptée le 24 décembre 2026)

- **Décision** : la capacité minière d'un monde bombé tombe à 0 (118 cas sur 118), avec l'avance due aux MEVA.
- **Amende** NBL-D337.

## NBL-D389 — Construire des robots sur son monde humain (acceptée le 24 décembre 2026)

- **Sources** : R02 § VI.5.1 pp. 31–32 et § VIII.1 p. 46 (« comptés comme étant émigrés ») ; 12 ordres de l'original.
- **Décision** : le Robotron construit des robots sur son monde humain. Ils attaquent sa population au poids 5, après les autres arrivées, comme
  des robots déchargés (NBL-D138, arrondis de NBL-D82). S'il en reste, le monde est robotisé et garde son propriétaire. L'aperçu prévient.
  Transformer des robots demande toujours un monde robotisé.
- **Amende** NBL-D77.

## NBL-D390 — Capacité minière mise en valeur : gain acquis (acceptée le 24 décembre 2026)

- **Sources** : R02 § VI.6.2 p. 34 ; 20 cas sur 20.
- **Décision** : le gain d'une MEVA de capacité minière est acquis dès le poids 12, même si le monde est neutre, pris, offert ou perdu au même
  tour : un point par multiple de 7 que l'avance du tour fait franchir au compteur lu à l'ouverture (0 pour un monde neutre). Le compteur
  repart ensuite de 0. Le nouveau propriétaire garde l'avance si elle n'a fait franchir aucun multiple, sinon elle est perdue. Tant qu'un
  monde est neutre, les VC déjà comptés le restent. Sur un monde gardé par son propriétaire, rien ne change.
- **Incertain** : l'original s'écarte parfois de cette règle de l'avance gardée dans les parties de 2003.
- **Amende** NBL-D38, NBL-D41, NBL-D42 et NBL-D44.

## NBL-D391 — Une flotte offerte arrive toujours (acceptée le 24 décembre 2026)

> **Remplacée par NBL-D452** dans `complet/1`, le 26 décembre 2026.

- **Source** : 812 cadeaux sur 812.
- **Décision** : une flotte offerte à un joueur que son auteur peut nommer n'est ni prise à la capture ni piratée ce tour, même vide. Elle
  compte toujours dans les forces présentes face au Pirate. Un cadeau refusé ne protège pas la flotte.

## NBL-D392 — Verser des protections à un monde neutre (acceptée le 24 décembre 2026)

- **Sources** : R02 § VII.4 p. 44 ; 24 ordres sur 26 exécutés par l'original.
- **Décision** : une flotte verse des VC en VI ou en VP à un monde neutre. Il reste neutre, et ses protections empêchent sa prise. Les
  flottes vides en orbite deviennent alors neutres (NBL-D15, inchangé), ce qui explique les 664 cas relevés autour des mondes neutres protégés.
- **Amende** NBL-D102 et NBL-D351 (ordre sans effet).

## NBL-D393 — L'Explorateur marque les mondes décrits (acceptée le 24 décembre 2026)

- **Source** : 271 tours sur 271, dont 95 de 2003.
- **Décision** : 20 points par monde que le rapport décrit, ou par trou noir identifié. Un voisin cité seulement par son numéro ne compte
  pas ; il comptera quand il sera décrit. Dans une partie en cours, les mondes déjà comptés ne le sont pas une seconde fois.
- **Amende** NBL-D36.

## NBL-D394 — Populations et convertis à bord (acceptée le 24 décembre 2026)

- **Sources** : 713 tours sur 715 pour l'Empereur, 765 sur 767 pour le Missionnaire.
- **Décision** : les populations à bord de ses flottes, converties ou non, comptent pour l'Empereur ; les convertis à bord des siennes comptent
  pour le Missionnaire. L'arrondi se fait sur le total.
- **Amende** NBL-D111 et NBL-D133, pour les points seulement.

## NBL-D395 — Une mine pillée compte pour l'Empereur (acceptée le 24 décembre 2026)

- **Source** : 409 tours sur 410.
- **Décision** : la capacité minière d'un monde pillé compte toujours dans les points. Le pillage bloque l'extraction comme avant.
- **Amende** NBL-D17.

## NBL-D396 — Le droit de charger et de décharger vaut aussi pour les convertis et les robots (acceptée le 24 décembre 2026)

> **Amendée par NBL-D448** dans `complet/1`, le 26 décembre 2026.

- **Source** : R02 § V.3 p. 24 (« Si un missionnaire a été déclaré chargeur de populations, il pourra charger non seulement ses convertis mais également des non-convertis ») ; environ 220 ordres exécutés par l'original. Les 44 déchargements sur un monde neutre visaient tous un monde sans population ni robot.
- **Chargement** (poids 13) : le joueur déclaré « CP : j » charge aussi, chez le déclarant, « C x C », « C x P » et « C x N » là où vivent des convertis. Un Missionnaire ne charge toujours que les convertis de sa Foi ; les autres classes ne chargent que des non-convertis. « C x R » chez autrui est réservé au Robotron (8 cas sur 9 ; le neuvième, un Missionnaire, n'a rien chargé).
- **Déchargement** (poids 5) : « D x C » et « D x P » suivent « D x N » (NBL-D121, NBL-D126) : chez un joueur qui a déclaré l'auteur déchargeur, ou sur un monde neutre sans population, pris comme par une émigration. Un monde neutre peuplé reste refusé.
- **Partage** : quand plusieurs joueurs demandent plus que le monde ne donne, la population chargeable (population moins un), puis les non-convertis, se partagent au prorata des demandes (NBL-D122). Les parts sont fixées avant tout chargement. L'ordre des joueurs ne compte pas. Les robots suivent la même règle.
- **Dépôt** : les formulaires proposent ces ordres sous condition d'autorisation. « D x N » sur un monde neutre vide et « C x N » ou « D x N » chez autrui, admis par le moteur, étaient refusés au dépôt dans `complet/1` : corrigé.
- **Amende** NBL-D121, NBL-D131, NBL-D135 et NBL-D137.

## NBL-D397 — Un reste de une à trois populations détruit aussi un robot (acceptée le 24 décembre 2026)

- **Source** : attaques isolées des archives, population non multiple de 4 : 34 attaques sur 34, 4 arrivées de robots sur 4 et 8 arrivées de populations sur 9 sont arrondies vers le haut. 15 habitants attaqués par 8 robots laissent 4 robots. R02 § VI.5.1 donne le taux sans l'arrondi.
- **Décision** : P populations détruisent min(R, ⌈P/4⌉) robots, à l'attaque, à l'émigration et au déchargement, et quand des populations arrivent sur un monde robotisé. Les robots tuent toujours min(P, 4R) populations. Si R = ⌈P/4⌉, le monde est vidé et devient neutre.
- **Exception** : des robots construits sur son propre monde humain (NBL-D389), sans autre arrivée de robots, gardent l'arrondi inférieur (2 cas sur 2 : 5 habitants et 3 robots laissent 2 robots ; 1 et 1 laissent 1).
- **Dépôt** : une prise par robots n'est tenue pour certaine que si 4 (R − 1) ≥ P.
- **Amende** NBL-D82.

## NBL-D398 — Une flotte prise dans le tour peut être offerte aussitôt (acceptée le 24 décembre 2026)

- **Source** : 33 cadeaux acceptés par l'original après une capture ou un piratage du même tour.
- **Décision** : l'exclusivité des ordres d'une flotte se juge par auteur. L'ordre de l'ancien propriétaire et le cadeau du nouveau ne se gênent pas. Le cadeau est jugé sur le propriétaire du début du poids 17 (NBL-D19) : sans prise, il est sans effet, et une flotte reçue en cadeau ne se redonne pas le même tour.
- **Dépôt** : une flotte d'autrui vue peut être offerte ; le formulaire le propose sur les mondes où l'auteur a une flotte et dit que le cadeau dépend de la prise.

## NBL-D399 — Les rechargements d'un Marchand se retirent en entier de ses livraisons (acceptée le 24 décembre 2026)

- **Source** : points du Marchand dans les archives ; 11 tours en écart avec NBL-D28, 6 avec cette règle, dont un seul sur les MP. R02 § VI.7 p. 35 exclut les MP déchargées puis rechargées.
- **Décision** : pour chaque monde, les MP comptées sont les MP livrées moins celles que le même Marchand y recharge ce tour, sans priorité au stock ancien. Les chargements des autres joueurs ne comptent pas. Le barème et le plafond ne changent pas.
- **Amende** NBL-D28.

## NBL-D400 — Une flotte charge ou décharge non-convertis et convertis au même tour (acceptée le 24 décembre 2026)

- **Source** : 57 paires d'ordres exécutées par l'original et refusées chez nous.
- **Décision** : une flotte peut donner « C x N » et « C y C », ou « D x N » et « D y C ». Chaque ordre est servi dans la place qui reste, dans l'ordre du lot. « C x P » et « D x P », qui prennent déjà les deux, restent seuls, comme les robots.
- **Amende** NBL-D132.

## NBL-D401 — Des humains déchargés sur un monde robotisé combattent les robots (acceptée le 24 décembre 2026)

- **Source** : R02 § V.3 p. 24 (« Il en va de même si des populations humaines sont déchargées sur un monde robotisé ») ; 10 ordres exécutés par l'original.
- **Décision** : les humains déchargés rejoignent les émigrés vers ce monde et suivent NBL-D236, avec l'arrondi de NBL-D397. Il faut toujours posséder le monde ou être déclaré déchargeur.
- **Écart connu, laissé de côté** : 4 cas où le propriétaire transforme tous ses robots puis décharge des humains le même tour. L'original n'extrait rien ce tour-là, nous extrayons selon la capacité.
- **Résout** l'interaction I29 (PC22).

## NBL-D402 — Univers tiré au hasard sur le modèle des parties d'origine (acceptée le 24 décembre 2026)

> **Amendée par NBL-D466** dans `complet/1`, le 26 décembre 2026.

- **Origine** : demande du propriétaire, le 24 décembre 2026 : « créer tout l'univers de manière aléatoire », « avec des paramètres
  similaires aux parties de référence », jusqu'à 24 joueurs, en s'appuyant sur « les plans de tous les tours 0 des archives ».
- **Sources** : comportement observé au tour 0 de 18 parties de 1997 à 2003, de 20 à 32 joueurs. Aucun fichier, nom ni carte n'est repris.
- **Carte** : 21 mondes par joueur, 71 % des cases d'un tore, 3,4 liaisons par monde. Toutes les liaisons des 18 cartes suivent une
  ligne, une colonne ou une diagonale : le tirage aussi. Il met 0,85 trou noir par joueur.
- **Équité** : chaque départ a trois voisins, dix mondes à deux sauts au plus et, sauf impossibilité, dix-huit à trois sauts. Six sauts au
  moins séparent deux départs. De douze univers, le lanceur garde celui où les richesses proches diffèrent le moins.
- **Départs** : R02 § III.2 p. 9, soit 30 industries, 100 de plafond, 30 MP, mine de +2, 1 VI et 1 VP, avec 50 habitants. Ils sont tous
  convertis chez le Missionnaire. Le Robotron a 40 robots à la place. Les dix-huit parties ont ces départs.
- **Mondes neutres** : tous peuplés, plafond de 1 à 500 (114 en moyenne), 0 à 7 MP, mine de 0 à 9, 1 à 4 industries sur 29 % d'entre
  eux, VI et VP seulement là où il y a des industries. Flottes neutres vides, 0,9 par monde.
- **Trésors** : à partir de 20 joueurs, 199 : quatorze noms, treize adjectifs, quatre diamants, quatre mangeurs de points et neuf tomes. La
  Chose, que le moteur ne connaît pas, manque. Au-dessous, neuf par joueur et 73 au moins (choix du projet), soit 0,4 à 0,5 par
  monde comme dans les archives. Le placement `placement-tresors/2` les pose tous sur des mondes neutres. La FAQ U-3
  décrit moitié monde, moitié flotte ; les archives, non.
- **Remplace** la partie, le monde de départ, les autres mondes, l'équité et les trésors de NBL-D344. Les parties déjà créées ne changent pas.
- **Tests** : `tests/test_service.py`, classe `LaunchTests`.

## NBL-D403 — Une partie rouverte ne relit que ce qui a changé (acceptée le 24 décembre 2026)

- **Origine** : à 24 joueurs, chaque dépôt et chaque étape d'un tour relisaient et réécrivaient tous les tours joués.
- **Décision** : le processus garde la dernière lecture de chaque tour avec son texte exact. Un tour dont le texte est identique, caractère
  pour caractère, n'est ni décodé ni recontrôlé ; l'écriture reprend ce texte si le tour est fait des mêmes objets immuables. Un
  instantané déjà admis n'est pas contrôlé une seconde fois. L'empreinte du fichier est toujours vérifiée en entier.
- **Plusieurs parties** (NBL-D404) : le processus garde ainsi quatre parties, les dernières lues.
- **Sans effet** sur le format du fichier, les règles et la reprise après redémarrage, qui relit tout une fois.
- **Tests** : `tests/test_reprise_partielle.py`.

## NBL-D404 — Site à inscriptions, avec toujours une partie ouverte (acceptée le 24 décembre 2026)

- **Origine** : demande du propriétaire, le 24 décembre 2026 : « Le site doit toujours proposer au moins une partie pour 7 à 24 joueurs. Les
  joueurs peuvent créer un compte puis s'inscrire, anonymement, à la prochaine partie. »
- **Site** : un dossier porte les comptes, les inscriptions et plusieurs parties, chacune avec ses propres fichiers. La partie suivante
  ouvre dans la même transaction que le départ de la précédente. Un joueur peut jouer plusieurs parties.
- **Compte** : toute adresse qui demande un lien reçoit un compte. Soixante comptes nouveaux par heure et deux cents par jour au plus
  sur tout le site, pour protéger la boîte d'envoi. La page le dit quand la limite est atteinte ; un compte existant entre toujours.
- **Anonymat** : un joueur voit le nombre d'inscrits, jamais leurs pseudonymes ni leurs adresses. Seule exception : un pseudonyme déjà pris est
  refusé. L'administrateur voit adresses et pseudonymes, mais ni les classes après le départ, ni aucune vue de jeu d'un autre.
- **Classes** : R02, formulaire d'inscription, « L'arbitre essayera […] de donner le premier choix à chaque joueur ». Choix du projet : un
  pseudonyme, trois classes par préférence, un tour final. Les sept classes sont présentes et réparties à une près, au plus près
  des préférences ; les égalités sont tirées au sort.
- **Tests** : `tests/test_lobby.py`.

## NBL-D405 — Départ d'une partie publique (acceptée le 24 décembre 2026)

- **Origine** : même demande : « Quand la partie est pleine, ou après un délai configurable […], à condition que suffisamment de joueurs aient
  accepté de participer avec le nombre de joueurs éligibles, la partie commence. »
- **Minimum d'un joueur** : il ne joue que si la partie réunit au moins ce nombre. Au départ, le site retient le plus grand groupe dont
  chacun accepte la taille, dans les limites de la partie. Un minimum au-dessus du maximum de la partie vaut ce maximum.
- **Délai** : il compte depuis l'ouverture des inscriptions. S'il passe sans groupe possible, les inscrits sont prévenus une fois et la
  partie commence dès qu'un groupe existe.
- **Écartés** : ils passent dans la partie suivante avec les mêmes choix.
- **Univers** : il est tiré au départ, selon NBL-D402. Le premier tour dure un tour entier à partir de là.
- **Reprise** : le groupe et les classes sont figés avant la création des fichiers. Après un arrêt ou une erreur, le même
  groupe repart avec un univers neuf et un premier tour entier. L'administrateur est prévenu d'un départ qui échoue.
- **Réglages généraux** : durée d'un tour, délai, nombre de joueurs. Ils valent pour la partie ouverte ; une partie commencée garde les siens.
- **Courriels** : inscription, délai passé, report, départ, retrait, puis rapport de chaque tour, rappels et fin de partie. Un rappel part
  48 heures avant la clôture, ou à mi-tour si le tour dure moins de trois jours, puis six heures avant.
- **Tests** : `tests/test_lobby.py`.

## NBL-D406 — Parties privées et administration (acceptée le 24 décembre 2026)

- **Origine** : même demande : une partie privée « avec des paramètres spécifiques, où pourront s'inscrire uniquement ceux qui sont invités », au
  « lancement […] manuel ».
- **Paramètres** : nom, durée d'un tour, nombre de joueurs, mondes par joueur. L'administrateur invite par adresse ; un compte est créé au
  besoin. Les autres joueurs ne voient pas que la partie existe.
- **Départ** : manuel, avec tous les inscrits, entre 7 et 24. Les joueurs n'y donnent donc pas de minimum. Elle peut aussi être annulée.
- **Retrait** : l'administrateur retire un inscrit de toute partie non commencée. Le joueur est prévenu et ne peut pas s'y réinscrire,
  sauf s'il est de nouveau autorisé ou invité.
- **Administrateur** : le premier est désigné à l'ouverture du site, par la commande `ouvrir` ; les autres, selon NBL-D407.
- **Tests** : `tests/test_lobby.py`.

## NBL-D407 — Autres administrateurs et adresses bloquées (acceptée le 24 décembre 2026)

- **Origine** : demande de Jean-Baptiste après la mise en ligne : « un mécanisme pour qu'un admin puisse bloquer des emails » et
  « d'autres admins ».
- **Administrateurs** : un administrateur en ajoute un par son adresse et peut retirer les autres. Tous ont les mêmes droits. Personne
  ne se retire soi-même : il en reste toujours un. La commande `administrateur` du service rétablit une adresse écartée ou bloquée.
- **Blocage** : une adresse, connue ou non, ne reçoit plus ni lien ni aucun courriel ; ses sessions sont fermées et ses courriels en
  attente effacés. Elle quitte les parties ouvertes aux inscriptions, sans courriel. Une partie déjà lancée garde son joueur, qui ne peut plus
  donner d'ordres : le retirer changerait la partie des autres.
- **Discrétion** : la page de connexion répond la même chose à une adresse bloquée qu'à une autre.
- **Limites** : un administrateur ne se bloque pas sans perdre d'abord ce droit. Le blocage vise une adresse exacte, pas la personne,
  qui peut revenir avec une autre. Débloquer ne rend pas les inscriptions perdues.
- **Base existante** : la table des adresses bloquées s'ajoute à la réouverture.
- **Tests** : `tests/test_lobby.py`.

## NBL-D408 — Départ forcé et tours clos par un administrateur (acceptée le 25 décembre 2026)

- **Origine** : demande de Jean-Baptiste, « pour pouvoir tester » : « forcer le démarrage d'une partie, même avec un seul inscrit », avec
  « un univers pour 7 personnes ». Puis, sur proposition, un bouton « clore le tour maintenant ».
- **Départ** : un administrateur force le départ d'une partie publique ou privée dès un inscrit. Tous les inscrits commencent, quel que soit
  leur minimum ; leur courriel de départ le dit. Si le nombre d'inscrits a changé depuis l'affichage, rien ne part. Si la partie est
  publique, la suivante ouvre aussitôt.
- **Clore un tour** : seulement dans une partie lancée de force. L'échéance du tour est avancée à maintenant, dans l'état enregistré de la
  partie, puis la clôture suit le chemin habituel : gel, résolution, publication, avis. Les dépôts reçus comptent et le rejeu reste
  identique. Le tour suivant dure un tour entier.
- **Places vides** : le moteur demande sept classes. Sous sept inscrits, un « Absent » tient chaque classe restante. Il n'a pas de compte,
  ne donne jamais d'ordres et ne reçoit rien. Pour le reste, c'est un joueur comme un autre : il a son départ, compte dans la partie et
  peut être attaqué. Aucune règle du moteur ne change.
- **Dernier tour** : la moyenne des inscrits, sans que les absents la déplacent.
- **Tests** : `tests/test_lobby.py`.

## NBL-D409 — Compte rendu complet d'un tour (acceptée le 25 décembre 2026)

- **Origine** : demande de Jean-Baptiste : « un écran qui présente le compte rendu complet d'un tour, avec les statistiques importantes, les
  évolutions, etc. »
- **Écran** : « Compte rendu », pour chaque tour publié : chiffres importants et leur écart, ordres, combats et événements, points par motif,
  évolution sur huit tours, mondes et flottes avec leur écart, relevés des espions. L'onglet de la carte y mène et garde le résumé.
- **Source** : le résultat officiel déjà enregistré, lu à la demande. Aucun recalcul, aucun changement de format ni de règle : les tours déjà
  joués ont aussi leur compte rendu, et le rejeu ne change pas.
- **Ordres** : le texte vient de l'envoi reçu, pas du brouillon. La quantité est celle que le moteur a exécutée. Un ordre sans effet donne sa
  raison. Le code d'un cas non prévu reste caché (NBL-D339).
- **Tests** : `tests/test_compte_rendu.py`, `tests/test_board_web.py`.

## NBL-D410 — Ce que le récit des combats montre à chacun (interprétation, 25 décembre 2026)

- **Source** : R02 pp. 52–53, légende du compte rendu : sur chaque monde que le rapport décrit, les tirs, les embuscades, les morts, les
  captures, les pillages, les cadeaux et les piratages.
- **Règle** : ces faits sont dits à tout joueur dont le rapport décrit le monde. Les pertes d'une flotte, des VI et des VP ne sont dites qu'à la
  victime et à l'auteur du tir ; sous un tir concentré, à tous les tireurs.
- **Hors de vue** : un joueur qui perd un monde qu'il ne voit plus apprend la perte, sans le nom de l'auteur ni de sa flotte.
  Celui dont l'embuscade a porté sur un monde qu'il ne voit plus apprend les pertes infligées, sans la victime ni sa flotte. Un tir direct
  garde ces noms : son ordre désignait déjà la cible.
- **Robots** : l'auteur des morts n'est pas nommé, car l'événement du moteur nomme tantôt l'attaquant, tantôt le propriétaire.
- **Doute** : une flotte et un monde peuvent porter le même numéro. Si une embuscade peut venir de l'un ou de l'autre, l'arme n'est pas dite, et le
  joueur n'est nommé que si les deux sont à lui.
- **Émigration perdue** : rien n'est dit. L'annoncer révélerait qu'un monde seulement signalé est un trou noir (`docs/emigration-trou-noir.md`).
- **Reste privé** : économie, conversions, pertes de cargaison hors combat. Les traces internes du barème ne sortent jamais.
- **Tests** : `tests/test_compte_rendu.py`.

## NBL-D411 — Ordres préparés mais pas envoyés (acceptée le 25 décembre 2026)

- **Origine** : Jean-Baptiste a clos un tour sans avoir envoyé ses ordres ; le rapport ne le disait pas.
- **Avant la clôture** : la carte prévient dès qu'un ordre est au brouillon sans envoi, ou que le brouillon a changé depuis l'envoi.
- **Après** : le compte rendu dit qu'aucun ordre n'avait été envoyé et liste les ordres restés au brouillon. L'envoi reste volontaire : un
  brouillon ne part jamais seul.
- **Tests** : `tests/test_board_web.py`.

## NBL-D412 — Qui a rendu ses ordres, avant de clore un tour (acceptée le 25 décembre 2026)

- **Origine** : demande de Jean-Baptiste : « Au moment de forcer la fin d'un tour, il faut afficher la liste des joueurs et signaler ceux qui ont
  rendu leurs ordres ou non. »
- **Écran** : la page d'administration d'une partie lancée de force liste les joueurs, ceux qui n'ont rien rendu d'abord, avec le nombre et
  l'heure du dernier envoi. La confirmation rappelle combien n'ont rien rendu. Le contenu des ordres et les brouillons ne sont jamais montrés.
- **Tests** : `tests/test_lobby.py`.

## NBL-D413 — Liaisons lues dans les deux sens (acceptée le 25 décembre 2026)

- **Constat** : « À portée du monde choisi » et le tracé des trajets s'arrêtaient sur un monde signalé mais jamais observé, car seul le monde
  observé publie ses liaisons. La carte, elle, dessinait déjà le trait.
- **Règle** : toutes les liaisons sont réciproques (contrôle de l'instantané par le moteur). Une liaison publiée sur un seul de ses deux mondes vaut donc
  dans les deux sens, pour la portée, le tracé et le dépôt de `complet/1`. Un trou noir connu termine toujours un trajet.
- **Tests** : `tests/test_compte_rendu.py`.

## NBL-D414 — Fiche d'un monde en icônes (acceptée le 25 décembre 2026)

- **Origine** : Jean-Baptiste trouvait les ordres à côté de la carte trop chargés : des icônes, le minimum d'informations par défaut, le détail au
  clic. Maquette acceptée le même jour.
- **Écran** : la planète, la jauge de production, puis une icône par sujet (population, industries, matières, mine, défenses, recherche) et une par
  flotte en orbite. Un clic ouvre le détail et ses ordres ; un seul détail et un seul ordre sont ouverts à la fois. Une pastille compte les ordres
  préparés. Les flottes vides sans ordre sont regroupées dès qu'il y en a deux.
- **Aucun ordre perdu** : les ordres proposés restent ceux du dépôt. Ceux qu'aucune icône ne réclame vont sous « Autres ordres du monde ».
  Sur un monde qui n'est pas au joueur, la fiche rappelle qu'ils ne valent que s'il est pris avant leur phase.
- **Sans script** : une icône est l'étiquette d'un bouton radio ; tout s'ouvre et se ferme sans script. Le script ajoute les boutons −, + et Max.
- **Max** : une aide de saisie tirée du rapport, moins les UP et les transferts déjà préparés ; en recherche, jusqu'au dernier niveau. Le contrôle du dépôt reste seul juge.
- **Tests** : `tests/test_fiche_monde.py`, `tests/test_board_web.py`, `tests/browser/recette_ecran_de_jeu.test.cjs`.

## NBL-D415 — Couleur du bouton « Envoyer mes ordres » (acceptée le 25 décembre 2026)

- **Origine** : demande de Jean-Baptiste : rouge quand aucun ordre n'est envoyé, orange si les ordres sont incomplets ou en partie erronés, vert si
  tout semble bon, en restant modifiables.
- **Rouge** : aucun envoi reçu pour ce tour, même avec des ordres au brouillon.
- **Orange** : ordres changés depuis l'envoi, ordre bloquant, zéro ordre envoyé, budget ou mise en valeur qui peut échouer, ou rappel non écarté
  (flotte avec des vaisseaux et sans ordre, industries sans production).
- **Rappels** : la construction de robots, la mise en valeur et les trésors chargés ou déchargés comptent aussi comme des ordres donnés.
- **Vert** : le reste. Une flotte vide ne compte pas ; un rappel écarté non plus. Les simples conditions d'un ordre, que le rapport ne permet pas de
  vérifier, n'empêchent pas le vert.
- **Mots** : la raison est écrite sous le bouton ; la couleur n'est jamais seule à la dire.
- **Tests** : `tests/test_board_web.py`, `tests/test_send_checks.py`.

## NBL-D416 — Embuscade d'une flotte et d'un monde de même numéro (acceptée le 25 décembre 2026)

- **Origine** : revue globale du 25 décembre 2026 ; correction demandée par Jean-Baptiste le même jour.
- **Défaut** : dans `complet/1`, une flotte en guerre posée sur un monde du même numéro tirait en embuscade avec les VI et les VP de
  ce monde à la place de ses propres vaisseaux, et les parts des pertes s'écrasaient. Essai : 40 VC et 1 VI contre 200 VC
  détruisaient 2 VC au lieu de 41. Les points des VI allaient au propriétaire de la flotte.
- **Règle** : une auteure d'embuscade est une flotte ou les protections d'un monde (R02 § VII.1.5 p. 40), jamais un simple numéro.
  Le calcul, les parts (NBL-D60) et les points (NBL-D283) suivent ce genre. À numéro égal, la part de la flotte est publiée avant
  celle du monde.
- **Limite** : l'évènement publié `perte_*_embuscade` ne porte toujours que le numéro de l'auteure. Le compte rendu d'un tour dit
  donc encore « arme inconnue » dans ce cas (NBL-D409), et l'oracle des mesures ne sait pas départager. Typer les numéros des
  évènements reste à faire.
- **Parties en cours** : la reprise ne recalcule aucun tour (NBL-D340) ; un tour déjà joué garde son résultat.
- **Tests** : `tests/test_partie_complete_bareme.py` (`test_ambush_by_fleet_and_world_of_same_number`).

## NBL-D417 — Copie quotidienne et alerte de tour en panne (acceptée le 25 décembre 2026)

- **Origine** : revue globale du 25 décembre 2026, constats 2 et 3 ; correction demandée par Jean-Baptiste le même jour.
- **Copie** : le service copie chaque jour le dossier servi, site ou partie seule, dans `sauvegardes/` à côté de lui, et garde les
  sept dernières copies (`NEBULA_SAUVEGARDES`, `0` pour aucune). Il n'efface que les copies qu'il a nommées. Le jour est compté en UTC.
- **Alerte** : au premier échec du passage d'un tour, les administrateurs du site reçoivent un courriel, un seul par partie et par
  tour ; de même une fois par jour si la copie échoue. Les joueurs ne sont pas prévenus : le site réessaie seul.
- **Limites** : la copie reste sur le même disque ; la sortir du serveur est une tâche de l'hébergeur (`docs/hebergement.md`).
  Une partie seule, sans administrateur, n'a que le journal. Une panne qui arrête tout le service n'envoie rien.
- **Tests** : `tests/test_lobby.py` (`test_copie_du_jour`, `test_deux_parties_avancent_et_une_panne_ne_bloque_pas_l_autre`).

## NBL-D418 — Demandes de lien protégées et suppression de compte (acceptée le 25 décembre 2026)

- **Origine** : revue globale du 25 décembre 2026, constat 4 ; Jean-Baptiste, le même jour : la création de compte reste ouverte,
  avec une protection contre les robots et une limite des demandes de connexion par unité de temps.
- **Robots** : le formulaire pose une addition écrite en lettres, à répondre en chiffres, et porte un champ caché qu'une personne ne
  remplit pas. Champ rempli : la réponse habituelle s'affiche et rien ne part. Mauvaise réponse, formulaire de plus de 30 minutes ou
  déjà envoyé : une nouvelle question. Aucun service extérieur, aucun script, aucun témoin de plus.
- **Limite** : 8 demandes par 10 minutes et 30 par jour pour un même visiteur, quelle que soit l'adresse de courriel demandée et que
  la réponse soit bonne ou non ; au-delà, réponse 429. Un visiteur est une adresse IPv4 ou un réseau IPv6 /64, lu dans la dernière
  adresse de `X-Forwarded-For`, que le serveur HTTP du service doit laisser passer : par défaut, il l'efface. Les limites antérieures restent : une demande par minute et par adresse de courriel, 60 comptes
  nouveaux par heure et 200 par jour pour le site.
- **Compte** : l'écran « Mon compte » dit ce que le site garde. La personne supprime son compte elle-même : adresse effacée, sessions
  et liens fermés, inscriptions aux parties non commencées retirées. Refusé à un administrateur et pendant une partie en cours. Une
  partie terminée garde le pseudonyme et ce qui y a été joué, rattachés à un compte sans adresse.
- **Limites** : la question arrête les robots ordinaires, pas un attaquant qui vise ce site ; la limite par visiteur et celles du site
  bornent alors les envois. Question et comptes par visiteur sont en mémoire : un redémarrage les oublie. Plusieurs personnes derrière
  une même adresse partagent la limite. Les notes et messages d'une partie terminée ne sont pas effacés à la suppression du compte.
- **Accessibilité** : la question demande un petit calcul, sans autre voie ; une personne que le calcul gêne doit se faire aider ou
  demander un lien à un administrateur (`lien`). À revoir si un joueur le signale. Un joueur retiré d'une partie par l'administrateur
  peut supprimer son compte et en recréer un : pour l'écarter, l'administrateur bloque son adresse.
- **Tests** : `tests/test_access.py` (question, champ piège, limite, visiteur), `tests/test_lobby.py` (`test_supprimer_son_compte`,
  `test_mon_compte_et_sa_suppression`).

## NBL-D419 — Fin de partie : classement complet, courriel final, résultats gardés (acceptée le 25 décembre 2026)

- **Origine** : Jean-Baptiste, le 25 décembre 2026, après le constat que le courriel final annonçait un classement que le site ne
  montrait pas : « OK pour l'écran de fin de partie », « il faut un email de fin de partie pour tous les joueurs ».
- **Change NBL-D302** : une fois le dernier tour publié, tous les joueurs de la partie lisent le classement complet : place,
  pseudonyme, classe et points de chacun, et les points tour après tour. Pendant la partie, rien ne change : chacun ne voit que son score.
- **Écran** : `/classement` dans la partie ; l'accueil d'une partie terminée y mène. Vainqueur nommé ; à égalité de points, même
  place, sans départage (NBL-D302). L'administrateur voit le même classement sur la page de la partie, avec les classes.
- **Courriel** : le courriel de fin part à chaque joueur qui a un compte ; il donne sa place, le vainqueur et le classement entier.
  Une place sans joueur (« Absent ») figure au classement et ne reçoit rien.
- **Résultats gardés** : à la fin d'une partie, le site garde son classement dans la base des comptes (table `result`) : il sert à
  l'historique et aux statistiques. Un compte supprimé y laisse son pseudonyme, détaché du compte (NBL-D418).
- **Limites** : la carte entière de l'univers et la relecture tour par tour ne sont pas dans ce lot. Les adresses de courriel ne
  figurent jamais au classement.
- **Tests** : `tests/test_lobby.py` (`test_fin_de_partie`).

## NBL-D420 — Historique des parties et statistiques (acceptée le 25 décembre 2026)

- **Origine** : Jean-Baptiste, le 25 décembre 2026 : « prévoir une page avec l'historique des parties, des statistiques par joueur,
  par classe, des top 10 ».
- **Écran** : « Historique », pour tout compte connecté. Il liste les parties terminées (fin, joueurs, tours, vainqueur), ouvre le
  classement de chacune avec les points tour après tour, puis donne les statistiques : les siennes, par classe, par joueur, et les dix
  meilleurs (totaux, points par tour, victoires).
- **Qui voit quoi** : une partie publique terminée est lisible de tous les comptes ; une partie privée, de ses joueurs et des
  administrateurs seulement. Rien d'une partie en cours n'y figure. Aucune adresse de courriel.
- **Ce qui compte** : les statistiques ne retiennent que les parties publiques qui n'ont pas été lancées de force, et les places
  réellement jouées (pas les « Absents »). Un joueur est son compte, montré sous le pseudonyme de sa partie la plus récente. Une place
  dont le compte a été supprimé compte pour sa classe, plus pour un joueur. Une victoire est une première place, même partagée.
- **Limites** : les totaux de parties de longueurs différentes ne se comparent pas ; le tableau « points par tour » le compense en
  partie. Les statistiques sont recalculées à chaque lecture depuis la table `result` (NBL-D419).
- **Tests** : `tests/test_history.py`.

## NBL-D421 — Revoir une partie terminée, tour par tour, univers entier (acceptée le 25 décembre 2026)

- **Origine** : Jean-Baptiste, le 25 décembre 2026 : « la possibilité de revoir une partie en tour par tour » ; écran de fin avec la
  carte entière.
- **Écran** : « Revoir », dans une partie terminée, pour ses joueurs. Du départ (tour 0) à la fin de chaque tour : tous les mondes
  à leur place, leur propriétaire (couleur et lettre), les vaisseaux présents, les liaisons, les trous noirs ; puis un tableau des
  joueurs à ce moment (mondes, flottes, vaisseaux, populations, industries, points). Liens tour précédent, tour suivant, et tous les tours.
- **Secret levé à la fin seulement** : cet écran lit l'état complet de la partie. Il n'existe qu'une fois le dernier tour publié ;
  avant, l'adresse renvoie à la carte du joueur. Il ne montre ni ordres, ni messages, ni trésors, ni adresses.
- **Limites** : ordres et combats absents de cette première version, ajoutés depuis par NBL-D426.
  L'administrateur qui ne joue pas la partie et les autres comptes n'y ont pas accès. La taille de l'univers est déduite des
  coordonnées les plus grandes : une liaison par le bord peut être tracée un peu court. Huit couleurs seulement : au-delà de huit
  joueurs, la lettre distingue.
- **Tests** : `tests/test_lobby.py` (`test_fin_de_partie`, `test_rien_de_l_univers_entier_pendant_la_partie`).

## NBL-D422 — Alerte si aucune copie ne quitte le serveur (acceptée le 25 décembre 2026)

- **Origine** : Jean-Baptiste, le 25 décembre 2026, d'accord pour un courriel aux administrateurs quand aucune copie n'est partie vers
  l'espace de sauvegarde externe depuis deux jours.
- **Partage** : le script d'envoi appartient au serveur et n'est pas dans ce dépôt ; ses accès n'approchent pas du conteneur. Il écrit
  seulement un témoin, l'heure de son dernier succès, à côté du dossier servi. Le service le lit chaque heure et n'y écrit jamais.
- **Alerte** : un courriel par jour tant que le dernier succès a plus de deux jours, et un
  courriel différent si le témoin est illisible ou daté du futur ; le journal le dit aussi. Sans témoin,
  aucune alerte : un serveur qui n'envoie rien ailleurs n'est pas en panne.
- **Limites** : l'alerte suit la boucle des copies, donc pas si `NEBULA_SAUVEGARDES=0`. Elle dit que l'envoi a réussi, pas que la copie
  distante se restaure. Un témoin effacé arrête la surveillance.
- **Tests** : `tests/test_lobby.py` (`test_copie_externe_en_retard`, `test_la_boucle_des_copies_surveille_les_envois`).

## NBL-D423 — Avis au bas de la fiche, et recette sur trois navigateurs (acceptée le 26 décembre 2026)

- **Origine** : Jean-Baptiste, le 26 décembre 2026 : corriger l'affichage et essayer Safari, Firefox et un téléphone avant l'ouverture.
- **Avis** : le message d'un ordre ajouté, modifié ou refusé se colle au bas du panneau. En haut, il cachait le nom du monde quand la
  fiche était défilée.
- **Recette** : l'écran de jeu est joué à chaque proposition sous Chromium, Firefox et WebKit, le moteur de Safari, à la souris puis au
  doigt dans un écran de téléphone.
- **Limites** : WebKit sous Linux n'est pas Safari sur un iPhone ; le glissement d'un monde au doigt n'est simulé que sous Chromium.
- **Tests** : `tests/browser/recette_ecran_de_jeu.test.cjs`, `tests/test_history.py`.

## NBL-D424 — Connexion par mot de passe et courriels plafonnés (acceptée le 26 décembre 2026)

- **Origine** : Jean-Baptiste, le 26 décembre 2026 : un système d'authentification moins exposé à quelqu'un qui saisit des adresses en
  boucle. Il a choisi « Mot de passe » parmi trois propositions. Remplace la connexion par lien de NBL-D343 et les limites du site de NBL-D418.
- **Constat** : 60 adresses en boucle depuis plusieurs centaines d'accès faisaient partir 7 200 courriels par jour. Une adresse saisie
  devenait un compte et n'était plus comptée comme nouvelle.
- **Connexion** : adresse et mot de passe, sans courriel. Un lien par courriel sert seulement à choisir un mot de passe : création de
  compte (valable un jour), oubli (une heure), invitation (sept jours). Une adresse saisie ne devient un compte qu'à ce choix.
- **Plafonds**, gardés dans la base et comptés sur une période glissante : création, une par jour et deux par 30 jours pour une adresse, 60 par
  jour pour le site ; oubli, un par heure et trois par jour, 60 par jour pour le site ; invitation, une par adresse et par partie, 100
  par jour. Un compte sans mot de passe suit les plafonds de la création. Les avis de partie ne comptent pas. Au plafond, les
  administrateurs reçoivent un courriel par jour. L'écran répond la même chose pour toutes les adresses.
- **« Ne plus m'écrire »** : lien des courriels envoyés à une adresse sans compte ; il la bloque comme le ferait un administrateur, qui peut
  la débloquer. Sans effet une fois le compte confirmé : un joueur ne s'écarte pas lui-même par erreur.
- **Mots de passe** : 12 à 128 caractères, sans composition imposée ; refusés s'ils figurent parmi les plus courants ou se devinent
  aisément. L'OWASP recommande 15 caractères sans second facteur ; 12 est un compromis pour un jeu. Empreinte scrypt (N=2^14, r=8, p=5) avec
  un sel par compte, deux calculs à la fois. Changer ou remplacer le mot de passe ferme les autres sessions.
- **Essais** : 10 par quart d'heure et 50 par jour pour une adresse, 30 par 10 minutes et 300 par jour pour un visiteur ; un essai juste ne
  compte pas. Un formulaire envoyé depuis un autre site est refusé (`Sec-Fetch-Site`).
- **Comptes antérieurs** : les sessions ouvertes restent ; l'accueil propose de choisir un mot de passe. Les liens déjà envoyés ne valent plus.
- **Limites** : un attaquant patient peut encore atteindre le plafond de 60 créations et fermer les inscriptions jusqu'au lendemain ; les
  joueurs inscrits et les invitations n'en souffrent pas. Qui connaît l'adresse d'un joueur peut suspendre sa connexion par des essais
  faux ; « Mot de passe oublié » la rétablit. Les essais sont comptés en mémoire : un redémarrage les oublie.
- **Tests** : `tests/test_access.py`, `tests/test_lobby.py` (`test_creations_de_compte_limitees`, `test_invitations_plafonnees`,
  `test_entrer_par_une_invitation`, `test_compte_d_avant_les_mots_de_passe`).

## NBL-D425 — Simuler le tour suivant et les populations (acceptée le 26 décembre 2026)

- **Origine** : Jean-Baptiste, le 26 décembre 2026, demande de développer quatre améliorations, dont « simuler le tour suivant et
  l'évolution des populations avant d'envoyer ses ordres ».
- **Écran** : « Simuler le tour », depuis les ordres préparés, l'écran d'envoi et le simulateur de combat. Il joue le brouillon, sans rien
  envoyer ni enregistrer : sort de chaque ordre, combats, mondes, flottes, points, puis la population de chaque monde sur six tours.
- **Secret** : la simulation ne reçoit jamais l'instantané de la partie. Elle rebâtit un univers supposé avec le dernier rapport publié, la
  fiche du joueur et ses notes, puis y fait jouer le moteur de la partie. Deux joueurs aux mêmes connaissances ont la même simulation.
- **Suppositions, dites à l'écran** : les autres joueurs ne donnent aucun ordre, mais leurs flottes et protections embusquent, sauf celles d'un
  allié déclaré ou noté « Allié sûr » ou « Plutôt fiable » ; un niveau inconnu vaut celui du joueur ; un monde jamais observé est vide et neutre,
  ses résultats ne sont pas montrés ; un monde vu autrefois garde son dernier état connu ; les tirages viennent d'une graine fixe ; le
  dernier tour, secret, est supposé lointain.
- **Limites** : les trésors ne sont pas simulés (complété par NBL-D435). Les ordres bloquants sont laissés de côté. Après
  le premier tour, personne ne donne plus d'ordres.
- **Mesure** : sur des parties fictives aux ordres tirés au sort (7 à 25 joueurs), le sort simulé d'un ordre est le vrai dans plus de 99 % des cas ;
  la population simulée d'un monde est exacte dans environ trois quarts des cas, le plus souvent à une unité près sinon.
- **Tests** : `tests/test_simulation_et_relecture.py` (`ForecastTests`), `tests/test_board_web.py` (`test_simuler_le_tour_sans_rien_envoyer`).

## NBL-D426 — Revoir une partie avec ses ordres et ses combats (acceptée le 26 décembre 2026)

- **Origine** : même demande, « revoir une partie avec ses ordres et ses combats ». Complète NBL-D421.
- **Écran** : pour chaque tour, la carte montre d'une flèche les trajets des flottes et d'un cadre rouge les mondes où il s'est passé quelque
  chose. Dessous : les combats, captures, pillages et cadeaux, monde par monde ; puis les ordres de chaque joueur, repliés, avec leur résultat.
- **Secret** : inchangé, rien n'existe avant le dernier tour publié, et seuls les joueurs de la partie y ont accès. Les ordres de tous leur
  deviennent alors lisibles : la page « Mon compte » le dit. Les messages, les notes et les brouillons restent privés.
- **Limites** : rien ne s'anime ; les pertes hors combat et l'évolution propre de chaque monde restent dans le compte rendu de son joueur. Le code
  d'un cas non prévu par les règles n'est pas montré.
- **Tests** : `tests/test_simulation_et_relecture.py` (`ReplayTests`), `tests/test_lobby.py` (`test_fin_de_partie`).

## NBL-D427 — Carte d'équipe (acceptée le 26 décembre 2026)

- **Origine** : même demande, « fusionner les cartes entre coéquipiers ». Le jeu n'a pas d'équipe officielle : un coéquipier est un joueur
  rencontré à qui l'on choisit de montrer sa carte.
- **Partage** : chacun montre la sienne depuis « Joueurs » ou « Équipe », à un joueur à la fois, et l'arrête quand il veut. Montrer sa carte ne
  donne pas à voir celle de l'autre. Seuls deux joueurs qui se sont rencontrés le peuvent, comme pour les messages.
- **Contenu** : ce que le rapport du tour dit des mondes, des liaisons et des flottes, celles du joueur comprises (VC, VT, bombe). Jamais les ordres,
  les notes, les trésors, les cargaisons, l'attitude des flottes, les points, les niveaux ni la classe.
- **Réunion** : pour un monde, l'observation la plus récente l'emporte, celle du lecteur à égalité ; pour une flotte, ce qu'en dit son propriétaire.
  L'écran dit qui a vu quoi, et à quel tour.
- **Lecture seule** : la carte réunie ne sert ni aux ordres, ni aux conseils, ni à la simulation, qui ne lisent que le rapport du joueur. À la fin
  de la partie, « Revoir » la remplace.
- **Limites** : aucun courriel ne signale un nouveau partage ; le lien « Équipe » apparaît dans le menu. Un compte ne se supprime pas
  pendant une partie (NBL-D418) : le partage reste donc toujours révocable par son auteur.
- **Tests** : `tests/test_simulation_et_relecture.py` (`TeamTests`), `tests/test_board_web.py` (`test_montrer_sa_carte_puis_arreter`).

## NBL-D428 — Archiver ou supprimer une partie terminée (acceptée le 26 décembre 2026)

- **Origine** : même demande, « archiver ou supprimer une partie finie ».
- **Qui** : les administrateurs, sur la page d'une partie terminée. Une partie en cours ne s'archive ni ne se supprime.
- **Archiver** : la partie quitte l'accueil de ses joueurs et la liste principale de l'administration, et sa mémoire est libérée. Rien n'est effacé :
  elle se relit depuis « Historique » et se remet dans les listes.
- **Supprimer** : sans retour depuis le site, confirmé en tapant le nom de la partie. L'administrateur garde ou efface aussi le classement final ;
  gardé, il compte toujours dans l'historique et les statistiques. Les inscriptions partent aussitôt, les fichiers dans la minute ; un
  effacement manqué est repris, et il attend la fin d'une copie automatique en cours. Une
  copie lancée à la main au même moment peut échouer, sans rien laisser de partiel : la relancer.
- **Retour arrière** : l'état est gardé dans une table à part. Une version antérieure du site lit la même base : une partie archivée y
  redevient visible, une partie supprimée y paraît annulée.
- **Limites** : les sauvegardes déjà faites contiennent encore une partie supprimée, jusqu'à leur propre effacement ; remettre une telle
  sauvegarde la fait revenir. Aucun courriel ne prévient les joueurs.
- **Tests** : `tests/test_lobby.py` (`ShelfTests`).

## NBL-D429 — Les flottes de départ sont en guerre (acceptée le 26 décembre 2026)

- **Origine** : répétition générale. Les flottes de départ étaient en paix : arrivées sur un monde neutre, elles ne le prenaient jamais, et rien ne le disait.
- **Source** : R02, § III.4 (p. 9 et 10), montre les flottes de départ sans marque de paix. Dans cinq parties d'origine (Odysse, Ombres, Onirik, Quark, Quasar), les
  660 flottes de joueurs sont en guerre au tour 0. Les cadeaux restent en paix, les captures et la piraterie en guerre, comme avant.
- **Décision** : toute nouvelle partie part avec ses flottes en guerre, et le rapport du tour 0 publie cette attitude. Un départ rejoué d'une archive
  garde celle de l'archive. L'écran d'un trajet prévient quand la flotte est en paix.
- **Limite** : une partie déjà commencée n'est pas modifiée. Ses joueurs mettent eux-mêmes leurs flottes en guerre, par ordre.
- **Tests** : `tests/test_service.py`, `tests/test_board_web.py` (`test_une_flotte_en_paix_est_signalee_avant_de_partir`).

## NBL-D430 — Page « Aide » (acceptée le 26 décembre 2026)

- **Origine** : même répétition. Un nouveau joueur choisissait sa classe sans explication, et aucun écran ne disait ce que sont VC, UP ou MP.
- **Décision** : une page « Aide » avec le jeu en bref, le premier tour, la prise des mondes, les sept classes et leurs points, le vocabulaire et la
  recherche. Elle se lit avant de créer un compte, depuis l'accueil et dans la partie, où la classe du joueur est ouverte. Le formulaire
  d'inscription présente aussi les classes.
- **Sources** : R02, § III à VIII. Le tableau de recherche est lu dans les barèmes du moteur (`research.standard_terms`).
- **Tests** : `tests/test_lobby.py` (`test_aide_pour_un_nouveau_joueur`), `tests/test_board_web.py` (`test_l_aide_ouvre_la_classe_du_joueur`).

## NBL-D431 — Une page ne redemande plus l'empreinte du fichier (acceptée le 26 décembre 2026)

- **Origine** : même répétition. La carte ralentissait à chaque tour : environ une seconde au tour 17 d'une partie à 7 joueurs, avec huit joueurs actifs en même temps.
- **Cause** : l'empreinte est rangée après tout l'état. SQLite parcourt donc le fichier pour la lire, et une page la demandait une quarantaine de fois.
- **Décision** : une connexion gardée ouverte demande à SQLite si une autre connexion a écrit (`PRAGMA data_version`). L'empreinte n'est lue que dans ce
  cas. Un fichier remplacé est reconnu à son identité sur le disque.
- **Tests** : `tests/test_board_web.py` (`test_une_page_relit_la_partie_seulement_apres_une_ecriture`).

## NBL-D432 — Mémoire d'une longue partie (acceptée le 26 décembre 2026)

- **Origine** : même répétition, partie à 24 joueurs dans un conteneur limité à 1 Go. La mémoire croissait à chaque tour.
- **Décision** : dans un tour relu, les valeurs exactement pareilles ne sont gardées qu'une fois ; l'identité des parties sert de clé, pour ne jamais confondre
  `1` et `true`. Le texte exact des tours (NBL-D403) est gardé
  compressé, et la lecture et l'écriture ne recopient plus l'état entier entre chaque étape. Le conteneur limite les réserves de mémoire du système (`MALLOC_ARENA_MAX=2`).
- **Sans effet** sur le format du fichier ni sur les contrôles de la reprise.
- **Tests** : `tests/test_reprise_partielle.py`.

## NBL-D433 — Envois rapprochés dans une grande partie (acceptée le 26 décembre 2026)

- **Origine** : répétition générale à 24 joueurs. Au quinzième tour, huit envois simultanés faisaient attendre le dernier jusqu'à vingt secondes.
- **Cause** : chaque envoi relit deux fois la partie, et refaisait à chaque fois l'empreinte de l'instantané de tous les tours.
- **Décision** : le début de l'empreinte d'un lot, qui ne dépend que de l'instantané, ne se calcule qu'une fois par instantané. Un tour inchangé est reconnu
  à la taille et à l'empreinte SHA-256 de son texte, au lieu d'une comparaison caractère par caractère (NBL-D403).
- **Sans effet** sur les empreintes elles-mêmes, le format du fichier et les contrôles.
- **Tests** : `tests/test_reprise_partielle.py`.

## NBL-D434 — Une seule relecture de partie à la fois (acceptée le 26 décembre 2026)

- **Origine** : répétition générale à 24 joueurs. Au tour 25, quand huit joueurs envoient ensemble, la mémoire du conteneur montait par pointes à environ 680 Mo ;
  une partie de quarante tours aurait dépassé la limite de 1 Go.
- **Cause** : le texte entier de la partie était présent jusqu'à huit fois, dans l'envoi en cours, les relectures et la boucle des échéances.
- **Décision** : le processus ne relit ou n'écrit qu'une partie à la fois, et ne garde que l'empreinte du texte après l'avoir lu. Les envois attendent ainsi
  leur tour dans le processus, sans tomber sur le délai de trente secondes de SQLite. Une page déjà à jour ne relit rien et n'attend pas.
- **Sans effet** sur le format du fichier et les contrôles.
- **Tests** : `tests/test_durable.py` (`test_une_seule_relecture_entiere_a_la_fois`).

## NBL-D435 — Les trésors dans « Simuler le tour » (acceptée le 26 décembre 2026)

- **Origine** : Jean-Baptiste, le 26 décembre 2026, demande pourquoi la simulation ignore les trésors, puis accepte de les y ajouter. Complète NBL-D425.
- **Décision** : la simulation place les trésors que le rapport publie à leur détenteur, relus d'après leur nom, joue leurs chargements et
  déchargements, et compte leurs points : trésors, musées et familles.
- **Secret** : un trésor d'un autre joueur ou d'un monde neutre n'y est jamais. Prendre un tel monde, ou une telle flotte, n'annonce donc aucun point de trésor, et l'écran le dit.
  Les bonus du dernier tour, dont la date est secrète, restent exclus.
- **Pas simulé** : un trésor envoyé à un joueur dont ni les notes ni le rapport ne donnent la classe, puisque seul un Antiquaire peut le recevoir (NBL-D358).
  Un Antiquaire qui donne de flotte à flotte n’a pas cette limite.
- **Tests** : `tests/test_simulation_et_relecture.py` (`ForecastTests`).

## NBL-D436 — Le code source d'origine fait foi ; embuscades l'une après l'autre (acceptée le 26 décembre 2026)

- **Origine** : Jean-Baptiste a trouvé le code source du programme d'origine, moteur 4.22 (https://gitlab.com/carambas/nebula), et demande d'aligner notre version. Sur carte, à la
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
  8. le premier de deux ordres exclusifs gardé : le dépôt les refuse avant l'envoi ;
  9. le compteur affiché après une MEVA CM ;
  10. un tir des VP avant celui d'une flotte sur la même population.
- **Tests** : `tests/test_regles_trous_noirs_cargaisons.py`.

## NBL-D437 — « Z » ne retient que les vaisseaux de son auteur (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : embuscades.
- **Décision** (`complet/1`) : « Z m » retient les seules flottes de son auteur sur ce monde, qui peut être tout monde connu. « Z » sans monde retient toutes les siennes. Les autres joueurs et les protections embusquent toujours.
- **Remplace** : NBL-D352, et la portée de « Z » de NBL-D362.
- **Tests** : `tests/test_regles_neutre_mines_robots.py`, `tests/test_regles_tactique_espionnage.py`.

## NBL-D438 — Des tirs sur une même cible se suivent (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : combats.
- **Décision** (`complet/1`) : les flottes tirent dans l'ordre de leurs numéros. Chacune détruit ce qu'elle aurait détruit seule, tant qu'il en reste, et en reçoit seule les points.
- **Remplace** : dans `complet/1`, le partage de NBL-D60.
- **Tests** : `tests/test_regles_code_source.py` (`FireTests`).

## NBL-D439 — Le tir conditionnel répond sur le même monde (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : combats.
- **Décision** (`complet/1`) : une agression ne déclenche que les tirs conditionnels placés sur le monde où elle a lieu.
- **Tests** : `tests/test_regles_code_source.py` (`FireTests`).

## NBL-D440 — Tirer sur son propre monde (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : combats.
- **Décision** (`complet/1`) : l'ordre est permis. Les VP ou les VI du monde sont touchés d'abord. Pour un tir sur les populations ou les industries, la technologie de défense du propriétaire ne protège rien ; pour un tir sur les seuls VI ou VP, elle compte, comme dans l'original.
- **Tests** : `tests/test_regles_code_source.py` (`FireTests`).

## NBL-D441 — Robots tués par une flotte, passagers perdus (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : points.
- **Décision** (`complet/1`) : un robot détruit par le tir d'une flotte compte comme un vaisseau. Ce qui meurt à bord d'une flotte ne rapporte et ne coûte rien, à aucune classe.
- **Remplace** : étend NBL-D354.
- **Tests** : `tests/test_partie_complete_bareme.py`.

## NBL-D442 — Numéro non utilisé (acceptée le 26 décembre 2026)

Réservé pendant le travail, puis abandonné. Aucune règle ne porte ce numéro.

## NBL-D443 — Un ordre qui demande trop est exécuté au maximum (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : production, transferts.
- **Décision** (`complet/1`) : construction, recherche, émigration, transfert, chargement, sondage et transformation prennent ce qui reste, dans l'ordre des phases puis de saisie. Sans reste, l'ordre est sans effet et le compte rendu le dit. Le dépôt continue d'avertir avant l'envoi de ce que le joueur peut prévoir.
- **Tests** : `tests/test_regles_code_source.py` (`ProductionTests`), `tests/test_partie_complete_garde.py`.

## NBL-D444 — Qui a travaillé peut partir ensuite (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : construction, mise au point.
- **Décision** (`complet/1`) : une population qui a construit au poids 3 peut émigrer au poids 5. Celles qui restent sans emploi extraient. Des robots qui viennent de prendre un monde humain n'extraient pas ce tour.
- **Tests** : `tests/test_regles_code_source.py` (`ProductionTests`).

## NBL-D445 — Part des convertis, arrondie vers le bas (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : émigration, chargements.
- **Décision** (`complet/1`) : quand un ordre vise les populations sans distinguer, la part des convertis est arrondie vers le bas, ordre après ordre.
- **Remplace** : NBL-D53 dans `complet/1`.
- **Tests** : `tests/test_regles_code_source.py` (`ProductionTests`).

## NBL-D446 — Un déchargement s'arrête dix au-dessus du plafond (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : déchargements.
- **Décision** (`complet/1`) : ce qui ne tient pas reste à bord.
- **Tests** : `tests/test_regles_code_source.py` (`CargoTests`).

## NBL-D447 — Un chargement peut vider le monde (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : chargements.
- **Décision** (`complet/1`) : il n'est plus obligatoire de laisser un habitant ou un robot. Le monde vide devient neutre.
- **Remplace** : l'habitant gardé par NBL-D109.
- **Tests** : `tests/test_regles_code_source.py` (`CargoTests`).

## NBL-D448 — Tout chargeur déclaré peut prendre des robots (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : chargements.
- **Décision** (`complet/1`) : l'autorisation de charger des populations vaut pour les robots, quelle que soit la classe de celui qui charge.
- **Remplace** : NBL-D137 et NBL-D396 sur ce point.
- **Tests** : `tests/test_regles_moteur_original.py` (`CargoRightTests`).

## NBL-D449 — Transférer vers toute flotte en orbite (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : transferts.
- **Décision** (`complet/1`) : des vaisseaux passent vers la flotte de n'importe qui, ou du neutre. Les transformations du Marchand aussi.
- **Tests** : `tests/test_regles_code_source.py` (`CargoTests`).

## NBL-D450 — L'Antiquaire donne un trésor à qui il veut (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : chargements.
- **Décision** (`complet/1`) : il peut charger un trésor de son monde sur toute flotte en orbite. Les autres classes ne le peuvent que vers un Antiquaire.
- **Remplace** : NBL-D358 sur ce point.
- **Tests** : `tests/test_regles_faq_marchand.py`, `tests/test_simulation_et_relecture.py`.

## NBL-D451 — Une MEVA ne consomme que les places restantes (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : mise en valeur.
- **Décision** (`complet/1`) : les VC au-delà des huit places restent dans la flotte.
- **Remplace** : NBL-D35 et NBL-D40 dans `complet/1`.
- **Tests** : `tests/test_regles_code_source.py` (`CargoTests`).

## NBL-D452 — Une flotte offerte peut d'abord être prise (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : cadeaux.
- **Décision** (`complet/1`) : la capture et le piratage passent avant le cadeau.
- **Remplace** : NBL-D391.
- **Tests** : `tests/test_regles_moteur_original.py`.

## NBL-D453 — Pilleur déclaré de toute classe (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : pillages.
- **Décision** (`complet/1`) : l'ancien propriétaire d'un monde peut le piller s'il est déclaré pilleur, même s'il n'est pas Pirate.
- **Tests** : `tests/test_regles_code_source.py` (`ScoreTests`).

## NBL-D454 — Les VI et VP d'un départ l'observent (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : points.
- **Décision** (`complet/1`) : l'Explorateur qui possède le monde de départ d'un autre, avec au moins un VI ou un VP, prend sa part du potentiel d'exploration sans flotte.
- **Tests** : `tests/test_regles_code_source.py` (`ScoreTests`).

## NBL-D455 — Vingt points pour tout monde entièrement converti (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : points.
- **Décision** (`complet/1`) : le Missionnaire les reçoit pour chaque monde qu'il possède et dont toute la population est convertie, quelle que soit sa Foi.
- **Remplace** : NBL-D47 sur ce point.
- **Tests** : `tests/test_regles_code_source.py` (`ScoreTests`).

## NBL-D456 — Convertis tués, bombe sur un monde corrompu (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : points.
- **Décision** (`complet/1`) : des convertis tués par le tir des VP d'un monde sur les convertis sont des populations de leur Missionnaire, non du monde. La bombe d'un Missionnaire sur un monde corrompu par la cible de son Jihad ne coûte rien.
- **Remplace** : NBL-D274 sur ce point.
- **Tests** : `tests/partie_complete_mesure.py` (oracle des points).

## NBL-D457 — Industries détruites par le Missionnaire (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : points.
- **Décision** (`complet/1`) : elles ne lui rapportent et ne lui coûtent rien.
- **Tests** : `tests/test_partie_complete_bareme.py`.

## NBL-D458 — VI et VP perdent moitié moitié (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : combats.
- **Décision** (`complet/1`) : la moitié des pertes va aux VI, l'autre aux VP, l'unité impaire aux VP. Ce qu'un type ne peut pas perdre passe à l'autre.
- **Remplace** : NBL-D12 et la réponse R-J04 de la FAQ.
- **Tests** : `tests/test_regles_code_source.py` (`FireTests`).

## NBL-D459 — Piller coûte la moitié du barème du Pirate (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : points.
- **Décision** (`complet/1`) : une autre classe perd 40, 25, 20, 15, puis 10 points selon le rang du pillage de ce monde, au lieu de 40 à chaque fois.
- **Tests** : `tests/test_regles_code_source.py` (`ScoreTests`).

## NBL-D460 — MEVA de capacité minière sur un monde sans mine (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : mise en valeur.
- **Décision** (`complet/1`) : le tour de la MEVA compte déjà comme un tour de possession.
- **Tests** : `tests/test_partie_complete_revue.py`.

## NBL-D461 — L'émigration n'a pas de limite d'arrivée (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : émigration, ouverture.
- **Décision** (`complet/1`) : toute la population envoyée arrive, même loin au-dessus du plafond. Au tour suivant, chaque habitant en trop meurt une fois sur deux, et les convertis perdent leur part, arrondie vers le bas.
- **Remplace** : la marge de dix habitants de l'émigration.
- **Tests** : `tests/test_regles_code_source.py` (`ProductionTests`).

## NBL-D462 — Jihad : les vaisseaux d'une flotte (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : points.
- **Décision** (`complet/1`) : ils ne comptent pour le Jihad que si la flotte appartient à sa cible, quel que soit le monde.
- **Tests** : `tests/test_partie_complete_bareme.py`.

## NBL-D463 — Une flotte offerte n'embusque pas (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : embuscades.
- **Décision** (`complet/1`) : le tour où elle est offerte, elle n'embusque personne.
- **Remplace** : NBL-D355 sur ce point.
- **Tests** : `tests/test_regles_faq_marchand.py`.

## NBL-D464 — Cargaison perdue au prorata (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : combats, trous noirs.
- **Décision** (`complet/1`) : quand des vaisseaux disparaissent, la place perdue se partage entre les MP et les passagers, selon ce que la flotte porte.
- **Remplace** : les MP perdues d'abord : NBL-D115, NBL-D341, NBL-D350 et NBL-D376 sur ce point.
- **Tests** : `tests/test_regles_trous_noirs_cargaisons.py`, `tests/test_cargaison_change_de_proprietaire.py`.

## NBL-D465 — Morts de l'attaque des robots (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : points.
- **Décision** (`complet/1`) : au poids 5, chaque Robotron ne compte que les habitants tués par ses propres robots.
- **Tests** : `tests/partie_complete_mesure.py` (oracle des points).

## NBL-D466 — Ressources réparties comme l'outil de création d'origine (acceptée le 26 décembre 2026)

- **Origine** : demande de Jean-Baptiste, « on applique les règles de répartition des ressources au plus proche ». Outil lu : `DebPar`, livré avec le même code.
- **Décision** : l'univers de NBL-D402 reste tiré au hasard, avec les tirages de l'outil :
  1. chaque monde neutre a un plafond tiré jusqu'à 100 (quatre fois sur dix), 260 (cinq) ou 500 (une), et une population au hasard jusqu'à ce plafond ;
  2. deux mondes sur sept ont une à quatre industries, et eux seuls peuvent avoir des VI et des VP ;
  3. la capacité minière va de 0 à 9, selon les fréquences de l'outil ;
  4. il y a autant de flottes que de mondes, dont cinq par joueur ;
  5. à deux sauts au plus de chaque départ, le nombre de flottes neutres et le nombre de trésors sont les mêmes pour tous ;
  6. la valeur des mondes voisins est rapprochée à 10 % de la moyenne à un saut, puis à 5 % à deux sauts, en tirant de nouveau le moins bon ou le meilleur.
  7. douze univers sont comparés, et le plus égal à trois sauts est gardé (choix du projet).
- **Tour final** : à la demi-unité, l'arrondi va au nombre pair, comme dans l'outil. Remplace NBL-D06 pour ces parties.
- **Mesuré** à 7, 16 et 24 joueurs : flottes et trésors strictement égaux à deux sauts, valeur entre 94 et 105 % de la moyenne ; création en moins de quatre secondes.
- **Tests** : `tests/test_regles_code_source.py` (`StartTests`), `tests/test_start_setup.py`, `tests/test_treasure_setup.py`.

## NBL-D467 — La Chose (acceptée le 26 décembre 2026)

- **Origine** : Jean-Baptiste, « elle est présente par défaut, mais peut être enlevée à la création de la partie par choix de l'arbitre ». Ses effets, qu'aucune règle
  écrite ne décrivait, sont lus dans le code d'origine. Complète NBL-D03.
- **Moment** : après la construction des bombes, avant la conversion et les captures.
- **Chez un neutre**, elle part à chaque tour sur un monde tiré au hasard, jamais un trou noir.
- **Chez un joueur**, elle agit une fois sur deux. Un tirage sur dix-neuf choisit alors l'effet :
  1. sur le monde où elle se trouve : industries (jusqu'à ±10), plafond (±20), population (±20, des robots ne peuvent que gagner), capacité minière (±5), VI (±10), VP (±10) ;
  2. un à dix mondes tirés au hasard sont montrés à son possesseur, sauf à un Explorateur ;
  3. son score change de −1 000 à +999 ;
  4. elle part ailleurs (quatre tirages) ;
  5. une technologie change de −2, −1, +1 ou +2 (deux tirages), sans dépasser le maximum de la classe ;
  6. les six autres tirages n'ont aucun effet.
- **Points** : 15 par tour pour l'Antiquaire, 0 pour les autres.
- **Ce que voit le joueur** : le trésor « La Chose », et la ligne « La Chose » de son score, comme dans l'original. La simulation du tour ne prévoit pas ses effets.
- **Choix** : case cochée à la création d'une partie privée ; bouton sur la page d'administration de toute partie qui n'a pas commencé ; `--sans-la-chose` en ligne de
  commande. Une partie sans elle l'annonce avant l'inscription.
- **Bornes ajoutées** : l'original laisse DEP, RAD, ALI et CAR descendre sous zéro. Ici, DEP et CAR s'arrêtent à 1, RAD et ALI à 0. La capacité minière reste entre 0 et 10,
  et une mine déjà avancée de sept tours par une MEVA garde au moins 1. Quand CAR baisse, ce qui ne tient plus à bord est perdu, au prorata (NBL-D464).
- **Tests** : `tests/test_regles_code_source.py` (`ThingTests`), `tests/test_lobby.py`.

## NBL-D468 — Le mode CRUEL (acceptée le 26 décembre 2026)

- **Origine** : Jean-Baptiste : « En CRUEL, tout le monde joue Empereur, pas de diplomatie, 20 tours fixes, 8 joueurs. » Le code d'origine a ce mode (`PartieCRUEL`, `DiploInterdite`)
  et un tirage de mondes à part dans son outil de création.
- **Règle** : huit joueurs exactement, tous Empereurs ; le dernier tour est le vingtième, et tous le savent. Toutes les autres règles sont celles de `complet/1`.
- **Code** : profil `cruel/1` ; `complete_supported` y est vrai. `--cruel` en ligne de commande.
- **Gardés** (interprétation) : les trésors et La Chose, comme dans une partie standard ; l'administrateur peut retirer La Chose.
- **Tests** : `tests/test_mode_cruel.py` ; parties entières avec `tests/parties_entieres_mesure.py --cruel`.

## NBL-D469 — CRUEL : aucune diplomatie (acceptée le 26 décembre 2026)

- **Code d'origine** : `DiploInterdite` refuse les déclarations d'allié et d'ennemi, de chargeur, de déchargeur et de pilleur, et les dons de flotte ou de monde.
  Pour un joueur sans coéquipier, il refuse aussi les ordres « paix », « guerre » et « annuler mes embuscades » : seul le Jihad y échappe.
- **Règle** : ces ordres ne sont ni proposés, ni acceptés à l'envoi, ni exécutés.
- **Conséquence** : toute flotte reste en guerre, comme au départ, et embusque toujours.
- **Restent possibles** : les notes privées sur les joueurs, et nommer un monde, comme dans l'original.
- **Choix du projet** : la messagerie, les messages anonymes et la carte montrée à un autre joueur sont fermés aussi, puisque l'original interdisait la diplomatie que ces écrans servent.
- **Tests** : `tests/test_mode_cruel.py` (`RulesTests`, `PlayedTests`).

## NBL-D470 — CRUEL : répartition des ressources (acceptée le 26 décembre 2026)

- **Source** : outil de création d'origine, tirage et harmonisation propres à CRUEL.
- **Tirage d'un monde neutre** : plafond de 20 à 99 (3 sur 10), 70 à 149 (4), 120 à 199 (2) ou 150 à 299 (1) ; population de 3 au plafond moins un ; mines et MP comme dans une
  partie standard ; industries (1 à 4) deux fois sur sept, toujours avec au moins un VI ou un VP et une mine.
- **Égalité** : comptée sur les mondes à trois sauts au plus de chaque départ, sans ceux qui sont à trois sauts de deux départs : mêmes industries, même capacité minière,
  populations à vingt près de la même cible ; trois flottes neutres à un saut, la moyenne à deux sauts, la moyenne à trois sauts (trois au moins).
- **Écarts** : les flottes en trop sont toutes mises en réserve avant de compléter les autres départs, pour que la réserve suffise ; l'original en vide une partie d'abord, dans le même but.
  Douze univers sont comparés, comme pour NBL-D466.
- **Tests** : `tests/test_mode_cruel.py` (`StartTests`).

## NBL-D471 — CRUEL : classement partiel (acceptée le 26 décembre 2026)

- **Code d'origine** : aux tours 10 et 15, le compte rendu donne le score du premier et la place du joueur.
- **Règle** : la même, dans « Vos points » du compte rendu. Le nom du premier n'est pas dit.
- **Tests** : `tests/test_mode_cruel.py` (`PlayedTests`).

## NBL-D472 — CRUEL : toujours une partie proposée (acceptée le 26 décembre 2026)

- **Origine** : Jean-Baptiste : « Comme le mode normal, il y aura toujours une partie proposée aux joueurs (à côté de la partie standard). »
- **Règle** : une partie CRUEL est toujours ouverte. L'inscription ne demande qu'un pseudonyme. Elle commence dès le huitième inscrit, sans délai ni minimum, et la suivante ouvre aussitôt.
  Elle suit les réglages généraux pour la durée d'un tour seulement. Lancée de force, des absents tiennent les places vides.
- **Historique** : le classement est lisible de tous ; les statistiques par classe et par joueur ne la comptent pas, car une seule classe y joue.
- **Stockage** : valeur 2 dans la colonne `private`, qu'une version antérieure du site lit comme une partie privée. Une base existante reçoit sa première partie CRUEL à l'ouverture du site.
- **Retour à une version antérieure** : elle ne sait pas lire une partie CRUEL commencée, qui s'arrête sans rien perdre et reprend avec la version nouvelle. Les autres parties continuent.
  D'ici là, ne pas lancer ni annuler la partie CRUEL ouverte, que cette version montre comme privée.
- **Tests** : `tests/test_mode_cruel.py` (`LobbyTests`), `tests/test_lobby.py`.

## NBL-D473 — Conflit entre plusieurs Foi : les plus faibles d'abord écartées (acceptée le 26 décembre 2026)

- **Code d'origine** (`ResolConflitsConversion`) : une Foi qui n'a pas plus du tiers de la première, ou pas plus de la moitié de la moyenne, est écartée ; la moyenne se recalcule entre celles qui restent, et
  ainsi de suite. Le tirage se fait ensuite entre les dernières, selon la formule des règles.
- **Règle** (`complet/1`, `cruel/1`) : la même. Rien ne change entre deux Foi ; à trois ou plus, une Foi faible ne fausse plus la moyenne. Exemple : 10, 3 et 3 donnent la victoire à la première, sans tirage.
- **Tests** : `tests/test_regles_code_source.py` (`FaithTests`).

## NBL-D474 — Des convertis de Foi différentes se départagent dès leur arrivée (acceptée le 26 décembre 2026)

- **Code d'origine** : le conflit de Foi est résolu une première fois à la fin des émigrations et des déchargements, puis à l'étape de conversion.
- **Règle** (`complet/1`) : la même. Les convertis d'une Foi perdante redeviennent des non-convertis avant les chargements et les combats. Remplace NBL-D54 sur ce point.
- **Avec des robots** : si les humains l'emportent, les Foi se départagent avant de compter les morts, et seule la gagnante a des martyrs. Si les robots l'emportent, il n'y a pas de tirage : chaque Foi a les siens
  (NBL-D334).
- **Pas repris** : un monde neutre dont les convertis arrivés égalent par hasard la population d'avant leur arrivée passe aussitôt à leur Foi dans l'original. C'est jugé comme un défaut du programme.
- **Tests** : `tests/test_regles_code_source.py` (`FaithTests`).

## NBL-D475 — Chances de conversion dans le simulateur (acceptée le 26 décembre 2026)

- **Origine** : Jean-Baptiste : « Côté Nebutil on peut ajouter le calcul des chances de conversion, et la fiche par adversaire. »
- **Écran** : page « Simulateur ». Entrées : population, convertis et VC en guerre d'une Foi, et d'une Foi rivale. Résultats : convertis attendus, chance de garder le monde à sa Foi, chance de le
  convertir en entier, VC nécessaires. Le calcul suit la résolution du jeu, pas l'ancienne règle de Nebutil, où chaque vaisseau tirait à part.
- **Accès** : la fiche d'un monde ouvre le calcul déjà rempli, pour un Missionnaire ou pour un monde qui porte des convertis. Absent d'une partie CRUEL.
- **Tests** : `tests/test_board_web.py` (`OddsTests`, `BoardTests`).

## NBL-D476 — Envoyer la fiche d'un monde (acceptée le 26 décembre 2026)

- **Origine** : partage d'un extrait de compte rendu ; proposition acceptée par Jean-Baptiste (« Oui, ça me convient »).
- **Règle** : depuis la fiche d'un monde qu'il a vu, un joueur l'envoie à un joueur déjà rencontré, trente fois par jour au plus. Celui-ci la lit dans ses messages, avec le nom de l'expéditeur et le tour, et
  peut l'ajouter à sa carte, où elle porte « reçu de X, tour N ».
- **Contenu** : ce que le compte rendu dit du monde, et les flottes d'autres joueurs vues dessus. Ni les flottes de l'expéditeur, ni sa classe. Seuls l'expéditeur, le monde et le tour sont enregistrés : la fiche se
  relit dans le vrai compte rendu, donc personne ne peut la falsifier.
- **Priorité** : à date égale ou plus récente, l'observation du joueur l'emporte. Une fiche ne sert ni aux ordres, ni aux conseils, ni à la simulation, et ne se renvoie pas.
- **Fermé** en CRUEL et après la fin de la partie.
- **Stockage** : table `sheet` du carnet, ajoutée à l'ouverture ; une version antérieure du site l'ignore.
- **Tests** : `tests/test_board_web.py`.

## NBL-D477 — Fiche par adversaire (acceptée le 26 décembre 2026)

- **Écran** : « Joueurs », puis le nom d'un joueur. Tour de la rencontre, mondes connus, dernière trace de chaque flotte dans tous les comptes rendus, ATT et DEF avec leur effet, indices sur la classe, notes.
- **Accords** : le jeu ne dit pas à un joueur ce qu'un autre a déclaré pour lui. Il coche donc lui-même ce qu'on lui a annoncé (allié, chargeur, déchargeur, pilleur), comme dans Nebutil.
- **Source** : seulement les comptes rendus du joueur, les fiches posées sur sa carte et ses notes.
- **Tests** : `tests/test_board_web.py`.

## NBL-D478 à NBL-D489 — Ordre des actes d'un même tour (acceptées le 26 décembre 2026)

- **Origine** : Jean-Baptiste demande un nouveau test de similitude sur Ombres, Odysse et RECONF ; « Le code d'origine partout ». Mêmes tours et mêmes ordres rejoués par notre moteur et par le moteur 4.22 compilé, à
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
- **Tests** : `tests/test_regles_code_source.py` (`SameTurnTests`).

## NBL-D490 — Page des utilisateurs (acceptée le 27 décembre 2026)

- **Origine** : demande de Jean-Baptiste : « Il faudrait qu'un administrateur puisse administrer les utilisateurs (liste, rôles, blocage). Une page dédiée. »
- **Liste** : `/admin/utilisateurs`, réservée aux administrateurs, montre chaque compte qui a une adresse et les adresses bloquées sans compte : rôle, état, nombre
  d'inscriptions, de parties en cours et terminées. Recherche par morceau d'adresse et filtre. Les comptes supprimés et les joueurs des parties importées, sans adresse, n'y sont pas.
- **Fiche** : les parties de la personne avec son pseudonyme, comme les pages de partie les montrent déjà aux administrateurs, jamais sa classe ni ses ordres. Les actions y sont, avec leurs effets.
- **Rôles** : lecture retenue, les deux rôles existants, joueur et administrateur. Aucun rôle nouveau. Les règles de NBL-D407 ne changent pas.
- **Déplacé** : les sections « Administrateurs » et « Adresses bloquées » quittent `/admin` pour cette page.
- **Traces** : chaque changement de rôle ou blocage est écrit dans le journal du service, par numéros de compte. La recherche part en POST pour que l'adresse cherchée n'entre pas dans les journaux d'accès.
- **Tests** : `tests/test_lobby.py` (`test_liste_et_fiche_des_utilisateurs`, `test_administrateurs_et_blocage_par_les_ecrans`).

## NBL-D491 — En-tête d'un tour passé (acceptée le 27 décembre 2026)

- **Origine** : défaut relevé pendant la revue des maquettes de refonte ; correction demandée par Jean-Baptiste le même jour.
- **Défaut** : la carte et le compte rendu d'un tour passé annonçaient « tour clos, calcul en cours » et retiraient le bouton d'envoi, alors que
  le tour en cours était ouvert.
- **Écran** : l'en-tête parle toujours du tour en cours : son numéro, son échéance, les ordres préparés et la couleur du bouton (NBL-D415). Le
  rapport passé reste en lecture seule : aucun ordre ne s'y prépare.
- **Tests** : `tests/test_board_web.py` (`test_un_tour_passe_garde_l_echeance_et_l_envoi_du_tour_en_cours`).

## NBL-D492 — Cadre commun des écrans (acceptée le 27 décembre 2026)

- **Origine** : maquettes de `docs/refonte-ux` et consignes de Jean-Baptiste : adapter la charte à tous les écrans, développer ceux qui manquent, garder un style de carte très proche de
  l'existant à toute taille, une police disponible partout, l'heure locale et le temps restant, les couleurs actuelles du bouton d'envoi (NBL-D415) et la fiche d'un monde en icônes (NBL-D414).
- **En-tête** : première ligne, les écrans du jeu, le menu « Outils » (Simuler le tour, Simulateur, Fichiers, Aide) et le bouton d'envoi ; seconde ligne, « Mes parties », le nom de la partie, le joueur et sa classe,
  l'échéance. Le même en-tête sert à l'accueil et à l'administration.
- **Police** : la police du système de chaque appareil. Rien à télécharger, la règle NBL-D371 (aucune ressource extérieure) reste entière.
- **Heures** : heure locale et temps restant ; l'heure UTC au survol, en clair sur l'accusé de réception, et partout sans script.
- **Téléphone** : le menu se replie ; la fiche est une feuille sous la carte, à trois hauteurs (repliée, partagée, en grand). Téléphone couché : carte et fiche côte à côte.
- **Sans script** : menus, onglets et feuille restent utilisables ; ce sont des cases, des boutons radio et des liens.
- **Écarts aux maquettes** : les modes de la carte restent des boutons visibles, et non une liste ; la carte garde sa densité.
- **Tests** : `tests/test_board_web.py`, `tests/browser/recette_ecran_de_jeu.test.cjs`.

## NBL-D493 — Double cadre du monde de départ (acceptée le 27 décembre 2026)

- **Origine** : Jean-Baptiste : « On doit voir clairement son monde départ. […] je préfère le double cadre (à la place). » Le signe ⌂ disparaît.
- **Écran** : deux traits fins autour du monde de départ, de la couleur de son propriétaire, d'épaisseur constante quel que soit le zoom. Choisi, un trait blanc entoure le tout.
- **Départ d'un autre joueur** : révélé seulement par le partage existant, fiche d'un monde (NBL-D476) ou carte d'équipe, et par les fichiers importés. Avant l'envoi d'une fiche ou le partage de la carte, l'écran prévient le joueur qu'il le révèle.
  Le serveur ne transmet rien d'autre de plus.
- **Partages déjà faits** : le départ se lit du rapport du tour 0, pas de la fiche. Une fiche ou une carte partagée avant cette version le révèle donc aussi. Accepté : le partage lui-même était voulu ; signalé à Jean-Baptiste.
- **Supposé** : un départ noté par le joueur lui-même a un cadre extérieur en tirets.
- **Tests** : `tests/test_board_web.py`.

## NBL-D494 — Joueurs et Messages (acceptée le 27 décembre 2026)

- **Joueurs** : la liste des joueurs connus et une seule fiche à onglets, observations, notes privées et partage de carte. Remplace la page séparée de NBL-D477, sans changer ce qu'elle montre. `?joueur=` ouvre un joueur, `&voir=` un onglet.
- **Messages** : trois onglets, conversations, fiches reçues et messages anonymes.
- **Tests** : `tests/test_board_web.py`.

## NBL-D495 — Débloquer et changer un rôle depuis la liste (acceptée le 27 décembre 2026)

- **Origine** : Jean-Baptiste : « pouvoir débloquer un joueur et changer les rôles dans les deux sens ». Complète NBL-D490.
- **Liste** : un bouton débloque, un autre rend administrateur ou redonne le rôle de joueur, et ramène à la liste. Bloquer passe par la fiche, qui dit d'abord ce qui arrivera dans chaque partie de la personne.
- **Inchangé** : personne ne change son propre rôle, et les droits se vérifient sur le serveur à chaque demande.
- **Téléphone** : chaque utilisateur se lit en fiche, ses actions toujours à l'écran.
- **Tests** : `tests/test_lobby.py` (`test_debloquer_et_changer_de_role_depuis_la_liste`).

## NBL-D496 — Messages non lus (acceptée le 27 décembre 2026)

- **Origine** : idée proposée à Jean-Baptiste, acceptée : « OK pour les 2 premiers. »
- **Écran** : le menu « Messages » porte le nombre de messages non lus ; chaque onglet et chaque conversation portent le leur. Un point le rappelle sur le bouton du menu replié. « Messages » s'ouvre sur l'onglet qui a du nouveau.
- **Lu** : l'onglet ou la conversation sur lequel la page s'ouvre, et rien d'autre. Un courrier reçu avant cette version et resté sans réponse compte une fois comme non lu. Répondre à une conversation vaut lecture de ce qui précède : les échanges d'avant cette version ne reviennent pas tous comme non lus.
- **Gardé** : dans les notes privées du joueur. Aucun accusé de lecture n'est montré à l'auteur d'un message.
- **Tests** : `tests/test_arbitre_et_historique.py`.

## NBL-D497 — Monde suivant à traiter (acceptée le 27 décembre 2026)

- **Origine** : seconde idée acceptée avec NBL-D496.
- **Écran** : en tête de la fiche, un bouton mène au monde suivant qui porte encore un rappel (NBL-D370), dans l'ordre des numéros, puis revient au premier. Une flotte sans vaisseau n'attend rien.
- **Rien à faire ici** : écarte les rappels de ce monde pour ce tour et passe au suivant. Ils se rétablissent comme avant dans « Ordres ».
- **Tests** : `tests/test_arbitre_et_historique.py`.

## NBL-D498 — Historique détaillé (acceptée le 27 décembre 2026)

- **Origine** : Jean-Baptiste : « Quand on visualise un historique, il faut pouvoir visualiser le détail de chaque monde et le compte rendu de chaque joueur, tour par tour. » Complète NBL-D421 et NBL-D426.
- **Monde** : chaque monde de la carte s'ouvre : propriétaire, populations, industries, réserves, mines, défenses, flottes et cargaisons, trésors, événements du tour, ordres donnés ici, évolution depuis le départ.
- **Joueur** : son compte rendu tel qu'il l'a reçu ce tour-là. « Vous » le désigne donc, et l'écran le dit.
- **Jamais montrés** : messages, notes, cartes partagées et brouillons.
- **Droit** : inchangé pour les joueurs, après la fin de la partie seulement.
- **Tests** : `tests/test_arbitre_et_historique.py`, `tests/test_simulation_et_relecture.py`.

## NBL-D499 — Un arbitre par partie (acceptée le 27 décembre 2026)

- **Origine** : Jean-Baptiste : « Chaque partie doit avoir un arbitre (un administrateur). L'arbitre peut visualiser une partie en cours (c'est le seul, même vue que pour l'historique). » Puis : « L'arbitre doit être défini avant le lancement
  de la partie. Sinon, l'arbitre est un des administrateur qui n'est pas inscrit à la partie. »
- **Choix** : dans la page d'administration de la partie, jusqu'au départ, parmi les administrateurs qui n'y sont pas inscrits. Qui crée une partie privée en est l'arbitre. Sans choix, un administrateur non inscrit est désigné d'office,
  celui qui en arbitre le moins ; les parties déjà en cours en reçoivent un de la même façon.
- **Après le départ** : il ne change plus, pour que personne ne se nomme arbitre afin de voir une partie en cours. Seule exception : il n'est plus administrateur, est bloqué ou supprime son compte ; un autre est alors désigné d'office,
  et tous les administrateurs en sont prévenus par courriel, l'ancien arbitre aussi. Qui vient de retirer le rôle d'administrateur à l'arbitre ne prend sa place que s'il est le seul possible.
- **Jouer et arbitrer** s'excluent : un arbitre qui s'inscrit cède sa place. Si tous les administrateurs sont inscrits, la partie se joue sans arbitre et l'administration le signale.
- **Ce qu'il voit** : les tours joués, comme dans NBL-D498. Jamais les ordres du tour ouvert, ni les messages entre joueurs, ni les notes, ni les brouillons. Les joueurs en sont prévenus à l'inscription et dans « Mon compte ».
- **Technique** : pages à part (`/arbitre/N/`), droit vérifié à chaque demande ; table `referee` à part, sans effet sur une version antérieure.
- **Tests** : `tests/test_arbitre_et_historique.py`.

## NBL-D500 — Messages de l'arbitre (acceptée le 27 décembre 2026)

- **Origine** : Jean-Baptiste : « L'arbitre doit aussi pouvoir envoyer un message à un joueur. »
- **Écran** : l'arbitre choisit un joueur et lui écrit. Le joueur le lit dans « Messages », onglet « Arbitre », même en mode CRUEL et une fois la partie finie. Le message est signé « Arbitre », sans nom ni adresse.
- **Réponse** : le joueur peut répondre, sans pouvoir ouvrir la conversation lui-même ; 20 réponses en 24 heures au plus.
- **Courriel** : aucun ; remplacé par NBL-D501.
- **Tests** : `tests/test_arbitre_et_historique.py`.

## NBL-D501 — Courriel et envoi à tous de l'arbitre (acceptée le 27 décembre 2026)

- **Origine** : Jean-Baptiste : « Si l'arbitre envoie un message, il faudrait envoyer un courriel (généralement un message important). Il faut qu'il puisse également envoyer un message à tous les joueurs. » Complète NBL-D500.
- **Courriel** : un par message et par joueur, avec le texte entier et un lien vers la partie. Il ne montre ni l'adresse de l'arbitre, ni les autres destinataires. La réponse se fait sur le site ; elle n'envoie pas de courriel à l'arbitre.
- **Tous les joueurs** : première ligne de la liste. Chacun reçoit le message dans sa propre conversation et peut y répondre ; tous le reçoivent, ou aucun.
- **Second clic** : un message identique, déjà le dernier envoyé à ce joueur depuis moins de dix minutes, ne repart pas.
- **Panne de l'envoi** : le message reste remis sur le site, et l'arbitre en est averti. Il l'est aussi quand le joueur n'a plus de compte où écrire.
- **Tests** : `tests/test_arbitre_et_historique.py`.

## NBL-D502 — Écrans au plus près des maquettes (acceptée le 27 décembre 2026)

- **Origine** : Jean-Baptiste, après avoir vu la version en ligne : « la plupart des écrans ont été beaucoup simplifiés par rapport à la proposition de base. Refait la conception et met moi côte à côte les propositions de ChatGPT et ta version. » Il a validé la comparaison le soir même. Complète NBL-D492 et suivantes.
- **Connexion, création de compte, aide publique** : une illustration du ciel dessinée dans la page, sans fichier extérieur. L'aide publique explique le jeu en quatre temps ; le reste se déplie.
- **Pages séparées** : `/inscription?partie=…` pour s'inscrire, `/admin/nouvelle` pour créer une partie, `/admin/blocage?compte=…` pour confirmer un blocage. Lire ces pages ne change rien ; une partie privée ou une page d'administration reste introuvable pour qui n'y a pas droit.
- **Carte** : ses réglages sont rangés dans trois menus, « Affichage », « Portée » et « Options », qui s'ouvrent sans script.
- **Fiche du monde** : une tuile ouverte remplace les autres ; la flèche y revient. Un second clic ne sert plus à refermer (change NBL-D414).
- **Ordres** : toujours deux lignes, ce qui est fait puis où et combien, avec les mêmes mots au brouillon, à la simulation et au compte rendu.
- **Relecture** : ordres, événements et combats à côté de la carte ; quatre mondes d'abord, les autres se déplient.
- **Téléphone** : en partie, le nom de la partie prend la place du logo.
- **Écarts voulus avec les maquettes** : couleurs du bouton d'envoi, heure locale, fiche du monde en icônes, police du système, notes du joueur dans sa fiche, compte rendu en une page avec sommaire, changement de rôle depuis la liste, question contre les robots.
- **Tests** : `tests/test_lobby.py`, `tests/test_board_web.py`, `tests/test_compte_rendu.py`, `tests/browser/recette_ecran_de_jeu.test.cjs`.

## Hors périmètre de la référence documentaire

Aucun code, aucun test exécutable, aucune ouverture de partie et aucun déploiement. La parité des formats historiques, les politiques d'archivage et les détails de comportement de la Chose restent hors de ce lot.
