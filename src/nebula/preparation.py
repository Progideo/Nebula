"""Brouillon privé et gel local. Le lancement et la publication sont distincts."""

from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from re import fullmatch
from typing import Optional

from .enrollment import DurableEnrollment, EnrollmentStorageError, _key, _label
from .galaxy import DraftGalaxy, GalaxyError, GalaxySpec, MapWorld, generate_galaxy, validate_galaxy
from .publication import PlayerAccessDenied
from .start_setup import (
    ChosenEntry, Crown, EntryChoice, Resources, StartDossier, StartSettings, _settings,
    freeze_start, summarize_crowns,
)
from .turns import Mode, Role


class InvalidPreparation(ValueError):
    pass


class PreparationConflict(ValueError):
    pass


@dataclass(frozen=True)
class StartingSelection:
    preference: int  # Rang affiché, de 1 à 3.
    world: str


def _finalizer(mode: Mode) -> Role:
    return Role.REFEREE if mode is Mode.REFEREED else Role.ADMINISTRATOR


@dataclass(frozen=True)
class PreparationView:
    game: str
    rules: str
    mode: Mode
    role: Role
    revision: int
    draft: Optional[DraftGalaxy]
    checked: bool
    problem: Optional[str]
    registered: int
    choices: tuple[tuple[EntryChoice, ...], ...]
    enrollment_ref: Optional[str]
    validated: bool
    selections: tuple[StartingSelection, ...]
    sealed: bool
    final_turn: Optional[int]
    home_resources: Resources
    other_resources: Resources
    crowns: tuple[tuple[str, tuple[Crown, ...]], ...]

    @property
    def can_finalize(self) -> bool:
        return self.role is _finalizer(self.mode)


@dataclass(frozen=True)
class _Validation:
    enrollment_ref: str
    selections: tuple[StartingSelection, ...]


@dataclass(frozen=True)
class _State:
    settings: StartSettings
    revision: int
    draft: Optional[DraftGalaxy]
    control: Optional[str]  # None = non vérifiée, "valide" ou diagnostic de galaxy.
    validation: Optional[_Validation]
    final_turn: Optional[int]


def _dump(value):
    return json.dumps(asdict(value) if value is not None else None, sort_keys=True, separators=(",", ":"))


def _reference(snapshot):
    return sha256(_dump(snapshot).encode("ascii")).hexdigest()


def _read_draft(raw):
    item = json.loads(raw)
    if item is None:
        return None
    item["spec"] = GalaxySpec(**item["spec"])
    item["worlds"] = tuple(MapWorld(w["id"], tuple(w["position"]), tuple(w["links"]), w["black_hole"])
                           for w in item["worlds"])
    item["starts"] = tuple(item["starts"])
    draft = DraftGalaxy(**item)
    if (type(draft.seed) is not int or any(type(v) is not int for v in asdict(draft.spec).values())
            or any(type(w.id) is not str or any(type(p) is not str for p in w.links) for w in draft.worlds)):
        raise ValueError
    return draft


def _read_settings(raw):
    item = json.loads(raw)
    item["mode"] = Mode(item["mode"])
    for key in ("home", "other"):
        item[key] = Resources(**item[key])
    return StartSettings(**item)


def _read_validation(raw):
    item = json.loads(raw)
    if item is None:
        return None
    reference = item["enrollment_ref"]
    selections = tuple(StartingSelection(**s) for s in item["selections"])
    if type(reference) is not str or not fullmatch(r"[0-9a-f]{64}", reference) or any(
        type(s.preference) is not int or not 1 <= s.preference <= 3 or not _label(s.world, 16)
        for s in selections
    ):
        raise ValueError
    return _Validation(reference, selections)


