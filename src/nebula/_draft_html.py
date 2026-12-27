"""Rendu serveur des ordres structurés, sans calcul officiel du tour."""

from collections import defaultdict
from html import escape
import re
from typing import Optional
from urllib.parse import urlencode

from ._draft_route import RouteSelection, encode_path, next_steps
from ._report_html import meva_indicator, shell
from .coloniser import (
    ALLIANCE_DECLARATIONS, BATTERY_FIRES, BATTERY_FLEET_FIRES, CATALOGUE, PROTECTION_FIRES, WORLD_FIRE_ACTIONS,
    Action, BUILD_ACTIONS, COMBAT_ACTIONS, FLEET_BUILD_TYPES, MP_ACTIONS, POSTURES, ROBOT_ACTIONS, ROBOT_TRANSFORMS,
    POPULATION_CARGO_ACTIONS, VESSEL_TRANSFERS,
    WORLD_PROBES,
    DIRECTIONAL_DECLARATIONS, Order, Profile, RouteOrder, action_supported,
    WorldNameOrder, black_hole_traversal_supported, complete_supported, pirate_plunder_supported, plunder_declarations_supported,
    treasure_web_supported,
)
from .drafts import (
    DRAFT_RESEARCH, FLEET_SCOUTING, REQUIRED_QUANTITY, TRANSFER_TO_FLEET, WORLD_DEVELOPMENT, WORLD_TO_MERCHANT_FLEET,
    DIPLOMATIC_ORDERS, GENERAL_ORDERS, OPTIONAL_QUANTITY, TREASURE_ORDERS, Draft, ForeignFleet, OrderChoice, choices, meva_places,
    treasure_entry_anchor, world_of,
)
from .espionage import CATEGORIES, LABELS
from .knowledge import (
    BlackHoleIntel, Diagnostic, IndustryPreviewEffect, Knowledge, OwnPosturedFleet, OwnTreasure, PreviewEffect,
    WeightOneExposure, preview, treasure_destinations, treasure_order_available,
    treasure_transfer_limited, validate, weight_one_exposure,
)
from .publication import PublishedTreasureReport
from .treasure_inventory import TreasureLocation


