"""Les écrans d’administration des parties : la liste, la création et la fiche d’une partie."""

from html import escape
import logging
from typing import Optional

from nebula.creation.launch import CRUEL_PLAYERS, MAX_WORLDS_PER_PLAYER, MIN_WORLDS_PER_PLAYER, WORLDS_PER_PLAYER
from nebula.ecrans.board_icons import icon
from nebula.ecrans.board_pages import standings_table
from nebula.ecrans.deposit_html import _time
from nebula.ecrans.page_frame import action_link, banner, chip, plural, tabs
from nebula.partie.durable import DurabilityError
from .lobby_frame import LobbyFrame, hidden_fields, kind, number_field, pace, sizes_fields
from .lobby_records import ARCHIVED, ERASED, LABEL_LIMIT, MAX_DELAY_DAYS, MAX_TURN_DAYS, Game, State
from .lobby_texts import NO_DIPLOMACY, STATES, THING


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
                    '<p class="muted">Ils valent pour la partie publique ouverte et les suivantes. Une partie '
                    'commencée garde les siens.</p>'
                    '<p class="muted">La partie CRUEL n’en suit que la durée d’un tour. Le délai compte depuis '
                    'l’ouverture des inscriptions.</p></section></div>')
        people = action_link(f"{self._home}/admin/utilisateurs", "Administrer les utilisateurs", "population",
                             "bouton")
        utilisateurs = ('<section><h2>Utilisateurs</h2><p class="muted">Comptes, administrateurs et adresses bloquées.'
                        f'</p><p>{people}</p></section>')
        body = tabs("administration", (("parties", "Parties", parties), ("reglages", "Réglages généraux", reglages),
                                       ("utilisateurs", "Utilisateurs", utilisateurs)),
                    "reglages" if typed is not None or code == "reglages" else "parties")
        return self._screen(account, "Administration", body, code, "/admin",
                            actions=action_link(f"{self._home}/admin/nouvelle", "Nouvelle partie privée", "plus",
                                                "bouton principal"))

    def _new_page(self, account: str, code: Optional[str], typed: Optional[dict] = None) -> str:
        """Créer une partie privée ; ce qui a été saisi revient après une erreur."""
        rules = self._lobby.rules()
        fresh = typed or {"nom": "", "jours": rules.turn_days, "minimum": rules.minimum, "maximum": rules.maximum,
                          "mondes": WORLDS_PER_PLAYER, "chose": "oui", "diplomatie": "oui"}
        form = self._form(account, "/admin/creer", (
            f'<label><span>Nom de la partie</span> <input type="text" name="nom" maxlength="{LABEL_LIMIT}" required '
            f'value="{escape(str(fresh.get("nom", "")), quote=True)}"></label><div class="champs">'
            + number_field("jours", f"Durée d’un tour en jours · 1 à {MAX_TURN_DAYS}", fresh.get("jours", ""), 1,
                           MAX_TURN_DAYS)
            + number_field("mondes", f"Mondes par joueur · {MIN_WORLDS_PER_PLAYER} à {MAX_WORLDS_PER_PLAYER}",
                           fresh.get("mondes", ""), MIN_WORLDS_PER_PLAYER, MAX_WORLDS_PER_PLAYER) + sizes_fields(fresh)
            + f'</div><label class="case">'
              f'<input type="checkbox" name="chose" value="oui"{" checked" if fresh.get("chose") == "oui" else ""}>'
              f' Avec La Chose</label><label class="case">'
              f'<input type="checkbox" name="diplomatie" value="oui"'
              f'{" checked" if fresh.get("diplomatie") == "oui" else ""}>'
              f' Avec la diplomatie</label>'
            f'<div class="fin-formulaire"><a class="bouton" href="{self._home}/admin">Annuler</a>'),
            f'{icon("plus")}Créer la partie privée', after="</div>")
        return self._screen(account, "Nouvelle partie privée", (
            f'<div class="deux large"><section>{form}</section><section><h2>Partie sur invitation</h2>'
            f'<p class="muted">Après la création, invitez les joueurs depuis la fiche de la partie. L’administrateur '
            f'choisit le moment du départ.</p><div class="partie-suivante"><h2>La Chose</h2><p class="muted">'
            f'{THING}</p><h2>La diplomatie</h2><p class="muted">Sans elle : ni message, ni alliance, ni cadeau, '
            f'ni carte partagée entre joueurs. L’arbitre reste joignable.</p><p class="muted">Vous pourrez '
            f'changer ces deux choix avant le départ.</p></div></section></div>'),
            code, "/admin", back=self._back("/admin", "Administration"))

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
            side = self._start_part(game, confirmed) + referee
        elif game.forced and game.state is State.RUNNING:
            left, side = roster, referee
            if game.closing == game.turn:
                above = banner("info", "Clôture demandée",
                               "Le tour suivant s’ouvre dans quelques minutes au plus : rechargez la page.")
            else:
                above = banner("condition", "Clôture anticipée réservée à cet essai",
                               "Cette partie a été lancée de force : vous pouvez en clore les tours sans attendre "
                               "l’échéance. Les ordres déjà envoyés comptent ; les brouillons non envoyés ne comptent "
                               "pas.") + self._closing(game, entries, confirmed)
        else:
            left, side = ranking + roster, referee
            if game.state is State.ENDED:
                side += self._shelving(account, game, typed)
        state = "Supprimée" if game.shelved == ERASED else STATES[game.state]
        if game.shelved == ARCHIVED:
            state += ", archivée"
        tone = {State.OPEN: "ok", State.RUNNING: "actif", State.LAUNCHING: "actif",
                State.CANCELLED: "arret"}.get(game.state, "")
        body = f'{above}<div class="deux large"><div class="pile">{left}</div><div class="pile">{side}</div></div>'
        return self._screen(account, game.label, body if side else above + left, code, "/admin",
                            back=self._back("/admin", "Administration"),
                            mark=chip(state, tone) + (" " + chip("Départ forcé", "attention") if game.forced else ""),
                            lead=self._facts(game))

    @staticmethod
    def _facts(game: Game) -> str:
        """Sous le titre de la fiche : type, joueurs, rythme et prochaine échéance."""
        absent = f' et {plural(game.absent, "absent")}' if game.absent else ""
        facts = [f"Partie {kind(game)}",
                 f"{game.count} sur {game.maximum} joueurs{absent}, {game.minimum} au minimum",
                 pace(game.turn_days)]
        if game.due is not None:
            facts.append(f"départ possible dès le {_time(game.due)}")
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

    def _start_part(self, game: Game, confirmed) -> str:
        """Lancer, forcer ou annuler une partie qui attend ses joueurs."""
        body, missing = "", max(0, game.places - game.count)
        if game.private and game.count >= game.minimum:
            body += (f'<p class="muted">Le minimum de {game.minimum} inscrits est atteint. Le lancement ferme les '
                     f'inscriptions.</p>'
                     + confirmed("/admin/lancer", f"Commencer avec {plural(game.count, 'joueur')}", "Lancer la partie",
                                 inscrits=game.count))
        else:
            if game.private:
                rule, other = f"Il faut {game.minimum} inscrits au moins pour lancer la partie.", "."
            elif game.cruel:
                rule = f"Cette partie commence d’elle-même dès qu’elle réunit {CRUEL_PLAYERS} joueurs."
                other = ". Une nouvelle partie CRUEL ouvre aussitôt."
            else:
                rule = "Cette partie commence d’elle-même quand ses conditions sont réunies."
                other = (". Tous les inscrits commencent alors, même ceux qui voulaient plus de joueurs, et une "
                         "nouvelle partie publique ouvre.")
            if missing:
                other += (f" Il y a toujours {game.places} départs : les places vides sont tenues par des absents, "
                          "qui ne donnent jamais d’ordres.")
            body += (f'<p class="muted">{rule}</p><details class="deplier"><summary>{icon("chevron", "chevron")}'
                     "Forcer le départ, pour un essai</summary>"
                     f"<p>Vous pouvez forcer le départ dès un inscrit{other}</p>")
            if game.count:
                body += confirmed("/admin/lancer", f"Forcer le départ avec {plural(game.count, 'joueur')}" + (
                    f" et {plural(missing, 'absent')}" if missing else ""), "Forcer le départ", forcer="oui",
                    inscrits=game.count)
            body += "</details>"
        if game.private:
            body += (f'<details class="deplier rouge"><summary>{icon("chevron", "chevron")}Annuler définitivement '
                     f'cette partie</summary>'
                     + confirmed("/admin/annuler", "Annuler définitivement cette partie", "Annuler la partie",
                                 "danger") + "</details>")
        return f"<section><h2>Départ</h2>{body}</section>"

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
                f'et il peut écrire à un joueur. '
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
        absent = (f'<p class="muted">{plural(game.absent, "place")} '
                  f'{"absentes ne donnent" if game.absent > 1 else "absente ne donne"} jamais d’ordres.'
                  f'</p>') if game.absent else ""
        late = sum(e.account not in sent for e in players)
        text = f"Clore le tour {game.turn} pour tous les joueurs" + (
            "" if not late else ", même si " + ("un joueur n’a" if late == 1 else f"{late} joueurs n’ont")
            + " pas rendu d’ordres")
        return (f'<div class="deux large"><section><h2>{len(players) - late} sur {plural(len(players), "joueur")} : '
                f'ordres rendus</h2><div class="tableau"><table><thead><tr>'
                f"<th>Joueur</th><th>Ordres du tour {game.turn}</th><th>Reçus</th></tr></thead><tbody>{rows}</tbody>"
                f"</table></div>{absent}</section>"
                f'<section><h2>Clore avant l’échéance</h2><p class="muted">Échéance prévue : {_time(game.deadline)}.'
                f'</p>'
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
                  f'<details class="deplier rouge"{" open" if typed else ""}><summary>'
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
