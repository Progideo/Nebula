# Préparer une conversion VI ou VP en VT

Le [brouillon par monde validé](maquettes-nebutil.md) reprend les deux
actions du [profil M15d](marchand-transformation-vt-mondes.md), sans nouvel écran.
Pour un marchand identifié dans son rapport, la liste de destination contient
uniquement ses flottes publiées dans l’orbite du monde source. La même vérification
s’applique aux requêtes envoyées directement. Le formulaire exige une quantité
entière et positive et ne calcule pas le stock futur.

Sur un monde neutre, inscrire une conversion ne suffit pas. Le brouillon doit
aussi établir une acquisition possible par émigration au poids 5. L’aperçu
signale que la possession et le stock seront contrôlés au poids 11. Il ne
confirme ni acquisition ni transformation. Les champs, les choix et les
diagnostics ne consultent aucun état non publié.

Les [tests WSGI sur SQLite](../../tests/test_merchant_world_conversion_web.py)
couvrent les deux actions, le contrôle de la destination, le profil précédent,
le changement de quantité après réouverture, le cas conditionnel d’émigration,
puis le dépôt explicite et la publication privée du résultat.
