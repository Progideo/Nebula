# Flottes neutres armées

Le profil optatif `flottes-neutres-armees/1` prolonge
`enveloppes-protections-neutres/1`. Le neutre ne donne aucun ordre et
ses flottes restent en guerre. Le profil admet des flottes neutres
avec VC ou VT, sans cargaison. Au poids 11, les transferts ordinaires
de VC ou de VT depuis une flotte propre peuvent viser une flotte
neutre dans la même orbite. Les retraits restent planifiés avant les
apports. Le dépôt exige que la cible soit visible dans le rapport
publié. Aucun nouveau formulaire n’est ajouté.

| À la phase de capture | Résultat avant le piratage |
| --- | --- |
| Une flotte neutre reçoit un VC d’une flotte en paix, autour d’un monde peuplé non protégé. | Le neutre est le seul camp en guerre. Il prend le monde et les enveloppes. Le donneur armé reste à son propriétaire. |
| Une flotte neutre et une flotte d’un joueur sont en guerre, autour d’un monde peuplé non protégé. | Le monde et les enveloppes vides deviennent ou restent neutres. Les flottes armées ne changent pas de main. |
| Le monde peuplé a encore un VI ou un VP, ou bien est inhabité. | Le monde protégé reste à son propriétaire, et le monde inhabité reste neutre. Les enveloppes se règlent séparément par D15. |

Le [§ VII.2 et le § VII.4 de R02](https://nebula.ludimail.net/regles/Regles_Nebula.pdf)
(p. 41 et 44 dans la [référence approuvée](../regles/reference-jeu-2002.md)) comptent
le neutre comme camp à part entière. Le [texte historique H99, §§ VII.2–4](https://nebula.ludimail.net/regles/RegleHTML/reghtm-VII.html)
atteste le cas d’un transfert de vaisseaux qui permet au neutre de
disputer ou de prendre un monde. La [FAQ R-L01 à R-L04](https://nebula.ludimail.net/FAQ.html)
confirme les cas de camp unique et de monde inhabité. R02 § VIII.1,
p. 46–47, place le transfert au poids 11 et la capture après les
mouvements. Le neutre n’est ni un destinataire diplomatique ni une
rencontre. La projection n’expose sa flotte qu’aux joueurs qui voient le
monde dans leur rapport.

Le piratage D18 compte les coques neutres dans sa défense et peut
prendre cette flotte après la capture ordinaire. Il ne recommence pas
la capture du monde. Les tirs, embuscades et blocus impliquant ces
flottes conservent leurs gardes actuelles. Les alliances, les cargaisons
neutres et les transferts neutres autres que VC/VT de flotte à flotte
restent hors tranche.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_armed_neutrals_turn.py -v
```
