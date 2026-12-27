"""Connexion par mot de passe devant une application WSGI, qui reçoit alors `REMOTE_USER` (NBL-D343, NBL-D424).

Un courriel ne part que pour créer un compte ou remplacer un mot de passe oublié. La demande passe trois contrôles avant
(NBL-D418) : une question simple, un champ piège que seul un robot remplit, et un nombre de demandes limité par visiteur.
`AccessStore` plafonne ensuite les envois par adresse et pour tout le site.
"""

from collections import deque
from functools import partial
from hmac import compare_digest, digest
from html import escape
from ipaddress import ip_address, ip_network
import logging
from re import fullmatch
from secrets import randbelow, token_bytes, token_urlsafe
from threading import Lock
from urllib.parse import parse_qs, urlsplit

from ._draft_web import _body
from ._help import help_body
from ._page_frame import LOGO
from ._report_html import shell
from ._passwords import MAX_LENGTH, MIN_LENGTH, weakness
from .access import CONFIRM, RECOVER, SESSION_LIFETIME, AccessStorageError, AccessStore
from .publication import PlayerAccessDenied
from .web import _response

_LOG = logging.getLogger("nebula")
_HEADER = f'<header class="entree"><a class="marque" href="{{home}}">{LOGO}<span>Nebula</span></a></header>'
_SKY = ('<aside class="ciel"><svg viewBox="0 0 400 300" aria-hidden="true"><ellipse class="orbite" cx="200" cy="150" rx="190" ry="120" transform="rotate(-14 200 150)"/>'
        '<circle class="astre" cx="200" cy="150" r="78"/><path class="stries" d="M128 122q72 30 144-4M123 142q77 32 154-5M123 162q77 32 154-6M130 184q70 28 140-6M146 206q54 18 108-6"/>'
        '<ellipse class="anneau" cx="200" cy="150" rx="138" ry="34" transform="rotate(-24 200 150)"/><circle class="lune" cx="316" cy="62" r="9"/></svg>'
        '<h2>Un tour à la fois.</h2><p>Explorez les mondes voisins, négociez et préparez vos ordres en secret. À chaque échéance, tous les ordres sont joués ensemble.</p></aside>')


def _page(title, body, *, home, sky=False):
    card = f'<main class="enrollment"><section><h1>{title}</h1>{body}</section></main>'
    return shell(title, _HEADER.format(home=escape(home)) + (f'<div class="accueil">{_SKY}{card}</div>' if sky else card))


QUESTION_LIFETIME = 1800  # Secondes pendant lesquelles un formulaire affiché peut être envoyé.
# Demandes par visiteur, toutes adresses confondues : (période en secondes, nombre). Un foyer ou un bureau partage une adresse.
REQUESTS_PER_VISITOR = ((600, 8), (86400, 30))
# Essais de mot de passe : par visiteur, puis par adresse de courriel, connue ou non. Un essai juste ne compte pas.
TRIES_PER_VISITOR = ((600, 30), (86400, 300))
TRIES_PER_ADDRESS = ((900, 10), (86400, 50))
VISITORS = 20000  # Visiteurs suivis à la fois, pour borner la mémoire sous une attaque.
_NUMBERS = ("zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf")


def visitor(environ) -> str:
    """Adresse du visiteur, vue par le serveur frontal ; un réseau IPv6 /64 compte pour un seul visiteur.

    Le service n'écoute que le serveur frontal : la dernière adresse de `X-Forwarded-For` est celle qu'il a lui-même vue,
    les précédentes viennent du visiteur et ne comptent pas.
    """
    seen = environ.get("HTTP_X_FORWARDED_FOR", "").rpartition(",")[2].strip() or environ.get("REMOTE_ADDR", "")
    try:
        address = ip_address(seen)
    except ValueError:
        return "inconnu"
    address = getattr(address, "ipv4_mapped", None) or address  # `::ffff:192.0.2.1` est le visiteur 192.0.2.1.
    return str(ip_network((address, 64), strict=False).network_address) if address.version == 6 else str(address)


