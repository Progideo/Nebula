"""Le message montré après une action du joueur, par code."""

from html import escape
from typing import Optional

from nebula.partie.annexes import MAX_CELL, MAX_REPLIES, MAX_SHEETS
from .page_frame import banner


NOTICES = {
    "ajoute": ("ok", "Ordre ajouté au brouillon."), "modifie": ("ok", "Ordre modifié."),
    "deja": ("ok", "Cet ordre était déjà dans votre liste. Rien n’a été ajouté."),
    "place": ("ok", "Carte enregistrée : elle garde cette disposition."),
    "plan": ("ok", "La carte est de nouveau disposée automatiquement."),
    "enleve": ("ok", "Ordre retiré du brouillon."), "note": ("ok", "Note enregistrée."),
    "ecarte": ("ok", "Rappel écarté pour ce tour."), "envoye": ("ok", "Ordres envoyés."),
    "reponse": ("ok", "Réponse remise à l’arbitre."),
    "trop_reponses": ("blocking", f"Vous avez déjà envoyé {MAX_REPLIES} réponses à l’arbitre en 24 heures."),
    "declare": ("ok", "Déclarations ajoutées au brouillon."), "message": ("ok", "Message anonyme remis."),
    "montree": ("ok", "Ce joueur voit maintenant votre carte. Vous pouvez arrêter quand vous voulez."),
    "cachee": ("ok", "Ce joueur ne voit plus votre carte."),
    "fiche": ("ok", "Fiche envoyée. Ce joueur la trouvera dans ses messages."),
    "posee": ("ok", "Fiche ajoutée à votre carte."), "otee": ("ok", "Fiche retirée de votre carte."),
    "trop_fiches": ("blocking", f"Vous avez déjà envoyé {MAX_SHEETS} fiches en 24 heures."),
    "fichier": ("ok", "Fichier chargé."), "retire": ("ok", "Fichier supprimé."),
    "revision": ("blocking", "Le brouillon a changé entre-temps, dans un autre onglet peut-être. L’ordre n’a pas été "
                             "enregistré : vérifiez la liste, puis recommencez."),
    "indisponible": ("blocking", "Cet ordre n’est pas possible d’après votre rapport. Rien n’a été enregistré."),
    "case_prise": ("blocking", "Cette case est déjà occupée par un autre monde. Rien n’a été déplacé."),
    "case_invalide": ("blocking", f"La colonne et la ligne sont des nombres entiers de −{MAX_CELL} à {MAX_CELL}. "
                                  "Rien n’a été déplacé."),
    "saisie": ("blocking", "Saisie incomplète ou invalide. Rien n’a été enregistré."),
    "clos": ("blocking", "Le tour est clos : les ordres ne peuvent plus changer."),
    "introuvable": ("condition", "Aucun monde, aucune flotte ni aucun trésor connu ne correspond à cette recherche."),
    "vide": ("blocking", "Votre brouillon est vide : cochez la confirmation pour envoyer zéro ordre."),
    "plein": ("blocking", "Votre carnet est plein : supprimez d’abord des notes ou des fichiers."),
    "perime": ("blocking", "La page était périmée. Recommencez."),
    "illisible": ("blocking", "Ce fichier n’est ni un NBT, ni un NBA, ni un texte lisible de moins de 1 Mo."),
    "legacy": ("ok", "Mode Legacy : vos ordres s’écrivent dans ce texte. Vos ordres déjà préparés y sont."),
    "formulaires": ("ok", "Mode formulaires. Vos ordres préparés sont conservés."),
    "texte": ("ok", "Texte enregistré. Il reste à envoyer vos ordres."),
    "texte_partiel": ("condition", "Texte enregistré, mais certaines lignes ne sont pas dans vos ordres."),
    "formulaires_partiel": ("condition", "Mode formulaires. Les lignes refusées restent dans le texte du mode Legacy, "
                                          "pas dans vos ordres."),
    "importe": ("ok", "Fichier importé. Il reste à envoyer vos ordres."),
    "importe_partiel": ("condition", "Fichier importé, mais certaines lignes ne sont pas dans vos ordres."),
    "texte_illisible": ("blocking", "Ce fichier n’est pas un texte d’ordres lisible. Rien n’a changé."),
    "texte_long": ("blocking", "Ce texte est trop long. Rien n’a été enregistré."),
    "texte_tour": ("blocking", "Un nouveau tour a été publié : ce texte n’a pas été enregistré. Copiez ce que vous "
                               "voulez garder."),
    "texte_change": ("blocking", "Vos ordres ont changé entre-temps, dans un autre onglet peut-être. Votre texte est "
                                 "encore ici, non enregistré : enregistrez-le de nouveau pour qu’il remplace ces "
                                 "ordres."),
    "trop": ("blocking", "Vous avez déjà envoyé dix messages anonymes en 24 heures."),
}


def notice(code: Optional[str], what: str = "") -> str:
    if code not in NOTICES:
        return ""
    tone, text = NOTICES[code]
    return banner(tone, escape(text), escape(what), role="status")