_ACTIONS = {
    Action.EMIGRATE: "Émigrer des non-convertis",
    Action.EMIGRATE_CONVERTS: "Émigrer des convertis",
    Action.EMIGRATE_POPULATIONS: "Émigrer des populations, converties ou non",
    Action.EMIGRATE_ROBOTS: "Émigrer des robots",
    Action.LOAD_TREASURE: "Charger un trésor",
    Action.UNLOAD_TREASURE: "Décharger un trésor",
    Action.NAME_WORLD: "Nommer le monde",
    Action.PLUNDER_WORLD: "Piller le monde",
    Action.GRANT_LOAD_MP: "Autoriser le chargement de matières premières",
    Action.REVOKE_LOAD_MP: "Retirer l’autorisation de charger des matières premières",
    # Lot C3 : R02 § VII.3.3 p. 42 (NBL-D120).
    Action.GRANT_LOAD_POPULATION: "Autoriser le chargement de populations",
    Action.REVOKE_LOAD_POPULATION: "Retirer l’autorisation de charger des populations",
    Action.GRANT_UNLOAD_POPULATION: "Autoriser le déchargement de populations",
    Action.REVOKE_UNLOAD_POPULATION: "Retirer l’autorisation de décharger des populations",
    # Lot « Alliances » : R02 § VII.3.1 p. 42 (NBL-D170).
    Action.DECLARE_ALLY: "Déclarer allié",
    Action.DECLARE_ENEMY: "Déclarer ennemi",
    Action.DECLARE_PLUNDERER: "Déclarer un pilleur",
    # Lot Q, bloc F (Q40) : « J:j » (lot M7) et « Z m » (M10d).
    Action.DECLARE_JIHAD: "Déclarer le Jihad",
    Action.SUPPRESS_AMBUSH: "Annuler l’embuscade sur le monde",
    Action.SUPPRESS_AMBUSHES: "Annuler toutes mes embuscades",
    Action.REVOKE_PLUNDERER: "Retirer un pilleur",
    Action.GIFT_WORLD: "Offrir le monde",
    Action.GIFT_FLEET: "Offrir la flotte",
    Action.MOVE: "Déplacer la flotte",
    Action.PROBE_VC: "Sonder un monde",
    Action.MEVA: "Mettre en valeur le monde",
    Action.PROBE_VI: "Sonder un monde avec un VI",
    Action.PROBE_VP: "Sonder un monde avec un VP",
    Action.FIRE_PROTECTIONS: "Tirer sur les protections du monde",
    Action.FIRE_POPULATIONS: "Tirer sur les populations du monde",
    Action.FIRE_INDUSTRIES: "Tirer sur les industries du monde",
    Action.CONDITIONAL_PROTECTIONS: "Tir conditionnel sur les protections du monde",
    Action.CONDITIONAL_POPULATIONS: "Tir conditionnel sur les populations du monde",
    Action.CONDITIONAL_INDUSTRIES: "Tir conditionnel sur les industries du monde",
    Action.FIRE_VI: "Tirer sur une flotte avec les VI",
    Action.FIRE_VP: "Tirer sur une flotte avec les VP",
    Action.CONDITIONAL_VI: "Tir conditionnel des VI sur une flotte",
    Action.CONDITIONAL_VP: "Tir conditionnel des VP sur une flotte",
    Action.FIRE_VP_NONCONVERTS: "Tirer sur les non-convertis du monde avec les VP",
    Action.FIRE_VP_CONVERTS: "Tirer sur les convertis du monde avec les VP",
    Action.CONDITIONAL_VP_CONVERTS: "Tir conditionnel des VP sur les convertis du monde",
    Action.SPY: "Envoyer des espions",
    Action.FIRE: "Tir direct",
    Action.CONDITIONAL_FIRE: "Tir conditionnel",
    Action.SET_PEACE: "Mettre en paix",
    Action.SET_WAR: "Mettre en guerre",
    Action.VP_TO_VI: "Convertir des VP en VI",
    Action.VI_TO_VP: "Convertir des VI en VP",
    Action.TRANSFER_VC: "Transférer des VC à une flotte",
    Action.TRANSFER_VT: "Transférer des VT à une flotte",
    Action.TRANSFER_VI_TO_FLEET: "Transférer des VI à une flotte",
    Action.TRANSFER_VP_TO_FLEET: "Transférer des VP à une flotte",
    Action.TRANSFER_VC_TO_VI: "Renforcer les industries avec des VC",
    Action.TRANSFER_VC_TO_VP: "Renforcer les populations avec des VC",
    Action.CONVERT_VC_TO_VT: "Transformer des VC en VT",
    Action.CONVERT_VC_TO_VT_ON_FLEET: "Transformer des VC en VT sur une autre flotte",
    Action.CONVERT_VI_TO_VT_ON_FLEET: "Transformer des VI du monde en VT",
    Action.CONVERT_VP_TO_VT_ON_FLEET: "Transformer des VP du monde en VT",
    Action.BUILD_VC: "Construire des VC",
    Action.BUILD_VT: "Construire des VT",
    Action.BUILD_VI: "Construire des VI",
    Action.BUILD_VP: "Construire des VP",
    Action.LOAD_MP: "Charger des matières premières",
    Action.UNLOAD_MP: "Décharger des matières premières",
    Action.LOAD_POPULATION: "Charger des populations non converties",
    Action.UNLOAD_POPULATION: "Décharger des populations non converties",
    Action.LOAD_CONVERTS: "Charger des convertis",
    Action.UNLOAD_CONVERTS: "Décharger des convertis",
    Action.LOAD_POPULATIONS: "Charger des populations (au prorata)",
    Action.UNLOAD_POPULATIONS: "Décharger des populations (au prorata)",
    Action.LOAD_ROBOTS: "Charger des robots",
    Action.UNLOAD_ROBOTS: "Décharger des robots",
    Action.UNLOAD_PC: "Décharger des produits de consommation (PC)",
    Action.RESEARCH_DEP: "Rechercher le déplacement (DEP)",
    Action.RESEARCH_CAR: "Rechercher la cargaison (CAR)",
    Action.RESEARCH_ATT: "Rechercher l’attaque (ATT)",
    Action.RESEARCH_DEF: "Rechercher la défense (DEF)",
    Action.RESEARCH_RAD: "Rechercher le radar (RAD)",
    Action.RESEARCH_ALI: "Étudier les civilisations (ALI)",
    Action.BUILD_INDUSTRY: "Construire des industries",
    Action.CONVERT_VI_TO_INDUSTRY: "Transformer des VI en industries",
    Action.RAISE_POPULATION_CAP: "Augmenter le plafond de population",
    Action.BUILD_ROBOTS: "Construire des robots",
    Action.ROBOTS_TO_VC: "Transformer des robots en VC",
    Action.ROBOTS_TO_VI: "Transformer des robots en VI",
    Action.ROBOTS_TO_VP: "Transformer des robots en VP",
    Action.ROBOTS_TO_INDUSTRY: "Transformer des robots en industries",
    Action.ROBOT_ATTACK: "Lancer une attaque de robots",
    Action.DROP_BOMB: "Larguer la bombe",
    Action.BUILD_BOMB: "Construire la bombe",
}
_DIAGNOSTICS = {
    # Lot C1 (NBL-D108 à NBL-D113) : cargaison de populations non converties.
    "ordres_populations_multiples": "Une flotte ne reçoit qu’un ordre de chargement ou de déchargement de "
                                    "populations par tour.",
    "cargaison_populations_monde_d_autrui_hors_tranche": "Cette partie ne charge et ne décharge des populations "
                                                         "que sur votre propre monde, vu dans ce rapport.",
    "cargaison_populations_et_mine_hors_tranche": "Le transport de populations depuis ou vers une mine n’est "
                                                  "pas encore pris en charge.",
    "dechargement_sur_monde_robotise_hors_tranche": "Décharger des humains sur un monde robotisé n’est pas "
                                                    "encore pris en charge.",
    "aucun_non_converti_sur_monde_robotise": "Un monde robotisé n’a pas de populations humaines à charger.",
    "aucune_population_a_decharger": "Cette flotte ne transporte aucune population.",
    "cargaison_populations_insuffisante": "La flotte transporte moins de populations que la quantité demandée.",
    # Lot C5 (NBL-D131).
    "convertis_reserves_au_missionnaire": "Seul un Missionnaire peut charger ses convertis.",
    "aucun_converti_a_decharger": "Cette flotte ne transporte aucun converti.",
    "cargaison_convertis_insuffisante": "La flotte transporte moins de convertis que la quantité demandée.",
    # Lot R8 (NBL-D137, NBL-D138, NBL-D140).
    "aucun_robot_sur_monde_humain": "Ce monde est peuplé d’humains : il n’a pas de robots à charger.",
    "aucun_robot_a_decharger": "Cette flotte ne transporte aucun robot.",
    "cargaison_robots_insuffisante": "La flotte transporte moins de robots que la quantité demandée.",
    "dechargement_robots_monde_non_observe_hors_tranche": "Le monde doit être vu à ce tour, avec sa population, "
                                                          "pour y décharger des robots.",
    "monde_vide_apres_dechargement_de_robots_hors_tranche": "Ces robots pourraient tuer toute la population de "
                                                            "votre monde en disparaissant tous (4 populations par "
                                                            "robot) : il redeviendrait neutre. Changez la quantité.",
    "robots_traites_comme_une_attaque": "Les robots déchargés sont traités comme une attaque de robots : un robot "
                                        "tue 4 populations et chaque groupe de 4 populations, même incomplet, tue un robot ; contre des robots, le "
                                        "plus nombreux l’emporte ; s’il reste des robots, le monde est à vous avec "
                                        "ses protections.",
    "possession_au_poids_5_requise": "Le monde doit vous appartenir à la phase 5.",
    # Lot R8 (NBL-D144).
    "monde_d_autrui_pris_ou_vide_au_poids_5": "Sur le monde d’un autre joueur, vos robots déchargés peuvent le "
                                              "prendre, le vider (il devient neutre) ou périr : son propriétaire "
                                              "après la phase 5 n’est pas connu au dépôt.",
    "possession_apres_dechargement_de_robots_a_verifier": "Vos robots déchargés au même tour peuvent changer le "
                                                          "propriétaire de ce monde à la phase 5 : l’ordre suit "
                                                          "le propriétaire du moment.",
    "ordre_sur_monde_dispute_par_dechargement_de_robots_hors_tranche": "Vos robots déchargés sur ce monde peuvent "
                                                                       "le prendre ou le vider à la phase 5 : tirer "
                                                                       "sur ses protections ou y transférer des VC "
                                                                       "vers les VP ou les VI n’est pas disponible "
                                                                       "au même tour.",
    "cargaison_de_populations_hors_tranche": "Une flotte chargée de populations ne peut sonder ou céder des "
                                             "vaisseaux que si les vaisseaux restants gardent toute sa cargaison. "
                                             "Dans les anciens formats de partie, elle ne peut pas non plus lancer "
                                             "des robots ni construire la bombe, et une flotte porteuse de la bombe "
                                             "ne charge pas de populations.",
    "place_de_cargaison_a_verifier": "Les vaisseaux restants doivent garder toute la cargaison (MP et "
                                     "populations) ; le dépôt le vérifie avec votre niveau de cargaison.",
    "chargements_populations_concurrents_hors_tranche": "Une seule de vos flottes peut charger des populations "
                                                        "sur un même monde à ce tour.",
    # Lot C4 (NBL-D125 à NBL-D128) : déchargement sur un monde neutre sans population.
    "dechargement_sur_monde_neutre_peuple": "Un monde neutre encore peuplé ne reçoit pas de populations "
                                            "déchargées : seul un monde sans population est pris ainsi.",
    "prise_par_dechargement_a_verifier": "Le monde est pris s’il est encore sans population à la phase 5 et si "
                                         "vous y amenez le plus de populations ce tour.",
    "prise_avant_chargement_a_verifier": "Ce monde neutre doit être devenu le vôtre à la phase 5 pour que la "
                                         "flotte y charge à la phase 13.",
    "possession_au_poids_13_requise": "Le monde doit vous appartenir à la phase 13.",
    "possession_au_poids_5_a_verifier": "Ce monde à plafond nul peut se vider à l’ouverture ; il doit encore "
                                        "vous appartenir à la phase 5.",
    "possession_au_poids_13_a_verifier": "Ce monde à plafond nul peut se vider à l’ouverture ; il doit encore "
                                         "vous appartenir à la phase 13.",
    "capture_en_orbite_hors_tranche": "Cet ordre pourrait faire changer de camp un monde industriel, ou "
                                      "créer à la capture une situation que cette partie ne sait pas encore "
                                      "résoudre ; il est refusé.",
    "budget_sous_blocage_hors_tranche": "Le budget de ce monde exposé au blocage industriel pourrait ne pas "
                                        "suffire ; réduisez les dépenses.",
    "tresor_a_decharger_indisponible": "Ce trésor ne peut pas être déchargé d’après votre rapport.",
    "ordre_tresor_indisponible": "Cet ordre n’est pas disponible d’après votre rapport.",
    "flotte_destinataire_indisponible": "Cette flotte n’est pas disponible d’après votre rapport.",
    "chargements_tresor_multiples": "Ne préparez qu’un chargement par trésor.",
    "dechargements_tresor_multiples": "Ne préparez qu’un déchargement par trésor.",
    "declarations_contradictoires": "Deux déclarations s’opposent pour ce même droit et ce même joueur.",
    "cadeaux_monde_multiples": "Un seul cadeau est possible pour ce monde.",
    "destinataire_non_autorise": "Ce destinataire ne figure pas dans les noms connus du dernier rapport.",
    "monde_a_offrir_indisponible": "Ce monde n’est pas disponible pour un cadeau.",
    "ordre_de_cadeau_invalide": "Cette flotte n’est pas disponible pour un cadeau.",
    "profil_hors_tranche": "Profil hors de la tranche disponible.",
    # Lot Q, bloc F (Q40) : diagnostics des ordres désormais proposés.
    "cible_de_jihad_non_autorisee": "Seul un joueur déjà rencontré peut être visé par le Jihad.",
    "declarations_de_jihad_multiples": "Ne préparez qu’une déclaration de Jihad par tour.",
    "annulation_embuscade_monde_non_possede": "Votre rapport ne décrit pas ce monde, ou il n’est pas à vous.",
    "possession_a_verifier_au_poids_13": "Le monde doit être devenu le vôtre à la phase 13 pour ce chargement.",
    "autorisation_dechargement_populations_a_verifier": "L’autorisation de décharger des populations sur ce monde "
                                                        "sera vérifiée à la résolution.",
    "espionnage_monde_non_possede": "Le rapport doit confirmer que ce monde vous appartient.",
    "tir_des_protections_monde_non_possede": "Le rapport doit confirmer que ce monde vous appartient.",
    "tir_des_vp_sur_monde_robotise": "Un monde robotisé n’a ni convertis ni non-convertis.",
    "recherche_monde_non_possede": "Le rapport doit confirmer que ce monde vous appartient.",
    "monde_a_nommer_indisponible": "Ce monde ne peut pas être nommé d’après le rapport.",
    "vi_a_verifier_apres_conversion": "Les VI restants dépendent du coût des industries de votre classe.",
    "ordres_exclusifs": "Ordres exclusifs pour une même flotte.",
    "source_ou_liaison_non_autorisee": "Monde de départ ou liaison indisponible.",
    "flotte_ou_liaison_non_autorisee": "Flotte sans vaisseau au départ, ou liaison indisponible d’après le rapport.",
    "trajet_non_autorise": "Flotte sans vaisseau au départ, ou itinéraire indisponible d’après le rapport.",
    "flotte_non_vide_apres_transferts": "Les transferts doivent laisser des vaisseaux dans la flotte au départ.",
    "tir_flottes_ou_orbite_non_autorise": "Tir indisponible d’après le rapport.",
    "flotte_vide_pour_tir": "Cette flotte n’a pas de vaisseau disponible pour tirer.",
    "sondage_flotte_ou_liaison_non_autorisee": "Monde ou flotte indisponible pour sonder d’après le rapport.",
    "vc_de_sondage_insuffisants": "Un VC est nécessaire par sondage.",
    "sondage_monde_ou_liaison_non_autorise": "Monde de départ ou liaison indisponible pour sonder d’après le rapport.",
    "vi_de_sondage_insuffisants": "Pas assez de VI d’ouverture pour ces sondages.",
    "vp_de_sondage_insuffisants": "Pas assez de VP d’ouverture pour ces sondages.",
    "cargaison_sondage_hors_tranche": "Ce profil ne gère pas le surplus de cargaison après sondage.",
    "cargaison_apres_sondage_a_verifier": "La place restante sera vérifiée après la perte du VC.",
    "tir_protections_ou_orbite_non_autorise": "Tir sur protections indisponible d’après le rapport.",
    "tir_monde_ou_orbite_non_autorise": "Tir sur ce monde indisponible d’après le rapport : il doit être en vue et appartenir à un autre joueur.",
    "tir_monde_mine_hors_tranche": "Ce profil ne gère pas le tir sur un monde minier.",
    "tir_monde_et_protections_hors_tranche": "Ne combinez pas un tir sur les protections et un tir sur les populations ou industries d’un même monde.",
    "tir_populations_et_emigration_convertis_hors_tranche": "Ne combinez pas un tir sur les populations d’un monde et une émigration de convertis vers ce monde.",
    "protections_mixtes_destruction_totale_a_verifier": "Un tir contre des protections mixtes n’est pris en charge que si elles disparaissent toutes.",
    "tirs_concentres_protections_hors_tranche": "Ne préparez qu’un tir sur les protections d’un même monde.",
    "cible_vide_au_rapport": "Cette flotte n’a aucun vaisseau au rapport : si elle n’en reçoit pas avant les tirs, "
                             "le tir ne lui fera rien, mais un tir direct comptera comme une agression et pourra "
                             "déclencher les tirs conditionnels de son propriétaire.",
    "postures_incompatibles": "Choisissez une seule posture pour cette flotte.",
    "posture_flotte_non_possedee": "Cette flotte ne vous appartient pas d’après le rapport.",
    "budget_connu_insuffisant": "Ressources connues insuffisantes pour les ordres de production de ce monde.",
    "emigration_videant_le_monde_hors_tranche": "Cette émigration viderait le monde : gardez au moins une population.",
    "activite_miniere_non_publiee": "Le nombre d’industries actives de cette mine n’est pas publié. Le budget reste à vérifier.",
    "vi_connus_insuffisants": "Pas assez de VI connus sur ce monde pour cet ordre.",
    "vp_connus_insuffisants": "Pas assez de VP connus sur ce monde pour cet ordre.",
    "vc_de_transfert_insuffisants": "Pas assez de VC disponibles avant les transferts.",
    "vt_de_transfert_insuffisants": "Pas assez de VT disponibles avant les transferts.",
    "vi_de_transfert_insuffisants": "Pas assez de VI disponibles avant les transferts.",
    "vp_de_transfert_insuffisants": "Pas assez de VP disponibles avant les transferts.",
    "cargaison_transfert_hors_tranche": "Les retraits ne laisseraient pas assez de place pour la cargaison.",
    "transfert_flottes_ou_orbite_non_autorise": "Flotte source ou destinataire indisponible dans cette orbite.",
    "transfert_vaisseaux_ou_orbite_non_autorise": "Source, destinataire ou orbite non établis dans le rapport.",
    "cargaison_conversion_vt_a_verifier": "La capacité de cargaison sera vérifiée après la transformation.",
    "transformation_vt_non_autorisee": "Transformation indisponible selon votre classe, le monde et vos flottes publiées.",
    "possession_et_vaisseaux_a_verifier": "La possession du monde et ses vaisseaux seront vérifiés à la phase 11.",
    "possession_et_vp_a_verifier": "Possession et protections à vérifier à la phase 11.",
    "possession_non_etablie": "Le brouillon et les renseignements publiés n’établissent pas la possession de ce monde.",
    "construction_source_ou_flotte_non_autorisee": "Monde de construction ou flotte indisponible.",
    "ordres_mp_multiples_hors_tranche": "Ne préparez qu’un chargement et qu’un déchargement par flotte.",
    "flotte_logistique_non_autorisee": "Cette flotte n’est pas disponible pour cet ordre.",
    "cargaison_connue_mp_insuffisante": "La cargaison connue ne contient pas assez de matières premières.",
    "cargaison_pc_insuffisante": "Après un éventuel sondage et le déchargement de MP de la phase 8, la cargaison "
                                 "connue ne contient pas assez de matières premières pour ces PC.",
    "autorisation_chargement_mp_a_verifier": "L’autorisation de charger sur ce monde sera vérifiée à la résolution.",
    "possession_monde_de_charge_non_etablie": "Le rapport et le brouillon n’établissent pas la possession du monde.",
    "credit_de_recherche_non_publie": "Le crédit déjà acquis ne figure pas dans le rapport. La progression reste à vérifier.",
    "up_au_dela_du_plafond": "L’investissement dépasse les unités nécessaires pour atteindre le plafond.",
    "industrie_monde_non_possede": "Le rapport doit confirmer que ce monde vous appartient.",
    "agrandissement_monde_non_possede": "Le rapport doit confirmer que ce monde vous appartient.",
    "cout_classe_non_publie": "Votre classe ne figure pas dans le rapport. Le coût reste à vérifier.",
    "vi_de_conversion_insuffisants": "Pas assez de VI pour ces conversions avant la phase 7.",
    "budget_apres_surpopulation_a_verifier": "Les pertes possibles à l’ouverture peuvent réduire le budget de production.",
    "place_a_verifier_au_poids_5": "Le nombre de places à l’arrivée ne peut être confirmé avant la phase 5.",
    "enveloppe_prise_sur_monde_protege": "Vidée sur ce monde protégé, la flotte passera à son propriétaire (ou au neutre) à la fin du tour.",
    "surpopulation_a_l_arrivee": "Les arrivées dépasseraient la place du monde à la phase 5 : son plafond, augmenté "
                                 "de dix habitants là où la surpopulation est admise.",
    "interaction_en_trajet_hors_tranche": "Ce trajet traverse un monde protégé d’un autre camp, ou, sans embuscade, "
                                          "un monde où se trouve une flotte d’un autre camp : la résolution ne le "
                                          "prend pas en charge.",
    "quantite_chargement_mp_hors_tranche": "La quantité dépasse la place libre de la flotte ou le stock du monde "
                                           "connus à la phase 13.",
    "surpopulation_et_mine_hors_tranche": "Ce profil ne prend pas en charge la surpopulation sur un monde minier.",
    "monde_a_piller_indisponible": "Ce monde ne peut pas être choisi d’après le rapport.",
    "pillages_multiples_meme_monde": "Ne préparez qu’un ordre de pillage par monde.",
    "pillage_monde_en_recuperation": "Le dernier rapport indique que ce monde ne sera pas rétabli à la phase 16.",
    "pillage_du_pirate_hors_tranche": "Le pillage de monde par le Pirate n’est pas activé dans ce profil.",
    "meva_flotte_ou_monde_non_autorise": "Flotte ou monde indisponible pour une mise en valeur d’après le rapport.",
    "meva_capacite_miniere_hors_tranche": "La mise en valeur de la capacité minière n’est pas encore disponible.",
    "meva_reservee_a_l_explorateur": "Seul l’Explorateur peut mettre un monde en valeur.",
    "tir_du_missionnaire_hors_tranche": "Le Missionnaire ne peut pas donner d’ordre de tir dans cette partie.",
    "robots_monde_non_possede": "Ce monde ne vous appartient pas d’après le rapport.",
    "robots_reserves_au_robotron": "Seul le Robotron peut construire ou transformer des robots.",
    "robots_monde_humain": "Cet ordre demande un monde peuplé de robots, pas d’humains : "
                           "robots et humains ne coexistent pas.",
    "robots_attaquent_le_monde": "Ce monde est peuplé d’humains : les robots construits l’attaquent à la phase 5. Un robot "
                                 "tue 4 habitants, 4 habitants détruisent un robot.",
    "robots_quantite_non_multiple": "Indiquez un nombre de robots pair (VC, VI, VP) ou multiple de 12 (industries).",
    "robots_insuffisants": "Pas assez de robots sur ce monde pour ces transformations.",
    "monde_vide_apres_transformation_hors_tranche": "Ces transformations videraient le monde : gardez au moins "
                                                    "un robot.",
    "bombe_ordre_invalide": "La bombe se construit ou se largue sans cible ni quantité.",
    "bombe_flotte_invalide": "Cette flotte n’est pas disponible d’après le rapport.",
    "constructions_de_bombe_multiples": "Une flotte ne construit qu’une bombe par tour.",
    "bombe_deja_transportee": "Cette flotte transporte déjà une bombe : larguez-la avant d’en construire une autre.",
    "bombe_absente": "Cette flotte ne transporte pas de bombe d’après le rapport. Une bombe construite ce tour se "
                     "largue au tour suivant.",
    "bombe_flotte_ou_orbite_non_autorisee": "Le monde d’orbite doit être vu à ce tour pour y larguer la bombe.",
    "bombe_mine_hors_tranche": "Larguer la bombe sur une mine n’est pas encore disponible.",
    "bombe_et_attaque_robots_hors_tranche": "Une bombe et une attaque de robots sur le même monde au même tour ne "
                                            "sont pas encore disponibles.",
    "bombes_concurrentes_hors_tranche": "Plusieurs joueurs larguent une bombe sur ce monde : ce cas n’est pas "
                                        "encore disponible.",
    "vc_de_bombe_insuffisants": "Pas assez de VC sur la flotte à la phase 15 : la bombe en coûte 25.",
    "bombe_flotte_videe_hors_tranche": "La flotte doit garder au moins un vaisseau après la construction de la bombe.",
    "bombe_cargaison_hors_tranche": "Une flotte qui porte ou charge des MP ne peut pas encore construire de bombe.",
    "attaque_robots_ordre_invalide": "Indiquez un nombre de robots, sans cible : ils sont lancés sur le monde d’orbite.",
    "attaque_robots_flotte_ou_orbite_non_autorisee": "Flotte ou monde d’orbite indisponible d’après le rapport.",
    "attaque_robots_mine_hors_tranche": "Une attaque de robots sur une mine n’est pas encore disponible.",
    "attaque_robots_reservee_au_robotron": "Seul le Robotron peut lancer une attaque de robots.",
    "vc_d_attaque_insuffisants": "Pas assez de VC sur la flotte à la phase 14 : deux robots par VC.",
    "attaque_robots_flotte_videe_hors_tranche": "La flotte doit garder au moins un vaisseau après l’attaque.",
    "attaque_robots_cargaison_hors_tranche": "Une flotte qui porte ou charge des MP ne peut pas encore lancer de "
                                             "robots.",
    "attaques_robots_concurrentes_hors_tranche": "Plusieurs joueurs lancent des robots sur ce monde : ce cas "
                                                 "n’est pas encore disponible.",
    "emigration_de_robots_hors_tranche": "La population de ce monde est faite de robots : leur émigration "
                                         "n’est pas encore disponible.",
    "emigration_non_convertis_monde_robotise": "La population de ce monde est faite de robots : émigrez-les "
                                               "avec « Émigrer des robots ».",
    "emigration_robots_monde_humain": "Ce monde est peuplé d’humains : il n’a pas de robots à émigrer.",
    "emigration_robots_monde_non_observe_hors_tranche": "Le monde d’arrivée doit être vu à ce tour, avec sa "
                                                        "population, pour y émigrer des robots.",
    "emigration_robots_mine_hors_tranche": "L’émigration de robots depuis ou vers une mine n’est pas encore "
                                           "disponible.",
    "emigration_robots_monde_humain_hors_tranche": "Des robots émigrés sur l’un de vos mondes peuplés d’humains "
                                                   "les combattraient : ce cas n’est pas encore disponible.",
    "emigration_robots_monde_d_autrui_hors_tranche": "L’émigration de robots vers le monde d’un autre joueur "
                                                     "n’est pas encore disponible : utilisez une attaque de "
                                                     "robots.",
    "emigration_robots_et_populations_hors_tranche": "Des robots et des populations émigrés vers le même monde "
                                                     "s’entre-tueraient : ce cas n’est pas encore disponible.",
    "monde_vide_apres_emigration_de_robots_hors_tranche": "Ces départs videraient le monde : gardez au moins "
                                                          "un robot.",
    "emigration_trou_noir_hors_tranche": "L’émigration vers un trou noir n’est pas disponible dans cette partie.",
    "emigration_vers_monde_robotise_hors_tranche": "Ce monde est robotisé : des populations qui y arriveraient "
                                                   "combattraient ses robots, ce qui n’est pas encore disponible.",
    "emigration_de_convertis_hors_tranche": "Cette émigration dépasse les non-convertis du monde d’après le "
                                            "rapport : l’émigration de convertis n’est pas encore disponible.",
    "emigration_non_convertis_insuffisants": "Cette émigration dépasse les non-convertis que le monde garde "
                                             "au pire après la surpopulation d’après le rapport.",
    "emigration_convertis_insuffisants": "Cette émigration dépasse les convertis que le monde garde au pire "
                                         "après la surpopulation d’après le rapport.",
    "protection_de_monde_neutre_hors_tranche": "Ce monde resterait neutre ou passerait à une Foi : vos VC ne "
                                               "peuvent pas y renforcer les protections.",
    "vc_meva_au_dela_des_vc_connus": "La flotte engage plus de VC qu’elle n’en a d’après le rapport et les "
                                     "constructions prévues. Un transfert peut encore compléter.",
    # Lot S1-c (NBL-D287 à NBL-D294) : garde de la partie complète.
    "cargaison_et_meva_hors_tranche": "Après ces MEVA, la cargaison de la flotte ne tiendrait plus dans ses "
                                      "vaisseaux.",
    "propriete_du_marche_hors_tranche": "Ce marché est neutre ou peut changer de propriétaire ce tour : la livraison "
                                        "n’est pas encore prise en charge.",
    "cargaison_excedentaire_perdue": "Les vaisseaux restants n’auront pas la place de toute la cargaison : l’excédent "
                                     "sera perdu, réparti entre les MP, les populations et les robots à bord.",
    "mine_robotisee_main_d_oeuvre_hors_tranche": "Une avance minière sur ce monde robotisé demande assez de robots "
                                                 "pour ses industries et une extraction de 10 MP.",
}
_CONDITIONS = {
    # Lot Q, bloc F (Q40) : conditions des ordres désormais proposés (« Z m », « J:j », « E x C », « E x P »).
    "possession_au_poids_1": "Le monde doit vous appartenir à la phase 1.",
    "annulation_embuscade_a_verifier": "Valable pour ce tour : les vaisseaux et protections du monde laissent passer "
                                       "les flottes qui le traversent, sauf embuscade d’un tiers.",
    "jihad_actif_au_poids_1": "Le Jihad est actif dès la phase 1.",
    "remplace_le_jihad_precedent": "Il remplace le Jihad précédent ; le délai entre deux changements est vérifié "
                                   "au dépôt.",
    "capture_par_la_foi_des_convertis": "Les convertis émigrés restent à leur Foi, qui capture à leur place.",
    "repartition_au_prorata_au_poids_5": "Non-convertis et convertis partent au prorata de la population de la "
                                         "phase 5.",
    # Lot Q, bloc F (Q41, NBL-D263) : budget du poids 1 sous blocage possible ou après les pertes d’ouverture.
    "refus_possible_au_poids_1": "Refus possible à la phase 1 : sous un blocage possible (flotte d’un autre camp "
                                 "en orbite, posture inconnue) ou après les pertes de la surpopulation d’ouverture, "
                                 "le budget de ce monde peut ne plus couvrir cet ordre. Les dépenses s’exécutent "
                                 "par phase, puis dans l’ordre de saisie ; un ordre qui ne tient plus est refusé en "
                                 "entier, sans dépense.",
    # Lot C1 (NBL-D109, NBL-D110).
    "possession_au_poids_5": "Le monde doit vous appartenir à la phase 5.",
    "comptes_comme_emigres_au_poids_5": "Les populations déchargées comptent comme des émigrés : au plus 10 "
                                        "au-delà de la limite du monde.",
    "place_apres_les_mp_au_poids_13": "Les matières premières sont chargées d’abord ; les populations prennent "
                                      "la place restante.",
    "un_habitant_reste_sur_le_monde": "Le monde garde au moins un habitant.",
    # Lot C3 (NBL-D121, NBL-D122).
    "possession_ou_autorisation_au_poids_5": "À la phase 5, vous devez posséder le monde, avoir l’autorisation de "
                                             "son propriétaire, ou le monde doit être sans population.",
    "chargements_un_par_un": "Quand plusieurs flottes chargent sur le même monde, chacune se sert à son tour, dans l’ordre "
                             "de saisie, jusqu’à épuisement.",
    "partage_au_prorata_des_demandes": "Plusieurs flottes qui chargent sur le même monde se partagent sa "
                                       "population au prorata de leurs demandes.",
    # Lot R8 (NBL-D137, NBL-D138).
    "robots_apres_les_mp_et_les_non_convertis_au_poids_13": "Les matières premières puis les non-convertis sont "
                                                            "chargés d’abord ; les robots prennent la place "
                                                            "restante.",
    "un_robot_reste_sur_le_monde": "Le monde garde au moins un robot.",
    "chargement_peut_vider_le_monde": "Si tout est chargé, le monde se vide et devient neutre.",
    "comptes_comme_robots_emigres_au_poids_5": "Les robots déchargés comptent comme des robots émigrés, sans "
                                               "limite de population.",
    # Lot C5 (NBL-D131, NBL-D132).
    "convertis_arrives_a_leur_foi": "Les convertis déchargés restent à votre Foi et rejoignent les convertis du "
                                    "monde ; une autre Foi présente entre en conflit à l’étape de conversion.",
    "repartition_au_prorata_de_la_cargaison": "Non-convertis et convertis sont déchargés au prorata de la "
                                              "cargaison, la demi-unité aux non-convertis.",
    "convertis_de_sa_foi_au_poids_13": "Seuls vos convertis présents au poids 13 sont chargés, jamais ceux "
                                       "d’une autre Foi.",
    "monde_converti_offert_repris_par_sa_foi": "Ce monde est entièrement converti à votre Foi : il vous reviendra à la "
                                               "capture du tour suivant, sauf si son nouveau propriétaire le "
                                               "déconvertit en partie.",
    "monde_entierement_converti_a_verifier": "Les convertis d’une autre Foi restent sur le monde : après la "
                                             "conversion, il peut être entièrement converti et passer à cette Foi "
                                             "à l’étape de capture.",
    "repartition_au_prorata_au_poids_13": "Non-convertis et convertis de votre Foi sont chargés au prorata de "
                                          "leur nombre au poids 13, la demi-unité aux non-convertis.",
    "detention_et_orbite_au_poids_10_a_verifier": "Le déchargement est vérifié au poids 10, avant les déplacements.",
    "detention_et_orbite_au_poids_12_a_verifier": "Le détenteur et l’orbite sont vérifiés au poids 12.",
    "nom_publie_requis": "Le destinataire doit figurer dans les noms connus du dernier rapport.",
    "alliance_active_au_poids_1": "La déclaration agit dès la phase 1 et dure jusqu’à la déclaration contraire.",
    "possession_au_poids_17": "La flotte doit vous appartenir au moment du don.",
    "possession_monde_au_poids_17": "Le monde doit vous appartenir au moment du don.",
    "possession_au_poids_16": "L’ordre ne s’applique que si ce monde vous appartient à la phase 16.",
    "possession_ou_autorisation_au_poids_16": "Il faut posséder le monde à la phase 16 ou, pour un Pirate évincé, "
                                           "l’avoir possédé à l’ouverture et être autorisé par le nouveau propriétaire.",
    "recuperation_apres_pillage_a_verifier": "Le monde doit aussi avoir récupéré d’un pillage précédent à la phase 16.",
    "preconditions_au_poids_5": "Préconditions de l’émigration à vérifier à la phase 5.",
    "aucune_capture_garantie": "Aucune capture garantie.",
    "posture_au_poids_1": "La posture sera appliquée à la phase 1.",
    "possession_au_poids_11": "Confirmer la conversion uniquement si le monde vous appartient à la phase 11.",
    "stock_vp_au_poids_11": "Le nombre de protections nécessaire doit être disponible à cette phase.",
    "possession_orbite_et_stock_au_poids_11": "La possession, l’orbite et le stock sont vérifiés à la phase 11.",
    "orbite_et_stock_vc_avant_poids_11": "L’orbite et le stock de VC sont vérifiés avant les apports de la phase 11.",
    "orbite_et_stock_vt_avant_poids_11": "L’orbite et le stock de VT sont vérifiés avant les apports de la phase 11.",
    "aucun_retransfert": "Les vaisseaux reçus ou transformés ne peuvent pas être retransférés durant cette phase.",
    "flotte_en_mesure_de_se_deplacer_au_poids_14": "Flotte en mesure de se déplacer à la phase 14.",
    "aucune_sortie_ni_perte_anticipee": "Aucune sortie ni perte n’est annoncée par l’aperçu.",
    "trajet_sans_interaction_hors_tranche": (
        "Le passage dépend de la résolution. Aucune embuscade ni observation n’est prédite."
    ),
    "dep_a_verifier_apres_recherche": "Le DEP sera vérifié en résolution.",
    "flottes_en_orbite_au_poids_14": "Les deux flottes doivent être en orbite du même monde à la phase 14.",
    "aucun_degats_anticipe": "Les pertes éventuelles ne sont pas calculées dans l’aperçu.",
    "vc_disponible_au_poids_2": "Un VC est consommé à la phase 2.",
    "rapport_prive_en_fin_de_tour": "Le résultat du sondage ne figure que dans votre rapport publié.",
    "flotte_en_orbite_et_protections_au_poids_14": "Orbite et protections à vérifier à la phase 14.",
    "flotte_en_orbite_et_monde_d_autrui_au_poids_14": "Orbite et propriétaire du monde à vérifier à la phase 14.",
    "vp_detruits_avant_les_populations": "Les VP du monde sont détruits avant les populations.",
    "monde_vide_devient_neutre": "Un monde vidé de ses populations devient neutre.",
    "points_des_populations_detruites": "Les points dépendent du nombre de populations détruites.",
    "vi_detruits_avant_les_industries": "Les VI du monde sont détruits avant les industries.",
    "points_des_industries_detruites": "Les points dépendent du nombre d’industries détruites.",
    "possession_et_protections_au_poids_14": "Le monde et ses vaisseaux de protection doivent être à vous à la phase 14.",
    "protections_sans_embuscade": "Les vaisseaux de protection qui tirent ne font pas d’embuscade ce tour.",
    "martyrs_de_la_foi_visee": "Les convertis tués rapportent des points à leur Foi, sauf si elle mène un Jihad contre vous.",
    "annulation_embuscades_a_verifier": "Valable pour ce tour : aucun de vos vaisseaux ne fait d’embuscade.",
    "releve_en_fin_de_tour": "Le relevé décrit la fin du tour et n’est donné qu’une fois.",
    "agression_directe_requise": "Le tir dépend d’une agression directe. Son déclenchement n’est pas prédit.",
    "possession_et_orbite_au_poids_3": "Vérifier la possession du monde et l’orbite de la flotte à la phase 3.",
    "possession_au_poids_3": "Vérifier la possession du monde à la phase 3.",
    "budget_up_au_poids_3": "Les unités de production doivent être disponibles pour la construction.",
    "cargaison_disponible_au_poids_8": "La cargaison doit être disponible à la phase 8.",
    "cargaison_disponible_au_poids_9": "Les PC sont pris sur la cargaison restante à la phase 9, après les MP "
                                       "déchargées à la phase 8.",
    "deconversion_aleatoire": "Chaque PC a une chance sur deux de déconvertir un converti ; les PC sont "
                              "consommés dans tous les cas.",
    "orbite_avant_deplacement": "Le déchargement se fait sur le monde d’orbite avant le déplacement.",
    "possession_au_poids_13": "Le monde doit vous appartenir à la phase 13.",
    "possession_ou_autorisation_au_poids_13": "À la phase 13, vous devez posséder le monde ou avoir l’autorisation de son propriétaire.",
    "stock_et_place_au_poids_13": "Le stock du monde et la place libre dans la flotte seront vérifiés à la phase 13.",
    "credit_dep_et_plafond_a_verifier": "Le crédit déjà acquis et le plafond DEP seront vérifiés en résolution.",
    "credit_car_a_verifier": "Le crédit CAR déjà acquis sera pris en compte en résolution.",
    "credit_att_et_plafond_a_verifier": "Le crédit ATT et le plafond seront vérifiés en résolution.",
    "credit_def_et_plafond_a_verifier": "Le crédit DEF et le plafond seront vérifiés en résolution.",
    "credit_rad_et_plafond_a_verifier": "Le crédit RAD et le plafond seront vérifiés en résolution.",
    "credit_ali_en_resolution": "Le crédit ALI est pris en compte en résolution. Aucun renseignement militaire n’est annoncé.",
    "credit_ali_et_portee_a_verifier": (
        "Le crédit ALI sera vérifié en résolution. Une progression au-delà du niveau 1 sort de cette tranche."
    ),
    "possession_initiale": "Le monde doit vous appartenir avant l’application des ordres.",
    "budget_up_du_tour": "Les unités de production sont partagées entre les ordres de ce monde.",
    "construction_au_poids_6": "La construction d’industries est évaluée à la phase 6.",
    "robots_comptes_au_poids_5": "Les robots construits rejoignent le monde à la phase 5 et ne travaillent "
                                 "qu’au tour suivant.",
    "bombe_larguee_meme_flotte_vide": "La bombe est larguée même si la flotte est vidée par des tirs à la phase 14.",
    "monde_rase_et_neutre_au_poids_14": "Le monde d’orbite perd toute population, robots compris, ses industries, "
                                        "VI, VP et MP ; son plafond tombe à 0 et il devient neutre.",
    "points_ou_penalite_de_bombe": "Le Robotron gagne 200 points par bombe et 2 par population, industrie ou "
                                   "protection détruites ; toute autre classe perd 100 points par bombe et 1 "
                                   "par population humaine détruite.",
    "vc_au_poids_15": "La flotte doit avoir 25 VC à la phase 15, après les combats ; sinon rien n’est construit.",
    "flotte_garde_un_vaisseau": "La flotte doit garder au moins un vaisseau après la construction.",
    "vc_et_orbite_au_poids_14": "La flotte doit avoir assez de VC à la phase 14 et rester en orbite du monde.",
    "vc_perdus_d_abord_sous_le_feu": "Si la flotte essuie des tirs, les VC destinés aux robots sont détruits "
                                     "en premier : moins de robots peuvent être lancés.",
    "agression_declenchant_les_tirs_conditionnels": "L’attaque est une agression contre le propriétaire du "
                                                    "monde : elle déclenche ses tirs conditionnels.",
    "largage_declenchant_les_tirs_conditionnels": "Le largage est une agression contre le propriétaire du monde : il "
                                                  "déclenche ses tirs conditionnels.",
    "robots_traites_comme_une_attaque": "Les robots émigrés sont traités comme une attaque de robots : sur un "
                                        "monde neutre, un robot tue 4 populations et chaque groupe de 4 "
                                        "populations, même incomplet, tue un robot ; s’il reste des robots, vous prenez le monde avec ses "
                                        "protections. Sur votre monde robotisé, ils s’ajoutent.",
    "population_au_poids_5_a_verifier": "La population du monde d’arrivée est celle de la phase 5 ; les robots "
                                        "émigrés ne travaillent qu’au tour suivant.",
    "monde_d_autrui_pris_ou_vide_au_poids_5": "Sur le monde d’un autre joueur, vos robots déchargés peuvent le "
                                              "prendre, le vider (il devient neutre) ou périr : son propriétaire "
                                              "après la phase 5 n’est pas connu au dépôt.",
    "possession_apres_dechargement_de_robots_a_verifier": "Vos robots déchargés au même tour peuvent changer le "
                                                          "propriétaire de ce monde à la phase 5 : l’ordre suit "
                                                          "le propriétaire du moment.",
    "population_au_poids_14_a_verifier": "Un robot tue 4 populations et chaque groupe de 4 populations, "
                                         "même incomplet, tue un robot ; s’il reste "
                                         "des robots, vous prenez le monde. S’il ne reste rien, le monde devient "
                                         "neutre.",
    "robots_de_l_ouverture": "Seuls les robots présents à l’ouverture peuvent être transformés à la phase 3.",
    "robots_au_poids_6": "Les robots présents à la phase 6, construits compris, peuvent être transformés.",
    "vi_disponibles_avant_poids_7": "Seuls les VI disponibles avant la phase 7 peuvent être transformés.",
    "budget_up_apres_surpopulation": "Les unités de production sont vérifiées après les éventuelles pertes à l’ouverture.",
    "augmentation_au_poids_4": "L’augmentation est évaluée à la phase 4, avant l’émigration.",
    "places_au_poids_5_a_verifier": "La place à l’arrivée reste à vérifier à la phase 5.",
    "vc_disponibles_au_poids_12": "Les VC de la flotte sont comptés à la phase 12, après sondages, constructions "
                                  "et transferts.",
    "places_au_poids_12_a_verifier": "Les places restantes et les MEVA d’autres Explorateurs sont vérifiées "
                                     "à la phase 12. Aucune place n’est réservée.",
}
_MEVA_EFFECTS = {"P": "population", "CM": "capacité minière"}


