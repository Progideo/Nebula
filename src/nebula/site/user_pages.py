"""Les écrans d’administration des utilisateurs (NBL-D490)."""

from html import escape
from typing import Optional

from nebula.ecrans.board_icons import icon
from nebula.ecrans.page_frame import action_link, banner, chip, plural
from nebula.partie.publication import PlayerAccessDenied
from .lobby_frame import LobbyFrame, hidden_fields
from .lobby_records import ARCHIVED, State, User
from .lobby_texts import BLOCKING, STATES


FILTERS = {
    "tous": ("Tous", lambda user: True),
    "administrateurs": ("Administrateurs", lambda user: user.administrator),
    "joueurs": ("Joueurs", lambda user: user.account is not None and not user.administrator),
    "bloques": ("Bloqués", lambda user: user.blocked),
    "sans_mot_de_passe": ("Sans mot de passe", lambda user: user.account is not None and not user.password),
}


def _role(user: User) -> str:
    return "Administrateur" if user.administrator else "Joueur" if user.account is not None else "Aucun compte"


def _standing(user: User) -> str:
    if user.blocked:
        return chip("Bloqué", "arret", "cadenas")
    if user.password:
        return chip("Actif", "ok", "coche")
    return chip("Sans mot de passe", "attention", "historique")


class UserPages(LobbyFrame):
    """La liste, la fiche d’une personne et la confirmation d’un blocage."""

    def _users_page(self, account: str, code: Optional[str], typed: Optional[dict] = None, path: str = "", *,
                    sought: str = "", shown: str = "tous") -> str:
        """Tous les comptes, avec leur rôle et leur état (NBL-D490). Une ligne mène à la fiche, où sont les actions."""
        users, wanted = self._lobby.users(), sought.strip().lower()
        listed = [user for user in users if wanted in user.address and FILTERS[shown][1](user)]
        count = lambda user, number: number if user.account is not None else "–"

        def name(user):
            if user.account is None:
                return escape(user.address)
            return (f'<a class="lien" href="{self._home}/admin/utilisateur?compte={user.account}">'
                    f'{escape(user.address)}</a>{" (vous)" if user.account == account else ""}')

        rows = "".join(
            f'<tr role="row"><td role="cell">{name(user)}'
            f'</td><td role="cell" data-titre="État">{_standing(user)}</td><td role="cell" data-titre="Rôle">'
            f'{f"<strong>{_role(user)}</strong>" if user.administrator else _role(user)}</td>'
            f'<td role="cell" class="nombre" data-titre="Inscriptions">{count(user, user.waiting)}</td>'
            f'<td role="cell" class="nombre" data-titre="En cours">{count(user, user.running)}</td>'
            f'<td role="cell" class="nombre" data-titre="Terminées">{count(user, user.ended)}</td><td role="cell">'
            f'{self._person_actions(account, user)}</td></tr>' for user in listed)
        table = (f'<div class="tableau en-fiches"><table role="table"><thead><tr><th>Adresse</th><th>État</th>'
                 f'<th>Rôle</th><th class="nombre">Inscriptions</th><th class="nombre">En cours</th>'
                 f'<th class="nombre">Terminées</th><th><span class="cache">Actions</span></th></tr></thead><tbody>'
                 f'{rows}</tbody></table></div>' if listed else "<p>Aucun utilisateur ne correspond.</p>")
        # Chaque filtre est un bouton du formulaire : il garde l'adresse cherchée, et tout reste en POST. Le premier
        # bouton, « Rechercher », sert à la touche Entrée.
        filters = "".join(f'<button name="montrer" value="{name}" '
                          f'class="filtre-liste"{" aria-pressed=\"true\"" if name == shown else ""}>{label}</button>'
                          for name, (label, _) in FILTERS.items())
        search = (f'<form method="post" class="chercher" action="{self._home}/admin/utilisateurs">'
                  f'{hidden_fields(jeton=self._token(account))}<div class="recherche">'
                  f'<input type="search" name="cherche" maxlength="254" autocomplete="off" aria-label="Adresse '
                  f'contenant" placeholder="Rechercher une adresse…" value="{escape(sought, quote=True)}">'
                  f'<span class="loupe">{icon("loupe")}</span></div>'
                  f'<button name="montrer" value="{shown}" class="chercher-bouton">Rechercher</button>'
                  f'<div class="filtres-liste" role="group" aria-label="Montrer">{filters}</div></form>')

        def address_form(action, button, style):
            value = escape(typed.get("adresse", ""), quote=True) if typed is not None and path == action else ""
            return self._form(account, action, '<label><span>Adresse de courriel</span>'
                                               ' <input type="text" inputmode="email" name="adresse" '
                              f'maxlength="254" autocomplete="off" required value="{value}"></label>', button,
                              style=style)

        appoint = address_form("/admin/nommer", f'{icon("plus")}Ajouter cet administrateur', "action")
        block = address_form("/admin/bloquer", f'{icon("cadenas")}Bloquer cette adresse', "danger")
        return self._screen(account, "Utilisateurs", (
            f'<section>{search}{table}<div class="suite"><p class="muted" role="status">'
            f'{len(listed)} sur {len(users)} dans la liste</p>'
            '<p class="muted">« Sans mot de passe » : la personne est invitée ou inscrite, mais n’a pas encore choisi '
            'de mot de passe.</p></div></section><div class="deux moitie"><section id="ajouter">'
            f'<h2>Ajouter un administrateur</h2><p class="muted">Les administrateurs ont tous les mêmes droits, '
            f'y compris celui d’en ajouter ou d’en retirer. Un courriel prévient la personne.</p>'
            f'{appoint}</section>'
            '<section id="bloquer"><h2>Bloquer une adresse</h2><p class="muted">Elle peut ne pas avoir de compte. '
            f'{BLOCKING}</p>{block}</section></div>'),
            code, "/admin/utilisateurs",
            lead=(f'{plural(sum(u.account is not None for u in users), "compte")} · '
                  f'{plural(sum(u.administrator for u in users), "administrateur")} · '
                  f'{plural(sum(u.blocked for u in users), "bloqué")}'),
            actions=action_link("#ajouter", "Ajouter un administrateur", "plus", "bouton")
            + action_link("#bloquer", "Bloquer une adresse", "cadenas", "bouton"))

    def _person_actions(self, account: str, user: User) -> str:
        """Dans la liste : débloquer et changer de rôle d'un clic. Bloquer passe par la fiche, qui en dit les
        conséquences (NBL-D495)."""
        def act(action, text, **values):
            return self._form(account, action, hidden_fields(retour="liste", **values), text, style="lien")

        found = ""
        if user.account != account:
            found = act("/admin/debloquer", "Débloquer", adresse=user.address) if user.blocked else ""
            if user.administrator:
                found += act("/admin/destituer", "Repasser joueur", compte=user.account)
            elif not user.blocked:
                found += act("/admin/nommer", "Rendre administrateur", adresse=user.address)
        if user.account is not None:
            found += (f'<a class="outil" href="{self._home}/admin/utilisateur?compte={user.account}" '
                      f'aria-label="Ouvrir la fiche de {escape(user.address, quote=True)}">{icon("suite")}</a>')
        return f'<div class="actions-compte">{found}</div>'

    def _user_page(self, account: str, who: str, code: Optional[str]) -> str:
        """Une personne : son rôle, son état, ses parties, et ce qu'un administrateur peut y changer."""
        user, games = self._lobby.user(who)
        rows = "".join(
            f'<tr><th scope="row"><a href="{self._home}/admin/partie?id={game.id}">{escape(game.label)}</a>'
            f'{" · CRUEL" if game.cruel else ""}</th><td>'
            f'{escape(name)}</td><td>{STATES[game.state]}{", archivée" if game.shelved == ARCHIVED else ""}</td></tr>'
            for game, name in games)
        listing = (f'<section><div class="suite"><h2>Parties associées</h2><small class="muted">'
                   f'{plural(len(games), "partie")}</small></div>' + (
            '<div class="tableau"><table><thead><tr><th>Partie</th><th>Pseudonyme</th><th>État</th></tr></thead>'
            f"<tbody>{rows}</tbody></table></div>" if games else "<p>Aucune partie.</p>")
            + f'<p class="muted prive">{icon("info")}Les pseudonymes sont propres à chaque partie. La classe et les '
              f'ordres restent confidentiels.</p></section>')
        address = hidden_fields(adresse=user.address)
        part = lambda title, text, form, ident="": (f'<section{ident}><h2>{title}</h2><p class="muted">{text}</p>'
                                                    f'{form}</section>')
        lower = lambda: self._form(account, "/admin/destituer", hidden_fields(compte=who),
                                   f'{icon("compte")}Retirer le rôle d’administrateur', style="action")
        if who == account:
            side = ('<section><h2>Rôle</h2><p class="muted">C’est votre compte : seul un autre administrateur peut '
                    'changer votre rôle.</p></section>')
        elif user.blocked:
            side = part("Débloquer cette adresse", "Cette personne pourra de nouveau se connecter, s’inscrire et "
                                                   "recevoir les courriels de Nebula.",
                        banner("condition", "Les inscriptions perdues ne reviennent pas",
                               "Elle devra se réinscrire aux parties encore ouvertes.")
                        + self._form(account, "/admin/debloquer", address, f'{icon("coche")}Débloquer cette adresse',
                                     style="principal large"),
                        ' id="blocage"')
            if user.administrator:  # « Ne plus m'écrire » peut bloquer un administrateur sans mot de passe.
                side += part("Rôle", "Cette personne garde le rôle d’administrateur, sans pouvoir se connecter.",
                             lower())
        elif user.administrator:
            side = part("Rôle", "Cette personne a les mêmes droits que vous. Pour la bloquer, retirez-lui d’abord ce "
                                "rôle.", lower())
        else:
            examine = action_link(f"{self._home}/admin/blocage?compte={who}", "Examiner le blocage", "cadenas",
                                  "bouton danger")
            side = (part("Rôle", "Un administrateur règle le site, gère les parties et les utilisateurs, "
                                 "et voit les adresses. Un courriel prévient la personne.",
                         self._form(account, "/admin/nommer", address, f'{icon("bouclier")}Rendre administrateur',
                                    style="action"))
                    + part("Accès au site", "Le blocage suspend l’accès et retire les inscriptions aux parties qui "
                                            "n’ont pas commencé. Vérifiez les conséquences avant de confirmer.",
                           f'<div class="gros-boutons">{examine}</div>', ' id="blocage"'))
        role = chip(_role(user), "", "bouclier" if user.administrator else "compte")
        return self._screen(account, user.address, f'<div class="deux large">{listing}<div class="pile">{side}</div>'
                                                   f'</div>', code, "/admin/utilisateurs",
                            back=self._back("/admin/utilisateurs", "Tous les utilisateurs"),
                            marks=role + _standing(user))

    def _block_page(self, account: str, who: str) -> str:
        """Ce que le blocage change pour cette personne, partie par partie, puis la confirmation."""
        user, games = self._lobby.user(who)
        if who == account or user.blocked or user.administrator:
            raise PlayerAccessDenied()
        waits = "Cette personne garde sa place, sans pouvoir donner d’ordres tant que le blocage dure."
        effect = {State.OPEN: "Son inscription est retirée. Un déblocage ne la rétablira pas.",
                  State.ENDED: "Cette partie est terminée. Son historique reste inchangé."}
        rows = "".join(f"<dt>{escape(game.label)}</dt><dd>"
                       f"{effect.get(game.state, waits)}</dd>"
                       for game, _ in games if game.state is not State.CANCELLED)
        silent = banner("condition", "Aucun courriel de blocage", "La personne n’est pas prévenue de cette décision.")
        return self._screen(account, "Bloquer cette adresse ?", (
            f'<section class="confirmation"><h1>{icon("cadenas")}Bloquer cette adresse ?</h1><div class="suite">'
            f'<p class="adresse"><strong>{escape(user.address)}</strong></p><p class="muted">'
            f'{_role(user)} / {"Actif" if user.password else "Sans mot de passe"}</p></div><dl><dt>Accès au site</dt>'
            f'<dd>Cette adresse ne pourra plus se connecter, s’inscrire ni recevoir de courriel de Nebula.</dd>'
            f'{rows}</dl>{silent}'
            + self._form(account, "/admin/bloquer",
                         f'{hidden_fields(adresse=user.address)}<div class="fin-formulaire">'
                         f'<a class="bouton" href="{self._home}/admin/utilisateur?compte={who}">Annuler</a>',
                         f'{icon("cadenas")}Confirmer le blocage', style="danger", after="</div>") + "</section>"),
                         None, "/admin/utilisateurs",
            back=self._back(f"/admin/utilisateur?compte={who}", "Retour à la fiche"), titled=False)
