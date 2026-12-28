"""Écrans d'accueil et d'administration des parties (NBL-D404 à D408, D490). Le compte vient de la connexion, jamais du formulaire."""

from hmac import compare_digest, digest
from html import escape
import logging
from secrets import token_bytes
from typing import Optional

from nebula.comptes.access import INVITE, PER_SITE, AccessStorageError
from nebula.creation.launch import (
    CRUEL_PLAYERS, MAX_PLAYERS, MAX_TURNS, MAX_WORLDS_PER_PLAYER, MIN_PLAYERS, MIN_TURNS, MIN_WORLDS_PER_PLAYER,
    WORLDS_PER_PLAYER,
)
from nebula.ecrans.board_html import plural
from nebula.ecrans.board_icons import icon, planet
from nebula.ecrans.board_pages import standings_table
from nebula.ecrans.board_style import POLICY, page
from nebula.ecrans.deposit_html import _time
from nebula.ecrans.draft_web import _body, _number, _params
from nebula.ecrans.help import class_list, public_help
from nebula.ecrans.history import game_body, game_facts, history_body
from nebula.ecrans.page_frame import action_link, banner, chip, heading, sign_out, tabs, top_bar
from nebula.ecrans.web import _response
from nebula.partie.durable import DurabilityError
from nebula.partie.publication import PlayerAccessDenied
from nebula.regles.orders import CRUEL_TURNS
from nebula.regles.research import CLASSES
from .lobby import (
    ARCHIVED, CHOICES, ERASED, LABEL_LIMIT, MAX_DELAY_DAYS, MAX_TURN_DAYS, PSEUDONYM_LIMIT, Entry, Game, Lobby,
    LobbyError, Rules, State, User,
)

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


def openings(games: list[Game]) -> str:
    """Prochaines parties, pour la page de connexion : aucun nom, de simples nombres."""
    if not games:
        return ""
    paces = {_pace(game.turn_days) for game in games}
    rows = "".join(f'<li><strong>{escape(game.label)}</strong><span class="muted">{game.count} / {game.maximum} inscrit{"s" if game.maximum > 1 else ""}'
                   f'{"" if len(paces) == 1 else f", {_pace(game.turn_days)}"}</span></li>' for game in games)
    pace = paces.pop() if len(paces) == 1 else ""
    return (f'<section class="ouvertes"><h2 class="surtitre muted">Inscriptions ouvertes</h2><ul>{rows}</ul>'
            f'<p class="muted">{pace[:1].upper() + pace[1:] + ". " if pace else ""}Il suffit de créer un compte pour s’inscrire.</p></section>')


def _role(user: User) -> str:
    return "Administrateur" if user.administrator else "Joueur" if user.account is not None else "Aucun compte"


def _standing(user: User) -> str:
    return chip("Bloqué", "arret", "cadenas") if user.blocked else chip("Actif", "ok", "coche") if user.password else chip("Sans mot de passe", "attention", "historique")


def _kind_chip(game: Game) -> str:
    return chip("CRUEL", "cruel") if game.cruel else chip("Sur invitation") if game.private else chip("Publique", "ok")


def _number_field(name: str, label: str, value, low: int, high: int) -> str:
    return (f'<label><span>{label}</span> <input type="number" name="{name}" value="{escape(str(value), quote=True)}" min="{low}" '
            f'max="{high}" required></label>')


