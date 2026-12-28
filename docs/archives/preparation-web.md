# Lot 14b · Préparation privée de Nebula

L’écran 07 approuvé dans la PR #31 est accessible avec `create_app(enrollment=inscriptions, preparation=service)`, même sans source de rapports. `/preparation` est une route facultative et privée. Le transport authentifie l’acteur par `REMOTE_USER`. Les attributs de la partie et les dotations sont fournis par le serveur. La version, le mode et les bornes de durée doivent correspondre à ceux annoncés à l’inscription. La Chose reste désactivée.

- L’administrateur peut générer un brouillon à partir des paramètres et de la graine, ajouter ou retirer une liaison réciproque et vérifier la carte. Une retouche invalide les contrôles et les affectations. Une carte échouant aux contrôles reste un brouillon, sans effet sur une partie.
- L’arbitre désigné d’une partie arbitrée peut retenir une préférence par inscrit, choisir un départ, valider les affectations et geler la configuration. L’administrateur de cette partie voit la carte, pas les choix ni la durée finale. Dans les deux modes automatiques, l’administrateur de préparation assume aussi ces opérations initiales, sans créer un rôle d’arbitre. Cette opération ponctuelle ne crée aucun nouvel accord sur les tours. La garde administrative en cas d’ONR ne concerne que la variante automatique correspondante. Les rôles privés restent distincts des comptes d'inscription.
- Une affectation en double, un pseudonyme retenu en conflit ou égal à un identifiant de compte privé, ou un dossier dont les inscriptions ont changé ne peut pas être gelé. Les validations et modifications portent sur une révision exacte, lue et protégée dans la session. Le numéro de dernier tour, calculé par `freeze_start`, n’apparaît qu’au rôle habilité à geler, après gel.

Sources : maquette 07 approuvée dans la PR #31, [R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), §§ III.1.2 et III.2–3 pour les mondes, § VIII, p. 48 pour l’affectation et la durée finale, [NBL-D03, D04 et D06](../decisions/README.md), [carte de brouillon](carte-brouillon.md), [tour zéro](tour-zero.md) et [inscription](inscription-web.md). Les six sauts ordinaires entre deux départs sont une convention classique du projet, non une distance tirée du PDF de règles.

## Stockage et séparation du lancement

`DurablePreparation.create(inscriptions, settings, administrators=…, referee=…)` ajoute deux tables au fichier SQLite de l’inscription. `DurablePreparation.reopen(inscriptions)` reprend le brouillon, le dernier état de contrôle et les affectations. Le journal privé conserve la révision, l’acteur et l’action. La validation utilise le contenu exact de la capture d’inscription. Le gel compare à nouveau cette capture et met à jour le dossier et le verrouillage des inscriptions **dans la même transaction**. Une écriture interrompue ne laisse pas les inscriptions verrouillées sans dossier.

`frozen_dossier(actor)` est une lecture de confiance réservée au rôle habilité à geler dans le mode choisi. Elle reconstitue le `StartDossier` privé à partir des entrées immuables, vérifie le numéro final conservé et ne publie rien. Ce dossier peut fournir les entrées de `provision_pilot` dans une autre opération explicitement autorisée. Il ne doit pas servir directement de source de rapports au site. Ce lot n’ajoute ni endpoint de lancement ou de publication, ni écriture dans une base de partie jouée, ni envoi de notification.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_preparation_web.py -v
PYTHONPATH=src python3 -m unittest discover -s tests -q
```
Les dotations sont lisibles séparément. Après un contrôle réussi, la comparaison C1–C4 agrège les mondes ordinaires, industries et capacités minières par distance sans téléportation. Elle n’affiche ni comptes ni durée. Une retouche retire cette projection jusqu’au contrôle suivant. Ce tableau est descriptif et ne fixe pas de seuil d’équilibrage.
