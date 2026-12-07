"""Transport d'inscription, séparé de la préparation privilégiée."""

from hmac import compare_digest, digest
import json
from typing import Protocol

from ._draft_web import _body, _number
from ._enrollment_html import render_enrollment
from .enrollment import EnrollmentConflict, EnrollmentView, InvalidEnrollment, RecordedPreferences
from .publication import PlayerAccessDenied
from .start_setup import EntryChoice


_FIELDS = {"jeton", "revision"} | {f"{key}{rank}" for key in ("classe", "pseudonyme", "duree")
                                 for rank in (1, 2, 3)}


class EnrollmentSource(Protocol):
    def read(self, account: str) -> EnrollmentView:
        ...

    def save(self, account: str, choices: tuple[EntryChoice, ...], *,
             expected_revision: int) -> RecordedPreferences:
        ...


def _token(secret, account, game, revision):
    data = json.dumps(("nebula/inscription/1", account, game, revision), separators=(",", ":")).encode("ascii")
    return digest(secret, data, "sha256").hex()


def _render(view, secret, account, route, error=None):
    revision = 0 if view.latest is None else view.latest.revision
    token = _token(secret, account, view.config.game, revision) if not view.sealed else ""
    return render_enrollment(view, route, revision, token, error)


def enrollment_page(environ, source: EnrollmentSource, account: str, route: str, secret: bytes):
    if environ.get("QUERY_STRING"):
        raise PlayerAccessDenied()
    view = source.read(account)
    if environ["REQUEST_METHOD"] != "POST":
        return "200 OK", _render(view, secret, account, route), None
    fields = _body(environ, max_fields=len(_FIELDS), allow_blank=True)
    if fields.keys() != _FIELDS:
        raise PlayerAccessDenied()
    revision = _number(fields["revision"], digits=19)
    expected = _token(secret, account, view.config.game, revision)
    if not compare_digest(fields["jeton"].encode("utf-8"), expected.encode("ascii")):
        raise PlayerAccessDenied()
    try:
        choices = tuple(EntryChoice(fields[f"classe{i}"], fields[f"pseudonyme{i}"],
                                    _number(fields[f"duree{i}"], digits=19)) for i in (1, 2, 3))
    except ValueError:
        return "400 Bad Request", _render(source.read(account), secret, account, route, "invalid"), None
    try:
        source.save(account, choices, expected_revision=revision)
    except InvalidEnrollment:
        return "400 Bad Request", _render(source.read(account), secret, account, route, "invalid"), None
    except EnrollmentConflict:
        return "409 Conflict", _render(source.read(account), secret, account, route, "conflict"), None
    return "303 See Other", "", route
