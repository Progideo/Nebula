"""Les actions du hall, une par adresse : lire le formulaire, appeler `Lobby`, rendre l’adresse où aller."""

from datetime import datetime, timezone
import logging
from typing import Optional

from nebula.creation.launch import CRUEL_PLAYERS
from nebula.ecrans.draft_web import _number
from nebula.partie.publication import PlayerAccessDenied
from .lobby_frame import LobbyFrame
from .lobby_records import CHOICES, START_FORMAT, LobbyError, NewGame, Rules


_LOG = logging.getLogger("nebula")


class LobbyActions(LobbyFrame):
    """`LobbyError` ramène à l’écran d’où vient l’action, avec ce que la personne avait saisi."""

    def _actions(self):
        return {
            "/inscription": self._enroll, "/retrait": self._withdraw, "/compte/supprimer": self._delete,
            "/admin/reglages": self._configure, "/admin/creer": self._create,
            "/admin/renommer": self._rename, "/admin/chose": self._thing,
            "/admin/diplomatie": self._diplomacy,
            "/admin/debut": self._start, "/admin/arbitre": self._referee,
            "/admin/inviter": self._invite, "/admin/retirer": self._remove,
            "/admin/readmettre": self._readmit, "/admin/lancer": self._launch, "/admin/annuler": self._cancel,
            "/admin/clore": self._close, "/admin/archiver": self._archive, "/admin/supprimer": self._erase,
            "/admin/nommer": self._appoint, "/admin/destituer": self._dismiss, "/admin/bloquer": self._block,
            "/admin/debloquer": self._unblock,
        }

    @staticmethod
    def _count(fields, name: str, code: str) -> int:
        try:
            return _number(fields[name], digits=4)
        except ValueError as error:
            raise LobbyError(code) from error

    @staticmethod
    def _moment(fields) -> Optional[datetime]:
        """La date de départ saisie, en UTC ; rien si le champ est vide."""
        if not fields["debut"]:
            return None
        try:
            return datetime.strptime(fields["debut"], START_FORMAT).replace(tzinfo=timezone.utc)
        except ValueError as error:
            raise LobbyError("debut") from error

    def _enroll(self, account, fields):
        number = _number(fields["partie"])
        minimum = self._count(fields, "minimum", "minimum") if "minimum" in fields else None
        # Une partie CRUEL ne demande rien d'autre ; ailleurs, les classes manquent.
        if fields.keys() == {"partie", "pseudonyme"}:
            self._lobby.enroll(account, number, fields["pseudonyme"])
            return "/?avis=inscrit"
        self._lobby.enroll(account, number, fields["pseudonyme"],
                           tuple(fields[f"classe{rank}"] for rank in range(1, CHOICES + 1)),
                           self._count(fields, "tour_final", "tour_final"), minimum)
        return "/?avis=inscrit"

    def _withdraw(self, account, fields):
        self._lobby.withdraw(account, _number(fields["partie"]))
        return "/?avis=retire"

    def _delete(self, account, fields):
        if fields != {"confirmer": "oui"}:
            raise LobbyError("confirmer")
        self._lobby.delete_account(account)
        _LOG.info("compte supprimé à la demande de son titulaire")
        return "/"  # La session n'existe plus : la page de connexion s'affiche.

    def _configure(self, _, fields):
        self._lobby.configure(Rules(self._count(fields, "jours", "duree_du_tour"),
                                    self._count(fields, "delai", "delai"),
                                    self._count(fields, "minimum", "joueurs"),
                                    self._count(fields, "maximum", "joueurs")))
        return "/admin?avis=reglages"

    def _create(self, account, fields):
        if fields["acces"] not in ("privee", "publique") or fields["mode"] not in ("standard", "cruel"):
            raise PlayerAccessDenied()
        private, cruel = fields["acces"] == "privee", fields["mode"] == "cruel"
        # En CRUEL, le nombre de joueurs est fixe : la page ne l'envoie pas toujours.
        low, high = (CRUEL_PLAYERS,) * 2 if cruel else (self._count(fields, name, "joueurs")
                                                        for name in ("minimum", "maximum"))
        number = self._lobby.open_game(NewGame(
            fields["nom"], self._count(fields, "jours", "duree_du_tour"), low, high,
            self._count(fields, "mondes", "mondes"), private=private, cruel=cruel, thing=fields.get("chose") == "oui",
            diplomacy=fields.get("diplomatie") == "oui", start=self._moment(fields)), account)
        return f"/admin/partie?id={number}&avis={'creee' if private else 'creee_publique'}"

    def _rename(self, account, fields):
        number = _number(fields["partie"])
        self._lobby.rename(number, fields["nouveau_nom"])
        _LOG.info("partie %s : renommée par %s", number, account)
        return f"/admin/partie?id={number}&avis=renommee"

    def _start(self, account, fields):
        number = _number(fields["partie"])
        self._lobby.choose_start(number, self._moment(fields))
        _LOG.info("partie %s : départ prévu %s, par %s", number, fields["debut"] or "sans date", account)
        return f"/admin/partie?id={number}&avis=depart_change"

    def _thing(self, _, fields):
        number = _number(fields["partie"])
        self._lobby.choose_thing(number, fields["chose"] == "oui")
        return f"/admin/partie?id={number}&avis=chose"

    def _diplomacy(self, _, fields):
        number = _number(fields["partie"])
        self._lobby.choose_diplomacy(number, fields["diplomatie"] == "oui")
        return f"/admin/partie?id={number}&avis=diplomatie"

    def _referee(self, account, fields):
        number = _number(fields["partie"])
        self._lobby.choose_referee(account, number, fields["compte"])
        _LOG.info("partie %s : %s en est l’arbitre, par %s", number, fields["compte"], account)
        return f"/admin/partie?id={number}&avis=arbitre_choisi"

    def _invite(self, _, fields):
        number = _number(fields["partie"])
        self._lobby.invite(number, tuple(fields["adresses"].replace(",", " ").replace(";", " ").split()))
        return f"/admin/partie?id={number}&avis=invites"

    def _remove(self, _, fields):
        number = _number(fields["partie"])
        self._lobby.remove(number, fields["compte"])
        return f"/admin/partie?id={number}&avis=joueur_retire"

    def _readmit(self, _, fields):
        number = _number(fields["partie"])
        self._lobby.readmit(number, fields["compte"])
        return f"/admin/partie?id={number}&avis=readmis"

    def _launch(self, account, fields):
        number = _number(fields["partie"])
        if fields.get("confirmer") != "oui":
            raise PlayerAccessDenied()
        self._lobby.launch(number, force=fields.get("forcer") == "oui", expected=_number(fields["inscrits"]))
        _LOG.info("partie %s : départ demandé par %s", number, account)
        return f"/admin/partie?id={number}&avis=lancee"

    def _close(self, account, fields):
        number = _number(fields["partie"])
        if fields.get("confirmer") != "oui":
            raise PlayerAccessDenied()
        self._lobby.close_turn(account, number, _number(fields["tour"]))
        _LOG.info("partie %s : clôture du tour %s demandée par %s", number, fields["tour"], account)
        return f"/admin/partie?id={number}&avis=cloture"

    def _cancel(self, _, fields):
        number = _number(fields["partie"])
        if fields.get("confirmer") != "oui":
            raise PlayerAccessDenied()
        self._lobby.cancel(number)
        return f"/admin/partie?id={number}&avis=annulee"

    def _archive(self, _, fields):
        number = _number(fields["partie"])
        if fields.get("retour") == "oui":
            self._lobby.unarchive(number)
            return f"/admin/partie?id={number}&avis=desarchivee"
        self._lobby.archive(number)
        self._forget(number)
        return f"/admin/partie?id={number}&avis=archivee"

    def _erase(self, _, fields):
        number = _number(fields["partie"])
        if fields["classement"] not in ("garder", "effacer"):
            raise PlayerAccessDenied()
        self._lobby.erase(number, fields["nom"], keep=fields["classement"] == "garder")
        self._forget(number)
        _LOG.info("partie %s supprimée par un administrateur", number)
        return "/admin?avis=supprimee"

    def _person(self, actor: str, done: str, target: Optional[str], notice: str, back: Optional[str] = None) -> str:
        """Trace l'intervention, par numéros de compte et sans adresse, puis revient à la fiche ; à la liste si
        l'action en vient, ou sans compte."""
        _LOG.info("%s : %s, par %s", target or "adresse sans compte", done, actor)
        if target is None or back == "liste":
            return f"/admin/utilisateurs?avis={notice}"
        return f"/admin/utilisateur?compte={target}&avis={notice}"

    def _appoint(self, account, fields):
        self._lobby.add_administrator(fields["adresse"])
        return self._person(account, "nommé administrateur", self._lobby.account_at(fields["adresse"]), "admin_ajoute",
                            fields.get("retour"))

    def _dismiss(self, account, fields):
        self._lobby.remove_administrator(account, fields["compte"])
        return self._person(account, "n’est plus administrateur", fields["compte"], "admin_retire",
                            fields.get("retour"))

    def _block(self, account, fields):
        self._lobby.block(fields["adresse"])
        return self._person(account, "bloqué", self._lobby.account_at(fields["adresse"]), "bloquee",
                            fields.get("retour"))

    def _unblock(self, account, fields):
        self._lobby.unblock(fields["adresse"])
        return self._person(account, "débloqué", self._lobby.account_at(fields["adresse"]), "debloquee",
                            fields.get("retour"))