def meva_warning(places: int) -> str:
    """Maquette MEVA validée : avertissement, pas refus (D35 autorise l'ordre)."""
    if not places:
        return "Aucune place ne reste : tous les VC engagés seront perdus (D35)."
    return f"Au-delà de {places} place{'s' if places > 1 else ''}, tous les VC engagés seront perdus (D35)."


def _meva_overflows(view: Knowledge, orders: tuple[Order, ...]) -> dict[str, int]:
    """Mondes dont les VC de ses propres MEVA dépassent les places du dernier rapport."""
    engaged = defaultdict(int)
    for order in orders:
        if order.action is Action.MEVA and order.amount is not None:
            world = world_of(view, order)
            if world is not None:
                engaged[world] += order.amount
    overflows = {}
    for world, total in engaged.items():
        places = meva_places(view, world)
        if places is not None and total > places:
            overflows[world] = places
    return overflows


def _meva_fields(view: Knowledge, choice: OrderChoice, edit: Optional[Order], profile: Profile) -> list[str]:
    fleet = next(f for f in view.own_fleets if f.id == choice.subject)
    world = fleet.world
    fields = [f"<p>Flotte {escape(fleet.id)} · {fleet.vc} VC en orbite de {escape(world)}</p>"]
    options = "".join(f'<option value="{effect}"{" selected" if edit is not None and edit.target == effect else ""}>'
                      f'{_MEVA_EFFECTS[effect].capitalize()}</option>' for effect in choice.targets)
    amount = edit.amount if edit is not None and edit.amount is not None else ""
    fields.append(f'<label>VC sacrifiés <input name="quantite" type="number" min="1" max="{fleet.vc}" step="1" '
                  f'value="{amount}" required></label>')
    fields.append(f"<small>De 1 à {fleet.vc} VC, selon la flotte publiée.</small>")
    fields.append(f'<label>Effet <select name="cible" required>{options}</select></label>')
    if "CM" in choice.targets:
        # T09z-e : R02 § VI.6.2 et NBL-D41. L'avance n'est pas publiée.
        fields.append("<small>Capacité minière : chaque VC avance de trois tours la prochaine augmentation de "
                      "la capacité minière du propriétaire. "
                      + ("Le gain reste acquis si le monde est neutre, pris ou offert ce tour.</small>"  # NBL-D390
                         if complete_supported(profile) else
                         "Sur un monde neutre, l’avance est perdue (règle D41), "
                         "mais la mise en valeur compte et rapporte ses points.</small>"))
    else:
        fields.append("<small>La capacité minière n’est pas encore proposée dans ce profil.</small>")
    places = meva_places(view, world)
    intel = next(item for item in view.worlds if item.id == world)
    if places is None:
        indicator = meva_indicator(intel, view.turn)
        known = f" Dernier indicateur connu : {indicator}." if indicator is not None else ""
        fields.append(f"<small>Le dernier rapport ne publie pas d’indicateur à jour pour ce monde. "
                      f"Les places restantes ne sont pas calculées.{escape(known)}</small>")
    else:
        count = f"{places} place reste" if places < 2 else f"{places} places restent"
        fields.append(f"<p>Selon le rapport du tour {view.turn:02d}, {count} au plus sur {escape(world)} "
                      f"({escape(meva_indicator(intel, view.turn))}).</p>")
        fields.append("<small>Si les VC engagés sur ce monde, par vous ou par d’autres Explorateurs, dépassent "
                      "les places restantes, tous sont perdus. Les points et les effets sont limités aux places "
                      "(règle D35).</small>")
        if max(fleet.vc, amount or 0) > places:
            fields.append(f'<p class="condition"><strong>Avertissement</strong> · {escape(meva_warning(places))}</p>')
    fields.append("<small>Phase 12 · Effet conditionnel : dépend des MEVA d’autres Explorateurs et de la présence "
                  "de la flotte et de ses VC à cette phase. Aucune place n’est réservée.</small>")
    return fields