class Limiter:
    """Compte des demandes de chacun. En mémoire : un redémarrage les oublie."""

    def __init__(self, now, limits):
        self._now, self._limits, self._lock, self._requests = now, limits, Lock(), {}

    def allowed(self, who: str) -> bool:
        """Compte cette demande, sauf si le visiteur en a déjà trop fait."""
        now, longest = self._now(), max(span for span, _ in self._limits)
        with self._lock:
            while self._requests and next(iter(self._requests.values()))[-1] <= now - longest:
                del self._requests[next(iter(self._requests))]  # Rangé du plus ancien au plus récent : rien à parcourir.
            if who not in self._requests and len(self._requests) >= VISITORS:
                # Mémoire bornée : le visiteur vu depuis le plus longtemps est oublié, un nouveau venu n'est jamais refusé pour cela.
                del self._requests[next(iter(self._requests))]
            times = self._requests.pop(who, None) or deque()
            self._requests[who] = times  # Remis en fin : le dictionnaire reste rangé du plus ancien au plus récent.
            while times and times[0] <= now - longest:
                times.popleft()
            if any(sum(moment > now - span for moment in times) >= limit for span, limit in self._limits):
                return False
            times.append(now)
            return True

    def give_back(self, who: str) -> None:
        """Retire la dernière demande comptée."""
        with self._lock:
            times = self._requests.get(who)
            if times:
                times.pop()
                if not times:
                    del self._requests[who]

    def forget(self, who: str) -> None:
        with self._lock:
            self._requests.pop(who, None)


class Gate:
    """Question posée avec le formulaire. En mémoire : un redémarrage l'oublie."""

    def __init__(self, now):
        self._now, self._secret, self._lock = now, token_bytes(32), Lock()
        self._used = {}

    def _sign(self, issued: str, nonce: str, answer: str) -> str:
        return digest(self._secret, f"nebula/question/1/{issued}/{nonce}/{answer}".encode("utf-8"), "sha256").hex()

    def question(self) -> tuple[str, str]:
        """(question, jeton). Le jeton ne contient pas la réponse : il la signe."""
        a, b = 1 + randbelow(9), 1 + randbelow(9)
        issued, nonce = str(int(self._now())), token_urlsafe(9)
        return f"Combien font {_NUMBERS[a]} plus {_NUMBERS[b]} ?", f"{issued}.{nonce}.{self._sign(issued, nonce, str(a + b))}"

    def answered(self, token: str, answer: str) -> bool:
        """La réponse est juste, le formulaire récent, et ce jeton n'a encore jamais servi. Un essai, juste ou non, l'use."""
        issued, _, rest = token.partition(".")
        nonce, _, mark = rest.partition(".")
        answer, now = answer.strip(), self._now()
        if not fullmatch(r"[0-9]{1,12}", issued) or not 0 <= now - int(issued) <= QUESTION_LIFETIME:
            return False
        mark = mark.encode("utf-8")
        # Le jeton vient d'ici s'il signe une des sommes possibles : seul un tel jeton est retenu comme usé.
        fits = [value for value in range(2, 19) if compare_digest(mark, self._sign(issued, nonce, str(value)).encode("ascii"))]
        if not fits:
            return False
        with self._lock:
            for old in [key for key, limit in self._used.items() if limit < now]:
                del self._used[old]
            if nonce in self._used:
                return False
            self._used[nonce] = int(issued) + QUESTION_LIFETIME
        return bool(fullmatch(r"[0-9]{1,3}", answer)) and int(answer) == fits[0]


def _link(prefix, path, text):
    return f'<a href="{escape(prefix)}{path}">{text}</a>'


def _alert(text):
    return f'<p class="blocking" role="alert">{text}</p>'


