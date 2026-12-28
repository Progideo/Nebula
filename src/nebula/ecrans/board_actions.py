"""Les petites actions d’un joueur : notes, places sur la carte, rappels, fiches, messages, partage de carte."""

from dataclasses import replace
from typing import Optional

from nebula.partie.annexes import PlayerNote, WorldNote
from nebula.partie.drafts import DraftUnavailable
from nebula.partie.publication import PlayerAccessDenied
from nebula.regles.orders import Order
from . import board_pages as pages
from .board_map import Scene
from .desk import Desk
from .desks import Desks
from .draft_web import _number
from .legacy_orders import MODE
from .map_page import can_place
from .map_places import arranged, placed, read_cell
from .rival_html import read_grants
from .sheets import sendable


Form = dict[str, str]
Done = tuple[Optional[str], dict]  # Code du message à montrer, et ce qui s'ajoute à l'adresse de retour.


class Actions:
    """Une méthode par adresse de `table`. Chacune vérifie le jeton du formulaire avant d'écrire."""

    def __init__(self, desks: Desks):
        self._source, self._drafts, self._annexes, self._check = desks.source, desks.drafts, desks.annexes, desks.check
        self.table = {
            "/carte/note": self._world_note,
            "/carte/placer": self._place,
            "/carte/ecarter": self._dismiss,
            "/carte/mode": self._choose_mode,
            "/joueurs/note": self._player_note,
            "/joueurs/declarer": self._declare,
            "/carte/envoyer": self._send_sheet,
            "/messages/fiche": self._keep_sheet,
            "/messages/arbitre": self._answer_referee,
            "/messages/anonyme": self._send_anonymous,
            "/equipe/partager": self._share_map,
            "/fichiers/retirer": self._remove_file,
        }

    def _world_note(self, desk: Desk, form: Form) -> Done:
        self._check(desk, form, "note")
        world = form["monde"]
        if not any(w.id == world for w in desk.view.worlds):
            raise PlayerAccessDenied()
        note = replace(desk.world_notes.get(world, WorldNote()), text=form.get("texte", "").strip(),
                       home=form.get("depart") == "oui")
        self._annexes.save_note(desk.account, desk.view.game, "monde", world, note)
        return "note", {"monde": world}

    def _place(self, desk: Desk, form: Form) -> Done:
        """Garde toute la carte telle qu'elle est dessinée, avec ce monde sur la case choisie."""
        self._check(desk, form, "placer")
        if "places" in form:
            parts = (part.split(":") for part in form["places"].split())
            spots = {ident: read_cell({"x": x, "y": y}) for ident, x, y in parts}
            notes = arranged(Scene(desk.view, notes=desk.world_notes), spots)
            self._annexes.place_worlds(desk.account, desk.view.game, _spots(notes))
            return "place", {"placer": "oui"}
        world = form["monde"]
        places = {}
        if form.get("automatique") != "oui":
            if not can_place(desk, world):
                raise PlayerAccessDenied()
            scene = Scene(desk.view, notes=desk.world_notes)
            places = _spots(placed(scene, world, read_cell(form)))
        self._annexes.place_worlds(desk.account, desk.view.game, places)
        return "place" if places else "plan", {"placer": form["monde"] or "oui"}

    def _dismiss(self, desk: Desk, form: Form) -> Done:
        self._check(desk, form, "ecarter")
        kind = f"ecarte:{desk.view.turn}"
        if "lieu" in form:  # « Rien à faire ici » : tous les rappels de ce monde, puis le suivant (NBL-D497).
            if not desk.open or form.get("tour") != str(desk.view.turn):
                # Page d'un tour passé : le nouveau tour garde ses rappels.
                return "perime", {}
            for mark in [r.key for r in desk.reminders if r.world == form["lieu"]]:
                self._annexes.mark(desk.account, desk.view.game, kind, mark, "1")
            return "ecarte", {"monde": desk.next_world(form["lieu"]) or form["lieu"]}
        key = form["cle"]
        for mark in ([key] if key else desk.dismissed):
            self._annexes.mark(desk.account, desk.view.game, kind, mark, "1" if key else None)
        return ("ecarte" if key else None), {}

    def _choose_mode(self, desk: Desk, form: Form) -> Done:
        """Le brouillon ne change pas : seule change la façon de l'écrire (NBL-D505)."""
        self._check(desk, form, "mode")
        legacy = form["mode"] == MODE
        self._annexes.mark(desk.account, desk.view.game, "saisie", "mode", MODE if legacy else None)
        return "legacy" if legacy else "formulaires", {"voir": "ordres"}

    def _player_note(self, desk: Desk, form: Form) -> Done:
        self._check(desk, form, "note")
        if form["joueur"] not in pages.known_players(desk):
            raise PlayerAccessDenied()
        level = lambda name: _number(form[name], digits=2) if form.get(name) else None
        self._annexes.save_note(desk.account, desk.view.game, "joueur", form["joueur"], PlayerNote(
            form.get("classe") or None, form["confiance"], level("att"), level("def"), form.get("texte", "").strip()))
        if desk.diplomacy:
            self._annexes.mark(desk.account, desk.view.game, "accord", form["joueur"], read_grants(form))
        return "note", {"joueur": form["joueur"], "voir": "notes"}

    def _declare(self, desk: Desk, form: Form) -> Done:
        self._check(desk, form, "declarer")
        name = form["joueur"]
        if not desk.open:
            return "clos", {}
        offered = {c.action for c in desk.offers(None) if name in c.targets}
        if not offered >= set(pages.DECLARE_ALL):
            raise DraftUnavailable()
        draft = desk.draft
        for action in pages.DECLARE_ALL:
            if not any(o.action is action and o.target == name for o in draft.orders):
                draft = self._drafts.change(
                    desk.account, desk.view, revision=draft.revision, token=draft.token, operation="ajouter",
                    order=Order("en-attente", desk.view.player, action, desk.view.player, name))
        return "declare", {"joueur": name, "voir": "ordres"}

    def _send_sheet(self, desk: Desk, form: Form) -> Done:
        self._check(desk, form, "fiche")
        name, world = form["joueur"], next((w for w in desk.view.worlds if w.id == form["monde"]), None)
        if not desk.may_talk or world is None or not sendable(world):
            raise PlayerAccessDenied()
        self._source.authorize_exchange(desk.account, (name,))  # Joueurs qui se sont rencontrés seulement.
        self._annexes.send_sheet(desk.account, desk.view.game, name, world.id, desk.view.turn)
        return "fiche", {"monde": world.id}

    def _keep_sheet(self, desk: Desk, form: Form) -> Done:
        self._check(desk, form, "fiche")
        keep = form["operation"] == "ajouter"
        sheet = next((s for s in desk.sheets if s.id == _number(form["fiche"])), None)
        if sheet is None or not keep and form["operation"] != "retirer":
            raise PlayerAccessDenied()
        self._annexes.keep_sheet(desk.view.game, desk.view.player, sheet.id, keep)
        return "posee" if keep else "otee", {}

    def _answer_referee(self, desk: Desk, form: Form) -> Done:
        """Un joueur répond à l'arbitre (NBL-D500), ou lui écrit le premier dans une partie sans diplomatie."""
        self._check(desk, form, "arbitre")
        self._annexes.answer_referee(desk.view.game, desk.view.player, form["message"],
                                     first=desk.may_write_referee)
        return "reponse", {}

    def _send_anonymous(self, desk: Desk, form: Form) -> Done:
        self._check(desk, form, "anonyme")
        if not desk.may_talk:
            raise PlayerAccessDenied()
        # Joueurs qui se sont rencontrés seulement.
        self._source.authorize_exchange(desk.account, (form["destinataire"],))
        self._annexes.send_anonymous(desk.account, desk.view.game, form["destinataire"], form["message"])
        return "message", {}

    def _share_map(self, desk: Desk, form: Form) -> Done:
        self._check(desk, form, "equipe")
        name, show = form["joueur"], form["operation"] == "montrer"
        if desk.archive is not None or not show and form["operation"] != "arreter":
            raise PlayerAccessDenied()
        if show:
            self._source.authorize_exchange(desk.account, (name,))  # Joueurs qui se sont rencontrés seulement.
        self._annexes.mark(desk.account, desk.view.game, "partage", name, "oui" if show else None)
        return "montree" if show else "cachee", {}

    def _remove_file(self, desk: Desk, form: Form) -> Done:
        self._check(desk, form, "fichier")
        self._annexes.remove_file(desk.account, form["id"])
        return "retire", {}


def _spots(notes: dict[str, WorldNote]) -> dict[str, tuple[int, int]]:
    return {ident: (note.x, note.y) for ident, note in notes.items() if note.x is not None}