_ROBOT_FORMS = {
    Action.BUILD_ROBOTS: "Phase 3 · Une unité de production par robot, budget partagé. Les robots rejoignent "
                         "le monde à la phase 5, sans plafond. Sur un monde peuplé d’humains, ils l’attaquent.",
    Action.ROBOTS_TO_VC: "Phase 3 · Deux robots par VC, nombre pair. Robots présents à l’ouverture ; "
                         "le monde garde au moins un robot.",
    Action.ROBOTS_TO_VI: "Phase 3 · Deux robots par VI, nombre pair. Robots présents à l’ouverture ; "
                         "le monde garde au moins un robot.",
    Action.ROBOTS_TO_VP: "Phase 3 · Deux robots par VP, nombre pair. Robots présents à l’ouverture ; "
                         "le monde garde au moins un robot.",
    Action.ROBOTS_TO_INDUSTRY: "Phase 6 · Douze robots par industrie, multiple de 12. Le monde garde au moins "
                               "un robot.",
    Action.EMIGRATE_ROBOTS: "Phase 5 · Une unité de production par robot, budget partagé. Le monde garde au "
                            "moins un robot. Vers votre monde robotisé, les robots s’ajoutent ; vers un autre "
                            "monde, ils sont traités comme une attaque de robots.",
    Action.ROBOT_ATTACK: "Phase 14 · Deux robots par VC, nombre pair, lancés sur le monde d’orbite. Un robot tue "
                         "4 populations, chaque groupe de 4 populations, même incomplet, tue un robot ; s’il reste des robots, vous prenez le "
                         "monde avec ses protections. Ordre exclusif : la flotte ne tire ni ne se déplace.",
}
_WORLD_DEVELOPMENT_FORMS = {
    Action.BUILD_INDUSTRY: ("Nombre d’industries", "Phase 6 · Budget partagé d’unités de production."),
    Action.CONVERT_VI_TO_INDUSTRY: ("Nombre d’industries", "Phase 7 · Utilise des VI déjà disponibles à cette phase."),
    Action.RAISE_POPULATION_CAP: ("Places à ajouter", "Phase 4 · Une unité de production par place, avant l’émigration."),
}