def _new_password(address):
    """Deux saisies : sans script, la page ne peut pas montrer ce qui est tapé. L'adresse sert au gestionnaire de mots de passe."""
    field = f'type="password" autocomplete="new-password" minlength="{MIN_LENGTH}" maxlength="{MAX_LENGTH}" required'
    return (f'<label>Votre compte <input type="email" autocomplete="username" value="{escape(address, quote=True)}" readonly></label>'
            f'<label>Nouveau mot de passe <input name="motdepasse" {field}></label>'
            f'<label>Le même, une seconde fois <input name="encore" {field}></label>'
            f'<p class="muted">Au moins {MIN_LENGTH} caractères. Une phrase convient ; ni chiffre ni symbole n’est exigé.</p>')


def _chosen(fields, address):
    """Ce qui empêche de garder le mot de passe saisi, ou rien."""
    if fields["motdepasse"] != fields["encore"]:
        return "Les deux saisies sont différentes."
    return weakness(fields["motdepasse"], address)


def with_access(app, store: AccessStore, base_url: str, *, secure: bool = True, mail: bool = True,
                signup: bool = False, intro=lambda: "", full=lambda kind: None):
    """Protège `app`. Seule la session décide du compte : un `REMOTE_USER` reçu d'ailleurs est toujours retiré.

    `signup` ouvre la création de compte à toute adresse. `intro` rend le HTML placé au-dessus du formulaire de connexion.
    `full` est appelé, avec le type de courriel, quand le plafond du site vient d'arrêter ou d'atteindre ses envois.
    """
    base = urlsplit(base_url)
    if (base.scheme not in ("https", "http") or not base.netloc or base.query or base.fragment
            or secure and base.scheme != "https"):
        raise ValueError("adresse_publique_invalide")
    root = base_url.rstrip("/")
    prefix = base.path.rstrip("/")
    page = partial(_page, home=f"{prefix}/")
    # Le préfixe `__Host-` interdit à un autre sous-domaine de poser ce cookie ; il exige HTTPS.
    cookie = "__Host-nebula" if secure else "nebula"

    gate = Gate(store._now)
    requests = Limiter(store._now, REQUESTS_PER_VISITOR)
    tries, tries_on = Limiter(store._now, TRIES_PER_VISITOR), Limiter(store._now, TRIES_PER_ADDRESS)
    asking = {"/mot-de-passe-oublie": ("Mot de passe oublié" if signup else "Première connexion ou mot de passe oublié", False)}
    if signup:
        asking["/creer-un-compte"] = ("Créer un compte", True)

    def login_page(notice="", address=""):
        other = (f'<p>Nouveau joueur ? Vous pouvez {_link(prefix, "/creer-un-compte", "créer un compte")}, '
                 f'ou d’abord lire {_link(prefix, "/aide", "comment jouer")}.</p>' if signup else "")
        return page("Se connecter", f'{intro()}{notice}<form method="post" class="order-form" action="{escape(prefix)}/connexion">'
                     '<label>Votre adresse de courriel <input type="email" name="adresse" autocomplete="username" '
                     f'maxlength="254" value="{escape(address, quote=True)}" required></label>'
                     '<label>Mot de passe <input type="password" name="motdepasse" autocomplete="current-password" '
                     f'maxlength="{MAX_LENGTH}" required></label><button type="submit">Entrer</button></form>{other}'
                     f'<p>{_link(prefix, "/mot-de-passe-oublie", asking["/mot-de-passe-oublie"][0])}</p>'
                     '<p class="muted">Vous entriez jusqu’ici par un lien reçu par courriel ? Choisissez votre mot de passe en passant '
                     f'une fois par « {asking["/mot-de-passe-oublie"][0]} ».</p>', sky=True)

    def ask_page(path, notice="", address=""):
        title, creation = asking[path]
        back = f'<p>{_link(prefix, "/connexion", "Revenir à la connexion")}</p>'
        if not mail:
            return page(title, '<p>L’envoi des courriels est coupé sur ce site : aucun lien ne peut être demandé ici. Demandez votre lien '
                         f'à l’organisateur de la partie.</p>{back}')
        question, token = gate.question()
        return page(title, f'{notice}<form method="post" class="order-form" action="{escape(prefix)}{path}">'
                     '<label>Votre adresse de courriel <input type="email" name="adresse" autocomplete="email" '
                     f'maxlength="254" value="{escape(address, quote=True)}" required></label>'
                     f'<label>{escape(question)} Répondez en chiffres. <input type="text" name="reponse" inputmode="numeric" '
                     'maxlength="2" autocomplete="off" required></label>'
                     f'<input type="hidden" name="jeton" value="{escape(token, quote=True)}">'
                     # Champ piège : invisible et hors du parcours au clavier, seul un robot le remplit.
                     '<p hidden><label>Ne rien écrire ici <input type="text" name="site" tabindex="-1" autocomplete="off"></label></p>'
                     '<button type="submit">Recevoir un lien</button></form><p class="muted">Un courriel vous apporte un lien pour choisir '
                     f'votre mot de passe.{" Les autres joueurs ne voient jamais votre adresse. Une fois connecté, l’écran « Mon compte » dit ce que le site garde et permet de supprimer le compte." if creation else ""}</p>{back}')

    def choose_page(token, address, notice=""):
        return page("Choisissez votre mot de passe", f'{notice}<form method="post" class="order-form" action="{escape(prefix)}/entrer">'
                     f'<input type="hidden" name="jeton" value="{escape(token, quote=True)}">{_new_password(address)}'
                     '<button type="submit">Enregistrer et entrer</button></form>')

    def change_page(address, known, notice=""):
        current = ('<label>Mot de passe actuel <input type="password" name="actuel" autocomplete="current-password" '
                   f'maxlength="{MAX_LENGTH}" required></label>' if known else '<input type="hidden" name="actuel" value="">')
        return page("Changer de mot de passe" if known else "Choisir un mot de passe",
                     f'{notice}<form method="post" class="order-form" action="{escape(prefix)}/mot-de-passe">{current}'
                     f'{_new_password(address)}<button type="submit">Enregistrer</button></form><p class="muted">Vos autres appareils '
                     f'seront déconnectés.</p><p>{_link(prefix, "/", "Revenir au jeu")}</p>')

    def session_of(environ):
        # Pas de `SimpleCookie` : un cookie mal formé d'un site voisin lui ferait ignorer celui-ci.
        for part in environ.get("HTTP_COOKIE", "").split(";"):
            name, _, value = part.strip().partition("=")
            if name == cookie and fullmatch(r"[A-Za-z0-9_-]{43}", value):
                return value
        return None

    def setting(start_response, value, age):
        flags = "; Secure" if secure else ""

        def start(status, headers, *exc):
            headers = [*headers, ("Set-Cookie", f"{cookie}={value}; Path=/; Max-Age={age}; HttpOnly; SameSite=Lax{flags}")]
            return start_response(status, headers, *exc)
        return start

    def answer(environ, start_response):
        method, path = environ["REQUEST_METHOD"], environ.get("PATH_INFO")
        environ = {key: value for key, value in environ.items() if key != "REMOTE_USER"}

        def reply(page, status="200 OK", location=None, start=start_response):
            return _response(start, status, page, method=method, forms=True, location=location)

        def enter(session):
            return reply("", "303 See Other", f"{prefix}/", setting(start_response, session, int(SESSION_LIFETIME.total_seconds())))

        def fields_of(*names):
            fields = _body(environ, max_fields=len(names), allow_blank=True)
            if fields.keys() != set(names):
                raise PlayerAccessDenied()
            return fields

        public = path in ("/connexion", "/entrer", "/ne-plus-ecrire", "/deconnexion") or path in asking
        if path == "/aide" and signup and method in ("GET", "HEAD"):  # Lisible avant de créer un compte.
            session = session_of(environ)
            if session is None or store.account(session) is None:
                return reply(page("Comment jouer", help_body() + f'<p>{_link(prefix, "/connexion", "Revenir à la connexion")}</p>'))
        if not public:
            session = session_of(environ)
            account = store.account(session) if session is not None else None
            if account is None:
                return reply("", "303 See Other", f"{prefix}/connexion")
            if path != "/mot-de-passe":
                environ["REMOTE_USER"] = account
                return app(environ, start_response)
        if method not in ("GET", "HEAD", "POST") or path == "/deconnexion" and method != "POST":
            return reply(page("Méthode non autorisée", ""), "405 Method Not Allowed")
        posted = method == "POST"
        # Un autre site, même voisin, ne connecte ni ne déconnecte personne. Un navigateur ancien n'envoie pas cet en-tête.
        if posted and environ.get("HTTP_SEC_FETCH_SITE", "same-origin") not in ("same-origin", "none"):
            raise PlayerAccessDenied()
        if path == "/deconnexion":
            session = session_of(environ)
            if session is not None:
                store.leave(session)
            return reply("", "303 See Other", f"{prefix}/connexion", setting(start_response, "", 0))
        if path == "/connexion":
            if not posted:
                return reply(login_page())
            fields = fields_of("adresse", "motdepasse")
            who, address = visitor(environ), fields["adresse"].strip().lower()[:254]
            if not tries.allowed(who) or not tries_on.allowed(address):
                _LOG.warning("essais de mot de passe suspendus : trop d'essais")
                return reply(login_page(_alert("Trop d’essais. Réessayez dans un quart d’heure, ou passez par le lien du mot de passe oublié."),
                                        address), "429 Too Many Requests")
            session = store.login(address, fields["motdepasse"])
            if session is None:  # Même réponse pour une adresse inconnue.
                return reply(login_page(_alert("Cette adresse et ce mot de passe ne vont pas ensemble."), address), "403 Forbidden")
            tries.give_back(who)
            tries_on.forget(address)
            return enter(session)
        if path in asking:
            if not posted or not mail:  # Envoi coupé : ne rien mettre en file, le lien partirait longtemps après.
                return reply(ask_page(path))
            fields, (_, creation) = fields_of("adresse", "jeton", "reponse", "site"), asking[path]
            if not requests.allowed(visitor(environ)):
                _LOG.warning("demandes de lien suspendues pour un visiteur : trop de demandes")
                return reply(page("Trop de demandes", "<p>Trop de liens ont été demandés depuis votre accès. Réessayez plus tard.</p>"),
                             "429 Too Many Requests")

            def sent(notice=""):
                # Même réponse pour toutes les adresses : ne pas révéler qui a un compte.
                return reply(page("Consultez vos courriels", (
                    f"<p>Si cette adresse {'est valable' if creation else 'a un compte'}, un lien pour choisir votre mot de passe lui est "
                    "envoyé. Il fonctionne une seule fois.</p><p>Rien reçu ? Regardez dans les indésirables. Le site écrit très peu à une "
                    "même adresse : un lien déjà reçu et pas encore utilisé reste bon, un jour pour un nouveau compte, une heure après un "
                    f"oubli. Sinon, réessayez plus tard ou écrivez à l’organisateur.</p>{notice}"
                    f'<p>{_link(prefix, "/connexion", "Revenir à la connexion")}</p>')))

            if fields["site"]:  # Un robot a rempli le champ piège : même réponse qu'à tout le monde, sans rien envoyer.
                _LOG.warning("demande de lien écartée : champ piège rempli")
                return sent()
            if not gate.answered(fields["jeton"], fields["reponse"]):
                return reply(ask_page(path, _alert("La réponse à la question n’est pas la bonne, ou la page était ouverte depuis trop "
                                                   "longtemps. Répondez à la nouvelle question."), fields["adresse"][:254]),
                             "422 Unprocessable Entity")
            kinds = (CONFIRM, RECOVER)
            before = [kind for kind in kinds if store.full(kind)]
            store.request_link(fields["adresse"], root, signup=creation)
            for kind in kinds:
                if store.full(kind):
                    _LOG.warning("plafond de courriels atteint pour aujourd'hui : %s", kind)
                    full(kind)
            return sent(_alert("Le site a atteint son nombre de courriels du jour : si rien n’arrive, réessayez demain.") if before else "")
        token = parse_qs(environ.get("QUERY_STRING", "")[:4096]).get("jeton", [""])[0]
        if path == "/ne-plus-ecrire":
            if not posted:  # Ouvrir le lien ne fait rien : certaines messageries le visitent.
                return reply(page("Ne plus recevoir de courriel", "<p>Quelqu’un a saisi ou invité votre adresse sur Nebula, un jeu en ligne. "
                                   "Confirmez, et ce site ne vous écrira plus.</p>"
                                   f'<form method="post" class="order-form" action="{escape(prefix)}/ne-plus-ecrire">'
                                   f'<input type="hidden" name="jeton" value="{escape(token, quote=True)}">'
                                   '<button type="submit">Ne plus m’écrire</button></form>'))
            if store.stop(fields_of("jeton")["jeton"]):
                return reply(page("C’est noté", "<p>Ce site n’écrira plus à votre adresse. Elle ne peut plus servir à créer un compte ; "
                                   "un administrateur peut lever ce blocage.</p>"))
            return reply(page("Lien sans effet", "<p>Ce lien a déjà servi, est trop ancien, ou l’adresse a maintenant un compte. Dans ce "
                               "dernier cas, connectez-vous : « Mon compte » permet de le supprimer.</p>"), "403 Forbidden")
        if path == "/mot-de-passe":
            address, known = store.address(account) or "", store.has_password(account)
            if not posted:
                return reply(change_page(address, known))
            fields = fields_of("actuel", "motdepasse", "encore")
            wrong, status = _chosen(fields, address), "422 Unprocessable Entity"
            if wrong is None:
                if known and not tries_on.allowed(address):
                    wrong, status = "Trop d’essais. Réessayez dans un quart d’heure.", "429 Too Many Requests"
                elif not store.change_password(account, session, fields["actuel"], fields["motdepasse"]):
                    wrong, status = "Le mot de passe actuel n’est pas le bon.", "403 Forbidden"
            if wrong is not None:
                return reply(change_page(address, known, _alert(wrong)), status)
            tries_on.forget(address)
            return reply(page("Mot de passe enregistré", "<p>Il servira à votre prochaine connexion. Vos autres appareils sont "
                               f'déconnectés.</p><p>{_link(prefix, "/", "Revenir au jeu")}</p>'))
        # Le lien reçu. L'ouvrir ne l'utilise pas : certaines messageries le visitent avant le joueur.
        fields = fields_of("jeton", "motdepasse", "encore") if posted else {"jeton": token}
        token, address = fields["jeton"], store.ticket_address(fields["jeton"])
        if address is not None and not posted:
            return reply(choose_page(token, address))
        if address is not None:
            wrong = _chosen(fields, address)
            if wrong is not None:
                return reply(choose_page(token, address, _alert(wrong)), "422 Unprocessable Entity")
            session = store.enter(token, fields["motdepasse"])
            if session is not None:
                tries_on.forget(address)
                return enter(session)
        return reply(page("Lien périmé", "<p>Ce lien a déjà servi ou n’est plus valable.</p>"
                           f'<p>{_link(prefix, "/connexion", "Se connecter")}</p>'
                           + "".join(f"<p>{_link(prefix, target, text)}</p>" for target, (text, _) in asking.items())), "403 Forbidden")

    def guarded(environ, start_response):
        try:
            return answer(environ, start_response)
        except (PlayerAccessDenied, ValueError):
            status, title = "400 Bad Request", "Demande invalide"
        except AccessStorageError:
            status, title = "503 Service Unavailable", "Connexion indisponible"
        return _response(start_response, status, page(title, "<p>Réessayez dans un instant.</p>"),
                         method=environ["REQUEST_METHOD"], forms=True)

    return guarded
