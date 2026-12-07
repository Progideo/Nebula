"""Transport du brouillon privé. Aucun endpoint de lancement ni de publication."""

from hmac import compare_digest, digest
from json import dumps

from ._draft_web import _body, _number
from ._preparation_html import preparation_html
from .galaxy import GalaxySpec
from .preparation import InvalidPreparation, PreparationConflict, StartingSelection
from .publication import PlayerAccessDenied
from .turns import Role


_ADMIN = frozenset(("generer", "retoucher", "verifier"))
_FINALIZE = frozenset(("valider", "geler"))
_COMMON = {"operation", "revision", "jeton"}
_OPTIONS = {
    "generer": {"largeur", "hauteur", "mondes", "departs", "trous", "densite", "graine"},
    "retoucher": {"premier", "second", "liaison"},
    "verifier": set(),
    "geler": {"inscriptions"},
}


def _token(secret, actor, game, revision, operation, enrollments):
    payload = dumps(("nebula/preparation/1", actor, game, revision, operation, enrollments),
                    separators=(",", ":")).encode("ascii")
    return digest(secret, payload, "sha256").hex()


def _render(view, route, secret, actor, error=None):
    def ticket(operation):
        ref = view.enrollment_ref if operation in _FINALIZE else None
        return _token(secret, actor, view.game, view.revision, operation, ref)
    return preparation_html(view, route, ticket, error)


def preparation_page(environ, source, actor, route, secret):
    if environ.get("QUERY_STRING"):
        raise PlayerAccessDenied()
    view = source.read(actor)
    if environ["REQUEST_METHOD"] != "POST":
        return "200 OK", _render(view, route, secret, actor), None
    fields = _body(environ, max_fields=52)
    if not _COMMON.issubset(fields):
        raise PlayerAccessDenied()
    op = fields["operation"]
    if not (op in _ADMIN and view.role is Role.ADMINISTRATOR or op in _FINALIZE and view.can_finalize):
        raise PlayerAccessDenied()
    revision = _number(fields["revision"])
    ref = fields.get("inscriptions") if op in _FINALIZE else None
    expected = _token(secret, actor, view.game, revision, op, ref)
    if not compare_digest(expected.encode("ascii"), fields["jeton"].encode("utf-8")):
        raise PlayerAccessDenied()
    try:
        if revision != view.revision or view.sealed or op in _FINALIZE and ref != view.enrollment_ref:
            raise PreparationConflict()
        fields_expected = _OPTIONS.get(op)
        if op == "valider":
            fields_expected = {"inscriptions"} | {f"{key}{i}" for key in ("choix", "depart")
                                                  for i in range(1, view.registered + 1)}
        if fields.keys() != _COMMON | fields_expected:
            raise PlayerAccessDenied()
        if op == "generer":
            spec = GalaxySpec(*(_number(fields[name]) for name in ("largeur", "hauteur", "mondes", "departs", "trous", "densite")))
            source.generate(actor, spec, _number(fields["graine"]), expected_revision=revision)
        elif op == "retoucher":
            if fields["liaison"] not in {"ajouter", "retirer"}:
                raise PlayerAccessDenied()
            source.retouch(actor, fields["premier"], fields["second"], add=fields["liaison"] == "ajouter",
                           expected_revision=revision)
        elif op == "verifier":
            source.verify(actor, expected_revision=revision)
        elif op == "valider":
            picks = tuple(StartingSelection(_number(fields[f"choix{i}"]), fields[f"depart{i}"])
                          for i in range(1, view.registered + 1))
            source.validate(actor, picks, expected_revision=revision, enrollment_ref=ref)
        else:
            source.freeze(actor, expected_revision=revision, enrollment_ref=ref)
    except PreparationConflict:
        return "409 Conflict", _render(source.read(actor), route, secret, actor,
                                       "La préparation a changé. Vérifiez la version de la carte et des inscriptions."), None
    except InvalidPreparation:
        return "400 Bad Request", _render(source.read(actor), route, secret, actor,
                                         "La préparation n’a pas été modifiée. Vérifiez la carte ou les affectations."), None
    return "303 See Other", "", route
