"""Enregistrer, importer et exporter le texte des ordres en mode Legacy (NBL-D505)."""

from re import sub
from unicodedata import normalize

from nebula.partie.drafts import DraftRevisionConflict, DraftUnavailable
from nebula.partie.nbt import decode
from .answers import Answer, download, go
from .desk import Desk
from .desks import Desks
from .draft_web import _body, _number
from .legacy_orders import MAX_TEXT, read_text, with_shortcuts
from .map_page import desk_page
from .uploads import multipart

SAVE, IMPORT, EXPORT = "/carte/texte", "/carte/importer", "/carte/exporter"
POSTS = frozenset((SAVE, IMPORT, EXPORT))
_BODY_LIMIT = 1 << 22  # Un caractère accentué du texte prend jusqu'à neuf octets dans un formulaire.
_NEXT = {"envoi": "/envoi", "simulation": "/simulation"}


def legacy_post(desks: Desks, desk: Desk, environ) -> Answer:
    if environ["PATH_INFO"] == IMPORT:
        try:
            form = {name: decode(raw) for name, (_, raw) in multipart(environ).items()}
        except (ValueError, KeyError):  # `NbtError` compris : fichier trop gros ou binaire.
            return go(f"{desk.base}/carte", voir="ordres", avis="texte_illisible")
        text, done = form.pop("fichier", ""), "importe"
        if "[GENERAL]" in text or not text.strip():  # Un NBT est un compte rendu, pas un fichier d'ordres.
            return go(f"{desk.base}/carte", voir="ordres", avis="texte_illisible")
        if len(text) > MAX_TEXT:
            return go(f"{desk.base}/carte", voir="ordres", avis="texte_long")
    else:
        form = _body(environ, max_fields=16, limit=_BODY_LIMIT)
        text, done = form.pop("texte", "").replace("\r\n", "\n").replace("\r", "\n"), "texte"
        if environ["PATH_INFO"] == EXPORT:
            return _exported(desk, text)
    return _save(desks, desk, form, text, done)


def _exported(desk: Desk, text: str) -> Answer:
    """Le texte de l'écran, enregistré ou non. La marque UTF-8 et les fins de ligne servent au Bloc-notes de Windows."""
    game = sub(r"[^A-Za-z0-9]+", "-", normalize("NFKD", desk.view.game).encode("ascii", "ignore").decode()).strip("-")
    turn = desk.view.turn + 1 if desk.context is None else desk.context.number
    return download(f"ordres-{game or 'partie'}-T{turn:02d}.txt", "\ufeff" + text.replace("\n", "\r\n"))


def _save(desks: Desks, desk: Desk, form: dict[str, str], text: str, done: str) -> Answer:
    """Les ordres compris remplacent le brouillon d'un coup. Un refus remontre le texte du joueur."""
    if len(text) > MAX_TEXT or "\0" in text:
        return _typed(desks, desk, text[:MAX_TEXT].replace("\0", ""), "texte_long")
    if not desk.open:
        return _typed(desks, desk, text, "clos")
    if _number(form.get("rapport", "")) != desk.view.turn:
        return _typed(desks, desk, text, "texte_tour")
    text = with_shortcuts(desk, text)
    read = read_text(desk, text)
    try:
        desks.drafts.change(desk.account, desk.view, revision=_number(form.get("revision", "")),
                            token=form.get("jeton", ""), operation="remplacer", orders=read.orders)
    except (DraftRevisionConflict, DraftUnavailable):
        return _typed(desks, desk, text, "texte_change")
    desks.annexes.save_order_text(desk.account, desk.view.game, desk.view.turn, text)
    onward = form.get("suite", "")
    if onward == "formulaires":
        desks.annexes.mark(desk.account, desk.view.game, "saisie", "mode", None)
        done = "formulaires"
    if onward in _NEXT:
        return go(f"{desk.base}{_NEXT[onward]}")
    if read.problems:
        done += "_partiel"
    return go(f"{desk.base}/carte", monde=form.get("monde") or None, voir="ordres", avis=done)


def _typed(desks: Desks, desk: Desk, text: str, code: str) -> Answer:
    fresh = desks.desk(desk.base, desk.account)  # Le brouillon a pu changer depuis le début de la demande.
    fresh.typed, fresh.legacy = text, True
    return desk_page(fresh, {"voir": "ordres"}, code)
