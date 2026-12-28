# Journal de reprise Nébula

| Lot | Livré | Limite à conserver en tête |
| --- | --- | --- |
| 1 | [Référence approuvée 2002 v1.0](../regles/reference-jeu-2002.md) et [décisions](../decisions/README.md) | La Chose est optionnelle et n'a pas de comportement validé. |
| 2–4 | Spécification moteur/recette, conception Nebutil web, scénario de pilote approuvés et référencés dans les lots techniques | Conception seule, ni interface ni lancement autorisés. |
| 5 | [Tranche Python « Coloniser N »](coloniser-n.md), V01–V08 | Moteur en mémoire, périmètre de règles volontairement étroit. |
| 6 | [Publication et diplomatie](publication-diplomatie.md), V09, fusion `bd96fed` | Résultat privé jusqu'à publication, droits selon les rencontres publiées. |
| 7 | [Clôture des dépôts et ONR](cloture-onr.md), T12/T14 (volet en mémoire), fusion `4c99e43` | Le gel et les autorisations sont distincts du moteur. |
| 8 | [Stockage SQLite et reprise](reprise-durable.md), dépôt, gel, autorisation, résultat privé et publication reprenables, fusion `00885f9` | Une partie par fichier local. Pas de planificateur, notification ou archivage jouable. |

**Lot 9 — [Maquettes Nebula](maquettes-nebutil.md).** Cinq planches de
conception validées le 7 décembre 2026, sans développement d’écran. Le suivi arbitre
présente l’accord préalable dans Résolution, sans modifier le contrat d’exploitation.
Le parcours joueur groupe les ordres par monde et réserve la carte aux cases
et aux liaisons. Les renseignements détaillés restent dans la fiche latérale.

**Lot 10 — [Rapport et carte](rapport-carte-web.md).** Première tranche web en
lecture seule sur les projections déjà publiées, vérifiée sur 47 tests.
Les accès métier et le moteur restent inchangés.

**Lot 11 — [Ordres par monde et aperçu](ordres-apercu-web.md).** Brouillon
privé de la tranche, saisie depuis la carte, diagnostics et aperçu non officiel.
Le brouillon ne vaut pas dépôt.

**Lot 12a — [Contexte de dépôt](contexte-depot.md).** Projection du prochain
tour et du seul reçu du joueur, en mémoire et après réouverture SQLite.

**Lot 12b — [Dépôt et reçu](depot-web.md).** Dépôt joueur distinct du
brouillon, confirmation du zéro ordre, échéance stricte et reçu propre.

**Lot 13a — [Carte torique de brouillon](carte-brouillon.md).** Graphe
paramétrable reproductible et validation des retouches.

**Lot 13b — [Tour zéro](tour-zero.md).** Dotations et choix retenus,
rapports propres, carte classique sans trou noir dans ce lot et dernier
tour secret. Un demi exact monte à l'entier supérieur (NBL-D06).

**[Suivi arbitre](suivi-arbitre-web.md).** Projection privée du tour et
autorisation du lot exact, sans lancement du calcul.

**Lots de poursuite.** [Orchestration durable](orchestration-tour.md)
sans planificateur ni notification, [conversations privées](diplomatie-conversations.md)
en mémoire et [écran Diplomatie](diplomatie-web.md), [construction de VC T02](construction-vc.md).