_BATTERY_FORM = ("Phase 14 · Les vaisseaux de protection tirent comme une flotte de VC, au plus une cible par groupe "
                 "et par tour. Un groupe qui a reçu un ordre de tir ne fait pas d’embuscade.")
_EXECUTION_FORM = ("Phase 14 · Vise la population de votre propre monde. Un monde vidé devient neutre. Les VP qui ont "
                   "reçu cet ordre ne font pas d’embuscade.")
_MARTYR_FORM = "Les convertis d’un autre joueur que vous tuez font des martyrs, sauf si vous êtes la cible de son Jihad."

# Lot Q, bloc F (Q40, NBL-D262) : aide des ordres que le brouillon propose désormais.
_GENERAL_AND_LATE_FORMS = {
    Action.UNLOAD_PC: "Phase 9 · Les PC sont des matières premières de la cargaison, déchargées sur le monde "
                      "d’orbite après les MP de la phase 8, avant tout déplacement, puis consommées. Chaque PC a une "
                      "chance sur deux de déconvertir un converti. Laissez vide pour toute la cargaison restante.",
    Action.FIRE_POPULATIONS: "Phase 14 · Vise le monde d’orbite d’un autre joueur : ses VP d’abord, puis ses "
                             "populations. Un monde vidé devient neutre. Ne combinez pas avec un tir sur les "
                             "protections du même monde.",
    Action.FIRE_INDUSTRIES: "Phase 14 · Vise le monde d’orbite d’un autre joueur : ses VI d’abord, puis ses "
                            "industries. Ne combinez pas avec un tir sur les protections du même monde.",
    Action.FIRE_VI: _BATTERY_FORM,
    Action.FIRE_VP: _BATTERY_FORM,
    Action.CONDITIONAL_VI: _BATTERY_FORM,
    Action.CONDITIONAL_VP: _BATTERY_FORM,
    Action.FIRE_VP_NONCONVERTS: _EXECUTION_FORM,
    Action.FIRE_VP_CONVERTS: f"{_EXECUTION_FORM} {_MARTYR_FORM}",
    Action.CONDITIONAL_VP_CONVERTS: f"{_EXECUTION_FORM} {_MARTYR_FORM}",
    Action.SPY: "Phase 3 · Une unité de production par espion. La marge d’erreur est de 50 % avec un espion, puis 30, "
                "20, 10, 5 et 2 %, et nulle à partir de sept. Les espions envoyés de plusieurs mondes dans la même "
                "statistique s’additionnent.",
    Action.SUPPRESS_AMBUSHES: "Phase 1 · Valable pour ce tour seulement : vos mondes laissent passer toutes les "
                              "flottes, et vos flottes n’embusquent nulle part.",
    Action.EMIGRATE_CONVERTS: "Phase 5 · Budget partagé d’unités de production. Au plus les convertis du monde ; "
                              "ils restent à leur Foi, qui capture à leur place.",
    Action.EMIGRATE_POPULATIONS: "Phase 5 · Budget partagé d’unités de production. Non-convertis et convertis "
                                 "partent au prorata de la population de la phase 5.",
    Action.LOAD_CONVERTS: "Phase 13 · Depuis votre monde, ou celui d’un joueur qui vous y autorise, seulement "
                          "vos convertis, après les matières premières, dans la place restante. Le monde garde au moins un habitant. Laissez vide "
                          "pour charger le plus possible.",
    Action.LOAD_POPULATIONS: "Phase 13 · Depuis votre monde, ou celui d’un joueur qui vous y autorise : "
                             "non-convertis et convertis de votre Foi au prorata, après les matières premières. Le monde garde au moins un habitant. Laissez "
                             "vide pour charger le plus possible.",
    Action.UNLOAD_CONVERTS: "Phase 5 · Sur votre monde, celui d’un joueur qui vous y autorise, ou un monde neutre "
                            "sans population, que vous prenez ainsi. Les convertis arrivent "
                            "comme des convertis émigrés de votre Foi. Sur un monde robotisé, ils combattent les robots. "
                            "Laissez vide pour tout décharger.",
    Action.UNLOAD_POPULATIONS: "Phase 5 · Sur votre monde, celui d’un joueur qui vous y autorise, ou un monde "
                               "neutre sans population, que vous prenez ainsi. Non-convertis et "
                               "convertis au prorata de la cargaison. Sur un monde robotisé, ils combattent les robots. "
                               "Laissez vide pour tout décharger.",
    Action.SUPPRESS_AMBUSH: "Phase 1 · Valable pour ce tour seulement, sur un monde que vous connaissez : vos VC, "
                            "VT, VI et VP y laissent passer les flottes qui le traversent. Les tirs directs et conditionnels "
                            "restent possibles.",
    Action.DECLARE_JIHAD: "Phase 1 · Actif aussitôt, il remplace le Jihad précédent. Seul un joueur déjà "
                          "rencontré peut être visé ; votre classe et le délai entre deux changements sont "
                          "vérifiés au dépôt.",
}


def _label(view: Knowledge, order: Order, own_treasures: tuple[OwnTreasure, ...] = ()) -> str:
    if order.action in TREASURE_ORDERS:
        piece = next((item for item in own_treasures if item.id == order.subject), None)
        if piece is None:
            return "Trésor indisponible dans le rapport"
        if order.action is Action.LOAD_TREASURE:
            return f"Charger {piece.label} sur la flotte {order.target}"
        return f"Décharger {piece.label} sur le monde {piece.world}"
    if isinstance(order, WorldNameOrder):
        return f"Nommer {order.subject} « {order.name} »"
    if order.action in (Action.GIFT_WORLD, Action.GIFT_FLEET):
        return f"{_ACTIONS[order.action]} {order.subject} à {order.target}"
    if order.action in DIRECTIONAL_DECLARATIONS or order.action is Action.DECLARE_JIHAD:
        return f"{_ACTIONS[order.action]} · {order.target}"
    if order.action is Action.SUPPRESS_AMBUSHES:
        return _ACTIONS[order.action]
    if order.action is Action.SPY:
        return (f"Envoyer {order.amount} espions depuis {order.subject} · "
                f"{LABELS[CATEGORIES[order.target]]}")
    if order.action in BATTERY_FIRES:
        aim = f" · vise {order.target}" if order.target else ""
        return f"{_ACTIONS[order.action]} · {order.subject}{aim}"
    if order.action is Action.SUPPRESS_AMBUSH:
        return f"Annuler l’embuscade sur {order.subject}"
    if order.action is Action.EMIGRATE:
        return f"Émigrer des non-convertis de {order.subject} vers {order.target}"
    if order.action is Action.EMIGRATE_ROBOTS:
        return f"Émigrer {order.amount} robots de {order.subject} vers {order.target}"
    if order.action in (Action.EMIGRATE_CONVERTS, Action.EMIGRATE_POPULATIONS):
        # Lot M4 ; proposés par le brouillon depuis le lot Q, bloc F (Q40).
        who = "convertis" if order.action is Action.EMIGRATE_CONVERTS else "populations"
        return f"Émigrer des {who} de {order.subject} vers {order.target}"
    if order.action is Action.PLUNDER_WORLD:
        return f"Piller {order.subject}"
    if order.action is Action.MOVE:
        return f"Déplacer {order.subject} de {world_of(view, order)} vers {order.target}"
    if isinstance(order, RouteOrder):
        worlds = " → ".join((world_of(view, order) or "Départ inconnu", *order.path))
        return f"Itinéraire {order.subject} · {worlds}"
    if order.action is Action.VP_TO_VI:
        return f"Convertir des VP en VI sur {order.subject}"
    if order.action is Action.CONVERT_VC_TO_VT:
        return f"Transformer des VC en VT sur {order.subject}"
    if order.action in VESSEL_TRANSFERS:
        suffix = f" vers {order.target}" if order.target is not None else ""
        return f"{_ACTIONS[order.action]} · {order.subject}{suffix}"
    if order.action is Action.ROBOT_ATTACK:
        return f"{_ACTIONS[order.action]} · flotte {order.subject} sur {world_of(view, order)} · {order.amount} robots"
    if order.action is Action.DROP_BOMB:
        return f"{_ACTIONS[order.action]} · flotte {order.subject} sur {world_of(view, order)}"
    if order.action is Action.BUILD_BOMB:
        return f"{_ACTIONS[order.action]} · flotte {order.subject}"
    if order.action in ROBOT_ACTIONS:
        if order.target:
            return f"{_ACTIONS[order.action]} de {order.subject} vers la flotte {order.target} · {order.amount} robots"
        return f"{_ACTIONS[order.action]} sur {order.subject} · {order.amount} robots"
    if order.action in BUILD_ACTIONS:
        destination = f" sur la flotte {order.target}" if order.target else f" sur {order.subject}"
        return _ACTIONS[order.action] + destination
    if order.action in MP_ACTIONS or order.action is Action.UNLOAD_PC or order.action in POPULATION_CARGO_ACTIONS:
        # Lot M5 : « F_f D (x) PC », proposé par le brouillon depuis le lot Q, bloc F (Q40).
        limit = " · Quantité maximale" if order.amount is None else ""
        return f"{_ACTIONS[order.action]} · flotte {order.subject}{limit}"
    if order.action in COMBAT_ACTIONS:
        return f"{_ACTIONS[order.action]} · {order.subject} vise {order.target}"
    if order.action is Action.PROBE_VC:
        return f"Sonder {order.target} avec {order.subject}"
    if order.action in WORLD_PROBES:
        return f"Sonder {order.target} avec un {WORLD_PROBES[order.action].upper()} de {order.subject}"
    if order.action is Action.FIRE_PROTECTIONS:
        return f"Tirer sur les protections avec {order.subject}"
    if order.action in WORLD_FIRE_ACTIONS or order.action in PROTECTION_FIRES:
        return f"{_ACTIONS[order.action]} avec {order.subject}"
    if order.action is Action.MEVA:
        effect = _MEVA_EFFECTS.get(order.target, order.target)
        return f"Mettre en valeur {world_of(view, order)} avec {order.amount} VC de {order.subject} · {effect}"
    if order.action in POSTURES:
        return f"{_ACTIONS[order.action]} · flotte {order.subject}"
    if order.action in DRAFT_RESEARCH or order.action in WORLD_DEVELOPMENT:
        return f"{_ACTIONS[order.action]} sur {order.subject}"
    return "Ordre non pris en charge"


def order_words(view: Knowledge, order: Order, own_treasures: tuple[OwnTreasure, ...] = ()) -> tuple[str, str]:
    """Un ordre en deux lignes, sans échappement : ce qui est fait, puis où, sur quoi ou combien."""
    known = world_of(view, order)
    start = (f"Du monde {known}" if known else "Départ inconnu,") if order.action is Action.MOVE or isinstance(order, RouteOrder) else ""
    if order.action is Action.MOVE:
        return f"Déplacer la flotte {order.subject}", f"{start} au monde {order.target}"
    if isinstance(order, RouteOrder) and order.path:
        middle = f", par {', '.join(order.path[:-1])}" if len(order.path) > 1 else ""
        return f"Déplacer la flotte {order.subject}", f"{start} au monde {order.path[-1]}{middle}"
    if order.amount is not None and _ACTIONS[order.action].startswith("Construire des "):
        what = _ACTIONS[order.action].removeprefix("Construire des ")
        if order.amount == 1:
            what = what.removesuffix("s")
        return f"Construire {order.amount} {what}", f"Flotte {order.target} · monde {order.subject}" if order.target else f"Monde {order.subject}"
    if order.action in DRAFT_RESEARCH and order.amount is not None:
        return _ACTIONS[order.action], f"Monde {order.subject} · {order.amount} UP"
    title, _, rest = _label(view, order, own_treasures).partition(" · ")
    if order.amount is not None and f" {order.amount} " not in f"{title} {rest} ":
        rest = " · ".join(filter(None, (rest, str(order.amount))))
    return title, rest


def _link(route: str, view: Knowledge, **values: str) -> str:
    return escape(route + "?" + urlencode({"rapport": view.turn, **values}))


def _hidden(name: str, value) -> str:
    return f'<input type="hidden" name="{name}" value="{escape(str(value))}">'


def _controls(view: Knowledge, draft: Draft, operation: str, order: Optional[str] = None) -> str:
    fields = [
        _hidden("operation", operation), _hidden("rapport", view.turn),
        _hidden("revision", draft.revision), _hidden("jeton", draft.token),
    ]
    if order is not None:
        fields.append(_hidden("ordre", order))
    return "".join(fields)


_KEPT = re.compile("[Ll]e monde garde au moins un (?:habitant|robot)")


