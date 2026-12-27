"""Écrans d'accueil et d'administration des parties (NBL-D404 à D408, D490). Le compte vient de la connexion, jamais du formulaire."""

from hmac import compare_digest, digest
from html import escape
import logging
from secrets import token_bytes
from typing import Optional

from ._board_html import plural
from ._board_pages import standings_table
from ._board_icons import icon
from ._board_style import POLICY, page
from ._deposit_html import _time
from ._draft_web import _body, _number, _params
from ._help import class_list, help_body
from ._history import game_body, history_body
from ._page_frame import sign_out, tabs, top_bar
from .access import INVITE, PER_SITE, AccessStorageError
from .durable import DurabilityError
from .launch import (
    CRUEL_PLAYERS, CRUEL_TURNS,
    MAX_PLAYERS, MAX_TURNS, MAX_WORLDS_PER_PLAYER, MIN_PLAYERS, MIN_TURNS, MIN_WORLDS_PER_PLAYER, WORLDS_PER_PLAYER,
)
from .lobby import (
    ARCHIVED, CHOICES, ERASED, LABEL_LIMIT, MAX_DELAY_DAYS, MAX_TURN_DAYS, PSEUDONYM_LIMIT, Entry, Game, Lobby, LobbyError, Rules, State, User,
)
from .publication import PlayerAccessDenied
from .start_setup import CLASSIC_ROLES
from .web import _response

_LOG = logging.getLogger("nebula")
_BODY_LIMIT = 32768  # Une liste d'adresses à inviter est longue.
_DEFAULT_TURNS = 20
_STATES = {State.OPEN: "Inscriptions ouvertes", State.LAUNCHING: "Départ en cours", State.RUNNING: "En cours",
           State.ENDED: "Terminée", State.CANCELLED: "Annulée"}
_NOTICES = {
    "inscrit": "Votre inscription est enregistrée.",
    "retire": "Vous n’êtes plus inscrit à cette partie.",
    "reglages": "Les réglages sont enregistrés.",
    "creee": "La partie privée est créée. Invitez maintenant ses joueurs.",
    "invites": "Les invitations sont enregistrées. Un courriel part vers chaque nouvel invité, un seul par adresse et par partie.",
    "joueur_retire": "Le joueur est retiré de la partie. Un courriel le prévient.",
    "readmis": "Ce joueur peut de nouveau s’inscrire.",
    "lancee": "La partie démarre. L’univers est créé dans la minute.",
    "cloture": "La clôture du tour est demandée. Le tour suivant s’ouvre dans quelques minutes au plus.",
    "arbitre_choisi": "L’arbitre est désigné.",
    "chose": "Votre choix pour La Chose est enregistré.",
    "annulee": "La partie est annulée. Un courriel prévient ses invités.",
    "archivee": "La partie est archivée. Elle reste lisible dans « Historique ».",
    "desarchivee": "La partie est de nouveau dans les listes.",
    "supprimee": "La partie est supprimée. Ses fichiers sont effacés dans la minute.",
    "admin_ajoute": "Cette adresse est administratrice.",
    "admin_retire": "Cette adresse n’est plus administratrice.",
    "bloquee": "L’adresse est bloquée.",
    "debloquee": "L’adresse est débloquée.",
}
_FILTERS = {
    "tous": ("Tous", lambda user: True),
    "administrateurs": ("Administrateurs", lambda user: user.administrator),
    "joueurs": ("Joueurs", lambda user: user.account is not None and not user.administrator),
    "bloques": ("Bloqués", lambda user: user.blocked),
    "sans_mot_de_passe": ("Sans mot de passe", lambda user: user.account is not None and not user.password),
}
_PEOPLE = ("/admin/nommer", "/admin/destituer", "/admin/bloquer", "/admin/debloquer")  # Actions des écrans « Utilisateurs ».
_BLOCKING = ("Une adresse bloquée ne peut plus se connecter, s’inscrire ni recevoir de courriel. Elle est retirée des parties encore "
             "ouvertes aux inscriptions. Dans une partie déjà lancée, son joueur reste, sans pouvoir donner d’ordres.")
_THING = ("Ce trésor agit au hasard, un tour sur deux chez un joueur : il change son monde ou ses technologies, déplace ses points de "
          "1 000 au plus, ou s’en va ailleurs.")
_CRUEL = (f"{CRUEL_PLAYERS} joueurs, tous Empereurs, {CRUEL_TURNS} tours, sans aucune diplomatie : ni alliance, ni cadeau, ni message, ni carte "
          "partagée. Les départs sont aussi égaux que possible, et les mondes plus peuplés.")
_DELETION = {
    "supprimer_administrateur": "Un administrateur ne supprime pas son compte : un autre administrateur doit d’abord lui retirer ce droit.",
    "supprimer_en_partie": "Vous jouez une partie en cours : votre compte y tient une place. Il pourra être supprimé à la fin "
                           "de la partie ; d’ici là, écrivez à l’organisateur si vous voulez la quitter.",
    "confirmer": "Cochez la case pour confirmer la suppression.",
}
_ERRORS = {
    "pseudonyme": f"Choisissez un pseudonyme de {PSEUDONYM_LIMIT} caractères au plus, sans adresse de courriel.",
    "pseudonyme_pris": "Ce pseudonyme n’est pas disponible pour cette partie.",
    "classes": "Choisissez trois classes différentes.",
    "tour_final": f"Le tour final va de {MIN_TURNS} à {MAX_TURNS}.",
    "minimum": "Ce nombre minimum de joueurs n’est pas possible pour cette partie.",
    "complete": "Cette partie est complète et va commencer. La suivante ouvre dans un instant.",
    "trop_tard": "Cette partie a déjà commencé ou n’existe plus.",
    "joueurs": f"Le nombre de joueurs va de {MIN_PLAYERS} à {MAX_PLAYERS}, et le minimum ne dépasse pas le maximum.",
    "duree_du_tour": f"Un tour dure de 1 à {MAX_TURN_DAYS} jours.",
    "delai": f"Le délai va de 1 à {MAX_DELAY_DAYS} jours.",
    "mondes": f"Il faut de {MIN_WORLDS_PER_PLAYER} à {MAX_WORLDS_PER_PLAYER} mondes par joueur.",
    "nom": f"Donnez à la partie un nom de {LABEL_LIMIT} caractères au plus.",
    "adresses": "Une adresse n’est pas valable : aucune invitation n’est partie.",
    "adresse": "Cette adresse de courriel n’est pas valable.",
    "adresse_bloquee": "Cette adresse est bloquée. Débloquez-la d’abord.",
    "invite_bloque": "Une de ces adresses est bloquée : aucune invitation n’est partie.",
    "trop_d_invitations": f"Le site envoie au plus {PER_SITE[INVITE]} invitations par jour : aucune n’est partie. Invitez moins de joueurs, ou attendez demain.",
    "bloquer_administrateur": "Cette adresse est administratrice. Retirez-lui d’abord ce droit.",
    "soi_meme": "Vous ne pouvez pas vous retirer vous-même. Un autre administrateur peut le faire.",
    "effectif_change": "Le nombre d’inscrits vient de changer. Vérifiez-le, puis recommencez.",
    "tour_deja_clos": "Ce tour est déjà clos.",
    "aucun_inscrit": "Il faut au moins un inscrit pour forcer le départ.",
    "classement_absent": "Le classement final de cette partie n’est pas encore enregistré. Réessayez dans quelques minutes.",
    "nom_different": "Le nom saisi n’est pas celui de la partie. Rien n’a été supprimé.",
    "arbitre_inscrit": "Cette personne ne peut pas arbitrer la partie : il faut un administrateur qui n’y est pas inscrit.",
    "pas_assez": "Le nombre d’inscrits ne permet pas de lancer cette partie.",
}


