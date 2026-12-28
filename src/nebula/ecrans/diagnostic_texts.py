"""Le texte montré au joueur pour chaque refus ou avertissement du contrôle de ses ordres, par code."""

DIAGNOSTICS = {
    "ordres_populations_multiples": (
        "Une flotte ne reçoit qu’un ordre de chargement ou de déchargement de populations par tour."),
    "cargaison_populations_monde_d_autrui_hors_tranche": (
        "Cette partie ne charge et ne décharge des populations que sur votre propre monde, vu dans ce rapport."),
    "aucun_non_converti_sur_monde_robotise": "Un monde robotisé n’a pas de populations humaines à charger.",
    "aucune_population_a_decharger": "Cette flotte ne transporte aucune population.",
    "cargaison_populations_insuffisante": "La flotte transporte moins de populations que la quantité demandée.",
    "convertis_reserves_au_missionnaire": "Seul un Missionnaire peut charger ses convertis.",
    "aucun_converti_a_decharger": "Cette flotte ne transporte aucun converti.",
    "cargaison_convertis_insuffisante": "La flotte transporte moins de convertis que la quantité demandée.",
    "aucun_robot_sur_monde_humain": "Ce monde est peuplé d’humains : il n’a pas de robots à charger.",
    "aucun_robot_a_decharger": "Cette flotte ne transporte aucun robot.",
    "cargaison_robots_insuffisante": "La flotte transporte moins de robots que la quantité demandée.",
    "dechargement_robots_monde_non_observe_hors_tranche": (
        "Le monde doit être vu à ce tour, avec sa population, pour y décharger des robots."),
    "robots_traites_comme_une_attaque": (
        "Les robots déchargés sont traités comme une attaque de robots : un robot tue 4 populations et chaque groupe "
        "de 4 populations, même incomplet, tue un robot ; contre des robots, le plus nombreux l’emporte ; s’il reste "
        "des robots, le monde est à vous avec ses protections."),
    "possession_au_poids_5_requise": "Le monde doit vous appartenir à la phase 5.",
    "monde_d_autrui_pris_ou_vide_au_poids_5": (
        "Sur le monde d’un autre joueur, vos robots déchargés peuvent le prendre, le vider (il devient neutre) ou "
        "périr : son propriétaire après la phase 5 n’est pas connu au dépôt."),
    "possession_apres_dechargement_de_robots_a_verifier": (
        "Vos robots déchargés au même tour peuvent changer le propriétaire de ce monde à la phase 5 : l’ordre suit le "
        "propriétaire du moment."),
    "ordre_sur_monde_dispute_par_dechargement_de_robots_hors_tranche": (
        "Vos robots déchargés sur ce monde peuvent le prendre ou le vider à la phase 5 : tirer sur ses protections ou "
        "y transférer des VC vers les VP ou les VI n’est pas disponible au même tour."),
    "dechargement_sur_monde_neutre_peuple": (
        "Un monde neutre encore peuplé ne reçoit pas de populations déchargées : seul un monde sans population est "
        "pris ainsi."),
    "prise_par_dechargement_a_verifier": (
        "Le monde est pris s’il est encore sans population à la phase 5 et si vous y amenez le plus de populations ce "
        "tour."),
    "prise_avant_chargement_a_verifier": (
        "Ce monde neutre doit être devenu le vôtre à la phase 5 pour que la flotte y charge à la phase 13."),
    "possession_au_poids_13_requise": "Le monde doit vous appartenir à la phase 13.",
    "possession_au_poids_5_a_verifier": (
        "Ce monde à plafond nul peut se vider à l’ouverture ; il doit encore vous appartenir à la phase 5."),
    "possession_au_poids_13_a_verifier": (
        "Ce monde à plafond nul peut se vider à l’ouverture ; il doit encore vous appartenir à la phase 13."),
    "budget_sous_blocage_hors_tranche": (
        "Le budget de ce monde exposé au blocage industriel pourrait ne pas suffire ; réduisez les dépenses."),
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
    "cible_de_jihad_non_autorisee": "Seul un joueur déjà rencontré peut être visé par le Jihad.",
    "declarations_de_jihad_multiples": "Ne préparez qu’une déclaration de Jihad par tour.",
    "annulation_embuscade_monde_non_possede": "Votre rapport ne décrit pas ce monde, ou il n’est pas à vous.",
    "possession_a_verifier_au_poids_13": "Le monde doit être devenu le vôtre à la phase 13 pour ce chargement.",
    "autorisation_dechargement_populations_a_verifier": (
        "L’autorisation de décharger des populations sur ce monde sera vérifiée à la résolution."),
    "espionnage_monde_non_possede": "Le rapport doit confirmer que ce monde vous appartient.",
    "tir_des_protections_monde_non_possede":
        "Ce monde doit être à vous, ou être neutre et recevoir vos populations ce tour.",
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
    "tir_protections_ou_orbite_non_autorise": "Tir sur protections indisponible d’après le rapport.",
    "tir_monde_ou_orbite_non_autorise": (
        "Tir sur ce monde indisponible d’après le rapport : il doit être en vue et appartenir à un autre joueur."),
    "tir_monde_mine_hors_tranche": "Ce profil ne gère pas le tir sur un monde minier.",
    "tir_populations_et_emigration_convertis_hors_tranche": (
        "Ne combinez pas un tir sur les populations d’un monde et une émigration de convertis vers ce monde."),
    "cible_vide_au_rapport": (
        "Cette flotte n’a aucun vaisseau au rapport : si elle n’en reçoit pas avant les tirs, le tir ne lui fera "
        "rien, mais un tir direct comptera comme une agression et pourra déclencher les tirs conditionnels de son "
        "propriétaire."),
    "postures_incompatibles": "Choisissez une seule posture pour cette flotte.",
    "posture_flotte_non_possedee": "Cette flotte ne vous appartient pas d’après le rapport.",
    "budget_connu_insuffisant": "Ressources connues insuffisantes pour les ordres de production de ce monde.",
    "activite_miniere_non_publiee": (
        "Le nombre d’industries actives de cette mine n’est pas publié. Le budget reste à vérifier."),
    "vi_connus_insuffisants": "Pas assez de VI connus sur ce monde pour cet ordre.",
    "vp_connus_insuffisants": "Pas assez de VP connus sur ce monde pour cet ordre.",
    "vc_de_transfert_insuffisants": "Pas assez de VC disponibles avant les transferts.",
    "vt_de_transfert_insuffisants": "Pas assez de VT disponibles avant les transferts.",
    "vi_de_transfert_insuffisants": "Pas assez de VI disponibles avant les transferts.",
    "vp_de_transfert_insuffisants": "Pas assez de VP disponibles avant les transferts.",
    "transfert_vaisseaux_ou_orbite_non_autorise": "Source, destinataire ou orbite non établis dans le rapport.",
    "transformation_vt_non_autorisee": (
        "Transformation indisponible selon votre classe, le monde et vos flottes publiées."),
    "possession_et_vaisseaux_a_verifier": "La possession du monde et ses vaisseaux seront vérifiés à la phase 11.",
    "construction_source_ou_flotte_non_autorisee": "Monde de construction ou flotte indisponible.",
    "ordres_mp_multiples_hors_tranche": "Ne préparez qu’un chargement et qu’un déchargement par flotte.",
    "flotte_logistique_non_autorisee": "Cette flotte n’est pas disponible pour cet ordre.",
    "cargaison_connue_mp_insuffisante": "La cargaison connue ne contient pas assez de matières premières.",
    "cargaison_pc_insuffisante": (
        "Après un éventuel sondage et le déchargement de MP de la phase 8, la cargaison connue ne contient pas assez "
        "de matières premières pour ces PC."),
    "autorisation_chargement_mp_a_verifier": "L’autorisation de charger sur ce monde sera vérifiée à la résolution.",
    "possession_monde_de_charge_non_etablie": "Le rapport et le brouillon n’établissent pas la possession du monde.",
    "credit_de_recherche_non_publie": (
        "Le crédit déjà acquis ne figure pas dans le rapport. La progression reste à vérifier."),
    "up_au_dela_du_plafond": "L’investissement dépasse les unités nécessaires pour atteindre le plafond.",
    "industrie_monde_non_possede":
        "Ce monde doit être à vous, ou être neutre et recevoir vos populations ce tour.",
    "industrie_si_le_monde_est_pris": "Ces industries ne se feront que si vous prenez le monde à la phase 5.",
    "agrandissement_monde_non_possede": "Le rapport doit confirmer que ce monde vous appartient.",
    "cout_classe_non_publie": "Votre classe ne figure pas dans le rapport. Le coût reste à vérifier.",
    "vi_de_conversion_insuffisants": "Pas assez de VI pour ces conversions avant la phase 7.",
    "budget_apres_surpopulation_a_verifier": (
        "Les pertes possibles à l’ouverture peuvent réduire le budget de production."),
    "quantite_chargement_mp_hors_tranche": (
        "La quantité dépasse la place libre de la flotte ou le stock du monde connus à la phase 13."),
    "monde_a_piller_indisponible": "Ce monde ne peut pas être choisi d’après le rapport.",
    "pillages_multiples_meme_monde": "Ne préparez qu’un ordre de pillage par monde.",
    "pillage_monde_en_recuperation": "Le dernier rapport indique que ce monde ne sera pas rétabli à la phase 16.",
    "meva_flotte_ou_monde_non_autorise": "Flotte ou monde indisponible pour une mise en valeur d’après le rapport.",
    "meva_reservee_a_l_explorateur": "Seul l’Explorateur peut mettre un monde en valeur.",
    "robots_monde_non_possede": "Ce monde ne vous appartient pas d’après le rapport.",
    "robots_reserves_au_robotron": "Seul le Robotron peut construire ou transformer des robots.",
    "robots_monde_humain": (
        "Cet ordre demande un monde peuplé de robots, pas d’humains : robots et humains ne coexistent pas."),
    "robots_attaquent_le_monde": (
        "Ce monde est peuplé d’humains : les robots construits l’attaquent à la phase 5. Un robot tue 4 habitants, 4 "
        "habitants détruisent un robot."),
    "robots_quantite_non_multiple": "Indiquez un nombre de robots pair (VC, VI, VP) ou multiple de 12 (industries).",
    "robots_insuffisants": "Pas assez de robots sur ce monde pour ces transformations.",
    "bombe_ordre_invalide": "La bombe se construit ou se largue sans cible ni quantité.",
    "bombe_flotte_invalide": "Cette flotte n’est pas disponible d’après le rapport.",
    "constructions_de_bombe_multiples": "Une flotte ne construit qu’une bombe par tour.",
    "bombe_deja_transportee": "Cette flotte transporte déjà une bombe : larguez-la avant d’en construire une autre.",
    "bombe_absente": (
        "Cette flotte ne transporte pas de bombe d’après le rapport. Une bombe construite ce tour se largue au tour "
        "suivant."),
    "bombe_flotte_ou_orbite_non_autorisee": "Le monde d’orbite doit être vu à ce tour pour y larguer la bombe.",
    "vc_de_bombe_insuffisants": "Pas assez de VC sur la flotte à la phase 15 : la bombe en coûte 25.",
    "attaque_robots_ordre_invalide": (
        "Indiquez un nombre de robots, sans cible : ils sont lancés sur le monde d’orbite."),
    "attaque_robots_flotte_ou_orbite_non_autorisee": "Flotte ou monde d’orbite indisponible d’après le rapport.",
    "attaque_robots_reservee_au_robotron": "Seul le Robotron peut lancer une attaque de robots.",
    "vc_d_attaque_insuffisants": "Pas assez de VC sur la flotte à la phase 14 : deux robots par VC.",
    "emigration_non_convertis_monde_robotise": (
        "La population de ce monde est faite de robots : émigrez-les avec « Émigrer des robots »."),
    "emigration_robots_monde_humain": "Ce monde est peuplé d’humains : il n’a pas de robots à émigrer.",
    "emigration_robots_monde_non_observe_hors_tranche": (
        "Le monde d’arrivée doit être vu à ce tour, avec sa population, pour y émigrer des robots."),
    "emigration_robots_et_populations_hors_tranche": (
        "Des robots et des populations émigrés vers le même monde s’entre-tueraient : ce cas n’est pas encore "
        "disponible."),
    "emigration_trou_noir_hors_tranche": "L’émigration vers un trou noir n’est pas disponible dans cette partie.",
    "emigration_vers_monde_robotise_hors_tranche": (
        "Ce monde est robotisé : des populations qui y arriveraient combattraient ses robots, ce qui n’est pas encore "
        "disponible."),
    "emigration_non_convertis_insuffisants": (
        "Cette émigration dépasse les non-convertis que le monde garde au pire après la surpopulation d’après le "
        "rapport."),
    "emigration_convertis_insuffisants": (
        "Cette émigration dépasse les convertis que le monde garde au pire après la surpopulation d’après le rapport."),
    "vc_meva_au_dela_des_vc_connus": (
        "La flotte engage plus de VC qu’elle n’en a d’après le rapport et les constructions prévues. Un transfert "
        "peut encore compléter."),
    "cargaison_excedentaire_perdue": (
        "Les vaisseaux restants n’auront pas la place de toute la cargaison : l’excédent sera perdu, réparti entre "
        "les MP, les populations et les robots à bord."),
}
