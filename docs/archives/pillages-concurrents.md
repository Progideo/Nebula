# D20 · Priorité des pillages simultanés

Dans le profil optatif `pillages-concurrents/1`, qui prolonge
`cargaison-changement-proprietaire/1`, les droits du propriétaire courant
et du Pirate évincé sont évalués après capture sur le même état, avant
toute perte par pillage. Le Pirate doit avoir possédé le monde à
l’ouverture et avoir été déclaré pilleur par son nouveau propriétaire.
Un monde qui n’a pas récupéré ne peut pas être pillé. Les ordres de
pillage sont toujours uniques par auteur et monde.

Après ce filtre, [D20](../decisions/captures.md#nbl-d20--priorité-des-pillages-simultanés-acceptée-le-7-décembre-2026)
donne une chance égale à chaque candidat lorsqu’ils sont plusieurs.
Le moteur trie les mondes puis, pour chacun, les candidats par pseudonyme
et utilise la valeur du tirage comme index dans cette liste. La clé est
`(partie, tour, "16", "priorite_pillage", monde, 0)` et la borne est le
nombre de candidats. À valeur de tirage identique, changer les identifiants
d’ordre ou leur rang de saisie ne peut pas changer le gagnant. Le tirage
est privé et appartient au lot et au rejeu existants. Avec zéro ou un
candidat, cette clé n’est pas consommée.

Seul l’ordre prioritaire applique le pillage et son barème. Par exemple,
si un Pirate perd un monde de 31 habitants au bénéfice d'un autre Pirate
qui l'a déclaré pilleur, chacun peut déposer son propre ordre. Une seule
perte de 10 habitants laisse 21 habitants et n’incrémente le compteur
mondial qu’une fois. Le premier pillage vaut 80 points, attribués au seul
Pirate tiré au sort. Si le propriétaire courant appartient à une autre
classe et l’emporte, il paie son malus ordinaire de 40 points. Dans
les rapports, chacun ne reçoit que le statut de son propre ordre.
L’identité du concurrent, sa priorité et le tirage ne sont pas publiés.
Le monde ne devient observable qu’aux conditions habituelles de visibilité.

[R02](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § V.2, p. 23,
§ VI.2.1, p. 28, et § VIII.1, p. 46–47, définit les droits, le délai et
la phase. La [FAQ Ludimail](https://nebula.ludimail.net/FAQ.html), R-M09
et O-02, ainsi que [l’exemple de la déclaration de pilleur](https://nebula.ludimail.net/regles/pilleur.htm),
montrent des conditions mais pas de concurrence entre deux ordres
admissibles. Le tirage et l’exécution unique relèvent de D20, sans
modification des profils précédents.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_contested_plunder_turn.py -v
```