def _form(route: str, view: Knowledge, profile: Profile, draft: Draft, choice: OrderChoice, edit: Optional[Order]) -> str:
    operation = "ajouter" if edit is None else "modifier"
    title = _ACTIONS[choice.action]
    if choice.action in (Action.GIFT_WORLD, Action.GIFT_FLEET):
        title += f" {choice.subject}"
    if choice.action is Action.MEVA:
        world = next(f.world for f in view.own_fleets if f.id == choice.subject)
        title = f"Mettre en valeur {world} · flotte {choice.subject}"
    elif (choice.action in (Action.MOVE, Action.CONVERT_VC_TO_VT) or choice.action in MP_ACTIONS
            or choice.action in POPULATION_CARGO_ACTIONS
            or choice.action in COMBAT_ACTIONS or choice.action in POSTURES or choice.action in FLEET_SCOUTING
            or choice.action in (Action.ROBOT_ATTACK, Action.DROP_BOMB, Action.BUILD_BOMB, Action.UNLOAD_PC)
            or choice.action in WORLD_FIRE_ACTIONS):
        title += f" {choice.subject}"
    elif choice.action in VESSEL_TRANSFERS and not VESSEL_TRANSFERS[choice.action].source_world:
        title += f" · {choice.subject}"
    fields = _meva_fields(view, choice, edit, profile) if choice.action is Action.MEVA else []
    if choice.action is Action.NAME_WORLD:
        name = edit.name if isinstance(edit, WorldNameOrder) else ""
        fields.append(f'<label>Nom du monde <input name="nom" type="text" value="{escape(name)}" required></label>')
        fields.append("<small>Phase 16 · Il faut être propriétaire du monde après la capture. "
                      "L’identifiant de carte ne change pas.</small>")
    if choice.action is Action.PLUNDER_WORLD:
        possession = (
            "Phase 16 · Vous devez posséder le monde à cette phase, ou l’avoir possédé à l’ouverture "
            "et en être déclaré pilleur par le nouveau propriétaire"
            + (". " if complete_supported(profile) else " si vous jouez le Pirate. ") +
            "Le monde doit avoir récupéré d’un pillage précédent."
            if plunder_declarations_supported(profile)
            else "Phase 16 · Le monde doit vous appartenir après la capture et avoir récupéré d’un pillage précédent."
        )
        consequence = (
            "Un pillage réussi bloque l’extraction pendant quatre tours. Le Pirate marque des points selon le rang "
            "du pillage de ce monde. Pour les autres classes, un pillage réussi coûte "
            + ("la moitié de ces points : 40 au premier, puis 25, 20, 15 et 10." if complete_supported(profile)
               else "40 points.")
            if pirate_plunder_supported(profile)
            else "Un pillage réussi coûte 40 points dans ce profil et bloque l’extraction pendant quatre tours."
        )
        fields.append(f"<small>{possession} {consequence}</small>")
        fields.append("<small>Si le monde est minier, sa capacité acquise est conservée"
                      + (". Elle rapporte toujours ses points à l’Empereur.</small>" if complete_supported(profile) else  # NBL-D395
                         ", mais elle ne rapporte aucun point de capacité à l’Empereur pendant l’arrêt.</small>"))
    if choice.action in (Action.GIFT_WORLD, Action.GIFT_FLEET):
        subject = "Le monde" if choice.action is Action.GIFT_WORLD else "La flotte"
        details = ("Les flottes en orbite ne sont pas comprises dans le cadeau."
                   if choice.action is Action.GIFT_WORLD else
                   "La flotte passe en paix. Elle arrive même vide ou devant un Pirate. Elle ne peut ni se déplacer ni tirer pendant ce tour.")
        if choice.action is Action.GIFT_FLEET and all(f.id != choice.subject for f in view.own_fleets):
            details = "Elle n’est pas à vous aujourd’hui : le cadeau vaut seulement si vous la prenez ou la piratez ce tour."
            fields.append(f"<small>{details}</small>")
        else:
            fields.append(f"<small>{subject} doit encore vous appartenir au moment du don. {details}</small>")
    elif choice.action in DIRECTIONAL_DECLARATIONS:
        fields.append("<small>Cette déclaration ne donne pas le droit d’écrire au destinataire.</small>")
    if choice.targets and choice.action is not Action.MEVA:
        holes = ({world.id for world in view.worlds if isinstance(world, BlackHoleIntel)} & set(choice.targets)
                 if choice.action is Action.MOVE and black_hole_traversal_supported(profile) else set())
        own = {f.id for f in view.own_fleets}

        def name(target):
            return LABELS[CATEGORIES[target]] if choice.action is Action.SPY else target

        def suffix(target):
            if target in choice.neutral_targets:
                return " · Flotte neutre"
            if (choice.action in FLEET_BUILD_TYPES or choice.action is Action.ROBOTS_TO_VC) and target not in own:
                return " · Flotte d’un autre joueur"  # NBL-D384
            return " · Trou noir identifié" if target in holes else ""

        options = "".join(f'<option value="{escape(target)}"'
                          f'{" selected" if edit is not None and edit.target == target else ""}>'
                          f'{escape(name(target))}{suffix(target)}</option>'
                          for target in choice.targets)
        label = ("Joueur connu dans le rapport" if choice.action in DIPLOMATIC_ORDERS
                 else "Joueur rencontré" if choice.action is Action.DECLARE_JIHAD
                 else "Flotte visée" if choice.action in COMBAT_ACTIONS or choice.action in BATTERY_FLEET_FIRES
                 else "Statistique" if choice.action is Action.SPY
                 else "Monde à sonder" if choice.action is Action.PROBE_VC or choice.action in WORLD_PROBES
                 else "Flotte en orbite" if choice.action in FLEET_BUILD_TYPES or choice.action is Action.ROBOTS_TO_VC
                 else "Flotte destinataire" if choice.action in TRANSFER_TO_FLEET else "Destination")
        fields.append(f'<label>{label} <select name="cible" required>{options}</select></label>')
        if holes:
            fields.append("<small>Si vous choisissez un trou noir, la sortie est aléatoire. "
                          "La flotte peut perdre tous ses vaisseaux.</small>")
        if choice.neutral_targets and choice.action not in BATTERY_FLEET_FIRES:
            fields.append("<small>Armer une flotte neutre peut lui permettre de prendre le monde "
                          "ou d’en empêcher la capture.</small>")
    if choice.action in COMBAT_ACTIONS:
        fields.append('<small>Phase 14 · Cible visible dans votre dernier rapport, en orbite du même monde.</small>')
    if choice.action is Action.PROBE_VC:
        fields.append("<small>Phase 2 · Consomme un VC. Aucun déplacement ni nouvelle rencontre.</small>")
    if choice.action in WORLD_PROBES:
        ship = WORLD_PROBES[choice.action].upper()
        fields.append(f"<small>Phase 2 · Consomme un {ship} déjà présent sur ce monde. "
                      "Aucun déplacement ni nouvelle rencontre.</small>")
    if choice.action in PROTECTION_FIRES:
        fields.append("<small>Phase 14 · Vise seulement les protections du monde d’orbite.</small>")
    if choice.action is Action.DROP_BOMB:
        fields.append("<small>Phase 14 · Ordre exclusif, possible même si la flotte est vide. Le monde d’orbite est "
                      "entièrement détruit et devient neutre ; les flottes en orbite ne subissent rien. Le Robotron "
                      "gagne 200 points par bombe ; toute autre classe perd 100 points par bombe et 1 par population "
                      "humaine détruite.</small>")
        if complete_supported(profile):  # NBL-D274, NBL-D336, NBL-D337.
            fields.append("<small>Une mine perd sa capacité minière. Les convertis tués par un autre joueur font des "
                          "martyrs. Le Missionnaire ne perd pas de points sur un monde de la cible de son Jihad.</small>")
    if choice.action is Action.BUILD_BOMB:
        fields.append("<small>Phase 15 · Transforme 25 VC de la flotte en une bombe, après les combats. La flotte "
                      "la transporte et pourra la larguer à partir du tour suivant. Ordre non exclusif.</small>")
    if choice.action in POSTURES:
        known = next((f for f in view.own_fleets if f.id == choice.subject), None)
        if isinstance(known, OwnPosturedFleet):
            state = "en paix" if known.peaceful else "en guerre"
            fields.append(f"<small>Dernière posture publiée · {state}.</small>")
        else:
            fields.append("<small>Posture non publiée dans ce rapport.</small>")
        fields.append("<small>Phase 1 · Cet ordre ne garantit aucune capture.</small>")
    form_detail = _WORLD_DEVELOPMENT_FORMS.get(choice.action)
    if ((choice.action in REQUIRED_QUANTITY or choice.action in OPTIONAL_QUANTITY)
            and choice.action is not Action.MEVA):
        label = {Action.EMIGRATE: "Population", Action.VP_TO_VI: "Protections VP",
                 Action.CONVERT_VC_TO_VT: "VC à transformer",
                 Action.CONVERT_VI_TO_VT_ON_FLEET: "VI à transformer",
                 Action.CONVERT_VP_TO_VT_ON_FLEET: "VP à transformer",
                 Action.CONVERT_VC_TO_VT_ON_FLEET: "VC à transformer"}.get(choice.action, "Quantité")
        if choice.action in MP_ACTIONS:
            label = "Quantité de MP (facultative)"
        elif choice.action in (Action.LOAD_ROBOTS, Action.UNLOAD_ROBOTS):
            label = "Nombre de robots (facultatif)"
        elif choice.action is Action.UNLOAD_PC:
            label = "Nombre de PC (facultatif)"
        elif choice.action in (Action.LOAD_CONVERTS, Action.UNLOAD_CONVERTS):
            label = "Nombre de convertis (facultatif)"
        elif choice.action in (Action.LOAD_POPULATIONS, Action.UNLOAD_POPULATIONS):
            label = "Nombre de populations (facultatif)"
        elif choice.action is Action.EMIGRATE_CONVERTS:
            label = "Convertis"
        elif choice.action is Action.EMIGRATE_POPULATIONS:
            label = "Population"
        elif choice.action in POPULATION_CARGO_ACTIONS:
            label = "Nombre de non-convertis (facultatif)"
        elif choice.action in DRAFT_RESEARCH:
            label = "Unités de production à investir"
        elif choice.action is Action.SPY:
            label = "Nombre d’espions"
        elif choice.action in ROBOT_ACTIONS or choice.action in (Action.ROBOT_ATTACK, Action.EMIGRATE_ROBOTS):
            label = "Nombre de robots"
        elif form_detail is not None:
            label = form_detail[0]
        amount = edit.amount if edit is not None and edit.amount is not None else ""
        required = " required" if choice.action in REQUIRED_QUANTITY else ""
        step = (ROBOT_TRANSFORMS[choice.action][1] if choice.action in ROBOT_TRANSFORMS
                else 2 if choice.action is Action.ROBOT_ATTACK else 1)
        fields.append(f'<label>{label} <input name="quantite" type="number" min="{step}" step="{step}" '
                      f'value="{amount}"{required}></label>')
        if choice.action in MP_ACTIONS:
            fields.append('<small>Laissez vide pour transférer le maximum possible.</small>')
            if choice.conditional_loading:
                fields.append("<small>Phase 13 · Le chargement dépend de l’autorisation du propriétaire "
                              "du monde à cette phase.</small>")
        foreign = choice.action in POPULATION_CARGO_ACTIONS and choice.conditional_loading
        if choice.action is Action.UNLOAD_POPULATION:
            # Lot C1 (NBL-D110) : R02 § V.3 p. 24, § IV.6 p. 21 et § VIII.1 p. 46 ; lot C3 (NBL-D121).
            where = ("Sur un monde neutre sans population" if choice.vacant_world
                     else "Sur le monde d’un autre joueur" if foreign else "Sur votre propre monde")
            fields.append(f"<small>Phase 5 · {where}, avant tout déplacement. Les populations "
                          "déchargées comptent comme des émigrés : au plus 10 au-delà de la limite. Laissez vide "
                          "pour tout décharger.</small>")
            if complete_supported(profile) and not choice.vacant_world:
                fields.append("<small>Sur un monde robotisé, elles combattent les robots : un robot tue 4 populations, "
                              "et chaque groupe de 4 populations, même incomplet, détruit un robot.</small>")  # NBL-D401
            if choice.vacant_world:
                # Lot C4 (NBL-D125, NBL-D126) : R02 § V.3 p. 24, § IV.2 p. 15 et § VII.4 p. 44.
                fields.append("<small>Le monde est pris s’il est encore sans population à cette phase et si vous "
                              "y amenez le plus de populations ce tour ; à égalité, il reste neutre.</small>")
            elif foreign:
                # Lot C3 (NBL-D121 à NBL-D123) : le registre des droits n'est pas publié.
                fields.append("<small>L’ordre dépend de la déclaration de déchargeur de populations du "
                              "propriétaire, en vigueur à cette phase.</small>")
        elif choice.action is Action.UNLOAD_ROBOTS:
            # Lot R8 (NBL-D138) : R02 § V.3 p. 24, § IV.2 p. 15, § VI.5.1 pp. 31–32 et § VIII.1 p. 46.
            where = ("Sur un monde neutre sans population" if choice.vacant_world
                     else "Sur le monde d’un autre joueur" if foreign else "Sur votre propre monde")
            fields.append(f"<small>Phase 5 · {where}, avant tout déplacement. Les robots déchargés sont des "
                          "robots émigrés, traités comme une attaque de robots : un robot tue 4 populations et chaque "
                          "groupe de 4 populations, même incomplet, tue un robot ; contre des robots, le plus nombreux l’emporte. S’il reste "
                          "des robots, le monde est à vous avec ses protections. Laissez vide pour tout "
                          "décharger.</small>")
            if foreign:
                fields.append("<small>L’ordre dépend de la déclaration de déchargeur de populations du "
                              "propriétaire, en vigueur à cette phase.</small>")
        elif choice.action is Action.LOAD_ROBOTS:
            # Lot R8 (NBL-D137) : R02 § V.3 pp. 23–24 et § VIII.1 p. 47.
            fields.append("<small>Phase 13 · Depuis un monde robotisé, le vôtre ou celui d’un joueur qui vous y autorise, après les matières premières et "
                          "les non-convertis : chaque VC porte 1, chaque VT autant que votre niveau CAR. Le monde "
                          "garde au moins un robot. Laissez vide pour charger le plus possible.</small>")
        elif choice.action is Action.LOAD_POPULATION:
            # Lot C1 (NBL-D109) : R02 § V.3 pp. 23–24 et § VIII.1 p. 47 ; lot C3 (NBL-D121, NBL-D122).
            where = "Depuis le monde d’un autre joueur" if foreign else "Depuis votre propre monde"
            fields.append(f"<small>Phase 13 · {where}, après les matières premières : chaque VC "
                          "porte 1, chaque VT autant que votre niveau CAR. Le monde garde au moins un habitant. "
                          "Laissez vide pour charger le plus possible.</small>")
            if foreign:
                fields.append("<small>L’ordre dépend de la déclaration de chargeur de populations du "
                              "propriétaire, en vigueur à cette phase. "
                              + ("Plusieurs flottes se servent l’une après l’autre, dans l’ordre de saisie.</small>"
                                 if complete_supported(profile) else
                                 "Les demandes de plusieurs flottes se partagent la population chargeable au prorata.</small>"))
        if choice.action is Action.VP_TO_VI:
            fields.append('<small>La possession et les protections doivent être vérifiées.</small>')
        if form_detail is not None:
            fields.append(f'<small>{escape(form_detail[1])}</small>')
        if choice.action in _ROBOT_FORMS:
            fields.append(f'<small>{escape(_ROBOT_FORMS[choice.action])}</small>')
        if choice.action is Action.CONVERT_VC_TO_VT:
            fields.append("<small>Phase 11 · Les VT restent sur cette flotte et peuvent charger des MP à la phase 13.</small>")
        elif choice.action in VESSEL_TRANSFERS and choice.action is not Action.VP_TO_VI:
            fields.append("<small>Phase 11 · Les retraits se font avant les apports. Les vaisseaux reçus ne peuvent pas repartir dans cette phase.</small>")
            if choice.action is Action.CONVERT_VC_TO_VT_ON_FLEET:
                fields.append("<small>Les MP restent sur la flotte de départ. "
                              "Si la transformation réussit, les VT arrivent sur la flotte destinataire.</small>")
            elif choice.action in WORLD_TO_MERCHANT_FLEET:
                fields.append("<small>Il faut posséder le monde à la phase 11. "
                              "Chaque protection transformée donne un VT à votre flotte, sans transférer de MP.</small>")
                if not any(w.id == choice.subject and w.seen_turn == view.turn and w.details is not None
                           and w.details.owner == view.player for w in view.worlds):
                    fields.append("<small>Pour un monde neutre, préparez aussi l’émigration qui pourrait vous en donner la possession.</small>")
        if choice.action in DRAFT_RESEARCH:
            fields.append('<small>Phase 3 · Budget partagé d’unités de production. '
                          'La progression dépend du crédit et sera calculée en résolution.</small>')
    if CATALOGUE[choice.action].historical.count(" ? ") and choice.action not in COMBAT_ACTIONS:
        fields.append("<small>Le tir part seulement si le propriétaire de la cible vous agresse, vous ou un de vos "
                      "alliés, par un tir direct, une attaque de robots ou une bombe.</small>")
    if choice.action in _GENERAL_AND_LATE_FORMS:
        fields.append(f"<small>{escape(_GENERAL_AND_LATE_FORMS[choice.action])}</small>")
    if complete_supported(profile):  # NBL-D351 et NBL-D447 : plus d'habitant ni de robot obligatoire.
        fields = [_KEPT.sub("Un monde vidé devient neutre", field) for field in fields]
    return (
        f'<form method="post" action="{route}" class="order-form"><fieldset><legend>{escape(title)}</legend>'
        f'{_controls(view, draft, operation, None if edit is None else edit.id)}'
        f'{_hidden("action", choice.action.value)}{_hidden("sujet", choice.subject)}'
        f'{"".join(fields)}<button>{"Ajouter au brouillon" if edit is None else "Enregistrer la modification"}</button>'
        '</fieldset></form>'
    )