def _dossier(state, snapshot, validation, private_identifiers):
    selections = validation.selections
    if (state.draft is None or len(selections) != len(snapshot.entries)
            or any(type(pick) is not StartingSelection or type(pick.preference) is not int
                   or not 1 <= pick.preference <= 3 or type(pick.world) is not str
                   or pick.world not in state.draft.starts for pick in selections)):
        raise InvalidPreparation("affectations_incoherentes")
    participants, placements = [], []
    for (account, recorded), pick in zip(snapshot.entries, selections):
        selected = pick.preference - 1
        pseudonym = recorded.choices[selected].pseudonym
        if _key(pseudonym) in private_identifiers:
            raise InvalidPreparation("affectations_incoherentes")
        participants.append(ChosenEntry(account, recorded.choices, selected))
        placements.append((pseudonym, pick.world))
    try:
        return freeze_start(state.draft, state.settings, tuple(participants), tuple(placements))
    except ValueError as exc:
        raise InvalidPreparation("affectations_incoherentes") from exc


class DurablePreparation:
    """Utilise le même fichier et le même commit que le registre d'inscription."""

    def __init__(self, enrollment: DurableEnrollment):
        self._enrollment = enrollment

    @classmethod
    def create(cls, enrollment: DurableEnrollment, settings: StartSettings, *,
               administrators: tuple[str, ...], referee: Optional[str] = None) -> "DurablePreparation":
        service = cls(enrollment)
        try:
            _settings(settings)
        except ValueError as exc:
            raise InvalidPreparation("parametres_incoherents") from exc
        if type(administrators) is not tuple or not administrators:
            raise InvalidPreparation("gestion_privee_incoherente")
        actors = administrators if referee is None else (*administrators, referee)
        if any(not _label(a, 512) for a in actors) or len({_key(a) for a in actors}) != len(actors):
            raise InvalidPreparation("gestion_privee_incoherente")
        if (settings.mode is Mode.REFEREED) != (referee is not None):
            raise InvalidPreparation("gestion_privee_incoherente")
        with enrollment._transaction(write=True) as db:
            config, _ = enrollment._meta(db)
            if (settings.game, settings.rules, settings.mode, settings.duration_min, settings.duration_max) != (
                config.game, config.rules, config.mode, config.duration_min, config.duration_max
            ):
                raise InvalidPreparation("parametres_incoherents")
            candidates = {_key(row[0]) for row in db.execute("SELECT account FROM candidates")}
            if any(_key(actor) in candidates for actor in actors):
                raise InvalidPreparation("gestion_privee_incoherente")
            db.execute("""CREATE TABLE preparation (id INTEGER PRIMARY KEY CHECK (id = 1),
                version INTEGER NOT NULL, settings TEXT NOT NULL, admins TEXT NOT NULL, referee TEXT,
                revision INTEGER NOT NULL, draft TEXT NOT NULL, control TEXT, validation TEXT NOT NULL,
                final_turn INTEGER)""")
            db.execute("""CREATE TABLE preparation_actions (revision INTEGER PRIMARY KEY,
                actor TEXT NOT NULL, action TEXT NOT NULL)""")
            db.execute("INSERT INTO preparation VALUES (1, 1, ?, ?, ?, 0, 'null', NULL, 'null', NULL)",
                       (_dump(settings), json.dumps(administrators), referee))
        return service

    @classmethod
    def reopen(cls, enrollment: DurableEnrollment) -> "DurablePreparation":
        service = cls(enrollment)
        with enrollment._transaction() as db:
            service._load(db)
        return service

    @staticmethod
    def _load(db):
        row = db.execute("SELECT version, settings, admins, referee, revision, draft, control, validation, final_turn "
                         "FROM preparation WHERE id = 1").fetchone()
        if row is None or row[0] != 1:
            raise EnrollmentStorageError("preparation_indisponible")
        try:
            _, settings, admins, referee, revision, draft, control, validation, final = row
            settings = _read_settings(settings)
            _settings(settings)
            decoded_admins = json.loads(admins)
            if type(decoded_admins) is not list or not decoded_admins:
                raise ValueError
            actors = tuple(decoded_admins) if referee is None else (*decoded_admins, referee)
            if (any(not _label(a, 512) for a in actors) or len({_key(a) for a in actors}) != len(actors)
                    or (settings.mode is Mode.REFEREED) != (referee is not None)
                    or type(revision) is not int or revision < 0
                    or final is not None and (type(final) is not int or not settings.duration_min <= final <= settings.duration_max)):
                raise ValueError
            state = _State(settings, revision, _read_draft(draft), control, _read_validation(validation), final)
            if state.final_turn is not None and (state.validation is None or state.control != "valide"):
                raise ValueError
            return state, tuple(decoded_admins), referee
        except (TypeError, ValueError, KeyError, RecursionError) as exc:
            raise EnrollmentStorageError("preparation_indisponible") from exc

    def _access(self, db, actor, role=None):
        state, admins, referee = self._load(db)
        actor_role = None
        if _label(actor, 512):
            if actor == referee and state.settings.mode is Mode.REFEREED:
                actor_role = Role.REFEREE
            elif actor in admins:
                actor_role = Role.ADMINISTRATOR
        if actor_role is None or role is not None and actor_role is not role:
            raise PlayerAccessDenied()
        return state, actor_role

    def _access_finalizer(self, db, actor):
        state, role = self._access(db, actor)
        if role is not _finalizer(state.settings.mode):
            raise PlayerAccessDenied()
        return state

    @staticmethod
    def _mutable(state, expected_revision):
        if state.final_turn is not None or type(expected_revision) is not int or state.revision != expected_revision:
            raise PreparationConflict("preparation_non_modifiee")

    @staticmethod
    def _save(db, state, actor, action):
        revision = state.revision + 1
        db.execute("UPDATE preparation SET revision = ?, draft = ?, control = ?, validation = ?, final_turn = ? "
                   "WHERE id = 1", (revision, _dump(state.draft), state.control, _dump(state.validation), state.final_turn))
        db.execute("INSERT INTO preparation_actions VALUES (?, ?, ?)", (revision, actor, action))

    def _snapshot(self, db):
        config, _ = self._enrollment._meta(db)
        return self._enrollment._snapshot(db, config)

    def _private_identifiers(self, db):
        _, admins, referee = self._load(db)
        identifiers = {_key(row[0]) for row in db.execute("SELECT account FROM candidates")}
        identifiers.update(map(_key, admins))
        if referee is not None:
            identifiers.add(_key(referee))
        return identifiers

    def read(self, actor: str) -> PreparationView:
        with self._enrollment._transaction() as db:
            state, role = self._access(db, actor)
            snapshot = self._snapshot(db)
            can_finalize = role is _finalizer(state.settings.mode)
            ref = _reference(snapshot) if can_finalize else None
            choices = tuple(item.choices for _, item in snapshot.entries) if can_finalize else ()
            valid = bool(ref and state.validation and ref == state.validation.enrollment_ref)
            checked = state.control == "valide"
            crowns = ()
            if checked and state.draft is not None:
                starts = set(state.draft.starts)
                resources = {world.id: state.settings.home if world.id in starts else state.settings.other
                             for world in state.draft.worlds if not world.black_hole}
                crowns = summarize_crowns(state.draft, {name: (r.industries, r.mining)
                                                        for name, r in resources.items()})
            return PreparationView(state.settings.game, state.settings.rules, state.settings.mode, role, state.revision,
                                   state.draft, checked, None if checked else state.control, len(snapshot.entries),
                                   choices, ref, valid, state.validation.selections if valid else (),
                                   state.final_turn is not None,
                                   state.final_turn if can_finalize else None,
                                   state.settings.home, state.settings.other, crowns)

    def generate(self, actor: str, spec: GalaxySpec, seed: int, *, expected_revision: int) -> None:
        with self._enrollment._transaction(write=True) as db:
            state, _ = self._access(db, actor, Role.ADMINISTRATOR)
            self._mutable(state, expected_revision)
            # Bornes de calcul de l'écran local, pas des règles de génération de Nebula.
            if (type(spec) is not GalaxySpec or any(type(v) is not int for v in (spec.width, spec.height,
                                                                               spec.worlds, spec.players))
                    or not 1 <= spec.width * spec.height <= 25000 or spec.worlds > 512 or spec.players > 24):
                raise InvalidPreparation("carte_indisponible")
            try:
                draft = generate_galaxy(spec, seed)
            except GalaxyError as exc:
                raise InvalidPreparation("carte_indisponible") from exc
            self._save(db, replace(state, draft=draft, control=None, validation=None), actor, "generer")

    def retouch(self, actor: str, first: str, second: str, *, add: bool, expected_revision: int) -> None:
        with self._enrollment._transaction(write=True) as db:
            state, _ = self._access(db, actor, Role.ADMINISTRATOR)
            self._mutable(state, expected_revision)
            if state.draft is None or type(first) is not str or type(second) is not str or first == second or type(add) is not bool:
                raise InvalidPreparation("retouche_indisponible")
            worlds = {w.id: w for w in state.draft.worlds}
            if first not in worlds or second not in worlds or (second in worlds[first].links) == add:
                raise InvalidPreparation("retouche_indisponible")
            for left, right in ((first, second), (second, first)):
                w = worlds[left]
                links = (*w.links, right) if add else tuple(p for p in w.links if p != right)
                worlds[left] = replace(w, links=tuple(sorted(links)))
            draft = replace(state.draft, worlds=tuple(worlds.values()))
            self._save(db, replace(state, draft=draft, control=None, validation=None), actor, "retoucher")

    def verify(self, actor: str, *, expected_revision: int) -> None:
        with self._enrollment._transaction(write=True) as db:
            state, _ = self._access(db, actor, Role.ADMINISTRATOR)
            self._mutable(state, expected_revision)
            if state.draft is None:
                raise InvalidPreparation("carte_indisponible")
            try:
                validate_galaxy(state.draft)
                control = "valide"
            except GalaxyError as exc:
                control = str(exc)
            self._save(db, replace(state, control=control, validation=None), actor, "verifier")

    def validate(self, actor: str, selections: tuple[StartingSelection, ...], *,
                 expected_revision: int, enrollment_ref: str) -> None:
        with self._enrollment._transaction(write=True) as db:
            state = self._access_finalizer(db, actor)
            self._mutable(state, expected_revision)
            snapshot = self._snapshot(db)
            if state.control != "valide" or enrollment_ref != _reference(snapshot):
                raise PreparationConflict("preparation_non_modifiee")
            if type(selections) is not tuple:
                raise InvalidPreparation("affectations_incoherentes")
            validation = _Validation(enrollment_ref, selections)
            _dossier(state, snapshot, validation, self._private_identifiers(db))
            self._save(db, replace(state, validation=validation), actor, "valider")

    def freeze(self, actor: str, *, expected_revision: int, enrollment_ref: str) -> None:
        with self._enrollment._transaction(write=True) as db:
            state = self._access_finalizer(db, actor)
            self._mutable(state, expected_revision)
            snapshot = self._snapshot(db)
            if (state.control != "valide" or state.validation is None
                    or state.validation.enrollment_ref != enrollment_ref or enrollment_ref != _reference(snapshot)):
                raise PreparationConflict("preparation_non_modifiee")
            dossier = _dossier(state, snapshot, state.validation, self._private_identifiers(db))
            self._enrollment._seal_snapshot(db, snapshot)
            self._save(db, replace(state, final_turn=dossier.final_turn), actor, "geler")

    def frozen_dossier(self, actor: str) -> StartDossier:
        """Entrée de confiance du futur amarrage. Aucun rapport n'est publié ici."""
        with self._enrollment._transaction() as db:
            state = self._access_finalizer(db, actor)
            if state.final_turn is None or state.validation is None:
                raise PreparationConflict("preparation_non_gelee")
            _, sealed = self._enrollment._meta(db)
            snapshot = self._snapshot(db)
            if not sealed or state.validation.enrollment_ref != _reference(snapshot):
                raise EnrollmentStorageError("preparation_indisponible")
            dossier = _dossier(state, snapshot, state.validation, self._private_identifiers(db))
            if state.final_turn != dossier.final_turn:
                raise EnrollmentStorageError("preparation_indisponible")
            return dossier