**Migration GitHub.** Le dépôt [Progideo/Nebula](https://github.com/Progideo/Nebula)
conserve les PR et l'historique du dépôt d'origine. La première exécution
après transfert a validé les deux versions de Python. Les trois
[maquettes complémentaires approuvées](maquettes-preparation-archives.md)
ont été fusionnées sans changer les cinq premières.

| Bloc | Vérifié | Limite actuelle |
| --- | --- | --- |
| Création | [Inscription privée](inscription-web.md), [préparation, couronnes et gel atomique](preparation-web.md), [amorce du pilote](pilote-local.md) | Session fournie par un transport de confiance, aucun lancement depuis un écran. |
| Moteur | [Constructions](construction-vaisseaux.md), [sondage](sondage-vc.md), [transferts](transferts-flottes.md), [duel](duel-tour.md), [trajets ordinaires](trajets-ordinaires.md), [mines](extraction-mines.md) | Profils partiels versionnés, pas de mécanisme supposé pour les cas non attestés. Les profils minier et de fin restent distincts. |
| Primitives non raccordées | [Conversion et robots](conversion-robots.md), [phases du monde](phases-du-monde.md), [cadeaux](cadeaux-flottes.md), [scores partagés](scores-partages.md) et [trésors](scores-tresors.md) | Un barème ou un cas isolé ne rend pas la famille d'ordres jouable. |
| Exploitation | [Registre d’avis](avis-publication.md), [graine du tour](graine-tour.md), [archive propre](archive-pilote.md) et [dossier de rejeu](dossier-rejeu.md) | Aucun envoi réel et aucune orchestration avec une infrastructure de production. Le rejeu ne restaure pas le service complet. |
| Recette | [Parcours fictif intégral](recette-pilote-integrale.md) avec WSGI, trois fichiers SQLite, panne de publication et avis non confirmé | Vérification programmatique du transport web et état d’avis seul, pas une qualification navigateur ni une partie classique complète. |

**Suite.** Raccorder les règles et ordres encore isolés ou absents, terminer
l’exploitation et qualifier l’application dans un navigateur. Voir les
[conditions d’achèvement](plan-achevement.md). Aucun déploiement, envoi
ni lancement de partie réelle dans la recette ci-dessus.

## Point de reprise du pilote élargi

La [recette intégrale fictive](recette-pilote-integrale.md) relie
inscription, préparation, dépôt, gel, résolution, publication et archivage
sur le profil terminal sans trésors. Le pilote v2 étend la
[démonstration locale](recette-pilote-integrale.md#vues-de-démonstration)
et dispose d'une [recette séparée pour son dernier tour](archive-pilote.md).
Aucun de ces parcours n'ouvre de partie réelle.

- La [recherche technologique](recherche-technologique.md) couvre DEP, CAR,
  ATT, DEF, RAD de 0 à 3 et ALI de 0 à 1 dans des profils distincts. Les
  [formulaires existants](formulaires-construction-logistique.md) ne dévoilent
  ni les crédits, ni l’état caché, ni un résultat avant publication.
- Le [profil distinct de combat en chaîne](tirs-simultanes.md) raccorde
  les tirs au poids 14 avec un tir actif au plus par cible. Le brouillon
  propose un tir direct ou conditionnel contre une flotte du même monde visible
  dans le rapport. La recette effectue trois dépôts indépendants avant
  résolution et compare les rapports propres résultants.
- Les [captures ordinaires](captures-ordinaires.md) s’appliquent après les
  déplacements dans le profil dédié. Les postures paix/guerre ont leurs
  formulaires et l’attitude publiée d’une flotte propre apparaît dans la
  fiche latérale, sans révéler celle des flottes adverses.
- La [fuite directe](tirs-simultanes.md) sous un tir isolé dispose d’un
  profil dédié. La [convention NBL-D07](../decisions/README.md) compte les VC
  propres en paix dans la défense des industries. Le [budget de
  production sous blocus](blocage-industriel.md) s'applique sur une orbite
  stable dans un profil distinct. L'aperçu ne déduit pas la pression réelle.

La [matrice de couverture](couverture-classique.md) est le point d’entrée
pour la parité 2002. Les quatre [décisions D08–D11](../decisions/README.md) sont
appliquées dans le profil `mines-conventions/1` et couvertes ensemble
dans le [pilote terminal v4](recette-pilote-integrale.md#pilote-ordinaire-v4).
Les enveloppes disputées restent hors de ces premiers profils. La
main-d’œuvre après émigration et le nommage ont leurs propres profils.
Les vérifications GitHub utilisent Python 3.12, avec Chromium ; l’écran de jeu est aussi joué sous Firefox et WebKit (NBL-D423).
La [recette Chromium](recette-navigateur-multirole.md) partage une seule
partie entre deux joueurs, l’administrateur et l’arbitre, sans utiliser de
compte réel. Elle couvre la carte au clavier et sur petit écran, le gel du
lot et l’accord avant publication, les archives propres et la reprise d’un
brouillon avec aperçu, sans reçu. Cela ne valide pas un déploiement ou un
pilote réel.

## Combat en transit et stockage joueur

- Les tirs orbitaux peuvent [vider une flotte](tirs-simultanes.md)
  en conservant son enveloppe. L’[embuscade isolée](embuscades.md) peut
  infliger des pertes sur une étape intermédiaire sans interrompre le
  reste du trajet si la flotte survit. Ces deux lots ont leurs profils.
  Ils ne lèvent pas les ambiguïtés sur les enveloppes disputées ni sur la
  destruction totale par embuscade.
- Les [brouillons](ordres-apercu-web.md) et les [conversations](diplomatie-conversations.md)
  disposent de stockages SQLite distincts. Un brouillon rouvert n’est pas
  un dépôt, et une conversation réouverte exige toujours les rencontres
  mutuelles publiées. Aucun transport d’avis n’est ajouté.
- Le [composeur de trajet](trajets-ordinaires.md) laisse avancer ou revenir
  sans sauver d’ordre. Il prend ses liaisons et son DEP dans le rapport
  publié. Les vrais effets et le reçu restent de la responsabilité
  du moteur et du dépôt officiel.
- Une [copie locale de la partie](reprise-durable.md#copie-privée-et-restauration-locale)
  permet de restaurer le checkpoint après résolution et de reprendre la
  publication sans recalcul. La copie ne couvre pas les autres bases du
  service et n'est pas une sauvegarde coordonnée de la plateforme.

- [L’annulation d’embuscade ciblée](embuscades.md) s’applique pour un
  seul tour à des forces propres, sur un monde admissible. L’annulation
  globale et l’autorité sur les flottes tierces ne sont pas tranchées.
- Le [pilote terminal v5](recette-pilote-integrale.md#pilote-ordinaire-v5)
  achève une partie fictive avec un ONR, une destruction directe et une
  embuscade isolée. Les archives restent privées et le dossier se rejoue
  sans la base. Les trésors et les règles propres aux autres classes
  ne font pas partie de cette recette.
- La [convention D12](../decisions/README.md) sur les [protections mixtes](tirs-protections.md#m11--défense-mixte-avec-pertes-partielles)
  donne un résultat déterministe aux pertes partielles. L’aperçu ne
  calcule pas les pertes. Le rapport publié montre les protections
  restantes lorsque le monde est observable.
- Le [cycle sur calendrier explicite](orchestration-tour.md#ouvrir-le-prochain-tour-sur-un-calendrier-explicite)
  ouvre au plus un tour à une échéance fournie, après accord si nécessaire,
  publication et rattrapage des avis. Il n’installe pas de planificateur
  et n’envoie pas d’avis.
- Le [nommage](phases-du-monde.md#nommage-raccordé-au-poids-16) se décide après
  capture, d’après le dernier ordre du propriétaire courant. Le rapport
  met le nom observé dans la fiche latérale et garde l’identifiant de carte.
- [D13](../decisions/README.md) raccorde la [main-d’œuvre locale](extraction-mines.md)
  à l’extraction en fin de tour. Avec un transfert de population de 5/5 à
  4/6 sans naissance ni autre tâche, les rendements deviennent 4 et 6 MP.
  Les industries actives sont comptées ensuite et le nouveau stock n’est
  utilisable que pour les ordres d’un tour ultérieur.

## Traversée, livraisons et pilote v6

- [D14](../decisions/README.md) qualifie le [saut direct par un trou noir](traversee-trou-noir.md).
  La destination peut être le départ, et aucun lien n’est ajouté à la carte.
  Même vide, la flotte atteint le monde tiré. Le joueur connaît ses pertes
  dans le rapport publié et n’a un avertissement en saisie que pour un
  trou noir déjà identifié. L’[émigration vers un trou noir](emigration-trou-noir.md)
  reste un cas distinct. Les habitants sont perdus, sans arrivée ailleurs.
- Le marchand marque les [points de ses livraisons effectives](marchand-livraisons.md)
  sur un marché adverse stable. Un profil distinct lui permet de
  [transformer des VC en VT sur la même flotte](marchand-transformation-vt.md)
  au poids 11, sans réutiliser les coques dans la même phase.
- Le [pilote v6](recette-pilote-integrale.md#pilote-ordinaire-v6) archive
  la traversée et le score marchand uniquement après publication. Le
  [lanceur local](recette-navigateur-multirole.md) a une option v6 et
  conserve v1 comme défaut pour la recette Chromium.
- [D15](enveloppes-vides.md) arbitre les enveloppes vides sans alliances.
  Plusieurs camps les laissent neutres. Un camp unique peut les prendre
  même sur un monde inhabité, sans acquérir ce monde. Une prise se fait
  en guerre et ne crée pas de rencontre. Ce profil ne modifie pas v6.
- [D16](../decisions/README.md) fixe l'arrondi du [pillage ordinaire](phases-du-monde.md#pillage-ordinaire-raccordé-au-poids-16)
  au poids 16 : 31 et 32 habitants en laissent 21. Le profil dédié règle
  les quatre tours sans extraction et conserve les compteurs à la reprise.
  Le [brouillon et la fiche latérale](formulaire-pillage.md) couvrent cet ordre.
  La classe Pirate, ses permissions et les populations spécialisées sont hors lot.
- [D17](../decisions/README.md) crédite le palier de possession même sous blocage.
  Les mines bloquées ne rapportent ni MP ni points de capacité à
  l'Empereur. Les deux bénéfices redeviennent possibles à la récupération.
- Le marchand peut aussi [transformer des VC vers une autre flotte propre](formulaire-conversion-vt-flottes.md)
  et [des VI ou VP d’un monde vers une flotte propre](formulaire-conversion-vt-mondes.md).
  Les formulaires ne proposent que les destinations propres déjà publiées.
- [D18](piratage-automatique.md) raccorde le piratage automatique après le
  poids 16 dans un profil optatif. Ratio 3 contre 1 inclusif et prise en
  guerre, sans réévaluer la capture du monde. Les alliances, les cadeaux
  et le pillage du Pirate restent à raccorder au moteur de tour.
- Le [pillage du Pirate](phases-du-monde.md#pillage-du-pirate-sur-un-monde-possédé)
  suit 80/50/40/30/20 selon le rang du monde. Le profil distinct
  réutilise le formulaire et crédite le score privé après résolution.
  Le droit de l'ancien propriétaire par `PI/NPI` reste hors tranche.

## Noms officiels, renseignement ALI et relances

- [Les formulaires diplomatiques](maquette-ordres-diplomatiques.md)
  préparent déclarations et cadeaux à partir des noms publiés. Le
  [contrôle précédant l’envoi](depot-web.md) reste distinct du reçu.
- Les [renseignements militaires ALI](recherche-technologique.md#m03e--renseignements-ali-et-contre-espionnage)
  sont projetés dans le seul rapport individuel. Le nouveau profil
  s’amorce avec [des rubriques de noms vides au tour zéro](pilote-local.md#tour-zéro-des-profils-à-noms-officiels).
- Les [relances privées H−48 et H−6](relances-ordres.md) excluent les
  dépôts acceptés, même vides, et n’installent ni planificateur ni
  transport. Une réserve dont l’issue est inconnue n’est pas rejouée.
- La [recette ALI et relances](recette-pilote-integrale.md) couvre trois
  tours, un ONR et la reprise après panne de publication. Elle ne
  qualifie pas le dernier tour de ce profil ni une partie réelle.
- Les [trésors prépositionnés](scores-tresors.md#t09c1--points-récurrents-pour-un-inventaire-prépositionné)
  comptent dans les points récurrents du détenteur sur un profil optatif
  statique. Seuls les motifs agrégés apparaissent dans son rapport. Les
  mouvements, familles, musées et bonus de fin restent hors tranche.

- Les profils terminaux des [trésors prépositionnés](scores-tresors.md#t09c5--musées-et-bonus-au-dernier-tour-du-pilote-statique)
  comptent les musées, les tomes et les collections, puis les familles dans
  `tresors-statiques/3` (D22 à D25). Le profil optatif
  [`tresors-capture-monde/1`](scores-tresors.md#t09c7--trésors-dun-monde-capturé)
  attribue en plus les trésors d’un monde habité à son nouveau propriétaire
  après capture militaire. Ni les objets, ni la limite des autres
  changements de support, ni les projections adverses ne sont élargis.

- Le profil [`tresors-cadeau-monde/1`](scores-tresors.md#t09c8--trésors-dun-monde-donné)
  conserve les trésors posés sur leur monde lors d’un don réussi au
  poids 17. Le score et les primes ne reviennent qu’au propriétaire
  final. Une flotte en orbite ne suit pas le don du monde et les
  profils antérieurs conservent leurs gardes.

- Le profil [`tresors-dechargement/1`](scores-tresors.md#t09c9--déchargement-de-trésor-au-poids-10)
  raccorde le largage au poids 10 sur le monde de l’orbite initiale,
  même adverse. Le point de reprise vérifie le support déplacé à partir
  du lot gelé et des issues du moteur. Aucun chargement, changement
  d’écran ou élargissement de l’aperçu.

- Le [profil des transferts de trésors](scores-tresors.md#t09c10--transferts-sans-restriction-de-classe)
  applique D26 au poids 12. Distinguer le détenteur après largage, le
  chargement figé avant tout retransfert et le détenteur final au score.
  La recette couvre le destinataire non Antiquaire, la non-divulgation
  et la reprise sans recalcul du tour.

- Dans [`tresors-trajet-direct/1`](scores-tresors.md#t09c11--saut-direct-dune-flotte-porteuse),
  une flotte transportant une pièce peut effectuer un saut direct au
  poids 14. L’orbite de fin du tour, et non l’ancienne orbite, gouverne
  le largage au tour suivant. L’inventaire reste privé ; aucun trajet
  avec trou noir ni changement de propriétaire de flotte n’est ajouté.

- Dans [le profil des dons de flottes porteuses](scores-tresors.md#t09c12--trésors-dune-flotte-donnée),
  les trésors embarqués ne changent pas de flotte au poids 17.
  Seul le bénéficiaire d’un don appliqué les détient au décompte et
  peut les larguer à l’ouverture suivante. Le piratage et la capture
  de flottes porteuses restent hors tranche.

- Le [profil D27](scores-tresors.md#t09c13--trésors-dune-flotte-vidée-au-combat)
  conserve les trésors sur une flotte vidée par des tirs orbitaux.
  Sauvegarder l’enveloppe et son détenteur final, ou son état neutre,
  sans recréer de coques ni suivre un saut qui n’a pas eu lieu.

- Le [profil de récupération des flottes vides](scores-tresors.md#t09c14--récupérer-les-trésors-dune-flotte-déjà-vide)
  permet au tour suivant la capture d’une enveloppe restée neutre.
  Ne pas anticiper cette capture dans l’ouverture. Le résultat
  neutre du tour précédent conserve précisément la pièce, sa flotte
  et son orbite.

- Le [placement de départ T09f](scores-tresors.md#t09f--placement-privé-au-lancement)
  construit l’inventaire une seule fois à partir d’un catalogue
  explicite. La base durable reprend les positions obtenues et
  ne recalcule pas à partir de la graine privée.

- Le [lanceur et sa recette Chromium](scores-tresors.md#t09h--recetter-le-lancement-avec-plan-dans-chromium)
  couvrent l’inscription, le gel, le placement et le premier tour
  sans accès au plan supprimé ni dépôt implicite après reprise.
- La [finale privée T09i](scores-tresors.md#t09i--recetter-la-finale-privée-du-profil-web)
  vérifie par WSGI un transfert de trésor au dernier tour, le
  décompte du détenteur final, la publication différée et le rejeu
  à partir du dossier privé. Il ne s’agit pas d’une qualification
  de toute la finale classique.
