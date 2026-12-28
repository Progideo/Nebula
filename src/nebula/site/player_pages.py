"""Les écrans d’un joueur hors de ses parties : ses parties, une inscription, son compte."""

from nebula.creation.launch import CRUEL_PLAYERS, MAX_TURNS, MIN_TURNS
from nebula.ecrans.board_icons import icon, planet
from nebula.ecrans.deposit_html import _time
from nebula.ecrans.help import class_list
from nebula.ecrans.history import game_body, game_facts, history_body
from nebula.ecrans.page_frame import action_link, banner, chip, plural, unread
from nebula.partie.publication import PlayerAccessDenied
from nebula.regles.orders import CRUEL_TURNS
from nebula.regles.research import CLASSES
from .lobby_frame import LobbyFrame, hidden_fields, kind, kind_chip, number_field, pace
from .lobby_records import CHOICES, ERASED, PSEUDONYM_LIMIT, Entry, Game, State
from .lobby_texts import CRUEL_FACTS, DELETION, ERRORS, NO_DIPLOMACY
from html import escape
from typing import Optional


_DEFAULT_TURNS = 20


class PlayerPages(LobbyFrame):
    """Une méthode par écran."""

    def _lobby_page(self, account: str, code: Optional[str]) -> str:
        running, ended, open_games = [], [], []
        for game, entry, removed in self._lobby.for_player(account):
            if game.state is State.OPEN:
                open_games.append((game, entry, removed))
            else:
                (ended if game.state is State.ENDED else running).append((game, entry))
        # L'échéance la plus proche d'abord ; un départ en cours avant tout.
        running.sort(key=lambda row: (row[0].deadline is not None, row[0].deadline))
        rows = lambda games: "".join(self._own_game(*row, first=not rank) for rank, row in enumerate(games))
        block = lambda title, count, lines: (f'<h2 class="surtitre{"" if count else " muted"}">'
                                             f'{title}{f" / {count}" if count else ""}</h2>'
                                             f'<section class="lignes-parties">{lines}</section>')
        body = ""
        if not self._lobby.has_password(account):  # Compte d'avant NBL-D424, encore connecté par un ancien lien.
            choose = action_link(f"{self._home}/mot-de-passe", "Choisir un mot de passe", "cadenas", "bouton principal")
            body = ('<section><h2>Choisissez un mot de passe</h2><p>Nebula se connecte maintenant avec votre adresse '
                    'et un mot de passe, sans courriel. Choisissez le vôtre avant votre prochaine connexion.</p>'
                    f'<p>{choose}</p></section>')
        if running:
            body += block("En cours", len(running), rows(running))
        if open_games:
            body += block("Invitations et inscriptions", 0, "".join(self._open_game(*row) for row in open_games))
        followed = self._lobby.arbitrated(account)
        if followed:
            body += block("Parties que j’arbitre", len(followed), "".join(
                f'<div class="ligne-partie">{planet("neutre")}<p class="nom"><strong>{escape(game.label)}</strong>'
                f'<small>Partie {kind(game)} · {plural(game.count, "joueur")}</small></p>'
                f'<p>Arbitre{unread(self._letters(game.id))}</p>'
                f'<p>Tour {game.turn}<small class="echeance">{_time(game.deadline)}</small></p>'
                f'<a class="bouton" href="{self._home}/arbitre/{game.id}/" aria-label="Suivre '
                f'{escape(game.label, quote=True)}">{icon("oeil")}Suivre</a></div>' for game in followed))
        if ended:
            body += (f'<details class="terminees"{"" if running or open_games else " open"}><summary>'
                     f'{icon("suite", "chevron")}<h2>Mes parties terminées</h2></summary>'
                     f'<section class="lignes-parties">{rows(ended)}</section></details>')
        return self._screen(account, "Mes parties", body, code, "/")

    def _own_game(self, game: Game, entry: Entry, *, first: bool) -> str:
        """`first` : l'échéance la plus proche, dont le bouton ressort."""
        over, starting = game.state is State.ENDED, game.state is State.LAUNCHING
        absent = f' et {plural(game.absent, "absent")}' if game.absent else ""
        name = (f'<div class="ligne-partie">{planet("ambre" if over else "autre" if game.cruel else "moi")}'
                f'<p class="nom"><strong>{escape(game.label)}</strong>'
                f'<small>Partie {kind(game)} · {plural(game.count, "joueur")}{absent}</small></p>'
                f'<p>{escape(entry.pseudonym)} <span class="muted">/</span> {entry.role.capitalize()}</p>')
        if starting:
            return f"{name}<p>L’univers est en cours de création.</p></div>"
        total = f" / {CRUEL_TURNS}" if game.cruel else ""
        when = "" if over else (f'Tour {game.turn}{total}<small class="echeance"><span class="cache">Ordres jusqu’au '
                                f'</span>{_time(game.deadline)}</small>')
        word, picture = ("Revoir", "historique") if over else ("Reprendre", "aller")
        return (f'{name}<p>{when}</p><a class="bouton{" principal" if first and not over else ""}" '
                f'href="{self._home}/partie/{game.id}/" aria-label="{word} {escape(game.label, quote=True)}">'
                f'{icon(picture)}{word}</a></div>')

    def _open_game(self, game: Game, entry: Optional[Entry], removed: bool) -> str:
        said = ""
        if removed:
            said = chip("Retiré", "attention")
        elif entry is not None:
            said = chip("Inscrit", "ok")
        elif game.count >= game.maximum:
            said = chip("Complète", "attention")
        link = (f'<a class="lien" href="{self._home}/inscription?partie={game.id}" aria-label="Voir les choix, '
                f'{escape(game.label, quote=True)}">{icon("suite")}Voir les choix</a>')
        start = "" if game.start is None else f'<small class="echeance">Départ le {_time(game.start)}</small>'
        return (f'<div class="ligne-partie ouverte"><p class="nom"><strong>{escape(game.label)}</strong></p>'
                f'<p>{kind_chip(game)}{said}</p><p>{game.count} / {game.maximum} inscrits</p>'
                f'<p class="muted">{pace(game.turn_days).capitalize()}{start}</p>{link}</div>')

    def _entry_page(self, account: str, number: int, code: Optional[str], typed: Optional[dict] = None) -> str:
        """L'inscription à une partie : le personnage à gauche, les conditions du départ à droite (NBL-D502)."""
        found = next((row for row in self._lobby.for_player(account) if row[0].id == number
                      and row[0].state is State.OPEN), None)
        if found is None:
            if code is None:
                raise PlayerAccessDenied()
            return self._lobby_page(account, code)  # Elle a commencé ou n'existe plus entre-temps.
        game, entry, removed = found
        back, full = self._back("/", "Mes parties"), entry is None and game.count >= game.maximum
        side = self._conditions(game)
        if removed or full:
            why = banner("condition", ERRORS["complete"])
            if removed:
                why = banner("blocking", "L’administrateur vous a retiré de cette partie.")
            return self._screen(account, game.label, f'<div class="deux large"><section>{why}</section>{side}</div>',
                                code, "/", back=back)
        if typed is None:
            typed = {"pseudonyme": entry.pseudonym, "tour_final": entry.final_turn, "minimum": entry.minimum,
                     **{f"classe{i}": role for i, role in enumerate(entry.roles, 1)}} if entry is not None else {}
        cancel = f'<div class="fin-formulaire"><a class="bouton" href="{self._home}/">Annuler</a>'
        form = self._form(account, "/inscription", self._choices(game, typed) + cancel,
                          f'{icon("coche")}{"M’inscrire" if entry is None else "Enregistrer mes choix"}',
                          after="</div>")
        leave = state = ""
        if entry is not None:
            leave = self._form(account, "/retrait", hidden_fields(partie=game.id), "Me désinscrire", style="danger")
            leave = f'<div class="partie-suivante">{leave}</div>'
            if code is None:
                state = banner("ok", "Vous êtes inscrit.", "Vous pouvez changer vos choix jusqu’au départ.")
        body = (f'{state}<div class="deux large"><section class="inscription"><h2>Votre personnage</h2>{form}{leave}'
                f'</section>{side}</div>')
        return self._screen(account, game.label, body, code, "/", back=back)

    def _conditions(self, game: Game) -> str:
        """À droite de l'inscription : quand la partie commence, et qui voit quoi."""
        start = self._start_conditions(game)
        if not game.cruel:
            start += '<p class="muted">Le dernier tour est la moyenne des souhaits et reste secret.</p>'
        if self._lobby.referee(game.id) is not None:
            start += ('<p class="muted">Un administrateur qui ne joue pas l’arbitre : il peut suivre toute la partie, '
                      'écrire aux joueurs et clore un tour avant son échéance.</p>')
        if not game.diplomacy:
            start += f'<p class="muted">{NO_DIPLOMACY}</p>'
        elif game.cruel:
            start += '<p class="muted">Dans cette partie CRUEL, la diplomatie est permise.</p>'
        what = chip("Partie privée") if game.private else chip("Partie publique")
        if game.cruel:
            what = chip("Variante CRUEL", "cruel") + (" " + what if game.private else "")
        return (f'<section class="conditions">'
                f'{what}<h2>{game.count} / {game.maximum} inscrits</h2>'
                f'<p class="muted">{pace(game.turn_days).capitalize()}{"" if game.thing else " · sans La Chose"}</p>'
                f'<div class="partie-suivante">{start}'
                '<p class="muted">L’inscription est anonyme : les autres joueurs voient seulement le nombre '
                f'd’inscrits. L’administrateur, lui, voit les inscriptions.</p><p>'
                f'{action_link(f"{self._home}/aide", "Comment jouer", "rapport")}</p></div></section>')

    @staticmethod
    def _start_conditions(game: Game) -> str:
        """Quand la partie commence, et ce qu'elle fait de qui voulait plus de joueurs."""
        enough = (f"elle réunit {CRUEL_PLAYERS} joueurs" if game.cruel else
                  f"elle a au moins {game.minimum} inscrits" if game.private else
                  f"au moins {game.minimum} inscrits acceptent le nombre de joueurs atteint")
        if game.automatic and not game.cruel:
            start = (f"Elle commence dès qu’elle réunit {game.maximum} joueurs. À partir du {_time(game.due)}, "
                     f"elle commence dès qu’{enough}.")
        elif game.start is not None:
            start = (f"Son départ est prévu le {_time(game.start)}. Elle commence alors si {enough} ; sinon, dès que "
                     "c’est le cas. L’administrateur peut changer cette date ou la lancer plus tôt.")
        elif game.private:
            start = "L’administrateur la lance quand il le décide."
        else:
            start = f"Elle commence dès qu’elle réunit {game.maximum} joueurs, ou quand l’administrateur la lance."
        said = f"<p>{start}</p>"
        if game.private:
            said += '<p class="muted">Partie privée sur invitation.</p>'
        if game.cruel:
            return said + f'<p class="muted">{CRUEL_FACTS}</p>'
        if not game.private:
            fate = "vous êtes inscrit d’office à la suivante" if game.automatic else "votre inscription est retirée"
            said += ('<p class="muted">Si elle commence avec moins de joueurs que votre minimum, '
                     f'{fate}, sauf si l’administrateur décide de la lancer quand même.</p>')
        return said

    @staticmethod
    def _choices(game: Game, typed: dict) -> str:
        """Les champs de l'inscription. En CRUEL, seul le pseudonyme se choisit."""
        roles = "".join(
            f'<label><span>{"1er" if rank == 1 else f"{rank}e"} choix</span> <select name="classe{rank}" required>'
            '<option value="">Choisir</option>' + "".join(
                f'<option value="{role}"{" selected" if typed.get(f"classe{rank}") == role else ""}>'
                f'{role.capitalize()}</option>'
                for role in sorted(CLASSES)) + "</select></label>" for rank in range(1, CHOICES + 1))
        fields = (f'{hidden_fields(partie=game.id)}<label><span>Pseudonyme</span>'
                  f' <input type="text" name="pseudonyme" '
                  f'value="{escape(str(typed.get("pseudonyme", "")), quote=True)}" maxlength="{PSEUDONYM_LIMIT}" '
                  f'autocomplete="off" required></label><p class="muted">{PSEUDONYM_LIMIT} caractères au plus. '
                  f'N’utilisez pas votre adresse de courriel.</p>')
        if not game.cruel:
            sizes = number_field("tour_final", f"Dernier tour souhaité · {MIN_TURNS} à {MAX_TURNS}",
                                 typed.get("tour_final", _DEFAULT_TURNS), MIN_TURNS, MAX_TURNS)
            if not game.private:
                sizes += number_field("minimum", f"Minimum de joueurs accepté · {game.minimum} à {game.maximum}",
                                      typed.get("minimum", game.minimum), game.minimum, game.maximum)
            fields += (f'<fieldset><legend>Classes souhaitées</legend><div class="champs trois">{roles}</div>'
                       f'</fieldset><p class="muted">Choisissez trois classes différentes. Votre première classe vous '
                       f'est donnée autant que possible : les sept classes sont réparties également.</p>'
                       f'<details class="deplier"><summary>{icon("chevron", "chevron")}Quelle classe choisir ?'
                       f'</summary>{class_list()}</details><div class="champs">{sizes}</div>')
        return fields

    def _account_page(self, account: str, code: Optional[str]) -> str:
        """Ce que le site garde sur la personne, et la suppression de son compte (NBL-D418)."""
        def kept(title, *rows):
            return (f'<details class="deplier neutre"><summary>{icon("chevron", "chevron")}{title}</summary><ul>'
                    f'{"".join(f"<li>{row}</li>" for row in rows)}</ul></details>')
        wording = "Changer mon mot de passe" if self._lobby.has_password(account) else "Choisir un mot de passe"
        change = action_link(f"{self._home}/mot-de-passe", wording, "cadenas", "bouton")
        return self._screen(account, "Mon compte", (
            f'<div class="deux moitie"><section><h2>Adresse de connexion</h2><p class="adresse ok">'
            f'{escape(self._lobby.address(account))}</p>'
            '<p class="muted">Elle sert à vous connecter et à vous envoyer les courriels de vos parties. '
            f'Les autres joueurs ne la voient jamais ; les administrateurs du site la voient.</p>'
            f'<div class="partie-suivante"><h2>Mot de passe</h2><p class="muted">Un changement de mot de passe '
            f'déconnecte vos autres appareils.</p><p>'
            f'{change}</p></div></section>'
            '<section><h2>Données conservées</h2>'
            + kept("Identifiants et session", "Votre mot de passe : seulement une empreinte, qui ne permet pas de le "
                                              "relire.",
                   "Votre connexion : un témoin (cookie) de session, nécessaire au fonctionnement, "
                   "effacé à la déconnexion. Le site ne pose aucun autre témoin et ne mesure pas votre navigation.",
                   "Rien n’est transmis à un tiers, sauf les courriels, qui passent par le service d’envoi du site.")
            + kept("Inscriptions et résultats", "Vos inscriptions : pseudonyme, classes demandées et réglages choisis "
                                                "pour chaque partie.",
                   "Vos résultats : à la fin d’une partie, son classement (pseudonymes, classes, points) est lisible "
                   "de ses joueurs ; celui d’une partie publique l’est de tous les comptes, dans « Historique », "
                   "avec les statistiques qui en sont tirées.")
            + kept("Ordres, messages et notes", "Ce que vous jouez : vos ordres, vos messages aux autres joueurs, "
                                                "vos notes et les fichiers que vous chargez dans une partie.",
                   "L’arbitre de la partie, un administrateur qui n’y joue pas, voit pendant la partie les tours "
                   "joués, avec les ordres et les comptes rendus de tous. Une fois la partie terminée, "
                   "ses joueurs les relisent aussi.", "Vos messages aux autres joueurs et vos notes restent privés.")
            + '<div class="partie-suivante"><h2 class="blocking">Supprimer mon compte</h2><p class="muted">'
              'La suppression est définitive. Les parties terminées gardent votre pseudonyme et ce que vous y avez '
              'joué.</p>'
            f'<details class="deplier rouge"{" open" if code in DELETION else ""}><summary>'
            f'{icon("chevron", "chevron")}Lire les conséquences</summary><p>Votre adresse est effacée, '
            f'vos inscriptions aux parties qui n’ont pas '
            'commencé sont retirées et vous êtes déconnecté. Créer un compte avec la même adresse en ferait un neuf.'
            '</p>'
            + self._form(account, "/compte/supprimer",
                         '<label class="case"><input type="checkbox" name="confirmer" value="oui" required> '
                         'Je confirme la suppression de mon compte</label>', "Supprimer mon compte", style="danger")
            + '</details></div></section></div>'), code, "/compte",
            lead="Ces informations concernent votre accès au site.")

    def _history_page(self, account: str) -> str:
        return self._screen(account, "Historique", history_body(
            self._home, self._lobby.history(account), self._lobby.public_results(), account), None, "/historique")

    def _past_game_page(self, account: str, number: int) -> str:
        game, final = next((item for item in self._lobby.history(account) if item[0].id == number), (None, None))
        if game is None:
            raise PlayerAccessDenied()
        body, replay = game_body(final), ""
        if game.shelved == ERASED:
            body += '<p class="muted">Cette partie a été supprimée : seul son classement est gardé.</p>'
        elif self._lobby.plays(account, number):
            replay = action_link(f"{self._home}/partie/{number}/", "Revoir ma partie", "historique", "bouton principal")
        return self._screen(account, game.label, body, None, "/historique", lead=game_facts(game, final),
                            actions=replay,
                            back=self._back("/historique", "Toutes les parties terminées"))
