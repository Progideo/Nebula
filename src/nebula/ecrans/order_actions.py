"""Ajouter, modifier ou enlever un ordre du brouillon, puis envoyer le brouillon."""

from typing import Optional

from nebula.partie.annexes import AnnexError
from nebula.partie.drafts import DraftRevisionConflict, DraftUnavailable
from nebula.partie.order_families import world_of
from nebula.partie.publication import PublishedTreasureReport
from nebula.partie.turn_records import TurnFlowError
from nebula.regles.orders import Order, RouteOrder
from . import board_pages as pages
from .answers import Answer, go
from .desk import Desk
from .desks import Desks
from .draft_web import _number, command


def change_draft(desks: Desks, desk: Desk, form: dict[str, str], target: str, extra: dict) -> Answer:
    if not desk.open:
        return go(target, **extra, avis="clos")
    row = next((o for o in desk.draft.orders if o.id == form.get("ordre")), None)
    subject, pieces = form.get("sujet"), getattr(desk.report, "own_treasures", ())
    place = None if row is None else world_of(desk.view, row, pieces, desk.report.foreign_fleets)
    same = _repeated(desk, form)
    try:
        order = same or command(form, desk.view, desk.account, desk.profile, desks.drafts, **_treasures(desk))
    except (DraftRevisionConflict, DraftUnavailable, ValueError, KeyError) as error:
        code = ("revision" if isinstance(error, DraftRevisionConflict) else
                "indisponible" if isinstance(error, DraftUnavailable) else "saisie")
        if place is None and subject is not None:  # Revenir là où l'ordre se préparait.
            place = (subject if any(w.id == subject for w in desk.view.worlds) else
                     next((f.world for f in desk.view.own_fleets if f.id == subject), None))
    else:
        code = "deja" if same else {"ajouter": "ajoute", "modifier": "modifie"}.get(form["operation"], "enleve")
        if order is not None:
            place = world_of(desk.view, order, pieces, desk.report.foreign_fleets)
    fait = {"modifie": form.get("ordre"), "deja": same and same.id}.get(code)
    if code == "ajoute":  # Un ordre ajouté est le dernier de la liste.
        fait = desks.drafts.peek(desk.account, desk.view).orders[-1].id
    if not target.endswith("/carte") or extra:
        return go(target, **extra, avis=code, fait=fait if target.endswith("/carte") else None)
    fleet = subject if any(f.id == subject for f in desk.view.own_fleets) else None
    return go(target, monde=place, flotte=fleet, avis=code, fait=fait)


def _repeated(desk: Desk, form: dict[str, str]) -> Optional[Order]:
    """Le même ordre sans quantité, déjà préparé : le répéter ne peut rien ajouter et bloquerait souvent l'envoi."""
    if form.get("operation") != "ajouter" or form.get("quantite") or {"chemin", "nom"} & form.keys():
        return None
    wanted = form.get("action"), form.get("sujet"), form.get("cible") or None
    return next((o for o in desk.draft.orders if o.amount is None and not isinstance(o, RouteOrder)
                 and (o.action.value, o.subject, o.target or None) == wanted), None)


def _treasures(desk: Desk) -> dict:
    report = desk.report if type(desk.report) is PublishedTreasureReport else None
    return dict(foreign_fleets=desk.report.foreign_fleets, recipients=desk.recipients, treasure_report=report,
                treasure_active=report is not None, own_role=desk.context.own_role)


def send_orders(desks: Desks, desk: Desk, form: dict[str, str]) -> Answer:
    route = f"{desk.base}/envoi"
    if desk.context is None:
        return go(f"{desk.base}/carte", avis="clos")
    if (form.keys() - {"confirmer_vide"} != {"rapport", "tour", "revision", "jeton"}
            or _number(form["rapport"]) != desk.view.turn or _number(form["tour"]) != desk.context.number):
        return go(route, avis="perime")
    try:
        draft = desks.drafts.checked(desk.account, desk.view, revision=_number(form["revision"]), token=form["jeton"])
    except DraftRevisionConflict:
        return go(route, avis="revision")
    if not draft.orders and form.get("confirmer_vide") != "oui":
        return go(route, avis="vide")
    try:
        result = desks.source.submit(desk.account, desk.context.number, draft.orders)
    except TurnFlowError as error:
        if error.args not in (("depot_tardif",), ("tour_gele",)):
            raise DraftUnavailable() from error
        return go(route, avis="clos")
    if result.receipt is None:
        return "422 Unprocessable Entity", pages.send_page(desk, None, result.review), None
    try:  # L'envoi est reçu : un carnet en panne ne doit pas le nier.
        desks.annexes.mark(desk.account, desk.view.game, "envoi", str(desk.context.number), str(draft.revision))
    except AnnexError:
        pass
    return go(route, avis="envoye")
