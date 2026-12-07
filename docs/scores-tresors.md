# T09c — Barèmes privés de trésors

Sources effectivement consultées. [Règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), §§ III.6 et VI.3.1, puis [référence approuvée A11](reference-jeu-2002.md#7-écarts-et-décisions-dinterprétation). Les points positifs et négatifs ne sont pas arrondis ni plafonnés par cette primitive.

| Entrée interne déjà vérifiée | Résultat testé |
| --- | --- |
| Nom et adjectif d'un trésor normal, classe du propriétaire | Priorité au trésor le plus recherché, puis à un seul critère correspondant. La malédiction s'ajoute au barème usuel sauf pour l'antiquaire. |
| Type de trésor spécial | Barèmes des diamants, des mangeurs et des tomes. Aucun effet ni score associé à la Chose n'est introduit. |
| Nombre de tomes distincts au dernier tour | Un seul bonus de 500 à 3500, pour toutes les classes, selon A11. |
| Collections recherchées complètes, par nom ou par adjectif | Chaque catégorie rapporte 1500 à l'antiquaire et 500 aux autres classes selon A11. Les deux bonus se cumulent selon [D22](decisions.md#nbl-d22--cumul-des-bonus-de-collection-recherchée-acceptée-le-7-décembre-2026). |
| Famille d'antiquaire détenue au même endroit | Barème par nombre et type de correspondance. Zéro si réunie sur une flotte. |
| Douze trésors distincts ou plus réunis sur un monde d'antiquaire | 100 par tour et 1000 en bonus final dans le cas où un seul musée est possible. |

La tranche ne traite ni la génération, ni les mouvements, ni l'agrégation des inventaires. Pour 24 trésors ou plus sur un monde, elle ne présume pas du cumul de musées. Le cumul des primes finales par nom et par adjectif est calculable séparément à partir de leur complétude, sans l'évaluer sur l'inventaire dans cette tranche. La liste blanche publiée, le classement final et l'attribution officielle des points restent à raccorder après la spécification de l'inventaire et de ses droits de lecture.

## T09c.1 — Points récurrents pour un inventaire prépositionné

Le profil non terminal et optatif `tresors-statiques/1` reprend `renseignements-ali/1`. Seul un instantané privé de confiance fourni à l'ouverture interne de la partie peut prépositionner ces trésors. L'inventaire du nouveau profil est explicite, y compris vide. Les instantanés et résultats des anciens profils ne comportent pas ce champ dans le lot gelé ni dans le point de reprise.

| Source R02 (pages imprimées) | Règle attestée et périmètre du moteur | Oracle dans `tests/test_static_treasures_turn.py` |
| --- | --- | --- |
| III.6, p. 11 | Un trésor est identifié et se trouve sur un monde ou sur une flotte. La possession suit le propriétaire du contenant. Les identifiants de monde et de flotte sont dans deux espaces distincts. | Le monde P rapporte à A et la flotte P à B. Un trésor neutre ne rapporte à personne. |
| III.6, pp. 12–13 | Le barème par classe est récurrent. L'effet maudit s'ajoute au barème ordinaire. Diamants, mangeurs de points et tomes sont distincts des objets ordinaires. | Le motif ordinaire de l'empereur comprend +15 et −5. La statue ancienne rapporte +90 à l'antiquaire. Les points spéciaux valent respectivement +10 (petit diamant) et +30 (tome). Les motifs négatifs restent visibles. |
| V.3, p. 24 et VII.3.6, p. 44 | Aucun encombrement, y compris sur une flotte vide, et le jeu classique prévoit des changements de contenant ou de propriétaire. Ce profil refuse ces effets plutôt que de les résoudre partiellement. | Une flotte neutre vide et stable est admise. Une neutralisation effective, un transfert de coques impliquant une flotte porteuse, un trajet aller-retour et une capture suivie d'un cadeau au propriétaire d'origine sont refusés. |
| VI.3–3.1, pp. 28–29 | Une famille rapporte dès cinq trésors ordinaires partageant nom ou adjectif sur un monde d'antiquaire, pas sur une flotte. Il faut au moins douze trésors quelconques sur un même monde d'antiquaire pour un musée. | Les deux formes de famille et le premier seuil de musée sont refusés. Les seuils inférieurs et une famille à bord sont admis. Aucun calcul ne choisit un cumul. |
| VIII.1, pp. 47–48 | Les points sont décomptés après la mise au point. Le jeu web ne publie que les deux motifs agrégés dans le rapport personnel officiel. | Le tour résolu reste privé avant publication. La page publiée ne montre ni objets, ni motifs adverses. Après réouverture et au tour suivant, les scores s'accumulent sans double résolution. |

Les clés normalisées de nom et d'adjectif sont des données de confiance, pas un catalogue exhaustif ni un début de génération. Le moteur exige des identifiants canoniques triés et distincts, refuse les paires ordinaires répétées et vérifie la multiplicité attestée des objets spéciaux (un par taille de diamant ou mangeur, neuf tomes au plus). Le monde porteur doit être ordinaire. Le contenant est vérifié à chaque phase et à la réouverture suivante. Un ordre de déplacement ou de transfert de vaisseaux impliquant une flotte porteuse est hors tranche même si plusieurs effets de la phase pouvaient s'annuler.

L'inventaire figé fait partie de l'empreinte et du dossier d'arbitrage privé, dont le codec est fermé. Il n'apparaît pas dans le brouillon, la carte, les rapports joueurs, ni l'archive joueur. Le test de non-régression compare à l'empreinte et au contenu SQLite sérialisé capturés sous le profil ALI précédent.

Aucun chargement, déchargement ou déplacement de trésor, aucune génération, aucun calcul des familles, musées ou bonus finaux, aucun classement et aucune règle de la Chose n'est ajouté. L'arbitrage sur le cumul des musées reste ouvert.

## T09c.2 — Cumul des primes finales de collection

La primitive privée reçoit deux états de complétude déjà validés, un pour le
nom recherché et un pour l'adjectif recherché. Les oracles dans
`tests/test_treasure_scores.py` vérifient 0 sans collection, 1500 ou 500 pour
l'une ou l'autre, puis respectivement 3000 ou 1000 pour les deux. Ils
préservent le barème d'une seule catégorie et le refus du cumul de musées.
Aucun profil de partie ne change et cette primitive ne publie ni classement
ni score final.
