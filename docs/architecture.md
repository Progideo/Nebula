# Architecture de départ

Le dépôt contient un paquet Python en disposition `src/`, des tests séparés
et une CI GitHub. Le premier lot n'introduit ni framework web, ni base, ni
service externe. Django et PostgreSQL sont la piste pour le lot web.

## Frontières à respecter

- **Moteur** — recevoir l'état de départ, les ordres figés, la version des
  règles et un aléa contrôlé. Retourner l'état résolu et les événements
  sans effet de bord. Stocker suffisamment d'entrées et de versions pour
  permettre le rejeu.
- **Vues joueur** — construire côté serveur une projection propre au joueur
  à partir des observations autorisées. La carte peut distinguer le présent
  observé du dernier état connu. L'aperçu n'obtient pas l'état caché.
- **Site et arbitre** — gérer comptes, pseudonymes de partie, calendrier,
  dépôt des ordres, décisions arbitre et messagerie autorisée.
- **Exploitation** — persister séparément la clôture, la résolution, la
  publication et les notifications. Prévoir une reprise par étape et tester
  les interruptions et les exécutions concurrentes.

Commencer par la référence 2002 et un petit scénario d'arbitrage de bout
en bout. Définir les frontières dans le code quand une première tranche
réelle les exerce. Éviter les modules vides et les abstractions prématurées.
