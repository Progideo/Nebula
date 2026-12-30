"""Les pages de connexion et de mot de passe."""

from functools import partial
from html import escape

from nebula.ecrans.board_icons import icon
from nebula.ecrans.help import public_help
from nebula.ecrans.page_frame import LOGO, heading
from nebula.ecrans.page_shell import page as board_page, shell
from nebula.ecrans.rulebook import READINGS, reading_links
from .entry_sky import PLANET, STARS
from .passwords import MAX_LENGTH, MIN_LENGTH

LOGIN, FORGOTTEN, SIGN_UP, ENTER = "/connexion", "/mot-de-passe-oublie", "/creer-un-compte", "/entrer"
CHANGE, STOP, LEAVE, HELP = "/mot-de-passe", "/ne-plus-ecrire", "/deconnexion", "/aide"

_SKY = (
    '<aside class="ciel"><svg class="etoiles" viewBox="0 0 775 670" preserveAspectRatio="xMidYMid slice" '
    f'aria-hidden="true">{STARS}</svg><a class="marque" href="{{home}}">{LOGO}<span>Nebula</span></a>'
    f'<svg class="planete" viewBox="40 135 675 525" aria-hidden="true">{PLANET}</svg>'
    '<p class="surtitre">Stratégie par correspondance</p><h2>Un tour à la fois.</h2><p>Explorez les mondes voisins, '
    'négociez et préparez vos ordres en secret. À chaque échéance, tous les ordres sont joués ensemble.</p></aside>')
_MARK = f'<a class="marque" href="{{home}}">{LOGO}<span>Nebula</span></a>'


def alert(text):
    return f'<p class="blocking" role="alert">{text}</p>'


def _step(name, text):
    return f'<li><strong>{name}</strong><span class="muted">{text}</span></li>'


def _hidden_token(token):
    return f'<input type="hidden" name="jeton" value="{escape(token, quote=True)}">'


def _address_field(autocomplete, address):
    return (f'<label>Adresse de courriel <input type="email" name="adresse" autocomplete="{autocomplete}" '
            f'maxlength="254" value="{escape(address, quote=True)}" required></label>')


def _new_password(address):
    """Deux saisies : sans script, la page ne peut pas montrer ce qui est tapé. L'adresse sert au gestionnaire de mots
    de passe."""
    field = (f'type="password" autocomplete="new-password" minlength="{MIN_LENGTH}" maxlength="{MAX_LENGTH}" '
             'required')
    return ('<label>Votre compte <input type="email" autocomplete="username" '
            f'value="{escape(address, quote=True)}" readonly></label>'
            f'<label>Nouveau mot de passe <input name="motdepasse" {field}></label>'
            f'<label>Le même, une seconde fois <input name="encore" {field}></label>'
            f'<p class="muted">Au moins {MIN_LENGTH} caractères. Une phrase convient ; ni chiffre ni symbole n’est '
            'exigé.</p>')