def _sizes(values) -> str:
    return (_number_field("minimum", f"Joueurs au minimum · {MIN_PLAYERS} à {MAX_PLAYERS}", values.get("minimum", ""), MIN_PLAYERS, MAX_PLAYERS)
            + _number_field("maximum", f"Joueurs au maximum · {MIN_PLAYERS} à {MAX_PLAYERS}", values.get("maximum", ""), MIN_PLAYERS, MAX_PLAYERS))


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
                account, "Page introuvable", f'<div class="gros-boutons court">{action_link(f"{self._home}/", "Revenir aux parties", "retour", "bouton principal")}</div>',
                lead="Cette page n’existe pas ou n’est plus à jour.")
        except AccessStorageError:
            status, body = "503 Service Unavailable", page("Service indisponible", (
                '<body class="page"><main><h1>Service indisponible</h1><p>Réessayez dans un instant.</p></main></body>'))
        return _response(start_response, status, body, method=method, forms=True, policy=POLICY, location=location)

    # ----------------------------------------------------------------------------------------- transport

    def _token(self, account: str) -> str:
        return digest(self._secret, f"nebula/accueil/1/{account}".encode("utf-8"), "sha256").hex()

    def _form(self, account: str, action: str, body: str, button: str, *, style: str = "principal", after: str = "") -> str:
        return (f'<form method="post" class="order-form" action="{self._home}{action}">{_hidden(jeton=self._token(account))}'
                f'{body}<button class="{style}">{button}</button>{after}</form>')

    def _administrator(self, account: str) -> None:
        if not self._lobby.is_administrator(account):
            raise PlayerAccessDenied()

    def _get(self, environ, account: str) -> str:
        path, query = environ["PATH_INFO"], _params(environ.get("QUERY_STRING", ""), 1024)
        code = query.pop("avis", None)
        if path == "/" and not query:
            return self._lobby_page(account, code)
        if path == "/aide" and not query:
            return self._screen(account, "Comment jouer", public_help(), None, "/aide", lead="Jeu de stratégie au tour par tour, par correspondance.")
        if path == "/inscription" and query.keys() == {"partie"}:
            return self._entry_page(account, _number(query["partie"]), code)
        if path == "/compte" and not query:
            return self._account_page(account, code)
        if path == "/historique" and not query:
            return self._screen(account, "Historique", history_body(
                self._home, self._lobby.history(account), self._lobby.public_results(), account), None, "/historique")
        if path == "/historique" and query.keys() == {"partie"}:
            number = _number(query["partie"])
            game, final = next((item for item in self._lobby.history(account) if item[0].id == number), (None, None))
            if game is None:
                raise PlayerAccessDenied()
            mine = self._lobby.plays(account, number) and game.shelved != ERASED
            gone = '<p class="muted">Cette partie a été supprimée : seul son classement est gardé.</p>' if game.shelved == ERASED else ""
            return self._screen(account, game.label, game_body(final) + gone, None, "/historique", lead=game_facts(game, final),
                                back=action_link(f"{self._home}/historique", "Toutes les parties terminées", "retour"),
                                actions=action_link(f"{self._home}/partie/{number}/", "Revoir ma partie", "historique", "bouton principal") if mine else "")
        if path == "/admin" and not query:
            self._administrator(account)
            return self._admin_page(account, code)
        if path == "/admin/nouvelle" and not query:
            self._administrator(account)
            return self._new_page(account, code)
        if path == "/admin/partie" and query.keys() == {"id"}:
            self._administrator(account)
            return self._game_page(account, _number(query["id"]), code)
        if path == "/admin/utilisateurs" and not query:
            self._administrator(account)
            return self._users_page(account, code)
        if path == "/admin/utilisateur" and query.keys() == {"compte"}:
            self._administrator(account)
            return self._user_page(account, query["compte"], code)
        if path == "/admin/blocage" and query.keys() == {"compte"}:
            self._administrator(account)
            return self._block_page(account, query["compte"])
        raise PlayerAccessDenied()

    def _post(self, environ, account: str):
        path = environ["PATH_INFO"]
        fields = _body(environ, max_fields=12, limit=_BODY_LIMIT)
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
            elif path == "/inscription":
                body = self._entry_page(account, _number(fields["partie"]), code, fields)
            elif not path.startswith("/admin"):
                body = self._lobby_page(account, code)
            elif path in _PEOPLE:
                body = self._users_page(account, code, fields, path)
            elif "partie" in fields:
                body = self._game_page(account, _number(fields["partie"]), code, fields)
            elif path == "/admin/creer":
                body = self._new_page(account, code, fields)
            else:
                body = self._admin_page(account, code, fields)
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

    def _screen(self, account: str, title: str, body: str, code: Optional[str] = None, active: str = "", **head) -> str:
        """`head` : le reste du haut d'écran, voir `heading`."""
        links = [("/", "Mes parties", "outils"), ("/historique", "Historique", "historique"), ("/aide", "Aide", "aide"), ("/compte", "Mon compte", "compte")]
        if self._lobby.is_administrator(account):
            links += [("/admin", "Administration", "bouclier"), ("/admin/utilisateurs", "Utilisateurs", "population")]
        bar = top_bar(f"{self._home}/", [(self._home + path, text, picture, path == active) for path, text, picture in links],
                      right=sign_out(self._home))
        wrong = _ERRORS.get(code) or _DELETION.get(code)
        said = banner("ok", _NOTICES[code], role="status") if code in _NOTICES else banner("blocking", wrong, role="alert") if wrong else ""
        return page(title, f'<body class="page">{bar}<main>{heading(title, **head)}{said}{body}</main></body>')

    def _back(self, path: str, text: str) -> str:
        return action_link(f"{self._home}{path}", text, "retour")

    def _account_page(self, account: str, code: Optional[str]) -> str:
        """Ce que le site garde sur la personne, et la suppression de son compte (NBL-D418)."""
        def kept(title, *rows):
            return f'<details class="deplier neutre"><summary>{icon("chevron", "chevron")}{title}</summary><ul>{"".join(f"<li>{row}</li>" for row in rows)}</ul></details>'
        return self._screen(account, "Mon compte", (
            f'<div class="deux moitie"><section><h2>Adresse de connexion</h2><p class="adresse ok">{escape(self._lobby.address(account))}</p>'
            '<p class="muted">Elle sert à vous connecter et à vous envoyer les courriels de vos parties. Les autres joueurs ne la voient jamais ; les administrateurs du site la voient.</p>'
            f'<div class="partie-suivante"><h2>Mot de passe</h2><p class="muted">Un changement de mot de passe déconnecte vos autres appareils.</p>'
            f'<p>{action_link(f"{self._home}/mot-de-passe", ("Changer mon" if self._lobby.has_password(account) else "Choisir un") + " mot de passe", "cadenas", "bouton")}</p></div></section>'
            '<section><h2>Données conservées</h2>'
            + kept("Identifiants et session", "Votre mot de passe : seulement une empreinte, qui ne permet pas de le relire.",
                   "Votre connexion : un témoin (cookie) de session, nécessaire au fonctionnement, effacé à la déconnexion. Le site ne pose aucun autre témoin et ne mesure pas votre navigation.",
                   "Rien n’est transmis à un tiers, sauf les courriels, qui passent par le service d’envoi du site.")
            + kept("Inscriptions et résultats", "Vos inscriptions : pseudonyme, classes demandées et réglages choisis pour chaque partie.",
                   "Vos résultats : à la fin d’une partie, son classement (pseudonymes, classes, points) est lisible de ses joueurs ; "
                   "celui d’une partie publique l’est de tous les comptes, dans « Historique », avec les statistiques qui en sont tirées.")
            + kept("Ordres, messages et notes", "Ce que vous jouez : vos ordres, vos messages aux autres joueurs, vos notes et les fichiers que vous chargez dans une partie.",
                   "L’arbitre de la partie, un administrateur qui n’y joue pas, voit pendant la partie les tours joués, avec les ordres et les comptes rendus de tous. "
                   "Une fois la partie terminée, ses joueurs les relisent aussi.", "Vos messages aux autres joueurs et vos notes restent privés.")
            + '<div class="partie-suivante"><h2 class="blocking">Supprimer mon compte</h2><p class="muted">La suppression est définitive. Les parties terminées gardent votre pseudonyme et ce que vous y avez joué.</p>'
            f'<details class="deplier rouge"{" open" if code in _DELETION else ""}><summary>{icon("chevron", "chevron")}Lire les conséquences</summary><p>Votre adresse est effacée, vos inscriptions aux parties qui n’ont pas '
            'commencé sont retirées et vous êtes déconnecté. Créer un compte avec la même adresse en ferait un neuf.</p>'
            + self._form(account, "/compte/supprimer", '<label class="case"><input type="checkbox" name="confirmer" value="oui" required> '
                         'Je confirme la suppression de mon compte</label>', "Supprimer mon compte", style="danger")
            + '</details></div></section></div>'), code, "/compte", lead="Ces informations concernent votre accès au site.")

    def _lobby_page(self, account: str, code: Optional[str]) -> str:
        running, ended, open_games = [], [], []
        for game, entry, removed in self._lobby.for_player(account):
            if game.state is State.OPEN:
                open_games.append((game, entry, removed))
            else:
                (ended if game.state is State.ENDED else running).append((game, entry))
        running.sort(key=lambda row: (row[0].deadline is not None, row[0].deadline))  # L'échéance la plus proche d'abord ; un départ en cours avant tout.
        rows = lambda games: "".join(self._own_game(*row, first=not rank) for rank, row in enumerate(games))
        block = lambda title, count, lines: (f'<h2 class="surtitre{"" if count else " muted"}">{title}{f" / {count}" if count else ""}</h2><section class="lignes-parties">{lines}</section>')
        body = ""
        if not self._lobby.has_password(account):  # Compte d'avant NBL-D424, encore connecté par un ancien lien.
            body = ('<section><h2>Choisissez un mot de passe</h2><p>Nebula se connecte maintenant avec votre adresse et un mot de passe, '
                    'sans courriel. Choisissez le vôtre avant votre prochaine connexion.</p>'
                    f'<p>{action_link(f"{self._home}/mot-de-passe", "Choisir un mot de passe", "cadenas", "bouton principal")}</p></section>')
        if running:
            body += block("En cours", len(running), rows(running))
        if open_games:
            body += block("Invitations et inscriptions", 0, "".join(self._open_game(*row) for row in open_games))
        followed = self._lobby.arbitrated(account)
        if followed:
            body += block("Parties que j’arbitre", len(followed), "".join(
                f'<div class="ligne-partie">{planet("neutre")}<p class="nom"><strong>{escape(game.label)}</strong><small>Partie {_kind(game)} · {plural(game.count, "joueur")}</small></p><p>Arbitre</p>'
                f'<p>Tour {game.turn}<small class="echeance">{_time(game.deadline)}</small></p>'
                f'<a class="bouton" href="{self._home}/arbitre/{game.id}/" aria-label="Suivre {escape(game.label, quote=True)}">{icon("oeil")}Suivre</a></div>' for game in followed))
        if ended:
            body += (f'<details class="terminees"{"" if running or open_games else " open"}><summary>{icon("suite", "chevron")}<h2>Mes parties terminées</h2></summary>'
                     f'<section class="lignes-parties">{rows(ended)}</section></details>')
        return self._screen(account, "Mes parties", body, code, "/")

    def _own_game(self, game: Game, entry: Entry, *, first: bool) -> str:
        """`first` : l'échéance la plus proche, dont le bouton ressort."""
        over, starting = game.state is State.ENDED, game.state is State.LAUNCHING
        name = (f'<div class="ligne-partie">{planet("ambre" if over else "autre" if game.cruel else "moi")}<p class="nom"><strong>{escape(game.label)}</strong><small>Partie {_kind(game)} · {plural(game.count, "joueur")}'
                f'{f" et {plural(game.absent, "absent")}" if game.absent else ""}</small></p><p>{escape(entry.pseudonym)} <span class="muted">/</span> {entry.role.capitalize()}</p>')
        if starting:
            return f"{name}<p>L’univers est en cours de création.</p></div>"
        total = f" / {CRUEL_TURNS}" if game.cruel else ""
        when = "" if over else f'Tour {game.turn}{total}<small class="echeance"><span class="cache">Ordres jusqu’au </span>{_time(game.deadline)}</small>'
        word, picture = ("Revoir", "historique") if over else ("Reprendre", "aller")
        return (f'{name}<p>{when}</p><a class="bouton{" principal" if first and not over else ""}" href="{self._home}/partie/{game.id}/" '
                f'aria-label="{word} {escape(game.label, quote=True)}">{icon(picture)}{word}</a></div>')

    def _open_game(self, game: Game, entry: Optional[Entry], removed: bool) -> str:
        said = "Retiré" if removed else "Inscrit" if entry is not None else "Complète" if game.count >= game.maximum else ""
        link = (f'<a class="lien" href="{self._home}/inscription?partie={game.id}" aria-label="Voir les choix, {escape(game.label, quote=True)}">{icon("suite")}Voir les choix</a>')
        return (f'<div class="ligne-partie ouverte"><p class="nom"><strong>{escape(game.label)}</strong></p><p>{_kind_chip(game)}{chip(said, "ok" if entry is not None and not removed else "attention") if said else ""}</p>'
                f'<p>{game.count} / {game.maximum} inscrits</p><p class="muted">{_pace(game.turn_days).capitalize()}</p>{link}</div>')

    def _entry_page(self, account: str, number: int, code: Optional[str], typed: Optional[dict] = None) -> str:
        """L'inscription à une partie : le personnage à gauche, les conditions du départ à droite (NBL-D502)."""
        found = next((row for row in self._lobby.for_player(account) if row[0].id == number and row[0].state is State.OPEN), None)
        if found is None:
            if code is None:
                raise PlayerAccessDenied()
            return self._lobby_page(account, code)  # Elle a commencé ou n'existe plus entre-temps.
        game, entry, removed = found
        back, full = self._back("/", "Mes parties"), entry is None and game.count >= game.maximum
        if game.cruel:
            start = f"<p>Elle commence dès qu’elle réunit {CRUEL_PLAYERS} joueurs.</p><p class=\"muted\">{_CRUEL}</p>"
        elif game.due is None:
            start = "<p>L’administrateur la lance quand il le décide.</p><p class=\"muted\">Partie privée sur invitation.</p>"
        else:
            start = (f"<p>Elle commence dès qu’elle réunit {game.maximum} joueurs. À partir du {_time(game.due)}, elle commence "
                     f"dès qu’au moins {game.minimum} inscrits acceptent le nombre de joueurs atteint.</p>"
                     '<p class="muted">Si elle commence avec moins de joueurs que votre minimum, vous êtes inscrit d’office à la suivante, sauf si l’administrateur décide de la lancer quand même.</p>')
        if not game.cruel:
            start += '<p class="muted">Le dernier tour est la moyenne des souhaits et reste secret.</p>'
        if self._lobby.referee(game.id) is not None:
            start += '<p class="muted">Un administrateur qui ne joue pas l’arbitre : il peut suivre toute la partie et écrire aux joueurs.</p>'
        side = (f'<section class="conditions">{chip("Variante CRUEL", "cruel") if game.cruel else chip("Partie privée") if game.private else chip("Partie publique")}'
                f'<h2>{game.count} / {game.maximum} inscrits</h2><p class="muted">{_pace(game.turn_days).capitalize()}{"" if game.thing else " · sans La Chose"}</p><div class="partie-suivante">{start}'
                '<p class="muted">L’inscription est anonyme : les autres joueurs voient seulement le nombre d’inscrits. L’administrateur, lui, voit les inscriptions.</p>'
                f'<p>{action_link(f"{self._home}/aide", "Comment jouer", "rapport")}</p></div></section>')
        if removed or full:
            why = banner("blocking", "L’administrateur vous a retiré de cette partie.") if removed else banner("condition", _ERRORS["complete"])
            return self._screen(account, game.label, f'<div class="deux large"><section>{why}</section>{side}</div>', code, "/", back=back)
        if typed is None:
            typed = {"pseudonyme": entry.pseudonym, "tour_final": entry.final_turn, "minimum": entry.minimum,
                     **{f"classe{i}": role for i, role in enumerate(entry.roles, 1)}} if entry is not None else {}
        roles = "".join(
            f'<label><span>{"1er" if rank == 1 else f"{rank}e"} choix</span> <select name="classe{rank}" required>'
            '<option value="">Choisir</option>' + "".join(
                f'<option value="{role}"{" selected" if typed.get(f"classe{rank}") == role else ""}>{role.capitalize()}</option>'
                for role in sorted(CLASSES)) + "</select></label>" for rank in range(1, CHOICES + 1))
        fields = (f'{_hidden(partie=game.id)}<label><span>Pseudonyme</span> <input type="text" name="pseudonyme" value="{escape(str(typed.get("pseudonyme", "")), quote=True)}" '
                  f'maxlength="{PSEUDONYM_LIMIT}" autocomplete="off" required></label><p class="muted">{PSEUDONYM_LIMIT} caractères au plus. N’utilisez pas votre adresse de courriel.</p>')
        if not game.cruel:
            least = "" if game.private else _number_field("minimum", f"Minimum de joueurs accepté · {game.minimum} à {game.maximum}", typed.get("minimum", game.minimum), game.minimum, game.maximum)
            fields += (f'<fieldset><legend>Classes souhaitées</legend><div class="champs trois">{roles}</div></fieldset><p class="muted">Choisissez trois classes différentes. Votre première classe vous est donnée '
                       f'autant que possible : les sept classes sont réparties également.</p><details class="deplier"><summary>{icon("chevron", "chevron")}Quelle classe choisir ?</summary>{class_list()}</details>'
                       f'<div class="champs">{_number_field("tour_final", f"Dernier tour souhaité · {MIN_TURNS} à {MAX_TURNS}", typed.get("tour_final", _DEFAULT_TURNS), MIN_TURNS, MAX_TURNS)}{least}</div>')
        form = self._form(account, "/inscription", fields + f'<div class="fin-formulaire"><a class="bouton" href="{self._home}/">Annuler</a>',
                          f'{icon("coche")}{"M’inscrire" if entry is None else "Enregistrer mes choix"}', after="</div>")
        leave = "" if entry is None else (f'<div class="partie-suivante">{self._form(account, "/retrait", _hidden(partie=game.id), "Me désinscrire", style="danger")}</div>')
        state = banner("ok", "Vous êtes inscrit.", "Vous pouvez changer vos choix jusqu’au départ.") if entry is not None and code is None else ""
        return self._screen(account, game.label, f'{state}<div class="deux large"><section class="inscription"><h2>Votre personnage</h2>{form}{leave}</section>{side}</div>', code, "/", back=back)

    def _admin_page(self, account: str, code: Optional[str], typed: Optional[dict] = None) -> str:
        """Les parties et les réglages. `typed` : des réglages refusés, à corriger."""
        rules = self._lobby.rules()
        general = typed or {"jours": rules.turn_days, "delai": rules.delay_days, "minimum": rules.minimum, "maximum": rules.maximum}
        settings = self._form(account, "/admin/reglages", '<div class="champs">' + _number_field(
            "jours", f"Durée d’un tour en jours · 1 à {MAX_TURN_DAYS}", general.get("jours", ""), 1, MAX_TURN_DAYS) + _number_field(
            "delai", f"Délai avant le départ en jours · 1 à {MAX_DELAY_DAYS}", general.get("delai", ""), 1, MAX_DELAY_DAYS) + _sizes(general) + '</div><div class="fin-formulaire">',
            f'{icon("coche")}Enregistrer les réglages', after="</div>")
        games = self._lobby.games()
        rows = "".join(
            f'<tr><th scope="row">{escape(g.label)}</th><td>{_kind(g)[0].upper()}{_kind(g)[1:]}</td>'
            f'<td>{"Départ forcé · " if g.forced and g.state is State.RUNNING else ""}{_STATES[g.state]}</td><td>{g.count} / {g.maximum}</td><td>{"–" if g.turn is None else f"{g.turn:02d}"}</td>'
            f'<td class="nombre"><a class="lien" href="{self._home}/admin/partie?id={g.id}" aria-label="Ouvrir {escape(g.label, quote=True)}">Ouvrir</a></td></tr>'
            for g in games if g.shelved is None)
        put_away = "".join(f'<li><a class="lien" href="{self._home}/admin/partie?id={g.id}">{escape(g.label)}</a></li>' for g in games if g.shelved == ARCHIVED)
        put_away = f'<details class="deplier"><summary>{icon("chevron", "chevron")}Parties archivées</summary><ul>{put_away}</ul></details>' if put_away else ""
        return self._screen(account, "Administration", tabs("administration", (
            ("parties", "Parties", '<section><div class="tableau"><table><thead><tr><th>Nom</th><th>Type</th><th>État</th><th>Joueurs</th>'
             f'<th>Tour</th><th></th></tr></thead><tbody>{rows}</tbody></table></div>{put_away}</section>'),
            ("reglages", "Réglages généraux", f'<div class="deux large"><section><h2>Réglages généraux</h2>{settings}</section><section><h2>À quoi ils servent</h2>'
             '<p class="muted">Ils valent pour la partie publique ouverte et les suivantes. Une partie commencée garde les siens.</p>'
             '<p class="muted">La partie CRUEL n’en suit que la durée d’un tour. Le délai compte depuis l’ouverture des inscriptions.</p></section></div>'),
            ("utilisateurs", "Utilisateurs", '<section><h2>Utilisateurs</h2><p class="muted">Comptes, administrateurs et adresses bloquées.</p>'
             f'<p>{action_link(f"{self._home}/admin/utilisateurs", "Administrer les utilisateurs", "population", "bouton")}</p></section>')),
            "reglages" if typed is not None or code == "reglages" else "parties"), code, "/admin",
            actions=action_link(f"{self._home}/admin/nouvelle", "Nouvelle partie privée", "plus", "bouton principal"))

    def _new_page(self, account: str, code: Optional[str], typed: Optional[dict] = None) -> str:
        """Créer une partie privée ; ce qui a été saisi revient après une erreur."""
        rules = self._lobby.rules()
        fresh = typed or {"nom": "", "jours": rules.turn_days, "minimum": rules.minimum, "maximum": rules.maximum, "mondes": WORLDS_PER_PLAYER, "chose": "oui"}
        form = self._form(account, "/admin/creer", (
            f'<label><span>Nom de la partie</span> <input type="text" name="nom" maxlength="{LABEL_LIMIT}" required value="{escape(str(fresh.get("nom", "")), quote=True)}"></label><div class="champs">'
            + _number_field("jours", f"Durée d’un tour en jours · 1 à {MAX_TURN_DAYS}", fresh.get("jours", ""), 1, MAX_TURN_DAYS)
            + _number_field("mondes", f"Mondes par joueur · {MIN_WORLDS_PER_PLAYER} à {MAX_WORLDS_PER_PLAYER}", fresh.get("mondes", ""), MIN_WORLDS_PER_PLAYER, MAX_WORLDS_PER_PLAYER) + _sizes(fresh)
            + f'</div><label class="case"><input type="checkbox" name="chose" value="oui"{" checked" if fresh.get("chose") == "oui" else ""}> Avec La Chose</label>'
            f'<div class="fin-formulaire"><a class="bouton" href="{self._home}/admin">Annuler</a>'), f'{icon("plus")}Créer la partie privée', after="</div>")
        return self._screen(account, "Nouvelle partie privée", (
            f'<div class="deux large"><section>{form}</section><section><h2>Partie sur invitation</h2><p class="muted">Après la création, invitez les joueurs depuis la fiche de la partie. '
            f'L’administrateur choisit le moment du départ.</p><div class="partie-suivante"><h2>La Chose</h2><p class="muted">{_THING} Vous pourrez changer ce choix avant le départ.</p></div></section></div>'),
            code, "/admin", back=self._back("/admin", "Administration"))

    def _person_actions(self, account: str, user: User) -> str:
        """Dans la liste : débloquer et changer de rôle d'un clic. Bloquer passe par la fiche, qui en dit les conséquences (NBL-D495)."""
        def act(action, text, **values):
            return self._form(account, action, _hidden(retour="liste", **values), text, style="lien")

        found = ""
        if user.account != account:
            found = act("/admin/debloquer", "Débloquer", adresse=user.address) if user.blocked else ""
            if user.administrator:
                found += act("/admin/destituer", "Repasser joueur", compte=user.account)
            elif not user.blocked:
                found += act("/admin/nommer", "Rendre administrateur", adresse=user.address)
        if user.account is not None:
            found += f'<a class="outil" href="{self._home}/admin/utilisateur?compte={user.account}" aria-label="Ouvrir la fiche de {escape(user.address, quote=True)}">{icon("suite")}</a>'
        return f'<div class="actions-compte">{found}</div>'

    def _users_page(self, account: str, code: Optional[str], typed: Optional[dict] = None, path: str = "", *,
                    sought: str = "", shown: str = "tous") -> str:
        """Tous les comptes, avec leur rôle et leur état (NBL-D490). Une ligne mène à la fiche, où sont les actions."""
        users, wanted = self._lobby.users(), sought.strip().lower()
        listed = [user for user in users if wanted in user.address and _FILTERS[shown][1](user)]
        count = lambda user, number: number if user.account is not None else "–"
        rows = "".join(
            '<tr role="row"><td role="cell">' + (escape(user.address) if user.account is None else
                          f'<a class="lien" href="{self._home}/admin/utilisateur?compte={user.account}">{escape(user.address)}</a>')
            + (" (vous)" if user.account == account else "") + f'</td><td role="cell" data-titre="État">{_standing(user)}</td><td role="cell" data-titre="Rôle">'
            f'{f"<strong>{_role(user)}</strong>" if user.administrator else _role(user)}</td><td role="cell" class="nombre" data-titre="Inscriptions">{count(user, user.waiting)}</td>'
            f'<td role="cell" class="nombre" data-titre="En cours">{count(user, user.running)}</td><td role="cell" class="nombre" data-titre="Terminées">{count(user, user.ended)}</td>'
            f'<td role="cell">{self._person_actions(account, user)}</td></tr>' for user in listed)
        table = (f'<div class="tableau en-fiches"><table role="table"><thead><tr><th>Adresse</th><th>État</th><th>Rôle</th><th class="nombre">Inscriptions</th><th class="nombre">En cours</th>'
                 f'<th class="nombre">Terminées</th><th><span class="cache">Actions</span></th></tr></thead><tbody>{rows}</tbody></table></div>' if listed else "<p>Aucun utilisateur ne correspond.</p>")
        # Chaque filtre est un bouton du formulaire : il garde l'adresse cherchée, et tout reste en POST. Le premier bouton, « Rechercher », sert à la touche Entrée.
        filters = "".join(f'<button name="montrer" value="{name}" class="filtre-liste"{" aria-pressed=\"true\"" if name == shown else ""}>{label}</button>' for name, (label, _) in _FILTERS.items())
        search = (f'<form method="post" class="chercher" action="{self._home}/admin/utilisateurs">{_hidden(jeton=self._token(account))}<div class="recherche"><input type="search" name="cherche" maxlength="254" '
                  f'autocomplete="off" aria-label="Adresse contenant" placeholder="Rechercher une adresse…" value="{escape(sought, quote=True)}"><span class="loupe">{icon("loupe")}</span></div>'
                  f'<button name="montrer" value="{shown}" class="chercher-bouton">Rechercher</button><div class="filtres-liste" role="group" aria-label="Montrer">{filters}</div></form>')

        def address_form(action, button, style):
            value = escape(typed.get("adresse", ""), quote=True) if typed is not None and path == action else ""
            return self._form(account, action, '<label><span>Adresse de courriel</span> <input type="text" inputmode="email" name="adresse" '
                              f'maxlength="254" autocomplete="off" required value="{value}"></label>', button, style=style)

        return self._screen(account, "Utilisateurs", (
            f'<section>{search}{table}<div class="suite"><p class="muted" role="status">{len(listed)} sur {len(users)} dans la liste</p>'
            '<p class="muted">« Sans mot de passe » : la personne est invitée ou inscrite, mais n’a pas encore choisi de mot de passe.</p></div></section>'
            '<div class="deux moitie"><section id="ajouter"><h2>Ajouter un administrateur</h2><p class="muted">Les administrateurs ont tous les mêmes droits, y compris '
            f'celui d’en ajouter ou d’en retirer. Un courriel prévient la personne.</p>{address_form("/admin/nommer", f"{icon('plus')}Ajouter cet administrateur", "action")}</section>'
            '<section id="bloquer"><h2>Bloquer une adresse</h2><p class="muted">Elle peut ne pas avoir de compte. '
            f'{_BLOCKING}</p>{address_form("/admin/bloquer", f"{icon('cadenas')}Bloquer cette adresse", "danger")}</section></div>'), code, "/admin/utilisateurs",
            lead=(f'{plural(sum(u.account is not None for u in users), "compte")} · {plural(sum(u.administrator for u in users), "administrateur")}'
                  f' · {plural(sum(u.blocked for u in users), "bloqué")}'),
            actions=action_link("#ajouter", "Ajouter un administrateur", "plus", "bouton") + action_link("#bloquer", "Bloquer une adresse", "cadenas", "bouton"))

    def _user_page(self, account: str, who: str, code: Optional[str]) -> str:
        """Une personne : son rôle, son état, ses parties, et ce qu'un administrateur peut y changer."""
        user, games = self._lobby.user(who)
        rows = "".join(
            f'<tr><th scope="row"><a href="{self._home}/admin/partie?id={game.id}">{escape(game.label)}</a></th><td>{escape(name)}</td>'
            f'<td>{_STATES[game.state]}{", archivée" if game.shelved == ARCHIVED else ""}</td></tr>' for game, name in games)
        listing = (f'<section><div class="suite"><h2>Parties associées</h2><small class="muted">{plural(len(games), "partie")}</small></div>' + (
            '<div class="tableau"><table><thead><tr><th>Partie</th><th>Pseudonyme</th><th>État</th></tr></thead>'
            f"<tbody>{rows}</tbody></table></div>" if games else "<p>Aucune partie.</p>")
            + f'<p class="muted prive">{icon("info")}Les pseudonymes sont propres à chaque partie. La classe et les ordres restent confidentiels.</p></section>')
        address = _hidden(adresse=user.address)
        part = lambda title, text, form, ident="": f'<section{ident}><h2>{title}</h2><p class="muted">{text}</p>{form}</section>'
        lower = lambda: self._form(account, "/admin/destituer", _hidden(compte=who), f'{icon("compte")}Retirer le rôle d’administrateur', style="action")
        if who == account:
            side = '<section><h2>Rôle</h2><p class="muted">C’est votre compte : seul un autre administrateur peut changer votre rôle.</p></section>'
        elif user.blocked:
            side = part("Débloquer cette adresse", "Cette personne pourra de nouveau se connecter, s’inscrire et recevoir les courriels de Nebula.",
                        banner("condition", "Les inscriptions perdues ne reviennent pas", "Elle devra se réinscrire aux parties encore ouvertes.") + self._form(account, "/admin/debloquer", address, f'{icon("coche")}Débloquer cette adresse', style="principal large"), ' id="blocage"')
            if user.administrator:  # « Ne plus m'écrire » peut bloquer un administrateur sans mot de passe.
                side += part("Rôle", "Cette personne garde le rôle d’administrateur, sans pouvoir se connecter.", lower())
        elif user.administrator:
            side = part("Rôle", "Cette personne a les mêmes droits que vous. Pour la bloquer, retirez-lui d’abord ce rôle.", lower())
        else:
            side = (part("Rôle", "Un administrateur règle le site, gère les parties et les utilisateurs, et voit les adresses. Un courriel prévient la personne.",
                         self._form(account, "/admin/nommer", address, f'{icon("bouclier")}Rendre administrateur', style="action"))
                    + part("Accès au site", "Le blocage suspend l’accès et retire les inscriptions aux parties qui n’ont pas commencé. Vérifiez les conséquences avant de confirmer.",
                           f'<div class="gros-boutons">{action_link(f"{self._home}/admin/blocage?compte={who}", "Examiner le blocage", "cadenas", "bouton danger")}</div>', ' id="blocage"'))
        role = chip(_role(user), "", "bouclier" if user.administrator else "compte")
        return self._screen(account, user.address, f'<div class="deux large">{listing}<div class="pile">{side}</div></div>', code, "/admin/utilisateurs",
                            back=self._back("/admin/utilisateurs", "Tous les utilisateurs"), marks=role + _standing(user))

    def _block_page(self, account: str, who: str) -> str:
        """Ce que le blocage change pour cette personne, partie par partie, puis la confirmation."""
        user, games = self._lobby.user(who)
        if who == account or user.blocked or user.administrator:
            raise PlayerAccessDenied()
        effect = {State.OPEN: "Son inscription est retirée. Un déblocage ne la rétablira pas.", State.ENDED: "Cette partie est terminée. Son historique reste inchangé."}
        rows = "".join(f"<dt>{escape(game.label)}</dt><dd>{effect.get(game.state, 'Cette personne garde sa place, sans pouvoir donner d’ordres tant que le blocage dure.')}</dd>"
                       for game, _ in games if game.state is not State.CANCELLED)
        return self._screen(account, "Bloquer cette adresse ?", (
            f'<section class="confirmation"><h1>{icon("cadenas")}Bloquer cette adresse ?</h1><div class="suite"><p class="adresse"><strong>{escape(user.address)}</strong></p><p class="muted">{_role(user)} / {"Actif" if user.password else "Sans mot de passe"}</p></div>'
            f'<dl><dt>Accès au site</dt><dd>Cette adresse ne pourra plus se connecter, s’inscrire ni recevoir de courriel de Nebula.</dd>{rows}</dl>'
            f'{banner("condition", "Aucun courriel de blocage", "La personne n’est pas prévenue de cette décision.")}'
            + self._form(account, "/admin/bloquer", f'{_hidden(adresse=user.address)}<div class="fin-formulaire"><a class="bouton" href="{self._home}/admin/utilisateur?compte={who}">Annuler</a>',
                         f'{icon("cadenas")}Confirmer le blocage', style="danger", after="</div>") + "</section>"), None, "/admin/utilisateurs",
            back=self._back(f"/admin/utilisateur?compte={who}", "Retour à la fiche"), titled=False)

    def _closing(self, game, entries, confirmed) -> str:
        """Qui a rendu ses ordres et qui ne l'a pas fait, puis la clôture (NBL-D412)."""
        try:
            turn, sent = self._submissions(game.id)
        except (DurabilityError, OSError):
            _LOG.exception("partie %s : ordres rendus illisibles", game.id)
            return ('<section><p class="blocking">La partie est illisible pour l’instant : ni la liste des ordres rendus ni la clôture ne sont '
                    "disponibles. La cause est dans le journal du service.</p></section>")
        if turn != game.turn:
            return "<section><p>Le tour vient de changer : rechargez la page.</p></section>"
        players = sorted((entry for entry, _ in entries), key=lambda e: (e.account in sent, e.pseudonym.casefold()))
        rows = "".join(f'<tr><th scope="row">{escape(e.pseudonym)}</th>' + (
            f'<td>Ordres rendus : {plural(sent[e.account].order_count, "ordre")}</td><td>{_time(sent[e.account].registered_at)}</td>' if e.account in sent
            else '<td><strong class="blocking">Ordres non rendus</strong></td><td>–</td>') + "</tr>" for e in players)
        absent = f'<p class="muted">{plural(game.absent, "place")} {"absentes ne donnent" if game.absent > 1 else "absente ne donne"} jamais d’ordres.</p>' if game.absent else ""
        late = sum(e.account not in sent for e in players)
        text = f"Clore le tour {game.turn} pour tous les joueurs" + (
            "" if not late else ", même si " + ("un joueur n’a" if late == 1 else f"{late} joueurs n’ont") + " pas rendu d’ordres")
        return (f'<div class="deux large"><section><h2>{len(players) - late} sur {plural(len(players), "joueur")} : ordres rendus</h2><div class="tableau"><table><thead><tr>'
                f"<th>Joueur</th><th>Ordres du tour {game.turn}</th><th>Reçus</th></tr></thead><tbody>{rows}</tbody></table></div>{absent}</section>"
                f'<section><h2>Clore avant l’échéance</h2><p class="muted">Échéance prévue : {_time(game.deadline)}.</p>'
                + confirmed("/admin/clore", text, "Clore le tour maintenant", tour=game.turn) + "</section></div>")

    def _shelving(self, account: str, game: Game, typed: Optional[dict]) -> str:
        """Archiver, ou supprimer en tapant le nom de la partie (NBL-D428)."""
        archived = game.shelved == ARCHIVED
        chosen = (typed or {}).get("classement", "garder")
        choice = "".join(
            f'<label class="case"><input type="radio" name="classement" value="{value}"{" checked" if value == chosen else ""}> {text}</label>'
            for value, text in (("garder", "Garder le classement final dans l’historique et les statistiques"),
                                ("effacer", "Effacer aussi le classement final")))
        return ('<section><h2>Archiver</h2>'
                + ('<p class="muted">Cette partie est archivée : ses joueurs et vous la retrouvez dans « Historique ».</p>' if archived else
                   '<p class="muted">La partie quitte l’accueil de ses joueurs et la liste principale de l’administration. Rien n’est effacé : ses joueurs la '
                   "relisent depuis « Historique », et vous pouvez la remettre dans les listes.</p>")
                + self._form(account, "/admin/archiver", _hidden(partie=game.id, **({"retour": "oui"} if archived else {})),
                             f'{icon("dossier")}{"Remettre dans les listes" if archived else "Archiver la partie"}', style="action")
                + f'</section><section><h2 class="blocking">Supprimer définitivement</h2><details class="deplier rouge"{" open" if typed else ""}><summary>{icon("chevron", "chevron")}Lire les conséquences</summary>'
                  '<p>Les cartes, les ordres, les comptes rendus, les '
                  'messages et les notes de cette partie sont effacés pour tous ses joueurs. C’est sans retour depuis le site. Les sauvegardes '
                  'déjà faites la contiennent encore, jusqu’à leur propre effacement. Aucun courriel ne prévient les joueurs.</p>'
                + self._form(account, "/admin/supprimer", (
                    f'{_hidden(partie=game.id)}<fieldset><legend>Classement</legend>{choice}</fieldset><label><span>Pour confirmer, tapez le nom de la partie : '
                    f'<strong>{escape(game.label)}</strong></span> <input type="text" name="nom" maxlength="{LABEL_LIMIT}" autocomplete="off" required></label>'),
                    "Supprimer définitivement", style="danger") + "</details></section>")

    def _referee_part(self, account: str, game: Game) -> str:
        """L'arbitre de la partie, à choisir jusqu'au départ (NBL-D499)."""
        if game.state is State.CANCELLED or game.shelved == ERASED:
            return ""
        referee, waiting = self._lobby.referee(game.id), game.state is State.OPEN
        if referee is None:
            said = "" if game.state is State.ENDED else banner("blocking", "Aucun arbitre", "Tous les administrateurs sont inscrits à cette partie. "
                                                               "Nommez un autre administrateur dans « Utilisateurs » : il sera désigné aussitôt.")
        else:
            said = f'<p class="adresse"><strong>{escape(referee[1])}</strong>{" (vous)" if referee[0] == account else ""}</p>'
            if self._lobby.arbitrates(account, game.id):
                said += f'<div class="gros-boutons">{action_link(f"{self._home}/arbitre/{game.id}/", "Suivre la partie et écrire aux joueurs", "oeil", "bouton principal")}</div>'
        choices = self._lobby.able_referees(game.id) if waiting else []
        if len(choices) > 1:
            options = "".join(f'<option value="{who}"{" selected" if referee is not None and who == referee[0] else ""}>{escape(address)}</option>' for who, address in choices)
            said += self._form(account, "/admin/arbitre", f'{_hidden(partie=game.id)}<label><span>Arbitre</span> <select name="compte">{options}</select></label>', "Choisir cet arbitre", style="action")
        if not said:
            return ""
        return (f'<section><h2>Arbitre</h2>{said}<p class="muted">Lui seul voit la partie pendant qu’elle se joue, et il peut écrire à un joueur. '
                + ("Il se choisit avant le départ, parmi les administrateurs qui ne sont pas inscrits. Sans choix, l’un d’eux est désigné d’office."
                   if waiting else "Il ne change plus une fois la partie commencée, sauf s’il n’est plus administrateur.") + "</p></section>")

    def _game_page(self, account: str, number: int, code: Optional[str], typed: Optional[dict] = None) -> str:
        game, entries, invited, removed = self._lobby.roster(number)
        waiting = game.state is State.OPEN

        def button(action, who, text):
            return self._form(account, action, _hidden(partie=number, compte=who), text, style="lien") if waiting else ""

        def confirmed(action, text, label, style="principal", **more):
            return self._form(account, action, (f'{_hidden(partie=number, **more)}<label class="case"><input type="checkbox" name="confirmer" value="oui" '
                                                f'required> {text}</label>'), label, style=style)

        choice = not (game.private or game.cruel)
        rows = "".join(
            f'<tr><th scope="row">{escape(e.pseudonym)}</th><td>{escape(address)}</td>'
            f'<td>{", ".join(role.capitalize() for role in e.roles) if waiting else e.role.capitalize() if game.state is State.ENDED else "masquées"}</td>'
            f'{f"<td>{e.minimum}</td>" if choice else ""}{f"<td class=\"nombre\">{button("/admin/retirer", e.account, "Retirer")}</td>" if waiting else ""}</tr>' for e, address in entries)
        roster = '<section><h2>Inscrits</h2>' + (
            f'<div class="tableau"><table><thead><tr><th>Pseudonyme</th><th>Adresse</th><th>Classes</th>{"<th>Minimum</th>" if choice else ""}{"<th></th>" if waiting else ""}</tr></thead>'
            f"<tbody>{rows}</tbody></table></div>" if entries else "<p>Aucun inscrit pour l’instant.</p>") + "</section>"
        final = self._lobby.results(number)
        ranking = "" if not final else ("<section><h2>Classement final</h2>" + standings_table(final) + "</section>")
        referee, above, side = self._referee_part(account, game), "", ""
        if waiting:
            left = tabs("partie", (
                ("invitations", "Invitations", self._invitations(account, game, invited, typed, button) if game.private else ""),
                ("inscrits", f"Inscrits ({len(entries)})" if entries else "Inscrits", roster),
                ("retires", "Joueurs retirés", "" if not removed else '<section><h2>Joueurs retirés</h2><ul class="fichiers">' + "".join(
                    f'<li>{icon("compte")}<div>{escape(address)}</div>{"" if game.private else button("/admin/readmettre", who, "Autoriser de nouveau")}</li>' for who, address in removed)
                 + "</ul>" + ('<p class="muted">Pour faire revenir un joueur, invitez-le de nouveau.</p>' if game.private else "") + "</section>"),
                ("chose", "La Chose", f"<section><h2>La Chose</h2><p>{'Elle est présente dans cette partie.' if game.thing else 'Elle est retirée de cette partie.'}"
                 f'</p><p class="muted">{_THING}</p>' + self._form(account, "/admin/chose", _hidden(partie=number, chose="non" if game.thing else "oui"),
                                                                    "Retirer La Chose" if game.thing else "Remettre La Chose", style="action") + "</section>")),
                {"joueur_retire": "inscrits", "readmis": "retires", "chose": "chose"}.get(code, "invitations" if game.private else "inscrits"))
            side = self._start_part(game, confirmed) + referee
        elif game.forced and game.state is State.RUNNING:
            left = roster
            side = referee
            above = (banner("info", "Clôture demandée", "Le tour suivant s’ouvre dans quelques minutes au plus : rechargez la page.") if game.closing == game.turn else
                     banner("condition", "Clôture anticipée réservée à cet essai", "Cette partie a été lancée de force : vous pouvez en clore les tours sans attendre l’échéance. Les ordres déjà "
                            "envoyés comptent ; les brouillons non envoyés ne comptent pas.") + self._closing(game, entries, confirmed))
        else:
            left, side = ranking + roster, referee + (self._shelving(account, game, typed) if game.state is State.ENDED else "")
        state = "Supprimée" if game.shelved == ERASED else _STATES[game.state] + (", archivée" if game.shelved == ARCHIVED else "")
        tone = {State.OPEN: "ok", State.RUNNING: "actif", State.LAUNCHING: "actif", State.CANCELLED: "arret"}.get(game.state, "")
        facts = [f"Partie {_kind(game)}", f'{game.count} sur {game.maximum} joueurs{f" et {plural(game.absent, "absent")}" if game.absent else ""}, {game.minimum} au minimum', _pace(game.turn_days)]
        facts += [f"départ possible dès le {_time(game.due)}"] if game.due is not None else []
        facts += [f"tour {game.turn}, clôture le {_time(game.deadline)}"] if game.state is State.RUNNING else []
        side = f'<div class="pile">{side}</div>' if side else ""
        return self._screen(account, game.label, f'{above}<div class="deux large"><div class="pile">{left}</div>{side}</div>' if side else above + left, code, "/admin",
                            back=self._back("/admin", "Administration"), mark=chip(state, tone) + (" " + chip("Départ forcé", "attention") if game.forced else ""), lead=" / ".join(facts))

    def _invitations(self, account: str, game: Game, invited, typed: Optional[dict], button) -> str:
        text = "" if typed is None else escape(typed.get("adresses", ""))
        waiting = "".join(f'<li>{icon("courriel")}<div>{escape(address)}</div>{button("/admin/retirer", who, "Retirer l’invitation")}</li>' for who, address in invited)
        return ('<section><h2>Inviter des joueurs</h2>' + self._form(account, "/admin/inviter", (
            f'{_hidden(partie=game.id)}<label><span>Adresses de courriel</span> <textarea name="adresses" rows="4" required>{text}</textarea></label>'
            '<p class="muted">Séparez les adresses par des espaces, des virgules ou des retours à la ligne. Chaque nouvel invité reçoit un courriel.</p>'), f'{icon("envoyer")}Inviter')
            + (f'<details class="deplier" open><summary>{icon("chevron", "chevron")}Sans inscription pour l’instant ({len(invited)})</summary><ul class="fichiers">{waiting}</ul></details>' if invited else "") + "</section>")

    def _start_part(self, game: Game, confirmed) -> str:
        """Lancer, forcer ou annuler une partie qui attend ses joueurs."""
        body, missing = "", max(0, game.places - game.count)
        if game.private and game.count >= game.minimum:
            body += (f'<p class="muted">Le minimum de {game.minimum} inscrits est atteint. Le lancement ferme les inscriptions.</p>'
                     + confirmed("/admin/lancer", f"Commencer avec {plural(game.count, 'joueur')}", "Lancer la partie", inscrits=game.count))
        else:
            body += '<p class="muted">' + (f"Il faut {game.minimum} inscrits au moins pour lancer la partie." if game.private else
                                           f"Cette partie commence d’elle-même dès qu’elle réunit {CRUEL_PLAYERS} joueurs." if game.cruel else
                                           "Cette partie commence d’elle-même quand ses conditions sont réunies.") + "</p>"
            body += f'<details class="deplier"><summary>{icon("chevron", "chevron")}Forcer le départ, pour un essai</summary><p>Vous pouvez forcer le départ dès un inscrit' + (
                "." if game.private else ". Une nouvelle partie CRUEL ouvre aussitôt." if game.cruel else ". Tous les inscrits commencent alors, même ceux qui voulaient plus de joueurs, et une "
                "nouvelle partie publique ouvre.") + (
                f" Il y a toujours {game.places} départs : les places vides sont tenues par des absents, qui ne donnent jamais d’ordres." if missing else "") + "</p>"
            if game.count:
                body += confirmed("/admin/lancer", f"Forcer le départ avec {plural(game.count, 'joueur')}" + (
                    f" et {plural(missing, 'absent')}" if missing else ""), "Forcer le départ", forcer="oui", inscrits=game.count)
            body += "</details>"
        if game.private:
            body += (f'<details class="deplier rouge"><summary>{icon("chevron", "chevron")}Annuler définitivement cette partie</summary>'
                     + confirmed("/admin/annuler", "Annuler définitivement cette partie", "Annuler la partie", "danger") + "</details>")
        return f"<section><h2>Départ</h2>{body}</section>"
