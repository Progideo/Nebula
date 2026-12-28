# Préparer une conversion VC→VT vers une autre flotte

Le [brouillon par monde validé](maquettes-nebutil.md) reprend le
[profil M15c](marchand-transformation-vt-flottes.md) dans `/ordres`.
Il propose **Transformer des VC en VT sur une autre flotte** lorsque
la classe marchande est établie dans le rapport et qu’au moins deux
flottes propres y figurent en orbite du même monde. La conversion
sur place reste un choix distinct.

Pour la flotte de départ affichée, la liste ne contient que ses autres
flottes propres publiées dans cette orbite. Une flotte ennemie connue,
une flotte propre dans une autre orbite et une flotte absente du rapport
ne peuvent pas être choisies, même en envoyant directement le formulaire.
La quantité doit être un entier positif. Le brouillon signale une
quantité dépassant le stock connu et rappelle que la capacité restante
sera vérifiée en résolution, sans promettre la conversion.

La ligne reste sous le monde d’orbite. L’aperçu ne change pas les
flottes du rapport et ne crée aucun reçu. Après dépôt explicite, le
résultat reste privé jusqu’à la publication. La cargaison ne suit pas
les vaisseaux transformés. La lecture et la confidentialité du rapport
suivent les mêmes règles que pour les autres ordres.

Les [tests WSGI sur SQLite](../../tests/test_merchant_fleet_conversion_web.py)
vérifient les choix et les refus, la modification d’une quantité
insuffisante, la réouverture du brouillon et le parcours jusqu’à la
publication. Aucun moteur, profil, écran ou chemin HTTP supplémentaire
n’est créé par ce raccord.
