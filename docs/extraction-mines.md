# T09b2 · Mines ordinaires et durée de possession

Le profil `mines-ordinaires/1` reprend `construction-vaisseaux/1` et ajoute l’extraction ordinaire sur les mondes miniers déjà possédés. `MiningWorld` porte le nombre de tours de possession consécutifs du propriétaire. Les mondes neutres et ceux de capacité zéro gardent le format précédent, sans compteur. Aucun ordre, transfert de propriété ou nouvel écran n’est ajouté.

## Règles et oracles

| Cas | Résultat et source |
| --- | --- |
| Main-d’œuvre attestée | Une MP occupe un habitant. L’extraction est le minimum entre la capacité et les habitants disponibles. R02 § III.1.6, p. 8 donne deux habitants pour une mine de capacité 8, soit 2 MP, puis 11 habitants dont 8 occupés aux industries pour une mine de capacité 5, soit 3 MP. L’appelant de la primitive `settle_ordinary_mine` fournit le nombre d’habitants disponibles. Les dépenses de construction attestées du moteur occupent une personne par UP sans la détruire, R02 §§ IV–IV.1, p. 13–14. |
| Compteur et nouveaux rendements | Le cas imprimé du monde 125 passe de 6 à 7 tours, de capacité 2 à 3, et de stock 5 à 8 dans la même mise au point (R02 § III.1.6, p. 9). Pour une possession continue, on compte un nouveau palier à chaque bloc de sept tours, jusqu’à la capacité 10. Le second palier à 14 est une interprétation de la règle des sept tours, corroborée par la notion de prochaine hausse dans § VI.6.2, p. 34, pas un deuxième exemple chiffré du PDF. La capacité zéro ne déclenche aucun compteur en l’absence de MEVA. Les mondes neutres n’extraient pas. |
| Cadeau ordinaire | Le compteur du donneur ne déclenche pas de hausse au tour du cadeau et ne passe pas au bénéficiaire. Le cadeau remet le compteur à zéro selon F03 R-M08. La capacité déjà gagnée reste. Le cadeau n’extrait pas, même si la croissance demeure possible hors pillage, conformément à A5 et au passage spécifique R02 § VII.3.6, p. 44. La règle est vérifiée en composant les primitives, sans ajouter l’ordre de cadeau. Le crédit particulier des MEVA lors d’un cadeau (§ VI.6.2, p. 34) reste hors tranche. |
| Capture | Aucun gain de population ni extraction le tour de capture, R02 § III.1.5, p. 7 et § VII.4, p. 44. Le profil accepte toujours la capture d’un monde sans mine. Pour une mine positive qui change de propriétaire, il ne déduit pas du cas du cadeau le point de départ du nouveau compteur. Il refuse ce scénario d’arbitrage avant d’établir un résultat officiel. |
| Décompte, rapports et reprise | Une exploitation possédée par un empereur avec 100 habitants, 10 industries dont 7 actives après extraction et une capacité de 2 donne 29 points (R02 § VI.1, p. 27 et T09). Le compteur figure dans les détails de monde uniquement lorsque ce monde est déjà visible au joueur, comme la notation du propriétaire en R02 § III.1.3, p. 7. Le stock extrait ne finance pas rétroactivement la construction du même tour. Des sous-types additifs permettent la reprise SQLite sans changer les représentations des mondes ou rapports anciens. |

Sources effectivement consultées : [R02, PDF du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf) via l’[index Ludimail](https://nebula.ludimail.net/regles/), [F03, FAQ du 1er septembre 2003](https://nebula.ludimail.net/FAQ.html), [déroulement historique H99](https://nebula.ludimail.net/regles/eval.html) et [référence approuvée A5 et T09](reference-jeu-2002.md).

## Garde avant raccordement des situations litigieuses

R02 § III.1.6 retire les habitants ayant accompli des tâches. R02 § VIII.1, p. 47 fait successivement avancer les compteurs, croître la population, extraire la mine et déterminer les industries actives. Ces passages ne précisent pas la disponibilité immédiate des nouveau-nés ni la façon de tenir compte des habitants déjà déplacés. Le raccordement actuel accepte les cas où le résultat est le même avec les deux décomptes. Par exemple, une mine de capacité 3 avec 19 à 21 habitants disponibles produit 3 MP dans tous les cas. Aucun taux ni refus de saisie joueur n’est déduit du stock caché ou des ordres adverses.

Trois cas discriminants à établir avant d’élargir le profil :

- Un monde de 7 habitants passe à 8 et la mine a une capacité de 10. Le nouveau-né peut-il extraire une huitième MP ce tour-là ? Si un habitant a déjà émigré, son départ suffit-il ou occupe-t-il aussi une place de travail parmi les restants ?
- Il y a cinq habitants, une personne a construit et les quatre autres ont extrait. L’unique industrie peut-elle redevenir active au prochain tour dès lors que le stock le permet, ou reste-t-elle inactive parce que personne n’était libre à la mise au point ?
- Une mine déjà ouverte vient d’être capturée. Le compteur du nouveau propriétaire démarre-t-il à zéro, comme pour un cadeau, ou le tour de capture est-il déjà son premier tour de possession ?

En cas de désaccord entre les décomptes, le moteur n’invente ni rendement ni industrie active. Le résultat du tour n’est pas partiellement publié. Les profils antérieurs ne sont pas concernés.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_mining_turn.py -v
PYTHONPATH=src python3 -m unittest discover -s tests -q
```
