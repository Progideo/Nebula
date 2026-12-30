"""Les phrases du hall : messages après une action, refus, explications."""


from nebula.comptes.access import INVITE, PER_SITE
from nebula.creation.launch import (
    CRUEL_PLAYERS, MAX_PLAYERS, MAX_TURNS, MAX_WORLDS_PER_PLAYER, MIN_PLAYERS, MIN_TURNS, MIN_WORLDS_PER_PLAYER,
)
from nebula.regles.orders import CRUEL_TURNS
from .lobby_records import LABEL_LIMIT, MAX_DELAY_DAYS, MAX_TURN_DAYS, PSEUDONYM_LIMIT, State


STATES = {State.OPEN: "Inscriptions ouvertes", State.LAUNCHING: "Départ en cours", State.RUNNING: "En cours",
           State.ENDED: "Terminée", State.CANCELLED: "Annulée"}
BLOCKING = ("Une adresse bloquée ne peut plus se connecter, s’inscrire ni recevoir de courriel. Elle est retirée des "
            "parties encore "
             "ouvertes aux inscriptions. Dans une partie déjà lancée, son joueur reste, sans pouvoir donner d’ordres.")
# Ses effets ne sont pas dits, comme dans le règlement de 2002 : les joueurs les découvrent (NBL-D518).
THING = "Ce trésor capricieux agit au hasard, parfois pour le bien de son possesseur, parfois non."
CRUEL_FACTS = (f"{CRUEL_PLAYERS} joueurs, tous Empereurs, {CRUEL_TURNS} tours. "
               "Les départs sont aussi égaux que possible, et les mondes plus peuplés.")
NO_DIPLOMACY = ("Partie sans diplomatie : ni message, ni alliance, ni cadeau, ni carte partagée entre joueurs, et aucune "
                "flotte en paix. L’arbitre, s’il y en a un, reste joignable.")
NOTICES = {
    "inscrit": "Votre inscription est enregistrée.",
    "retire": "Vous n’êtes plus inscrit à cette partie.",
    "reglages": "Les réglages sont enregistrés.",
    "creee": "La partie est créée, et vous en êtes l’arbitre. Invitez maintenant ses joueurs.",
    "creee_publique": "La partie est créée, et vous en êtes l’arbitre. Tous les joueurs peuvent s’y inscrire.",
    "renommee": "Le nom de la partie est enregistré.",
    "depart_change": "Le départ est enregistré. S’il a changé, un courriel prévient les inscrits et les invités.",
    "invites": "Les invitations sont enregistrées. Un courriel part vers chaque nouvel invité, un seul par adresse et "
               "par partie.",
    "joueur_retire": "Le joueur est retiré de la partie. Un courriel le prévient.",
    "readmis": "Ce joueur peut de nouveau s’inscrire.",
    "lancee": "La partie démarre. L’univers est créé dans la minute.",
    "cloture": "La clôture du tour est demandée. Le tour suivant s’ouvre dans quelques minutes au plus.",
    "arbitre_choisi": "L’arbitre est désigné.",
    "chose": "Votre choix pour La Chose est enregistré.",
    "diplomatie": "Votre choix pour la diplomatie est enregistré.",
    "annulee": "La partie est annulée. Un courriel prévient ses joueurs.",
    "archivee": "La partie est archivée. Elle reste lisible dans « Historique ».",
    "desarchivee": "La partie est de nouveau dans les listes.",
    "supprimee": "La partie est supprimée. Ses fichiers sont effacés dans la minute.",
    "admin_ajoute": "Cette adresse est administratrice.",
    "admin_retire": "Cette adresse n’est plus administratrice.",
    "bloquee": "L’adresse est bloquée.",
    "debloquee": "L’adresse est débloquée.",
}
DELETION = {
    "supprimer_administrateur": "Un administrateur ne supprime pas son compte : un autre administrateur doit d’abord "
                                "lui retirer ce droit.",
    "supprimer_en_partie": "Vous jouez une partie en cours : votre compte y tient une place. Il pourra être supprimé "
                           "à la fin de la partie ; d’ici là, écrivez à l’organisateur si vous voulez la quitter.",
    "confirmer": "Cochez la case pour confirmer la suppression.",
}
ERRORS = {
    "pseudonyme": f"Choisissez un pseudonyme de {PSEUDONYM_LIMIT} caractères au plus, sans adresse de courriel.",
    "pseudonyme_pris": "Ce pseudonyme n’est pas disponible pour cette partie.",
    "classes": "Choisissez trois classes différentes.",
    "tour_final": f"Le tour final va de {MIN_TURNS} à {MAX_TURNS}.",
    "minimum": "Ce nombre minimum de joueurs n’est pas possible pour cette partie.",
    "complete": "Cette partie est complète : elle n’accepte plus d’inscription.",
    "trop_tard": "Cette partie a déjà commencé ou n’existe plus.",
    "joueurs": f"Le nombre de joueurs va de {MIN_PLAYERS} à {MAX_PLAYERS}, et le minimum ne dépasse pas le maximum.",
    "duree_du_tour": f"Un tour dure de 1 à {MAX_TURN_DAYS} jours.",
    "debut": f"Choisissez une date de départ à venir, dans moins de {MAX_DELAY_DAYS} jours.",
    "delai": f"Le délai va de 1 à {MAX_DELAY_DAYS} jours.",
    "mondes": f"Il faut de {MIN_WORLDS_PER_PLAYER} à {MAX_WORLDS_PER_PLAYER} mondes par joueur.",
    "nom": f"Donnez à la partie un nom de {LABEL_LIMIT} caractères au plus.",
    "adresses": "Une adresse n’est pas valable : aucune invitation n’est partie.",
    "adresse": "Cette adresse de courriel n’est pas valable.",
    "adresse_bloquee": "Cette adresse est bloquée. Débloquez-la d’abord.",
    "invite_bloque": "Une de ces adresses est bloquée : aucune invitation n’est partie.",
    "trop_d_invitations": f"Le site envoie au plus {PER_SITE[INVITE]} invitations par jour : aucune n’est partie. "
                          "Invitez moins de joueurs, ou attendez demain.",
    "bloquer_administrateur": "Cette adresse est administratrice. Retirez-lui d’abord ce droit.",
    "soi_meme": "Vous ne pouvez pas vous retirer vous-même. Un autre administrateur peut le faire.",
    "effectif_change": "Le nombre d’inscrits vient de changer. Vérifiez-le, puis recommencez.",
    "tour_deja_clos": "Ce tour est déjà clos.",
    "aucun_inscrit": "Il faut au moins un inscrit pour forcer le départ.",
    "classement_absent": "Le classement final de cette partie n’est pas encore enregistré. Réessayez dans quelques "
                         "minutes.",
    "nom_different": "Le nom saisi n’est pas celui de la partie. Rien n’a été supprimé.",
    "arbitre_inscrit": "Cette personne ne peut pas arbitrer la partie : il faut un administrateur qui n’y est pas "
                       "inscrit.",
    "pas_assez": "Le nombre d’inscrits ne permet pas de lancer cette partie.",
}
