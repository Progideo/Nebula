"""Les écrans d’administration des parties : la liste, la création et la fiche d’une partie."""

from html import escape
import logging
from typing import Optional

from nebula.creation.launch import CRUEL_PLAYERS, MAX_WORLDS_PER_PLAYER, MIN_WORLDS_PER_PLAYER, WORLDS_PER_PLAYER
from nebula.ecrans.board_icons import icon
from nebula.ecrans.board_pages import standings_table
from nebula.ecrans.deposit_html import _time
from nebula.ecrans.page_frame import action_link, banner, chip, plural, tabs
from nebula.ia.seats import is_virtual
from nebula.partie.durable import DurabilityError
from .lobby_frame import LobbyFrame, hidden_fields, kind, number_field, pace, sizes_fields, start_field
from .lobby_records import (
    ARCHIVED, ERASED, LABEL_LIMIT, MAX_DELAY_DAYS, MAX_TURN_DAYS, START_FORMAT, Game, State,
)
from .lobby_texts import CRUEL_FACTS, NO_DIPLOMACY, STATES, THING


_LOG = logging.getLogger("nebula")


class GamePages(LobbyFrame):
    """La fiche d’une partie change avec son état : inscriptions, départ, tours, fin."""

    def _admin_page(self, account: str, code: Optional[str], typed: Optional[dict] = None) -> str:
        """Les parties et les réglages. `typed` : des réglages refusés, à corriger."""
        rules = self._lobby.rules()
        general = typed or {"jours": rules.turn_days, "delai": rules.delay_days, "minimum": rules.minimum,
                            "maximum": rules.maximum}
        turn = number_field("jours", f"Durée d’un tour en jours · 1 à {MAX_TURN_DAYS}", general.get("jours", ""),
                            1, MAX_TURN_DAYS)
        delay = number_field("delai", f"Délai avant le départ en jours · 1 à {MAX_DELAY_DAYS}",
                             general.get("delai", ""), 1, MAX_DELAY_DAYS)
        settings = self._form(account, "/admin/reglages",
                              f'<div class="champs">{turn}{delay}{sizes_fields(general)}</div>'
                              '<div class="fin-formulaire">',
                              f'{icon("coche")}Enregistrer les réglages', after="</div>")
        games = self._lobby.games()
        rows = "".join(
            f'<tr><th scope="row">{escape(g.label)}</th><td>{kind(g)[0].upper()}{kind(g)[1:]}</td>'
            f'<td>{"Départ forcé · " if g.forced and g.state is State.RUNNING else ""}{STATES[g.state]}</td><td>'
            f'{g.count} / {g.maximum}</td><td>{"–" if g.turn is None else f"{g.turn:02d}"}</td><td class="nombre">'
            f'<a class="lien" href="{self._home}/admin/partie?id={g.id}" aria-label="Ouvrir '
            f'{escape(g.label, quote=True)}">Ouvrir</a></td></tr>'
            for g in games if g.shelved is None)
        put_away = "".join(f'<li><a class="lien" href="{self._home}/admin/partie?id={g.id}">{escape(g.label)}</a></li>'
                           for g in games if g.shelved == ARCHIVED)
        put_away = (f'<details class="deplier"><summary>{icon("chevron", "chevron")}Parties archivées</summary><ul>'
                    f'{put_away}</ul></details>') if put_away else ""
        parties = ('<section><div class="tableau"><table><thead><tr><th>Nom</th><th>Type</th><th>État</th>'
                   f'<th>Joueurs</th><th>Tour</th><th></th></tr></thead><tbody>{rows}</tbody></table></div>'
                   f'{put_away}</section>')
        reglages = (f'<div class="deux large"><section><h2>Réglages généraux</h2>{settings}</section>'
                    '<section><h2>À quoi ils servent</h2>'
                    '<p class="muted">Ils valent pour les parties que le site ouvre de lui-même, en attente de joueurs '
                    'et suivantes. Une partie que vous créez, ou déjà commencée, garde les siens.</p>'
                    '<p class="muted">La partie CRUEL du site n’en suit que la durée d’un tour. Le délai compte depuis '
                    'l’ouverture des inscriptions.</p></section></div>')
        people = action_link(f"{self._home}/admin/utilisateurs", "Administrer les utilisateurs", "population",
                             "bouton")
        utilisateurs = ('<section><h2>Utilisateurs</h2><p class="muted">Comptes, administrateurs et adresses bloquées.'
                        f'</p><p>{people}</p></section>')
        body = tabs("administration", (("parties", "Parties", parties), ("reglages", "Réglages généraux", reglages),
                                       ("utilisateurs", "Utilisateurs", utilisateurs)),
                    "reglages" if typed is not None or code == "reglages" else "parties")
        return self._screen(account, "Administration", body, code, "/admin",
                            actions=action_link(f"{self._home}/admin/nouvelle", "Nouvelle partie", "plus",
                                                "bouton principal"))

    def _new_page(self, account: str, code: Optional[str], typed: Optional[dict] = None) -> str:
        """Créer une partie, privée ou publique ; ce qui a été saisi revient après une erreur."""
        rules = self._lobby.rules()
        shown = {"nom": "", "jours": rules.turn_days, "minimum": rules.minimum, "maximum": rules.maximum,
                 "mondes": WORLDS_PER_PLAYER, "acces": "privee", "mode": "standard", "debut": "",
                 # Une case décochée n'est pas envoyée.
                 **({"chose": "oui", "diplomatie": "oui"} if typed is None else typed)}

        def choice(name, label, options):
            return f'<label><span>{label}</span> <select name="{name}">' + "".join(
                f'<option value="{value}"{" selected" if shown[name] == value else ""}>{text}</option>'
                for value, text in options) + "</select></label>"

        def case(name, label):
            return (f'<label class="case"><input type="checkbox" name="{name}" value="oui"'
                    f'{" checked" if shown.get(name) == "oui" else ""}> {label}</label>')

        form = self._form(account, "/admin/creer", (
            f'<label><span>Nom de la partie</span> <input type="text" name="nom" maxlength="{LABEL_LIMIT}" required '
            f'value="{escape(str(shown["nom"]), quote=True)}"></label><div class="champs">'
            + choice("acces", "Qui peut s’inscrire", (("privee", "Privée, sur invitation"),
                                                      ("publique", "Publique, ouverte à tous")))
            + choice("mode", "Mode", (("standard", "Standard"), ("cruel", "CRUEL")))
            + number_field("jours", f"Durée d’un tour en jours · 1 à {MAX_TURN_DAYS}", shown["jours"], 1, MAX_TURN_DAYS)
            + number_field("mondes", f"Mondes par joueur · {MIN_WORLDS_PER_PLAYER} à {MAX_WORLDS_PER_PLAYER}",
                           shown["mondes"], MIN_WORLDS_PER_PLAYER, MAX_WORLDS_PER_PLAYER)
            + f'</div><div class="champs mode-standard">{sizes_fields(shown)}</div>'
            f'<p class="muted mode-cruel">{CRUEL_FACTS}</p>'
            + start_field(shown["debut"]) + case("chose", "Avec La Chose") + case("diplomatie", "Avec la diplomatie")
            + f'<div class="fin-formulaire"><a class="bouton" href="{self._home}/admin">Annuler</a>'),
            f'{icon("plus")}Créer la partie', after="</div>")
        return self._screen(account, "Création d’une partie", (
            f'<div class="deux large"><section>{form}</section>{self._new_page_help()}</div>'),
            code, "/admin", back=self._back("/admin", "Administration"),
            lead="Elle s’ajoute aux parties déjà ouvertes aux inscriptions.")

    @staticmethod
    def _new_page_help() -> str:
        return ('<section><h2>Inscriptions</h2>'
                '<p class="muted">Privée : vous invitez les joueurs depuis la fiche de la partie. '
                'Publique : elle paraît chez tous les joueurs, qui s’y inscrivent comme aux autres.</p>'
                '<div class="partie-suivante"><h2>Départ</h2><p class="muted">À la date prévue, la partie commence '
                'si elle a assez de joueurs ; sinon, dès qu’elle les réunit. Sans date, une partie publique commence '
                'une fois pleine, et une partie privée quand vous la lancez. Vous pouvez toujours forcer le départ.</p>'
                '<h2>Arbitre</h2><p class="muted">Vous êtes l’arbitre de la partie que vous créez. Vous pourrez en '
                'choisir un autre avant le départ. Un arbitre ne joue pas : si vous vous y inscrivez, un autre '
                f'administrateur prend votre place.</p><h2>La Chose</h2><p class="muted">{THING}</p>'
                '<h2>La diplomatie</h2><p class="muted">Sans elle : ni message, ni alliance, ni cadeau, ni carte '
                'partagée entre joueurs. L’arbitre reste joignable. Une partie CRUEL se joue d’ordinaire sans.</p>'
                '<p class="muted">La date, l’arbitre, La Chose et la diplomatie se changent jusqu’au départ.</p>'
                '</div></section>')

    def _game_page(self, account: str, number: int, code: Optional[str], typed: Optional[dict] = None) -> str:
        game, entries, invited, removed = self._lobby.roster(number)
        waiting = game.state is State.OPEN

        def button(action, who, text):
            return self._form(account, action, hidden_fields(partie=number, compte=who), text,
                              style="lien") if waiting else ""

        def confirmed(action, text, label, style="principal", **more):
            return self._form(account, action, (f'{hidden_fields(partie=number, **more)}<label class="case">'
                                                f'<input type="checkbox" name="confirmer" value="oui" required>'
                                                f' {text}</label>'), label, style=style)

        roster = self._roster(game, entries, button)
        final = self._lobby.results(number)
        ranking = "" if not final else ("<section><h2>Classement final</h2>" + standings_table(final) + "</section>")
        referee, above, side = self._referee_part(account, game), "", ""
        if waiting:
            guests = self._invitations(account, game, invited, typed, button) if game.private else ""
            opened = {"joueur_retire": "inscrits", "readmis": "retires", "chose": "chose",
                      "diplomatie": "diplomatie"}
            left = tabs("partie", (("invitations", "Invitations", guests),
                                   ("inscrits", f"Inscrits ({len(entries)})" if entries else "Inscrits", roster),
                                   ("retires", "Joueurs retirés", self._removed_part(game, removed, button)),
                                   ("chose", "La Chose", self._thing_part(account, game)),
                                   ("diplomatie", "Diplomatie", self._diplomacy_part(account, game))),
                        opened.get(code, "invitations" if game.private else "inscrits"))
            side = self._start_part(account, game, confirmed, typed) + referee
        elif game.state is State.RUNNING and self._lobby.closes_turns(account, number):
            left, side = roster, referee
            if game.closing == game.turn:
                above = banner("info", "Clôture demandée",
                               "Le tour suivant s’ouvre dans quelques minutes au plus : rechargez la page.")
            else:
                above = self._closing(game, entries, confirmed)
        else:
            left, side = ranking + roster, referee
            if game.state is State.ENDED:
                side += self._shelving(account, game, typed)
        state = "Supprimée" if game.shelved == ERASED else STATES[game.state]
        if game.shelved == ARCHIVED:
            state += ", archivée"
        tone = {State.OPEN: "ok", State.RUNNING: "actif", State.LAUNCHING: "actif",
                State.CANCELLED: "arret"}.get(game.state, "")
        side += self._name_part(account, game, typed)
        body = f'{above}<div class="deux large"><div class="pile">{left}</div><div class="pile">{side}</div></div>'
        return self._screen(account, game.label, body, code, "/admin",
                            back=self._back("/admin", "Administration"),
                            mark=chip(state, tone) + (" " + chip("Départ forcé", "attention") if game.forced else ""),
                            lead=self._facts(game))

    def _name_part(self, account: str, game: Game, typed: Optional[dict]) -> str:
        """Renommer la partie, à tout moment : avant le départ, en cours de jeu ou une fois finie (NBL-D514)."""
        shown = (typed or {}).get("nouveau_nom", game.label)
        form = self._form(account, "/admin/renommer", (
            f'{hidden_fields(partie=game.id)}<label><span>Nom de la partie</span> <input type="text" '
            f'name="nouveau_nom" maxlength="{LABEL_LIMIT}" autocomplete="off" required '
            f'value="{escape(shown, quote=True)}"></label>'), "Renommer", style="action")
        return (f'<section><h2>Nom</h2>{form}<p class="muted">Le nouveau nom paraît partout aussitôt. Aucun courriel '
                'ne prévient les joueurs.</p></section>')

    @staticmethod
    def _facts(game: Game) -> str:
        """Sous le titre de la fiche : type, joueurs, rythme et prochaine échéance."""
        virtual = f" et {game.virtual} IA" if game.virtual else ""
        facts = [f"Partie {kind(game)}",
                 f"{game.count} sur {game.maximum} joueurs{virtual}, {game.minimum} au minimum",
                 pace(game.turn_days)]
        if game.state is State.OPEN and game.due is not None:
            facts.append(f"départ {'possible dès' if game.automatic else 'prévu'} le {_time(game.due)}")
        if game.state is State.RUNNING:
            facts.append(f"tour {game.turn}, clôture le {_time(game.deadline)}")
        return " / ".join(facts)

    @staticmethod
    def _roster(game: Game, entries, button) -> str:
        """Les inscrits et leurs adresses. Les classes restent masquées tant que la partie se joue."""
        if not entries:
            return "<section><h2>Inscrits</h2><p>Aucun inscrit pour l’instant.</p></section>"
        waiting, choice = game.state is State.OPEN, not (game.private or game.cruel)
        rows = ""
        for entry, address in entries:
            roles = "masquées"
            if waiting:
                roles = ", ".join(role.capitalize() for role in entry.roles)
            elif game.state is State.ENDED:
                roles = entry.role.capitalize()
            rows += (f'<tr><th scope="row">{escape(entry.pseudonym)}</th><td>{escape(address)}</td><td>{roles}</td>'
                     + (f"<td>{entry.minimum}</td>" if choice else ""))
            if waiting:
                rows += f'<td class="nombre">{button("/admin/retirer", entry.account, "Retirer")}</td>'
            rows += "</tr>"
        more = ("<th>Minimum</th>" if choice else "") + ("<th></th>" if waiting else "")
        return ('<section><h2>Inscrits</h2><div class="tableau"><table><thead><tr><th>Pseudonyme</th><th>Adresse</th>'
                f"<th>Classes</th>{more}</tr></thead><tbody>{rows}</tbody></table></div></section>")

    @staticmethod
    def _removed_part(game: Game, removed, button) -> str:
        if not removed:
            return ""
        rows = ""
        for who, address in removed:
            again = "" if game.private else button("/admin/readmettre", who, "Autoriser de nouveau")
            rows += f'<li>{icon("compte")}<div>{escape(address)}</div>{again}</li>'
        how = '<p class="muted">Pour faire revenir un joueur, invitez-le de nouveau.</p>' if game.private else ""
        return f'<section><h2>Joueurs retirés</h2><ul class="fichiers">{rows}</ul>{how}</section>'

    def _thing_part(self, account: str, game: Game) -> str:
        """La Chose, présente ou retirée : le choix reste ouvert jusqu'au départ."""
        said, change, wanted = ("Elle est présente dans cette partie.", "Retirer La Chose", "non")
        if not game.thing:
            said, change, wanted = ("Elle est retirée de cette partie.", "Remettre La Chose", "oui")
        form = self._form(account, "/admin/chose", hidden_fields(partie=game.id, chose=wanted), change, style="action")
        return f'<section><h2>La Chose</h2><p>{said}</p><p class="muted">{THING}</p>{form}</section>'

    def _diplomacy_part(self, account: str, game: Game) -> str:
        """Ouverte ou fermée : le choix reste ouvert jusqu'au départ, CRUEL comprise."""
        said, change, wanted = ("Les joueurs peuvent s’écrire, s’allier et s’offrir des flottes ou des mondes.",
                                "Désactiver la diplomatie", "non")
        if not game.diplomacy:
            said, change, wanted = NO_DIPLOMACY, "Activer la diplomatie", "oui"
        warned = ('<p class="muted">Les joueurs déjà inscrits ne sont pas prévenus de ce changement.</p>'
                  if game.count else "")
        form = self._form(account, "/admin/diplomatie", hidden_fields(partie=game.id, diplomatie=wanted), change,
                          style="action")
        return f'<section><h2>Diplomatie</h2><p>{said}</p>{warned}{form}</section>'

    def _invitations(self, account: str, game: Game, invited, typed: Optional[dict], button) -> str:
        text = "" if typed is None else escape(typed.get("adresses", ""))
        waiting = "".join(f'<li>{icon("courriel")}<div>{escape(address)}</div>'
                          f'{button("/admin/retirer", who, "Retirer l’invitation")}</li>' for who, address in invited)
        return ('<section><h2>Inviter des joueurs</h2>' + self._form(account, "/admin/inviter", (
            f'{hidden_fields(partie=game.id)}<label><span>Adresses de courriel</span>'
            f' <textarea name="adresses" rows="4" required>{text}</textarea></label>'
            '<p class="muted">Séparez les adresses par des espaces, des virgules ou des retours à la ligne. '
            'Chaque nouvel invité reçoit un courriel.</p>'), f'{icon("envoyer")}Inviter')
            + (f'<details class="deplier" open><summary>{icon("chevron", "chevron")}Sans inscription pour l’instant '
               f'({len(invited)})</summary><ul class="fichiers">{waiting}</ul></details>' if invited else "")
               + "</section>")

    def _start_part(self, account: str, game: Game, confirmed, typed: Optional[dict]) -> str:
        """Dater, lancer, forcer ou annuler une partie qui attend ses joueurs."""
        body = ""
        if not game.automatic:
            shown = (typed or {}).get("debut", "" if game.start is None else game.start.strftime(START_FORMAT))
            body += (f'<p>{self._start_rule(game)}</p>'
                     + self._form(account, "/admin/debut", hidden_fields(partie=game.id) + start_field(shown)
                                  + f'<p class="muted">{self._without_date(game)}</p>',
                                  "Enregistrer la date", style="action"))
        if not game.automatic and game.count >= game.minimum:
            body += ('<div class="partie-suivante"><p class="muted">Le minimum de '
                     f'{game.minimum} inscrits est atteint. Le lancement ferme les inscriptions, et tous les inscrits '
                     'commencent.</p>'
                     + confirmed("/admin/lancer", f"Commencer avec {plural(game.count, 'joueur')}",
                                 "Lancer la partie maintenant", inscrits=game.count) + "</div>")
        else:
            body += self._forcing(game, confirmed)
        if not game.automatic:
            body += (f'<details class="deplier rouge"><summary>{icon("chevron", "chevron")}Annuler définitivement '
                     f'cette partie</summary>'
                     + confirmed("/admin/annuler", "Annuler définitivement cette partie", "Annuler la partie",
                                 "danger") + "</details>")
        return f"<section><h2>Départ</h2>{body}</section>"

    @staticmethod
    def _without_date(game: Game) -> str:
        if game.private:
            return "Sans date, la partie attend que vous la lanciez."
        return f"Sans date, la partie commence dès qu’elle réunit {game.maximum} joueurs."

    def _start_rule(self, game: Game) -> str:
        """Ce que fera d'elle-même une partie créée par un administrateur."""
        if game.start is None:
            return ("Aucune date prévue : la partie attend que vous la lanciez." if game.private else
                    f"Aucune date prévue : la partie commence dès qu’elle réunit {game.maximum} joueurs.")
        if game.start.timestamp() <= self._lobby._now():
            return (f"La date prévue, le {_time(game.start)}, est passée : la partie commence dès qu’elle a assez de "
                    "joueurs.")
        enough = f"si elle a alors au moins {game.minimum} joueurs"
        if not (game.private or game.cruel):
            enough = f"si au moins {game.minimum} inscrits acceptent alors le nombre de joueurs atteint"
        return f"La partie commence le {_time(game.start)}, {enough} ; sinon, dès que c’est le cas."

    @staticmethod
    def _forcing(game: Game, confirmed) -> str:
        """Forcer le départ d'une partie qui n'a pas réuni ses joueurs, ou que le site ouvre d'office."""
        missing, other = max(0, game.places - game.count), "."
        rule = f"Il faut {game.minimum} inscrits au moins pour lancer la partie."
        if game.automatic and game.cruel:
            rule = f"Cette partie commence d’elle-même dès qu’elle réunit {CRUEL_PLAYERS} joueurs."
            other = ". Une nouvelle partie CRUEL ouvre aussitôt."
        elif game.automatic:
            rule = "Cette partie commence d’elle-même quand ses conditions sont réunies."
            other = (". Tous les inscrits commencent alors, même ceux qui voulaient plus de joueurs, et une "
                     "nouvelle partie publique ouvre.")
        if missing:
            other += (f" Il y a toujours {game.places} départs : les places vides sont tenues par des IA, "
                      "qui jouent comme les autres joueurs.")
        go = "" if not game.count else confirmed(
            "/admin/lancer", f"Forcer le départ avec {plural(game.count, 'joueur')}"
            + (f" et {missing} IA" if missing else ""), "Forcer le départ", forcer="oui",
            inscrits=game.count)
        return (f'<p class="muted">{rule}</p><details class="deplier"><summary>{icon("chevron", "chevron")}'
                f"Forcer le départ</summary><p>Vous pouvez forcer le départ dès un inscrit{other}</p>{go}</details>")

    def _referee_part(self, account: str, game: Game) -> str:
        """L'arbitre de la partie, à choisir jusqu'au départ (NBL-D499)."""
        if game.state is State.CANCELLED or game.shelved == ERASED:
            return ""
        referee, waiting = self._lobby.referee(game.id), game.state is State.OPEN
        if referee is None:
            said = ""
            if game.state is not State.ENDED:
                said = banner("blocking", "Aucun arbitre",
                              "Tous les administrateurs sont inscrits à cette partie. Nommez un autre administrateur "
                              "dans « Utilisateurs » : il sera désigné aussitôt.")
        else:
            said = (f'<p class="adresse"><strong>{escape(referee[1])}</strong>'
                    f'{" (vous)" if referee[0] == account else ""}</p>')
            if self._lobby.arbitrates(account, game.id):
                follow = action_link(f"{self._home}/arbitre/{game.id}/", "Suivre la partie et écrire aux joueurs",
                                     "oeil", "bouton principal")
                said += f'<div class="gros-boutons">{follow}</div>'
        choices = self._lobby.able_referees(game.id) if waiting else []
        if len(choices) > 1:
            options = ""
            for who, address in choices:
                chosen = " selected" if referee is not None and who == referee[0] else ""
                options += f'<option value="{who}"{chosen}>{escape(address)}</option>'
            said += self._form(account, "/admin/arbitre",
                               f'{hidden_fields(partie=game.id)}<label><span>Arbitre</span> <select name="compte">'
                               f'{options}</select></label>', "Choisir cet arbitre", style="action")
        if not said:
            return ""
        return (f'<section><h2>Arbitre</h2>{said}<p class="muted">Lui seul voit la partie pendant qu’elle se joue, '
                f'il peut écrire à un joueur et clore un tour plus tôt. '
                + ("Il se choisit avant le départ, parmi les administrateurs qui ne sont pas inscrits. Sans choix, "
                   "l’un d’eux est désigné d’office."
                   if waiting else "Il ne change plus une fois la partie commencée, sauf s’il n’est plus "
                                   "administrateur.") + "</p></section>")

    def _closing(self, game, entries, confirmed) -> str:
        """Qui a rendu ses ordres et qui ne l'a pas fait, puis la clôture (NBL-D412)."""
        try:
            turn, sent = self._submissions(game.id)
        except (DurabilityError, OSError):
            _LOG.exception("partie %s : ordres rendus illisibles", game.id)
            return ('<section><p class="blocking">La partie est illisible pour l’instant : ni la liste des ordres '
                    'rendus ni la clôture ne sont '
                    "disponibles. La cause est dans le journal du service.</p></section>")
        if turn != game.turn:
            return "<section><p>Le tour vient de changer : rechargez la page.</p></section>"
        players = sorted((entry for entry, _ in entries), key=lambda e: (e.account in sent, e.pseudonym.casefold()))
        rows = "".join(f'<tr><th scope="row">{escape(e.pseudonym)}</th>' + (
            f'<td>Ordres rendus : {plural(sent[e.account].order_count, "ordre")}</td><td>'
            f'{_time(sent[e.account].registered_at)}</td>' if e.account in sent
            else '<td><strong class="blocking">Ordres non rendus</strong></td><td>–</td>') + "</tr>" for e in players)
        virtual = (f'<p class="muted">{plural(game.virtual, "place")} '
                   f'{"tenues" if game.virtual > 1 else "tenue"} par une IA, qui donne ses ordres dès l’ouverture du '
                   'tour.</p>') if game.virtual else ""
        silent = game.virtual - sum(is_virtual(account) for account in sent)
        if silent > 0:
            virtual += (f'<p class="blocking">{silent} IA sans ordres pour ce tour. La cause est dans le '
                        'journal du service.</p>')
        late = sum(e.account not in sent for e in players)
        text = f"Clore le tour {game.turn} pour tous les joueurs" + (
            "" if not late else ", même si " + ("un joueur n’a" if late == 1 else f"{late} joueurs n’ont")
            + " pas rendu d’ordres")
        return (f'<div class="deux large"><section><h2>{len(players) - late} sur {plural(len(players), "joueur")} : '
                f'ordres rendus</h2><div class="tableau"><table><thead><tr>'
                f"<th>Joueur</th><th>Ordres du tour {game.turn}</th><th>Reçus</th></tr></thead><tbody>{rows}</tbody>"
                f"</table></div>{virtual}</section>"
                f'<section><h2>Clore avant l’échéance</h2><p class="muted">Chaque tour se clôt de lui-même, celui-ci '
                f'le {_time(game.deadline)}. Si vous n’attendez pas, les ordres déjà envoyés comptent, pas les '
                f'brouillons.</p>'
                + confirmed("/admin/clore", text, "Clore le tour maintenant", tour=game.turn) + "</section></div>")

    def _shelving(self, account: str, game: Game, typed: Optional[dict]) -> str:
        """Archiver, ou supprimer en tapant le nom de la partie (NBL-D428)."""
        archived = game.shelved == ARCHIVED
        chosen = (typed or {}).get("classement", "garder")
        choice = "".join(
            f'<label class="case"><input type="radio" name="classement" '
            f'value="{value}"{" checked" if value == chosen else ""}> {text}</label>'
            for value, text in (("garder", "Garder le classement final dans l’historique et les statistiques"),
                                ("effacer", "Effacer aussi le classement final")))
        return ('<section><h2>Archiver</h2>'
                + ('<p class="muted">Cette partie est archivée : ses joueurs et vous la retrouvez dans « Historique ».'
                   '</p>' if archived else
                   '<p class="muted">La partie quitte l’accueil de ses joueurs et la liste principale de '
                   'l’administration. Rien n’est effacé : ses joueurs la '
                   "relisent depuis « Historique », et vous pouvez la remettre dans les listes.</p>")
                + self._form(account, "/admin/archiver",
                             hidden_fields(partie=game.id, **({"retour": "oui"} if archived else {})),
                             f'{icon("dossier")}{"Remettre dans les listes" if archived else "Archiver la partie"}',
                             style="action")
                + f'</section><section><h2 class="blocking">Supprimer définitivement</h2>'
                  f'<details class="deplier rouge"{" open" if typed and "classement" in typed else ""}><summary>'
                  f'{icon("chevron", "chevron")}Lire les conséquences</summary>'
                  '<p>Les cartes, les ordres, les comptes rendus, les '
                  'messages et les notes de cette partie sont effacés pour tous ses joueurs. C’est sans retour depuis '
                  'le site. Les sauvegardes déjà faites la contiennent encore, jusqu’à leur propre effacement. '
                  'Aucun courriel ne prévient les joueurs.</p>'
                + self._form(account, "/admin/supprimer", (
                    f'{hidden_fields(partie=game.id)}<fieldset><legend>Classement</legend>{choice}</fieldset><label>'
                    f'<span>Pour confirmer, tapez le nom de la partie : <strong>{escape(game.label)}</strong>'
                    f'</span> <input type="text" name="nom" maxlength="{LABEL_LIMIT}" autocomplete="off" required>'
                    f'</label>'),
                    "Supprimer définitivement", style="danger") + "</details></section>")