class AccessPages:
    """`prefix` : le chemin du site, sans barre finale. `signup` : le site ouvre la création de compte. `mail` : il
    envoie des courriels. `intro` rend le HTML placé sous le formulaire de connexion."""

    def __init__(self, prefix, *, signup, mail, intro):
        self.prefix, self.signup, self.mail, self.intro = escape(prefix), signup, mail, intro
        self.home = _MARK.format(home=f"{self.prefix}/")
        # Les deux pages qui demandent un lien par courriel, et leur titre.
        self.asking = {FORGOTTEN: "Mot de passe oublié" if signup else "Première connexion ou mot de passe oublié"}
        if signup:
            self.asking[SIGN_UP] = "Créer un compte"

    def page(self, title, body, *, lead="", steps="", back=""):
        """Un écran de compte : une carte, et à côté ce qui se passe ensuite."""
        beside = ('<aside class="etapes"><h2 class="surtitre">Après réception du lien</h2>'
                  f'<ol>{steps}</ol></aside>') if steps else ""
        lead = f'<p class="chapeau muted">{lead}</p>' if lead else ""
        alone = "" if steps else " seul"
        return shell(title, f'<body class="acces"><header class="entree">{self.home}{back}</header>'
                            f'<main class="compte"><h1>{title}</h1>{lead}<div class="volets{alone}">'
                            f'<section>{body}</section>{beside}</div></main></body>')

    def link(self, path, text):
        return f'<a href="{self.prefix}{path}">{text}</a>'

    def back_link(self, path, text):
        return f'<a class="lien" href="{self.prefix}{path}">{icon("retour")}{text}</a>'

    def form(self, path, body, kind=""):
        return f'<form method="post"{kind} action="{self.prefix}{path}">{body}</form>'

    def login(self, notice="", address=""):
        """Le décor à gauche, le formulaire à droite. Sur un petit écran, le formulaire seul (NBL-D502)."""
        forgotten = self.asking[FORGOTTEN]
        form = self.form(LOGIN, (
            f'{_address_field("username", address)}'
            '<label>Mot de passe <input type="password" name="motdepasse" autocomplete="current-password" '
            f'maxlength="{MAX_LENGTH}" required></label>'
            f'<p><a class="lien" href="{self.prefix}{FORGOTTEN}">{forgotten} ?</a></p>'
            f'<button type="submit">{icon("aller")}Entrer</button>'))
        create = learn = ""
        if self.signup:
            create = f'<a class="bouton" href="{self.prefix}{SIGN_UP}">Créer un compte</a>'
            learn = f'<p class="aider"><a class="lien" href="{self.prefix}{HELP}">{icon("aide")}Comment jouer</a></p>'
        body = (f'{notice}{form}{create}{self.intro()}{learn}'
                '<p class="muted ancien">Vous entriez jusqu’ici par un lien reçu par courriel ? Choisissez votre mot '
                f'de passe en passant une fois par « {forgotten} ».</p>')
        return shell("Se connecter", f'<body class="acces"><div class="accueil">{_SKY.format(home=f"{self.prefix}/")}'
                                     f'<main class="entrer">{self.home}<h1>Se connecter</h1>{body}</main></div></body>')

    def ask(self, path, question, notice="", address=""):
        """Demander un lien. `question` rend une question simple et son jeton."""
        creation = path == SIGN_UP
        page = partial(self.page, self.asking[path], back=self.back_link(LOGIN, "Revenir à la connexion"), lead=(
            "Votre adresse reste invisible aux autres joueurs." if creation else
            "Un lien personnel permet de choisir un nouveau mot de passe."))
        if not self.mail:
            return page('<p>L’envoi des courriels est coupé sur ce site : aucun lien ne peut être demandé ici. '
                        'Demandez votre lien à l’organisateur de la partie.</p>')
        text, token = question()
        form = self.form(path, (
            f'{_address_field("email", address)}'
            f'<label>{escape(text)} <input class="court" type="text" name="reponse" inputmode="numeric" '
            'maxlength="2" autocomplete="off" required><small>Répondez en chiffres.</small></label>'
            f'{_hidden_token(token)}'
            # Champ piège : invisible et hors du parcours au clavier, seul un robot le remplit.
            '<p hidden><label>Ne rien écrire ici <input type="text" name="site" tabindex="-1" autocomplete="off">'
            f'</label></p><button type="submit">{icon("envoyer")}Recevoir un lien</button>'))
        kept = (" Une fois connecté, l’écran « Mon compte » dit ce que le site garde et permet de supprimer le compte."
                if creation else "")
        last = ("Reprenez vos parties", "Rien n’y change : seul votre mot de passe est remplacé.")
        if creation:
            last = ("Rejoignez une partie", "Choisissez un pseudonyme propre à la partie lors de l’inscription.")
        steps = (_step("Ouvrez le courriel", "Suivez le lien à usage unique.")
                 + _step("Choisissez un mot de passe",
                         f"Prévoyez au moins {MIN_LENGTH} caractères et saisissez le mot de passe deux fois.")
                 + _step(*last))
        return page(f'{notice}{form}<p class="muted">Vous recevrez un lien personnel pour choisir votre mot de passe.'
                    f'{kept}</p>', steps=steps)

    def sent(self, path, notice=""):
        """La même réponse pour toutes les adresses : ne pas révéler qui a un compte."""
        return self.page("Consultez vos courriels", (
            f"<p>Si cette adresse {'est valable' if path == SIGN_UP else 'a un compte'}, un lien pour choisir votre "
            "mot de passe lui est envoyé. Il fonctionne une seule fois.</p><p>Rien reçu ? Regardez dans les "
            "indésirables. Le site écrit très peu à une même adresse : un lien déjà reçu et pas encore utilisé reste "
            "bon, un jour pour un nouveau compte, une heure après un oubli. Sinon, réessayez plus tard "
            "ou écrivez à l’organisateur.</p>"
            f'{notice}<p>{self.link(LOGIN, "Revenir à la connexion")}</p>'))

    def choose(self, token, address, notice=""):
        form = self.form(ENTER, (f'{_hidden_token(token)}{_new_password(address)}'
                                 '<button type="submit">Enregistrer et entrer</button>'))
        return self.page("Choisissez votre mot de passe", f"{notice}{form}")

    def expired(self):
        others = "".join(f"<p>{self.link(path, title)}</p>" for path, title in self.asking.items())
        return self.page("Lien périmé", "<p>Ce lien a déjà servi ou n’est plus valable.</p>"
                                        f'<p>{self.link(LOGIN, "Se connecter")}</p>{others}')

    def change(self, address, known, notice=""):
        """`known` : le compte a déjà un mot de passe."""
        current = ('<label>Mot de passe actuel <input type="password" name="actuel" autocomplete="current-password" '
                   f'maxlength="{MAX_LENGTH}" required></label>' if known else
                   '<input type="hidden" name="actuel" value="">')
        form = self.form(CHANGE, f'{current}{_new_password(address)}<button type="submit">Enregistrer</button>')
        return self.page("Changer de mot de passe" if known else "Choisir un mot de passe", f"{notice}{form}",
                         lead="Vos autres appareils seront déconnectés.", back=self.back_link("/", "Revenir au jeu"))

    def changed(self):
        return self.page("Mot de passe enregistré", (
            "<p>Il servira à votre prochaine connexion. Vos autres appareils sont déconnectés.</p>"
            f'<p>{self.link("/", "Revenir au jeu")}</p>'))

    def stop(self, token):
        form = self.form(STOP, f'{_hidden_token(token)}<button type="submit">Ne plus m’écrire</button>',
                         ' class="order-form"')
        return self.page("Ne plus recevoir de courriel", (
            "<p>Quelqu’un a saisi ou invité votre adresse sur Nebula, un jeu en ligne. Confirmez, et ce site ne vous "
            f"écrira plus.</p>{form}"))

    def stopped(self):
        return self.page("C’est noté", (
            "<p>Ce site n’écrira plus à votre adresse. Elle ne peut plus servir à créer un compte ; un administrateur "
            "peut lever ce blocage.</p>"))

    def not_stopped(self):
        return self.page("Lien sans effet", (
            "<p>Ce lien a déjà servi, est trop ancien, ou l’adresse a maintenant un compte. Dans ce dernier cas, "
            "connectez-vous : « Mon compte » permet de le supprimer.</p>"))

    def open_page(self, path):
        """L'aide, les règles et l'histoire du jeu, lisibles avant de créer un compte, ou `None`. Elles ont le décor des
        écrans du jeu, donc leur propre politique."""
        if not self.signup:
            return None
        if path in READINGS:
            reading = READINGS[path]
            return self._open(reading.title, reading.body, **reading.head)
        if path == HELP:
            return self._open("Comment jouer à Nebula", public_help(), actions=reading_links(),
                              lead="Jeu de stratégie au tour par tour, par correspondance. Les règles simplifiées.")
        return None

    def _open(self, title, body, **head):
        login = f"{self.prefix}{LOGIN}"
        return board_page(title, (
            '<body class="page"><header id="entete" class="public"><div class="barre">'
            f'<a class="marque" href="{login}" aria-label="Nebula">{LOGO}<span>Nebula</span></a>'
            f'<a class="bouton" href="{login}">Se connecter</a></div></header>'
            f'<main>{heading(title, **head)}{body}</main>'
            '</body>'))