def _alliance_form(
    route: str, view: Knowledge, draft: Draft, alliances: tuple[OrderChoice, ...], edit: Optional[Order],
) -> str:
    """Lot Q, bloc F (Q42, NBL-D264) : « A : j » et « E : j » dans un seul formulaire, contrôlé comme les autres.

    Le serveur reçoit la déclaration choisie comme action ; `_draft_web._order` la confronte aux choix du brouillon,
    puis `knowledge.validate` la juge, comme au dépôt.
    """
    operation = "ajouter" if edit is None else "modifier"
    kinds = "".join(f'<option value="{choice.action.value}"'
                    f'{" selected" if edit is not None and edit.action is choice.action else ""}>'
                    f'{escape(_ACTIONS[choice.action])} ({escape(CATALOGUE[choice.action].historical)})</option>'
                    for choice in alliances)
    players = sorted(set().union(*(choice.targets for choice in alliances)))
    targets = "".join(f'<option value="{escape(player)}"'
                      f'{" selected" if edit is not None and edit.target == player else ""}>{escape(player)}</option>'
                      for player in players)
    return (
        f'<form method="post" action="{route}" class="order-form"><fieldset><legend>Alliances</legend>'
        f'{_controls(view, draft, operation, None if edit is None else edit.id)}{_hidden("sujet", view.player)}'
        f'<label>Déclaration <select name="action" required>{kinds}</select></label>'
        f'<label>Joueur connu dans le rapport <select name="cible" required>{targets}</select></label>'
        "<small>Phase 1 · La déclaration agit dès la phase 1 et dure jusqu’à la déclaration contraire. Elle n’est "
        "pas réciproque. Par défaut, tous les autres joueurs sont vos ennemis.</small>"
        "<small>Envers un allié, vos flottes ne font pas d’embuscade et ne bloquent pas ses industries ; seules "
        "en guerre, elles ne prennent pas son monde ; vos tirs conditionnels partent aussi quand on l’agresse.</small>"
        "<small>Le rapport ne publie pas vos alliances en cours : le brouillon ne peut pas les afficher. "
        "Cette déclaration ne donne pas le droit d’écrire au destinataire.</small>"
        f'<button>{"Ajouter au brouillon" if edit is None else "Enregistrer la modification"}</button>'
        '</fieldset></form>'
    )


def _route_form(
    route: str, view: Knowledge, profile: Profile, draft: Draft, origin: str, selection: RouteSelection,
    edit: Optional[Order],
) -> str:
    path = selection.path
    params = {"monde": origin, "itineraire": selection.fleet}
    if edit is not None:
        params["modifier"] = edit.id

    def link(steps, label):
        return f'<a href="{_link(route, view, **params, chemin=encode_path(steps))}#saisie">{escape(label)}</a>'

    known_holes = {world.id for world in view.worlds if isinstance(world, BlackHoleIntel)}

    def named(step):
        return f"{step} · Trou noir identifié" if step in known_holes else step

    steps = "".join(f"<li>{escape(named(step))}</li>" for step in path)
    chosen = f'<ol aria-label="Étapes choisies">{steps}</ol>' if steps else '<p>Aucune étape choisie.</p>'
    next_links = "".join(f'<li>{link((*path, step), "Ajouter l’étape " + named(step))}</li>'
                         for step in next_steps(view, profile, origin, path))
    next_options = f'<ul aria-label="Étapes suivantes possibles">{next_links}</ul>' if next_links else ""
    undo = f'<p>{link(path[:-1], "Retirer la dernière étape")}</p>' if path else ""
    submit = '<p>Choisissez au moins deux sauts pour enregistrer un itinéraire.</p>'
    if len(path) >= 2:
        operation = "ajouter" if edit is None else "modifier"
        submit = (f'<form method="post" action="{route}" class="order-form">'
                  f'{_controls(view, draft, operation, edit.id if edit else None)}'
                  f'{_hidden("action", Action.ROUTE.value)}{_hidden("sujet", selection.fleet)}'
                  f'{_hidden("chemin", encode_path(path))}<button>Enregistrer l’itinéraire</button></form>')
    holes = ("Un trou noir identifié termine l’itinéraire : la sortie est aléatoire, et la flotte peut perdre tous ses "
             "vaisseaux. Un trou noir encore inconnu a le même effet." if complete_supported(profile)
             else "Les trous noirs déjà identifiés sont exclus.")
    return (f'<div><h3>Itinéraire de {escape(selection.fleet)}</h3><p>Départ {escape(origin)}</p>'
            f'<p>Le DEP publié permet de préparer jusqu’à {view.dep} sauts.</p>{chosen}{undo}{next_options}{submit}'
            f'<p class="muted">Seules les liaisons du rapport sont proposées. {holes} Un ordre de '
            'recherche n’augmente pas la limite de saisie. Le passage sera vérifié en résolution '
            'et peut être refusé. Aucune embuscade ni observation n’est prédite.</p></div>')


def _message(diagnostic: Diagnostic) -> str:
    tone, title = ("blocking", "Bloquant") if diagnostic.severity == "erreur" else ("condition", "Condition")
    explanation = _DIAGNOSTICS.get(diagnostic.code, "Ordre indisponible d’après ce rapport.")
    return f'<li class="{tone}"><strong>{title}</strong> · {escape(explanation)}</li>'


def weight_one_notice(item: WeightOneExposure) -> str:
    """Lot Q, bloc F (Q41, NBL-D263) : budget du poids 1 au pire d'un monde exposé."""
    return (f"Monde {item.world} : au pire {item.lowest} UP à la phase 1 pour {item.required} UP demandées "
            f"(budget publié : {item.published} UP).")


def _listing(
    route: str, view: Knowledge, draft: Draft, diagnostics: tuple[Diagnostic, ...],
    *, own_treasures: tuple[OwnTreasure, ...] = (), partial: bool = False, selected: Optional[str] = None,
    editable: bool = True, exposures: tuple[WeightOneExposure, ...] = (),
) -> str:
    overflows = _meva_overflows(view, draft.orders)
    exposed = {ident: item for item in exposures for ident in item.orders}
    rows = defaultdict(list)
    for order in draft.orders:
        world = world_of(view, order, own_treasures)
        if not partial or world == selected:
            rows[world].append(order)
    content = ['<section aria-labelledby="brouillon"><h2 id="brouillon">Mes ordres du tour</h2>']
    if partial:
        content.append(f'<p>Vue partielle · <a href="{_link(route, view)}#brouillon">Voir tous mes ordres</a></p>')
    generic = "".join(_message(diagnostic) for diagnostic in diagnostics if not diagnostic.orders)
    if generic:
        content.append(f"<ul>{generic}</ul>")
    if not rows:
        content.append("<p>Aucun ordre préparé.</p>")
    for world in sorted(rows, key=lambda name: (name is not None, name or "")):
        name = "Sans monde" if world is None else f"Monde {world}"
        content.append(f'<div class="order-group" data-monde="{escape(world or "")}"><h3>{escape(name)}</h3>')
        for order in rows[world]:
            feedback = "".join(_message(diagnostic) for diagnostic in diagnostics if order.id in diagnostic.orders)
            if order.action is Action.MEVA and world in overflows:
                feedback += (f'<li class="condition"><strong>Avertissement</strong> · '
                             f'{escape(meva_warning(overflows[world]))}</li>')
            if order.id in exposed:
                # Lot Q, bloc F (Q41) : visible dans la liste, sans attendre l'aperçu.
                feedback += (f'<li class="condition"><strong>Condition</strong> · '
                             f'{escape(_CONDITIONS["refus_possible_au_poids_1"])} '
                             f'{escape(weight_one_notice(exposed[order.id]))}</li>')
            amount = "" if order.amount is None else f" · Quantité {order.amount}"
            actions = (
                '<div class="order-row-actions">'
                f'<a href="{_link(route, view, modifier=order.id)}">Modifier</a>'
                f'<form method="post" action="{route}">{_controls(view, draft, "enlever", order.id)}'
                '<button>Enlever</button></form></div>'
            ) if editable else ""
            content.append(
                f'<article class="order-row" data-ordre="{escape(order.id)}">'
                f'<p><strong>{escape(_label(view, order, own_treasures))}</strong>{amount}</p>'
                f'{f"<ul>{feedback}</ul>" if feedback else ""}{actions}</article>'
            )
        content.append("</div>")
    content.append("</section>")
    return "".join(content)