def _kind(game: Game) -> str:
    return "CRUEL" if game.cruel else "privée" if game.private else "publique"


def _pace(days: int) -> str:
    return "un tour par jour" if days == 1 else f"un tour tous les {days} jours"


def summary(game: Game) -> str:
    """Prochaine partie, pour la page de connexion : aucun nom, un simple nombre."""
    return (f'<p><strong>{escape(game.label)}</strong> : inscriptions ouvertes, {plural(game.count, "inscrit")} sur '
            f'{game.maximum} places, {_pace(game.turn_days)}.</p>')


def _role(user: User) -> str:
    return "Administrateur" if user.administrator else "Joueur" if user.account is not None else "Aucun compte"


def _standing(user: User) -> str:
    return ('<strong class="etiquette arret">Bloqué</strong>' if user.blocked else '<span class="etiquette ok">Actif</span>' if user.password else
            '<span class="etiquette attention">Sans mot de passe</span>')


def _number_field(name: str, label: str, value, low: int, high: int) -> str:
    return (f'<label>{label} <input type="number" name="{name}" value="{escape(str(value), quote=True)}" min="{low}" '
            f'max="{high}" required></label>')


def _hidden(**values) -> str:
    return "".join(f'<input type="hidden" name="{name}" value="{escape(str(value), quote=True)}">'
                   for name, value in values.items())