def _entry(
    route: str, view: Knowledge, profile: Profile, draft: Draft, world: Optional[str], edit: Optional[Order],
    *, foreign_fleets: tuple[ForeignFleet, ...], selection: Optional[RouteSelection],
    recipients: tuple[str, ...], own_role: Optional[str] = None,
) -> str:
    links = []
    for item in sorted(view.worlds, key=lambda ident: ident.id):
        current = ' aria-current="true"' if item.id == world else ""
        links.append(f'<a href="{_link(route, view, monde=item.id)}"{current}>{escape(item.id)}</a>')
    rendered = []
    if (edit is None or edit.action in GENERAL_ORDERS) and any(
            action_supported(profile, action) for action in GENERAL_ORDERS):
        # Lot Q, bloc F (Q40, Q42) : ordres généraux, qui resteront hors de l'écran de la carte dans la refonte.
        general = choices(view, None, profile, recipients=recipients, own_role=own_role)
        alliances = tuple(choice for choice in general if choice.action in ALLIANCE_DECLARATIONS)
        forms = ""
        if alliances and (edit is None or edit.action in ALLIANCE_DECLARATIONS):
            forms += _alliance_form(route, view, draft, alliances, edit)
        forms += "".join(_form(route, view, profile, draft, choice, edit) for choice in general
                         if choice.action not in ALLIANCE_DECLARATIONS and (edit is None or edit.action is choice.action))
        message = "<p>Aucun destinataire connu dans le dernier rapport.</p>"
        rendered.append(f'<div class="order-group"><h3>Ordres généraux</h3>{forms or message}</div>')
    if world is not None:
        for choice in choices(view, world, profile, foreign_fleets=foreign_fleets, recipients=recipients,
                              own_role=own_role):
            if edit is not None and (choice.action is not edit.action or choice.subject != edit.subject):
                continue
            if choice.action is not Action.ROUTE:
                rendered.append(_form(route, view, profile, draft, choice, edit))
            elif selection is not None and selection.fleet == choice.subject:
                rendered.append(_route_form(route, view, profile, draft, world, selection, edit))
            else:
                href = _link(route, view, monde=world, itineraire=choice.subject)
                rendered.append(f'<p><a href="{href}#saisie">Préparer un itinéraire pour {escape(choice.subject)}</a></p>')
    heading = ("Modifier l’ordre" if edit is not None else "Ajouter un ordre")
    if world is not None:
        heading += f" · Monde {world}"
    actions = "".join(rendered) or "<p>Aucune action disponible dans ce contexte.</p>"
    return (f'<section aria-labelledby="saisie"><h2 id="saisie">{escape(heading)}</h2>'
            f'<nav aria-label="Choisir un monde connu">{"".join(links)}</nav>{actions}</section>')


def _treasure_entry(
    route: str, view: Knowledge, draft: Draft, report: PublishedTreasureReport,
    selected: Optional[str], edit: Optional[Order], *, complete: bool, treasure_selection: Optional[str],
    limited: bool = False,
) -> str:
    pieces = sorted((piece for piece in report.own_treasures if complete or piece.world == selected),
                    key=lambda item: (item.world, item.label, item.id))

    def may_unload(piece: OwnTreasure) -> bool:
        candidate = Order("en-attente", view.player, Action.UNLOAD_TREASURE, piece.id)
        return treasure_order_available(report, candidate)

    active_id = edit.subject if edit is not None else treasure_selection
    piece = next((item for item in pieces if item.id == active_id), None)
    if active_id is None:
        piece = next((item for item in pieces if may_unload(item)
                      or treasure_destinations(view, report.foreign_fleets, item, limited=limited)), pieces[0] if pieces else None)

    picker = ""
    if piece is not None and edit is None:
        options = []
        for item in pieces:
            chosen = " selected" if item.id == piece.id else ""
            support = "Au sol" if item.location is TreasureLocation.WORLD else f"Flotte {item.holder}"
            label = f"{item.label} · Monde {item.world} · {support}"
            options.append(f'<option value="{escape(item.id)}"{chosen}>{escape(label)}</option>')
        context = _hidden("rapport", view.turn)
        if not complete and selected is not None:
            context += _hidden("monde", selected)
        picker = (
            f'<form method="get" action="{escape(route)}#saisie-tresors">{context}'
            f'<label>Trésor<select name="tresor">{"".join(options)}</select></label>'
            '<button>Choisir ce trésor</button></form>'
        )
    forms = []
    if piece is not None:
        source = "depuis le sol" if piece.location is TreasureLocation.WORLD else f"depuis la flotte {piece.holder}"
        targets = treasure_destinations(view, report.foreign_fleets, piece, limited=limited)
        for action in (Action.LOAD_TREASURE, Action.UNLOAD_TREASURE):
            if edit is not None and edit.action is not action:
                continue
            if action is Action.LOAD_TREASURE:
                if not targets:
                    continue
                options = []
                for fleet in sorted(targets, key=lambda item: item.id):
                    owner = getattr(fleet, "owner", view.player)
                    label = f"{fleet.id} · {owner}"
                    chosen = " selected" if edit is not None and edit.target == fleet.id else ""
                    options.append(f'<option value="{escape(fleet.id)}"{chosen}>{escape(label)}</option>')
                target = f'<label>Flotte destinataire<select name="cible" required>{"".join(options)}</select></label>'
                description = "Même orbite · Poids 12"
                if limited:
                    description += " · La flotte d’un autre joueur ne le reçoit que s’il est Antiquaire"
            else:
                if not may_unload(piece):
                    continue
                target = ""
                description = "Vers le sol · Poids 10"
            fields = _controls(view, draft, "ajouter" if edit is None else "modifier", edit.id if edit else None)
            fields += _hidden("action", action.value) + _hidden("sujet", piece.id)
            button = "Ajouter au brouillon" if edit is None else "Enregistrer la modification"
            title = f"{_ACTIONS[action]} · Monde {piece.world}"
            anchor = treasure_entry_anchor(action, piece)
            forms.append(
                f'<form id="{anchor}" class="order-form" method="post" action="{escape(route)}">{fields}'
                f'<h3>{escape(title)}</h3><p>{escape(piece.label)} · {escape(source)}</p>'
                f'{target}<p class="muted">{description}</p><button>{button}</button></form>'
            )
    detail = "".join(forms) or "<p>Aucun ordre de trésor disponible ici d’après votre rapport.</p>"
    return f'<section aria-labelledby="saisie-tresors"><h2 id="saisie-tresors">Ordres de trésor</h2>{picker}{detail}</section>'


def _render_effect(label: str, effect: PreviewEffect, warning: Optional[str] = None) -> str:
    texts = [_CONDITIONS[condition] for condition in effect.conditions]
    if warning is not None:
        texts.append(warning)
    if effect.action in WORLD_PROBES:
        texts.insert(0, f"Un {WORLD_PROBES[effect.action].upper()} est consommé à la phase 2 si le sondage a lieu.")
    if isinstance(effect, IndustryPreviewEffect) and effect.cost is not None:
        unit = "unités de production (UP)" if effect.resource == "UP" else "VI"
        texts.append(f"D’après le rapport, le coût est de {effect.cost} {unit}.")
    return f"<li>{escape(label)}<ul>" + "".join(f"<li>{escape(text)}</li>" for text in texts) + "</ul></li>"


def send_form(view: Knowledge, draft: Draft, deposit_action: str, complete_view_token: Optional[str] = None) -> str:
    fields = (_hidden("rapport", view.turn) + _hidden("tour", view.turn + 1)
              + _hidden("revision", draft.revision) + _hidden("jeton", draft.token)
              + _hidden("verifier", "oui"))
    if complete_view_token is not None:
        fields += _hidden("vue_integrale", complete_view_token)
    return (f'<form class="send-orders" action="{escape(deposit_action)}" method="post">{fields}'
            '<button>Envoyer mes ordres</button></form>')


def render_draft(
    view: Knowledge, profile: Profile, draft: Draft, selected: Optional[str], edit: Optional[Order], route: str,
    *, deposit_href: Optional[str] = None, foreign_fleets: tuple[ForeignFleet, ...] = (),
    selection: Optional[RouteSelection] = None, deposit_action: Optional[str] = None,
    confirmation: str = "", recipients: tuple[str, ...] = (),
    treasure_report: Optional[PublishedTreasureReport] = None, treasure_active: bool = False,
    complete: bool = True, complete_view_token: Optional[str] = None, treasure_selection: Optional[str] = None,
    own_role: Optional[str] = None, fiche_role: Optional[str] = None, fiche_car: Optional[int] = None,
) -> str:
    heading = f"Ordres du tour {view.turn + 1:02d}"
    own_treasures = treasure_report.own_treasures if treasure_report is not None else ()
    treasure_web = treasure_web_supported(profile)
    treasure_validation = ({"own_unloadable_treasures": frozenset(
        piece.id for piece in own_treasures if treasure_order_available(
            treasure_report, Order("en-attente", view.player, Action.UNLOAD_TREASURE, piece.id)))}
        if treasure_report is not None else {})
    # Lot Q, bloc E (Q36, NBL-D257) : classe et CAR de la fiche, comme au dépôt (`GameTurns.submit`).
    fiche = {"own_role": fiche_role, "own_car": fiche_car}
    # Lot Q, bloc F (Q41) : seulement pour un lot que le dépôt accepterait.
    exposures = ()
    simulation = (preview(view, profile, draft.orders, foreign_fleets=foreign_fleets, **treasure_validation, **fiche)
                  if draft.preview_revision == draft.revision else None)
    review = (simulation.review if simulation is not None
              else validate(view, profile, draft.orders, foreign_fleets=foreign_fleets, **treasure_validation, **fiche))
    if review.accepted:
        exposures = tuple(weight_one_exposure(view, profile, draft.orders, foreign_fleets=foreign_fleets,
                                              own_role=fiche_role).values())
    if simulation is None:
        detail = ("<p>Aperçu périmé. Recalculez-le pour cette révision.</p>"
                  if draft.preview_revision is not None else "<p>Aucun aperçu pour cette révision.</p>")
    elif not review.accepted:
        detail = "<p>Aperçu bloqué. Corrigez les diagnostics du brouillon.</p>"
    else:
        labels = {order.id: _label(view, order, own_treasures) for order in draft.orders}
        overflows = _meva_overflows(view, draft.orders)
        warnings = {order.id: meva_warning(overflows[world_of(view, order)]) for order in draft.orders
                    if order.action is Action.MEVA and world_of(view, order) in overflows}
        items = "".join(_render_effect(labels[effect.order], effect, warnings.get(effect.order))
                        for effect in simulation.conditional)
        # Lot Q, bloc F (Q41, NBL-D263) : budget du poids 1 au pire, par monde exposé.
        budgets = "".join(
            f'<li class="condition"><strong>Budget du poids 1</strong> · {escape(weight_one_notice(item))} '
            f'Ordres qui peuvent être refusés, dans l’ordre d’exécution : '
            f'{escape(" ; ".join(labels[ident] for ident in item.orders))}.</li>'
            for item in exposures)
        detail = (f'<p>Rapport {view.turn:02d} · révision {draft.revision}</p>'
                  + (f'<ul class="budget-exposure">{budgets}</ul>' if budgets else "")
                  + (f"<ul>{items}</ul>" if items else "<p>Aucun effet à présenter.</p>"))

    back = f'{route.rsplit("/", 1)[0]}/rapport'
    query = urlencode({"tour": view.turn, **({"monde": selected} if selected is not None else {})})
    deposit = "" if deposit_href is None else f'<a href="{escape(deposit_href)}">Dépôt et reçu</a>'
    legacy = (f'<section id="apercu" aria-labelledby="apercu-titre">'
              f'<h2 id="apercu-titre">Aperçu non officiel</h2>{detail}'
              '<p class="muted">Les effets conditionnels reposent uniquement sur votre rapport publié. '
              'L’aperçu ne prédit ni résultat officiel, ni rencontre, ni tirage.</p></section>'
              if draft.preview_revision is not None and not confirmation else "")
    may_send = deposit_action is not None and (not treasure_web or complete and complete_view_token is not None)
    send = send_form(view, draft, deposit_action, complete_view_token) if may_send else ""
    listing = _listing(route, view, draft, review.diagnostics, own_treasures=own_treasures,
                       partial=treasure_web and not complete, selected=selected, editable=not treasure_web or treasure_active,
                       exposures=exposures)
    entry = ("" if treasure_web and (not treasure_active or edit is not None and edit.action in TREASURE_ORDERS) else
             _entry(route, view, profile, draft, selected, edit, foreign_fleets=foreign_fleets,
                    selection=selection, recipients=recipients, own_role=own_role))
    if treasure_web:
        treasure_entry = (_treasure_entry(route, view, draft, treasure_report, selected, edit, complete=complete,
                                          treasure_selection=treasure_selection,
                                          limited=treasure_transfer_limited(profile, fiche_role or own_role))
                          if treasure_active and treasure_report is not None
                          and (edit is None or edit.action in TREASURE_ORDERS) else "")
        closed_notice = ('' if treasure_active else
                         '<p class="muted">Aucun dépôt ouvert · Brouillon en lecture seule.</p>')
        orders = f'{closed_notice}{entry}{treasure_entry}{listing}'
        if not complete:
            legacy = ""
    else:
        orders = f'<div class="draft-columns">{listing}{entry}</div>'
    inert = ' inert' if confirmation else ''
    content = (
        f'<body><div{inert}><header><strong>Nebula</strong>'
        f'<nav aria-label="Joueur"><a href="{escape(f"{back}?{query}#fiche")}">Rapport et carte</a>{deposit}</nav></header>'
        f'<main><h1>{heading}</h1><p>Brouillon · Non déposé · révision {draft.revision} · rapport {view.turn:02d}</p>'
        '<p class="muted">Le brouillon n’est pas un dépôt.</p>'
        f'{orders}{legacy}<div id="fin-des-ordres">{send}</div></main></div>{confirmation}</body>'
    )
    return shell(heading, content)