class LobbyPages:
    def __init__(self, lobby: Lobby, home: str, *, submissions=None, forget=lambda number: None):
        """`submissions` : (tour ouvert, accusé par compte) d'une partie en cours, pour qui en force la clôture.

        `forget` : libère la mémoire d'une partie archivée ou supprimée."""
        self._forget = forget
        self._lobby, self._home, self._secret, self._submissions = lobby, home, token_bytes(32), submissions

    def __call__(self, environ, start_response):
        method, account = environ["REQUEST_METHOD"], environ["REMOTE_USER"]
        location = None
        try:
            if method == "POST":
                status, body, location = self._post(environ, account)
            elif method in ("GET", "HEAD"):
                status, body = "200 OK", self._get(environ, account)
            else:
                status, body = "405 Method Not Allowed", self._screen(account, "Méthode non autorisée", "")
        except (PlayerAccessDenied, ValueError):
            status, body = "404 Not Found", self._screen(
                account, "Page introuvable", "<p>Cette page n’existe pas ou n’est plus à jour.</p>"
                f'<p><a href="{self._home}/">Revenir aux parties</a></p>')
        except AccessStorageError:
            status, body = "503 Service Unavailable", page("Service indisponible", (
                '<body class="page"><main><h1>Service indisponible</h1><p>Réessayez dans un instant.</p></main></body>'))
        return _response(start_response, status, body, method=method, forms=True, policy=POLICY, location=location)

    # ----------------------------------------------------------------------------------------- transport

    def _token(self, account: str) -> str:
        return digest(self._secret, f"nebula/accueil/1/{account}".encode("utf-8"), "sha256").hex()

    def _form(self, account: str, action: str, body: str, button: str, *, style: str = "principal") -> str:
        return (f'<form method="post" class="order-form" action="{self._home}{action}">{_hidden(jeton=self._token(account))}'
                f'{body}<button class="{style}">{button}</button></form>')

    def _administrator(self, account: str) -> None:
        if not self._lobby.is_administrator(account):
            raise PlayerAccessDenied()

    def _get(self, environ, account: str) -> str:
        path, query = environ["PATH_INFO"], _params(environ.get("QUERY_STRING", ""), 1024)
        code = query.pop("avis", None)
        if path == "/" and not query:
            return self._lobby_page(account, code)
        if path == "/aide" and not query:
            return self._screen(account, "Comment jouer", help_body(), None, "/aide")
        if path == "/compte" and not query:
            return self._account_page(account, code)
        if path == "/historique" and not query:
            return self._screen(account, "Historique et statistiques", history_body(
                self._home, self._lobby.history(account), self._lobby.public_results(), account), None, "/historique")
        if path == "/historique" and query.keys() == {"partie"}:
            number = _number(query["partie"])
            game, final = next((item for item in self._lobby.history(account) if item[0].id == number), (None, None))
            if game is None:
                raise PlayerAccessDenied()
            link = (f'<p><a class="bouton" href="{self._home}/partie/{number}/">Revoir ma partie</a></p>'
                    if self._lobby.plays(account, number) else "")
            return self._screen(account, game.label, game_body(self._home, game, final) + (
                link if game.shelved != ERASED else '<p class="muted">Cette partie a été supprimée : seul son classement est gardé.</p>'), None, "/historique")
        if path == "/admin" and not query:
            self._administrator(account)
            return self._admin_page(account, code)
        if path == "/admin/partie" and query.keys() == {"id"}:
            self._administrator(account)
            return self._game_page(account, _number(query["id"]), code)
        if path == "/admin/utilisateurs" and not query:
            self._administrator(account)
            return self._users_page(account, code)
        if path == "/admin/utilisateur" and query.keys() == {"compte"}:
            self._administrator(account)
            return self._user_page(account, query["compte"], code)
        raise PlayerAccessDenied()

    def _post(self, environ, account: str):
        path = environ["PATH_INFO"]
        fields = _body(environ, max_fields=12, allow_blank=True, limit=_BODY_LIMIT)
        if not compare_digest(fields.pop("jeton", "").encode("utf-8"), self._token(account).encode("ascii")):
            raise PlayerAccessDenied()
        if path.startswith("/admin"):
            self._administrator(account)
        if path == "/admin/utilisateurs":  # Une recherche ne change rien ; en POST, l'adresse cherchée n'entre pas dans les journaux du serveur.
            if fields.keys() != {"cherche", "montrer"} or fields["montrer"] not in _FILTERS:
                raise PlayerAccessDenied()
            return "200 OK", self._users_page(account, None, sought=fields["cherche"], shown=fields["montrer"]), None
        action = {"/inscription": self._enroll, "/retrait": self._withdraw, "/compte/supprimer": self._delete, "/admin/reglages": self._configure,
                  "/admin/creer": self._create, "/admin/chose": self._thing, "/admin/arbitre": self._referee, "/admin/inviter": self._invite, "/admin/retirer": self._remove,
                  "/admin/readmettre": self._readmit, "/admin/lancer": self._launch,
                  "/admin/annuler": self._cancel, "/admin/clore": self._close, "/admin/archiver": self._archive, "/admin/supprimer": self._erase, "/admin/nommer": self._appoint, "/admin/destituer": self._dismiss,
                  "/admin/bloquer": self._block, "/admin/debloquer": self._unblock}.get(path)
        if action is None:
            raise PlayerAccessDenied()
        try:
            target = action(account, fields)
        except KeyError as error:
            raise PlayerAccessDenied() from error
        except LobbyError as error:  # La page revient avec ce que la personne avait saisi.
            code = error.args[0]
            if code in _DELETION:
                body = self._account_page(account, code)
            elif not path.startswith("/admin"):
                body = self._lobby_page(account, code, fields)
            elif path in _PEOPLE:
                body = self._users_page(account, code, fields, path)
            elif "partie" in fields:
                body = self._game_page(account, _number(fields["partie"]), code, fields)
            else:
                body = self._admin_page(account, code, fields, path)
            return "409 Conflict" if code in ("trop_tard", "complete", "pseudonyme_pris", "effectif_change", "tour_deja_clos") else "400 Bad Request", body, None
        return "303 See Other", "", f"{self._home}{target}"

    @staticmethod
    def _count(fields, name: str, code: str) -> int:
        try:
            return _number(fields[name], digits=4)
        except ValueError as error:
            raise LobbyError(code) from error

    # -------------------------------------------------------------------------------------------- actions

    def _enroll(self, account, fields):
        number = _number(fields["partie"])
        minimum = self._count(fields, "minimum", "minimum") if "minimum" in fields else None
        if fields.keys() == {"partie", "pseudonyme"}:  # Une partie CRUEL ne demande rien d'autre ; ailleurs, les classes manquent.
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
        self._lobby.configure(Rules(self._count(fields, "jours", "duree_du_tour"), self._count(fields, "delai", "delai"),
                                    self._count(fields, "minimum", "joueurs"), self._count(fields, "maximum", "joueurs")))
        return "/admin?avis=reglages"

    def _create(self, account, fields):
        number = self._lobby.create_private(
            fields["nom"], self._count(fields, "jours", "duree_du_tour"), self._count(fields, "minimum", "joueurs"),
            self._count(fields, "maximum", "joueurs"), self._count(fields, "mondes", "mondes"), thing=fields.get("chose") == "oui", creator=account)
        return f"/admin/partie?id={number}&avis=creee"

    def _thing(self, _, fields):
        number = _number(fields["partie"])
        self._lobby.choose_thing(number, fields["chose"] == "oui")
        return f"/admin/partie?id={number}&avis=chose"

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

    def _launch(self, _, fields):
        number = _number(fields["partie"])
        if fields.get("confirmer") != "oui":
            raise PlayerAccessDenied()
        self._lobby.launch(number, force=fields.get("forcer") == "oui", expected=_number(fields["inscrits"]))
        return f"/admin/partie?id={number}&avis=lancee"

    def _close(self, _, fields):
        number = _number(fields["partie"])
        if fields.get("confirmer") != "oui":
            raise PlayerAccessDenied()
        self._lobby.close_turn(number, _number(fields["tour"]))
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
        """Trace l'intervention, par numéros de compte et sans adresse, puis revient à la fiche ; à la liste si l'action en vient, ou sans compte."""
        _LOG.info("%s : %s, par %s", target or "adresse sans compte", done, actor)
        return f"/admin/utilisateurs?avis={notice}" if target is None or back == "liste" else f"/admin/utilisateur?compte={target}&avis={notice}"

    def _appoint(self, account, fields):
        self._lobby.add_administrator(fields["adresse"])
        return self._person(account, "nommé administrateur", self._lobby.account_at(fields["adresse"]), "admin_ajoute", fields.get("retour"))

    def _dismiss(self, account, fields):
        self._lobby.remove_administrator(account, fields["compte"])
        return self._person(account, "n’est plus administrateur", fields["compte"], "admin_retire", fields.get("retour"))

    def _block(self, account, fields):
        self._lobby.block(fields["adresse"])
        return self._person(account, "bloqué", self._lobby.account_at(fields["adresse"]), "bloquee", fields.get("retour"))

    def _unblock(self, account, fields):
        self._lobby.unblock(fields["adresse"])
        return self._person(account, "débloqué", self._lobby.account_at(fields["adresse"]), "debloquee", fields.get("retour"))

    # --------------------------------------------------------------------------------------------- écrans

    def _screen(self, account: str, title: str, body: str, code: Optional[str] = None, active: str = "") -> str:
        links = [("/", "Mes parties", "outils"), ("/historique", "Historique", "historique"), ("/aide", "Aide", "aide"), ("/compte", "Mon compte", "compte")]
        if self._lobby.is_administrator(account):
            links += [("/admin", "Administration", "bouclier"), ("/admin/utilisateurs", "Utilisateurs", "population")]
        bar = top_bar(f"{self._home}/", [(self._home + path, text, picture, path == active) for path, text, picture in links],
                      right=sign_out(self._home))
        said = (f'<p class="avis ok" role="status">{_NOTICES[code]}</p>' if code in _NOTICES else
                f'<p class="avis blocking" role="alert">{_ERRORS[code]}</p>' if code in _ERRORS else
                f'<p class="avis blocking" role="alert">{_DELETION[code]}</p>' if code in _DELETION else "")
        return page(title, f'<body class="page">{bar}<main><h1>{escape(title)}</h1>{said}{body}</main></body>')

    def _account_page(self, account: str, code: Optional[str]) -> str:
        """Ce que le site garde sur la personne, et la suppression de son compte (NBL-D418)."""
        address = self._lobby.address(account)
        return self._screen(account, "Mon compte", (
            f'<section><h2>Ce que le site garde</h2><p>Votre adresse de courriel : <strong>{escape(address)}</strong>. '
            'Elle sert à vous connecter et à vous envoyer les courriels de vos parties. Les autres joueurs ne la voient '
            'jamais ; les administrateurs du site la voient.</p>'
            '<ul><li>Votre mot de passe : seulement une empreinte, qui ne permet pas de le relire.</li>'
            '<li>Vos inscriptions : pseudonyme, classes demandées et réglages choisis pour chaque partie.</li>'
            '<li>Vos résultats : à la fin d’une partie, son classement (pseudonymes, classes, points) est lisible de ses joueurs ; '
            'celui d’une partie publique l’est de tous les comptes, dans « Historique », avec les statistiques qui en sont tirées.</li>'
            '<li>Ce que vous jouez : vos ordres, vos messages aux autres joueurs, vos notes et les fichiers que vous chargez '
            'dans une partie. L’arbitre de la partie, un administrateur qui n’y joue pas, voit pendant la partie les tours joués, avec les ordres et les comptes rendus de '
            'tous. Une fois la partie terminée, ses joueurs les relisent aussi. Vos messages aux autres joueurs et vos notes restent privés.</li>'
            '<li>Votre connexion : un témoin (cookie) de session, nécessaire au fonctionnement, effacé à la déconnexion. '
            'Le site ne pose aucun autre témoin et ne mesure pas votre navigation.</li></ul>'
            '<p>Rien n’est transmis à un tiers, sauf les courriels, qui passent par le service d’envoi du site.</p></section>'
            f'<section><h2>Mot de passe</h2><p><a class="bouton" href="{self._home}/mot-de-passe">{"Changer mon" if self._lobby.has_password(account) else "Choisir un"} mot de passe</a></p></section>'
            '<section><h2>Supprimer mon compte</h2><p>Votre adresse est effacée, vos inscriptions aux parties qui n’ont pas '
            'commencé sont retirées et vous êtes déconnecté. Les parties terminées gardent votre pseudonyme et ce que vous y '
            'avez joué, sans votre adresse. C’est définitif : créer un compte avec la même adresse en ferait un neuf.</p>'
            + self._form(account, "/compte/supprimer", '<label><input type="checkbox" name="confirmer" value="oui" required> '
                         'Je confirme la suppression de mon compte</label>', "Supprimer mon compte")
            + '</section>'), code, "/compte")

    def _lobby_page(self, account: str, code: Optional[str], typed: Optional[dict] = None) -> str:
        running, ended, open_games = [], [], []
        for game, entry, removed in self._lobby.for_player(account):
            if game.state is State.OPEN:
                open_games.append((game, entry, removed, typed if typed is not None and typed.get("partie") == str(game.id) else None))
            else:
                (ended if game.state is State.ENDED else running).append((game, entry))
        running.sort(key=lambda row: (row[0].deadline is not None, row[0].deadline))  # L'échéance la plus proche d'abord ; un départ en cours avant tout.
        rows = lambda games: f'<div class="lignes-parties">{"".join(self._own_game(*row) for row in games)}</div>'
        body = f"<section><h2>Mes parties en cours</h2>{rows(running)}</section>" if running else ""
        alone = not running and len(open_games) == 1
        if open_games:
            body += ('<section><h2>Invitations et inscriptions</h2><div class="lignes-parties">'
                     + "".join(self._open_game(account, *row, unfolded=alone or row[3] is not None) for row in open_games) + "</div></section>")
        followed = self._lobby.arbitrated(account)
        if followed:
            body += "<section><h2>Parties que j’arbitre</h2><div class=\"lignes-parties\">" + "".join(
                f'<div class="ligne-partie"><p><strong>{escape(game.label)}</strong><small>Partie {_kind(game)} · {plural(game.count, "joueur")}</small></p><p>Arbitre</p>'
                f'<p>Tour {game.turn}<small>Ordres jusqu’au <span class="echeance">{_time(game.deadline)}</span></small></p>'
                f'<p><a class="bouton" href="{self._home}/arbitre/{game.id}/" aria-label="Suivre {escape(game.label, quote=True)}">Suivre</a></p></div>'
                for game in followed) + "</div></section>"
        body += f"<section><h2>Mes parties terminées</h2>{rows(ended)}</section>" if ended else ""
        if not self._lobby.has_password(account):  # Compte d'avant NBL-D424, encore connecté par un ancien lien.
            body = ('<section><h2>Choisissez un mot de passe</h2><p>Nebula se connecte maintenant avec votre adresse et un mot de passe, '
                    'sans courriel. Choisissez le vôtre avant votre prochaine connexion.</p>'
                    f'<p><a class="bouton" href="{self._home}/mot-de-passe">Choisir un mot de passe</a></p></section>') + body
        return self._screen(account, "Mes parties", body, code, "/")

    def _own_game(self, game: Game, entry: Entry) -> str:
        who = f"{escape(entry.pseudonym)}, {entry.role.capitalize()}"
        name = (f'<div class="ligne-partie"><p><strong>{escape(game.label)}</strong><small>Partie {_kind(game)} · {plural(game.count, "joueur")}'
                f'{f" et {plural(game.absent, "absent")}" if game.absent else ""}</small></p><p>{who}</p>')
        if game.state is State.LAUNCHING:
            return f"{name}<p>L’univers est en cours de création.</p></div>"
        over = game.state is State.ENDED
        when = "" if over else f"Tour {game.turn}<small>Ordres jusqu’au <span class=\"echeance\">{_time(game.deadline)}</span></small>"
        return (f'{name}<p>{when}</p><p><a class="bouton{"" if over else " principal"}" href="{self._home}/partie/{game.id}/" '
                f'aria-label="{"Revoir" if over else "Reprendre"} {escape(game.label, quote=True)}">{"Revoir" if over else "Reprendre"}</a></p></div>')

    def _open_game(self, account: str, game: Game, entry: Optional[Entry], removed: bool, typed: Optional[dict], *,
                   unfolded: bool = False) -> str:
        if game.cruel:
            start = f"{_CRUEL} Elle commence dès qu’elle réunit {CRUEL_PLAYERS} joueurs."
        elif game.due is None:
            start = "Partie privée sur invitation. L’administrateur la lance quand il le décide."
        else:
            start = (f"Elle commence dès qu’elle réunit {game.maximum} joueurs. À partir du {_time(game.due)}, elle commence "
                     f"dès qu’au moins {game.minimum} inscrits acceptent le nombre de joueurs atteint.")
        tone = "cruel" if game.cruel else "" if game.private else "ok"
        said = "Retiré" if removed else "Inscrit" if entry is not None else "Complète" if game.count >= game.maximum else "Voir les choix"
        intro = (f'<details name="inscription"{" open" if unfolded else ""}><summary><strong>{escape(game.label)}</strong>'
                 f'<span class="facultatif"><span class="etiquette {tone}">{_kind(game)[0].upper()}{_kind(game)[1:]}</span></span>'
                 f'<span>{game.count} / {game.maximum}<span class="cache"> inscrits</span></span><span class="facultatif muted">{_pace(game.turn_days).capitalize()}</span>'
                 f'<span>{said} {icon("chevron")}</span></summary><section class="enrollment"><p>{plural(game.count, "inscrit")} sur {game.maximum} '
                 f'places · {_pace(game.turn_days)}{"" if game.thing else " · sans La Chose"}</p><p>{start}</p>')
        if self._lobby.referee(game.id) is not None:
            intro += '<p class="muted">Un administrateur qui ne joue pas l’arbitre : il peut suivre toute la partie et écrire aux joueurs.</p>'
        if removed:
            return f"{intro}<p>L’administrateur vous a retiré de cette partie.</p></section></details>"
        if entry is None and game.count >= game.maximum:
            return f'{intro}<p>{_ERRORS["complete"]}</p></section></details>'
        if typed is None:
            typed = {"pseudonyme": entry.pseudonym, "tour_final": entry.final_turn, "minimum": entry.minimum,
                     **{f"classe{i}": role for i, role in enumerate(entry.roles, 1)}} if entry is not None else {}
        roles = "".join(
            f'<label>{"1re" if rank == 1 else f"{rank}e"} classe souhaitée <select name="classe{rank}" required>'
            '<option value="">Choisir</option>' + "".join(
                f'<option value="{role}"{" selected" if typed.get(f"classe{rank}") == role else ""}>{role.capitalize()}</option>'
                for role in sorted(CLASSIC_ROLES)) + "</select></label>" for rank in range(1, CHOICES + 1))
        least = "" if game.private else (
            "<fieldset><legend>Nombre de joueurs</legend>"
            + _number_field("minimum", "Je joue seulement à partir de ce nombre de joueurs",
                            typed.get("minimum", game.minimum), game.minimum, game.maximum)
            + "<p class=\"muted\">Si elle commence avec moins de joueurs, vous êtes inscrit d’office à la suivante, sauf si "
              "l’administrateur décide de la lancer quand même.</p></fieldset>")
        form = self._form(account, "/inscription", (
            f'{_hidden(partie=game.id)}<fieldset><legend>Votre personnage</legend><label>Pseudonyme <input type="text" '
            f'name="pseudonyme" value="{escape(str(typed.get("pseudonyme", "")), quote=True)}" maxlength="{PSEUDONYM_LIMIT}" '
            f'autocomplete="off" required></label>'
            + ("</fieldset>" if game.cruel else f'{roles}<details><summary>Quelle classe choisir ?</summary>{class_list()}</details>'
            + _number_field("tour_final", f"Dernier tour souhaité ({MIN_TURNS} à {MAX_TURNS})",
                            typed.get("tour_final", _DEFAULT_TURNS), MIN_TURNS, MAX_TURNS)
            + "<p class=\"muted\">Votre première classe vous est donnée autant que possible : les sept classes sont réparties "
            f"également. Le dernier tour est la moyenne des souhaits et reste secret.</p></fieldset>{least}")),
            "M’inscrire" if entry is None else "Enregistrer mes choix")
        leave = "" if entry is None else self._form(account, "/retrait", _hidden(partie=game.id), "Me désinscrire", style="discret")
        state = "" if entry is None else '<p class="avis ok">Vous êtes inscrit.</p>'
        return (f'{intro}{state}{form}{leave}<p class="muted">L’inscription est anonyme : les autres joueurs voient seulement le nombre '
                'd’inscrits. L’administrateur, lui, voit les inscriptions.</p></section></details>')

    def _admin_page(self, account: str, code: Optional[str], typed: Optional[dict] = None, path: str = "") -> str:
        rules = self._lobby.rules()
        general = typed if typed is not None and path == "/admin/reglages" else {
            "jours": rules.turn_days, "delai": rules.delay_days, "minimum": rules.minimum, "maximum": rules.maximum}
        fresh = typed if typed is not None and path == "/admin/creer" else {
            "nom": "", "jours": rules.turn_days, "minimum": rules.minimum, "maximum": rules.maximum, "mondes": WORLDS_PER_PLAYER, "chose": "oui"}

        def sizes(values):
            return (_number_field("minimum", "Joueurs au minimum", values.get("minimum", ""), MIN_PLAYERS, MAX_PLAYERS)
                    + _number_field("maximum", "Joueurs au maximum", values.get("maximum", ""), MIN_PLAYERS, MAX_PLAYERS))

        settings = self._form(account, "/admin/reglages", "<fieldset>" + _number_field(
            "jours", "Durée d’un tour (jours)", general.get("jours", ""), 1, MAX_TURN_DAYS) + _number_field(
            "delai", "Délai avant le départ (jours)", general.get("delai", ""), 1, MAX_DELAY_DAYS) + sizes(general) + "</fieldset>",
            "Enregistrer les réglages")
        create = self._form(account, "/admin/creer", (
            f'<fieldset><label>Nom de la partie <input type="text" name="nom" maxlength="{LABEL_LIMIT}" required '
            f'value="{escape(str(fresh.get("nom", "")), quote=True)}"></label>'
            + _number_field("jours", "Durée d’un tour (jours)", fresh.get("jours", ""), 1, MAX_TURN_DAYS) + sizes(fresh)
            + _number_field("mondes", "Mondes par joueur", fresh.get("mondes", ""), MIN_WORLDS_PER_PLAYER, MAX_WORLDS_PER_PLAYER)
            + f'<label><input type="checkbox" name="chose" value="oui"{" checked" if fresh.get("chose") == "oui" else ""}> Avec '
            f"La Chose</label><p class=\"muted\">{_THING}</p></fieldset>"), "Créer la partie privée")
        games = self._lobby.games()
        rows = "".join(
            f'<tr><td><a href="{self._home}/admin/partie?id={g.id}">{escape(g.label)}</a></td><td>{_kind(g)[0].upper()}{_kind(g)[1:]}</td>'
            f'<td>{_STATES[g.state]}</td><td>{g.count} / {g.maximum}</td><td>{"" if g.turn is None else g.turn}</td></tr>'
            for g in games if g.shelved is None)
        put_away = "".join(f'<li><a href="{self._home}/admin/partie?id={g.id}">{escape(g.label)}</a></li>' for g in games if g.shelved == ARCHIVED)
        put_away = f'<details><summary>Parties archivées</summary><ul>{put_away}</ul></details>' if put_away else ""
        active = {"/admin/reglages": "reglages", "/admin/creer": "creer"}.get(path) or ("reglages" if code == "reglages" else "parties")
        return self._screen(account, "Administration", tabs("administration", (
            ("parties", "Parties", '<section><h2>Parties</h2><div class="tableau"><table><thead><tr><th>Nom</th><th>Type</th><th>État</th><th>Joueurs</th>'
             f'<th>Tour</th></tr></thead><tbody>{rows}</tbody></table></div>{put_away}</section>'),
            ("creer", "Nouvelle partie privée", f'<section class="enrollment"><h2>Nouvelle partie privée</h2>{create}</section>'),
            ("reglages", "Réglages généraux", '<section class="enrollment"><h2>Réglages généraux</h2><p class="muted">Ils valent pour la partie publique ouverte et les '
             'suivantes. Une partie commencée garde les siens. La partie CRUEL n’en suit que la durée d’un tour. Le délai compte depuis l’ouverture des inscriptions.</p>'
             f'{settings}</section>'),
            ("utilisateurs", "Utilisateurs", '<section class="enrollment"><h2>Utilisateurs</h2><p>Comptes, administrateurs et adresses bloquées.</p>'
             f'<p><a class="bouton" href="{self._home}/admin/utilisateurs">Administrer les utilisateurs</a></p></section>')), active), code, "/admin")

    def _person_actions(self, account: str, user: User) -> str:
        """Dans la liste : débloquer et changer de rôle d'un clic. Bloquer passe par la fiche, qui en dit les conséquences (NBL-D495)."""
        def act(action, text, **values):
            return self._form(account, action, _hidden(retour="liste", **values), text, style="action")

        if user.account == account:
            return '<span class="muted">Votre compte</span>'
        found = act("/admin/debloquer", "Débloquer", adresse=user.address) if user.blocked else ""
        if user.administrator:
            found += act("/admin/destituer", "Repasser joueur", compte=user.account)
        elif not user.blocked:
            found += (act("/admin/nommer", "Rendre administrateur", adresse=user.address)
                      + f'<a class="bouton" href="{self._home}/admin/utilisateur?compte={user.account}#blocage">Bloquer…</a>')
        return f'<div class="actions-compte">{found}</div>'

    def _users_page(self, account: str, code: Optional[str], typed: Optional[dict] = None, path: str = "", *,
                    sought: str = "", shown: str = "tous") -> str:
        """Tous les comptes, avec leur rôle et leur état (NBL-D490). Une ligne mène à la fiche, où sont les actions."""
        users, wanted = self._lobby.users(), sought.strip().lower()
        listed = [user for user in users if wanted in user.address and _FILTERS[shown][1](user)]
        rows = "".join(
            '<tr role="row"><td role="cell">' + (escape(user.address) if user.account is None else
                          f'<a href="{self._home}/admin/utilisateur?compte={user.account}">{escape(user.address)}</a>')
            + (" (vous)" if user.account == account else "") + f'</td><td role="cell" data-titre="État">{_standing(user)}</td><td role="cell" data-titre="Rôle">{_role(user)}</td>'
            f'<td role="cell" data-titre="Inscrit">{user.waiting}</td>'
            f'<td role="cell" data-titre="En cours">{user.running}</td><td role="cell" data-titre="Terminées">{user.ended}</td>'
            f'<td role="cell">{self._person_actions(account, user)}</td></tr>' for user in listed)
        table = (f'<div class="tableau en-fiches"><table role="table"><thead><tr><th>Adresse</th><th>État</th><th>Rôle</th><th>Inscrit</th><th>En cours</th>'
                 f"<th>Terminées</th><th>Actions</th></tr></thead><tbody>{rows}</tbody></table></div>" if listed else "<p>Aucun utilisateur ne correspond.</p>")
        options = "".join(f'<option value="{name}"{" selected" if name == shown else ""}>{label}</option>' for name, (label, _) in _FILTERS.items())
        search = self._form(account, "/admin/utilisateurs", (
            f'<label>Adresse contenant <input type="search" name="cherche" maxlength="254" autocomplete="off" value="{escape(sought, quote=True)}"></label> '
            f'<label>Montrer <select name="montrer">{options}</select></label> '), "Chercher")

        def address_form(action, button):
            value = escape(typed.get("adresse", ""), quote=True) if typed is not None and path == action else ""
            return self._form(account, action, '<label>Adresse de courriel <input type="text" inputmode="email" name="adresse" '
                              f'maxlength="254" autocomplete="off" required value="{value}"></label>', button)

        return self._screen(account, "Utilisateurs", (
            f'<section><p>{plural(sum(u.account is not None for u in users), "compte")} · {plural(sum(u.administrator for u in users), "administrateur")}'
            f' · {plural(sum(u.blocked for u in users), "bloqué")}. Ouvrez une adresse pour voir ses parties.</p>{search}'
            f'<p class="muted" role="status">{len(listed)} sur {len(users)} dans la liste</p>{table}'
            '<p class="muted">« Sans mot de passe » : la personne est invitée ou inscrite, mais n’a pas encore choisi de mot de passe.</p></section>'
            '<section class="enrollment"><h2>Ajouter un administrateur</h2><p class="muted">Les administrateurs ont tous les mêmes droits, y compris '
            f'celui d’en ajouter ou d’en retirer. Un courriel prévient la personne.</p>{address_form("/admin/nommer", "Ajouter cet administrateur")}</section>'
            '<section class="enrollment"><h2>Bloquer une adresse</h2><p class="muted">Elle peut ne pas avoir de compte. '
            f'{_BLOCKING}</p>{address_form("/admin/bloquer", "Bloquer cette adresse")}</section>'), code, "/admin/utilisateurs")

    def _user_page(self, account: str, who: str, code: Optional[str]) -> str:
        """Une personne : son rôle, son état, ses parties, et ce qu'un administrateur peut y changer."""
        user, games = self._lobby.user(who)
        rows = "".join(
            f'<tr><td><a href="{self._home}/admin/partie?id={game.id}">{escape(game.label)}</a></td><td>{escape(name)}</td>'
            f'<td>{_STATES[game.state]}{", archivée" if game.shelved == ARCHIVED else ""}</td></tr>' for game, name in games)
        body = (f'<p><a href="{self._home}/admin/utilisateurs">Tous les utilisateurs</a></p><section><p>{_role(user)} · {_standing(user)}</p><h2>Parties</h2>' + (
            '<div class="tableau"><table><thead><tr><th>Partie</th><th>Pseudonyme</th><th>État</th></tr></thead>'
            f"<tbody>{rows}</tbody></table></div>" if games else "<p>Aucune partie.</p>") + "</section>")
        address = _hidden(adresse=user.address)
        effects = "".join(f"<li>{escape(game.label)} : {'son inscription est retirée' if game.state is State.OPEN else 'elle garde sa place, sans pouvoir jouer'}.</li>"
                          for game, _ in games if game.state in (State.OPEN, State.LAUNCHING, State.RUNNING))
        effects = f"<p>Pour cette personne :</p><ul>{effects}</ul>" if effects else ""
        if who == account:
            body += '<section class="enrollment"><p>C’est votre compte : seul un autre administrateur peut changer votre rôle.</p></section>'
        elif user.blocked:
            body += ('<section class="enrollment" id="blocage"><h2>Blocage</h2><p>Débloquée, cette personne pourra de nouveau se connecter et s’inscrire. '
                     "Les inscriptions perdues ne reviennent pas.</p>" + self._form(account, "/admin/debloquer", address, "Débloquer") + "</section>")
            if user.administrator:  # « Ne plus m'écrire » peut bloquer un administrateur sans mot de passe.
                body += ('<section class="enrollment"><h2>Rôle</h2><p>Cette personne garde le rôle d’administrateur, sans pouvoir se connecter.</p>'
                         + self._form(account, "/admin/destituer", _hidden(compte=who), "Retirer le rôle d’administrateur") + "</section>")
        elif user.administrator:
            body += ('<section class="enrollment"><h2>Rôle</h2><p>Cette personne a les mêmes droits que vous. Pour la bloquer, retirez-lui '
                     "d’abord ce rôle.</p>" + self._form(account, "/admin/destituer", _hidden(compte=who), "Retirer le rôle d’administrateur")
                     + "</section>")
        else:
            body += ('<section class="enrollment"><h2>Rôle</h2><p>Un administrateur règle le site, gère les parties et les utilisateurs, et '
                     "voit les adresses. Un courriel prévient la personne.</p>" + self._form(account, "/admin/nommer", address, "Rendre administrateur")
                     + f'</section><section class="enrollment" id="blocage"><h2>Blocage</h2><p>{_BLOCKING} Aucun courriel ne prévient la personne.</p>{effects}'
                     + self._form(account, "/admin/bloquer", address, "Bloquer") + "</section>")
        return self._screen(account, user.address, body, code, "/admin/utilisateurs")

    def _closing(self, game, entries, confirmed) -> str:
        """Qui a rendu ses ordres et qui ne l'a pas fait, puis la clôture (NBL-D412)."""
        try:
            turn, sent = self._submissions(game.id)
        except (DurabilityError, OSError):
            _LOG.exception("partie %s : ordres rendus illisibles", game.id)
            return ('<p class="blocking">La partie est illisible pour l’instant : ni la liste des ordres rendus ni la clôture ne sont '
                    "disponibles. La cause est dans le journal du service.</p>")
        if turn != game.turn:
            return "<p>Le tour vient de changer : rechargez la page.</p>"
        players = sorted((entry for entry, _ in entries), key=lambda e: (e.account in sent, e.pseudonym.casefold()))
        rows = "".join(f'<tr><td>{escape(e.pseudonym)}</td><td>' + (
            f'Ordres rendus : {plural(sent[e.account].order_count, "ordre")}, le {_time(sent[e.account].registered_at)}' if e.account in sent
            else '<strong class="blocking">Ordres non rendus</strong>') + "</td></tr>" for e in players)
        if game.absent:
            rows += f'<tr><td>{plural(game.absent, "absent")}</td><td class="muted">Ne donnent jamais d’ordres</td></tr>'
        late = sum(e.account not in sent for e in players)
        text = f"Clore le tour {game.turn} pour tous les joueurs" + (
            "" if not late else ", même si " + ("un joueur n’a" if late == 1 else f"{late} joueurs n’ont") + " pas rendu d’ordres")
        return (f'<h3>{len(players) - late} sur {plural(len(players), "joueur")} : ordres rendus</h3><div class="tableau"><table><thead><tr><th>Joueur</th>'
                f"<th>Ordres du tour {game.turn}</th></tr></thead><tbody>{rows}</tbody></table></div>"
                + confirmed("/admin/clore", text, "Clore le tour maintenant", tour=game.turn))

    def _shelving(self, account: str, game: Game, typed: Optional[dict]) -> str:
        """Archiver, ou supprimer en tapant le nom de la partie (NBL-D428)."""
        archived = game.shelved == ARCHIVED
        chosen = (typed or {}).get("classement", "garder")
        choice = "".join(
            f'<label><input type="radio" name="classement" value="{value}"{" checked" if value == chosen else ""}> {text}</label>'
            for value, text in (("garder", "Garder le classement final dans l’historique et les statistiques"),
                                ("effacer", "Effacer aussi le classement final")))
        return ('<section class="enrollment"><h2>Archiver</h2>'
                + ("<p>Cette partie est archivée : ses joueurs et vous la retrouvez dans « Historique ».</p>" if archived else
                   "<p>La partie quitte l’accueil de ses joueurs et la liste principale de l’administration. Rien n’est effacé : ses joueurs la "
                   "relisent depuis « Historique », et vous pouvez la remettre dans les listes.</p>")
                + self._form(account, "/admin/archiver", _hidden(partie=game.id, **({"retour": "oui"} if archived else {})),
                             "Remettre dans les listes" if archived else "Archiver la partie", style="discret" if archived else "principal")
                + '</section><section class="enrollment"><h2>Supprimer définitivement</h2><p>Les cartes, les ordres, les comptes rendus, les '
                  'messages et les notes de cette partie sont effacés pour tous ses joueurs. C’est sans retour depuis le site. Les sauvegardes '
                  'déjà faites la contiennent encore, jusqu’à leur propre effacement. Aucun courriel ne prévient les joueurs.</p>'
                + self._form(account, "/admin/supprimer", (
                    f'{_hidden(partie=game.id)}<fieldset><legend>Classement</legend>{choice}</fieldset><label>Pour confirmer, tapez le nom de la partie : '
                    f'<strong>{escape(game.label)}</strong> <input type="text" name="nom" maxlength="{LABEL_LIMIT}" autocomplete="off" required></label>'),
                    "Supprimer définitivement", style="discret") + "</section>")

    def _referee_part(self, account: str, game: Game) -> str:
        """L'arbitre de la partie, à choisir jusqu'au départ (NBL-D499)."""
        if game.state is State.CANCELLED or game.shelved == ERASED:
            return ""
        referee, waiting = self._lobby.referee(game.id), game.state is State.OPEN
        if referee is None:
            said = "" if game.state is State.ENDED else ('<p class="avis blocking">Aucun arbitre : tous les administrateurs sont inscrits à cette partie. '
                    'Nommez un autre administrateur dans « Utilisateurs » : il sera désigné aussitôt.</p>')
        else:
            said = f"<p><strong>{escape(referee[1])}</strong>{' (vous)' if referee[0] == account else ''}</p>"
            if self._lobby.arbitrates(account, game.id):
                said += f'<p><a class="bouton principal" href="{self._home}/arbitre/{game.id}/">Suivre la partie et écrire aux joueurs</a></p>'
        choices = self._lobby.able_referees(game.id) if waiting else []
        if len(choices) > 1:
            options = "".join(f'<option value="{who}"{" selected" if referee is not None and who == referee[0] else ""}>{escape(address)}</option>' for who, address in choices)
            said += self._form(account, "/admin/arbitre", f'{_hidden(partie=game.id)}<label>Arbitre <select name="compte">{options}</select></label>', "Choisir cet arbitre")
        if not said:
            return ""
        return (f'<section><h2>Arbitre</h2>{said}<p class="muted">Lui seul voit la partie pendant qu’elle se joue, et il peut écrire à un joueur. '
                + ("Il se choisit avant le départ, parmi les administrateurs qui ne sont pas inscrits. Sans choix, l’un d’eux est désigné d’office."
                   if waiting else "Il ne change plus une fois la partie commencée, sauf s’il n’est plus administrateur.") + "</p></section>")

    def _game_page(self, account: str, number: int, code: Optional[str], typed: Optional[dict] = None) -> str:
        game, entries, invited, removed = self._lobby.roster(number)
        waiting = game.state is State.OPEN

        def button(action, who, text):
            return self._form(account, action, _hidden(partie=number, compte=who), text, style="discret") if waiting else ""

        rows = "".join(
            f"<tr><td>{escape(address)}</td><td>{escape(e.pseudonym)}</td>"
            f'<td>{", ".join(role.capitalize() for role in e.roles) if waiting else e.role.capitalize() if game.state is State.ENDED else "masquées"}</td>'
            f'<td>{"" if game.private or game.cruel else e.minimum}</td><td>{button("/admin/retirer", e.account, "Retirer")}</td></tr>' for e, address in entries)
        final = self._lobby.results(number)
        ranking = "" if not final else ("<section><h2>Classement final</h2>" + standings_table(final) + "</section>")
        state = "Supprimée" if game.shelved == ERASED else _STATES[game.state] + (", archivée" if game.shelved == ARCHIVED else "")
        body = (f'<p>{state} · partie {_kind(game)} · {game.count} sur '
                f'{game.maximum} joueurs{f" et {plural(game.absent, "absent")}" if game.absent else ""}, {game.minimum} au minimum · {_pace(game.turn_days)}'
                + (f" · départ possible dès le {_time(game.due)}" if game.due is not None else "")
                + (f" · tour {game.turn}, clôture le {_time(game.deadline)}" if game.state is State.RUNNING else "") + "</p>"
                + ranking + self._referee_part(account, game) + '<section><h2>Inscrits</h2>' + (
                    '<div class="tableau"><table><thead><tr><th>Adresse</th><th>Pseudonyme</th><th>Classes</th>'
                    f'<th>{"" if game.private or game.cruel else "Minimum"}</th><th></th></tr></thead><tbody>{rows}</tbody></table></div>'
                    if entries else "<p>Aucun inscrit pour l’instant.</p>") + "</section>")
        if waiting and game.private:
            text = "" if typed is None else escape(typed.get("adresses", ""))
            body += '<section><h2>Invitations</h2>' + self._form(account, "/admin/inviter", (
                f'{_hidden(partie=number)}<label>Adresses de courriel, séparées par des espaces, des virgules ou des retours à la ligne '
                f'<textarea name="adresses" rows="4" required>{text}</textarea></label>'), "Inviter")
            if invited:
                body += "<h3>Sans inscription pour l’instant</h3>" + "".join(
                    f'<div class="ordre">{escape(address)}{button("/admin/retirer", who, "Retirer l’invitation")}</div>'
                    for who, address in invited)
            body += "</section>"
        if waiting and removed:
            body += "<section><h2>Joueurs retirés</h2>" + "".join(
                f'<div class="ordre">{escape(address)}'
                f'{"" if game.private else button("/admin/readmettre", who, "Autoriser de nouveau")}</div>' for who, address in removed)
            body += ('<p class="muted">Pour faire revenir un joueur, invitez-le de nouveau.</p>' if game.private else "") + "</section>"

        def confirmed(action, text, label, style="principal", **more):
            return self._form(account, action, (f'{_hidden(partie=number, **more)}<label><input type="checkbox" name="confirmer" value="oui" '
                                                f'required> {text}</label>'), label, style=style)

        if game.forced and game.state is State.RUNNING:
            body += f"<section><h2>Tour {game.turn}</h2>" + (
                "<p>Clôture demandée. Le tour suivant s’ouvre dans quelques minutes au plus : rechargez la page.</p>"
                if game.closing == game.turn else
                "<p>Cette partie a été lancée de force : vous pouvez en clore les tours sans attendre l’échéance. Les ordres déjà "
                "envoyés comptent ; les brouillons non envoyés ne comptent pas.</p>" + self._closing(game, entries, confirmed)) + "</section>"
        if game.state is State.ENDED:
            body += self._shelving(account, game, typed)
        if waiting:
            body += (f"<section><h2>La Chose</h2><p>{'Elle est présente dans cette partie.' if game.thing else 'Elle est retirée de cette partie.'}"
                     f" {_THING}</p>" + self._form(account, "/admin/chose", _hidden(partie=number, chose="non" if game.thing else "oui"),
                                                    "Retirer La Chose" if game.thing else "Remettre La Chose", style="discret") + "</section>")
            body += "<section><h2>Départ</h2>"
            if game.private and game.count >= game.minimum:
                body += confirmed("/admin/lancer", f"Commencer avec {plural(game.count, 'joueur')}", "Lancer la partie",
                                  inscrits=game.count)
            else:
                missing = max(0, game.places - game.count)
                body += (f"<p>Il faut {game.minimum} inscrits au moins pour lancer la partie.</p>" if game.private else
                         f"<p>Cette partie commence d’elle-même dès qu’elle réunit {CRUEL_PLAYERS} joueurs.</p>" if game.cruel else
                         "<p>Cette partie commence d’elle-même quand ses conditions sont réunies.</p>")
                body += "<p>Pour un essai, vous pouvez forcer le départ dès un inscrit" + (
                    "." if game.private else ". Une nouvelle partie CRUEL ouvre aussitôt." if game.cruel else ". Tous les inscrits commencent alors, même ceux qui voulaient plus de joueurs, et une "
                    "nouvelle partie publique ouvre.") + (
                    f" Il y a toujours {game.places} départs : les places vides sont tenues par des absents, qui ne donnent jamais "
                    "d’ordres." if missing else "") + "</p>"
                if game.count:
                    body += confirmed("/admin/lancer", f"Forcer le départ avec {plural(game.count, 'joueur')}" + (
                        f" et {plural(missing, 'absent')}" if missing else ""), "Forcer le départ", forcer="oui", inscrits=game.count)
            if game.private:
                body += confirmed("/admin/annuler", "Annuler définitivement cette partie", "Annuler la partie", "discret")
            body += "</section>"
        return self._screen(account, game.label, body, code)
