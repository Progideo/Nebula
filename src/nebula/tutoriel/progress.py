"""L’étape courante découle uniquement de ce que le joueur peut lire dans ses écrans."""

from dataclasses import dataclass, replace
from urllib.parse import parse_qs, urlsplit

from nebula.regles.orders import Action, Order
from .scenario import ACCOUNT, Step


@dataclass(frozen=True)
class Progress:
    number: int
    orders: tuple[Order, ...]
    revision: int
    sent: int | None
    current: bool

    @property
    def unsent(self) -> bool:
        return not self.current and (bool(self.orders) or self.sent is not None)


def progress(game) -> Progress:
    context = game.source.player_turn(ACCOUNT)
    if context is None:
        return Progress(game.source.own_archive(ACCOUNT).turn + 1, (), 0, None, False)
    view = context.knowledge
    draft = game.drafts.read(ACCOUNT, view)
    # Même repère que « Mes ordres ». La révision du reçu compte les envois, celle du brouillon les éditions.
    sent = context.receipt.revision if context.receipt else None
    marks = game.annexes.marks(ACCOUNT, view.game, "envoi")
    current = sent is not None and marks.get(str(context.number)) == str(draft.revision)
    return Progress(context.number, draft.orders, draft.revision, sent, current)


def _on_screen(link: str, environ, turn: int) -> bool:
    target = urlsplit(link)
    if target.path != environ["PATH_INFO"] or environ["REQUEST_METHOD"] not in ("GET", "HEAD"):
        return False
    values = parse_qs(environ.get("QUERY_STRING", ""))
    if values.get("tour", values.get("rapport", [str(turn)])) != [str(turn)]:
        return False
    return all(values.get(key) == value for key, value in parse_qs(target.query).items())


def _prepared(orders, wanted) -> bool:
    # « Tout » vaut aussi pour un chargement ou une livraison, même sans quantité saisie.
    if wanted.action in (Action.LOAD_MP, Action.UNLOAD_MP):
        amounts = [o.amount for o in orders if o.action == wanted.action and o.subject == wanted.subject]
        return None in amounts or sum(amounts) >= wanted.amount
    return any(replace(order, id=wanted.id) == wanted for order in orders)


def _reading(step, following, opened, here, prepared):
    """Un affichage ne prouve pas que le joueur a fini de lire. La flèche ouvre la suite."""
    if prepared or (opened and here(following.link)):
        return None, "lu"
    if step.link == following.link:
        # La case Industries s’ouvre localement. La flèche et un clic sur le monde ouvrent la même fiche.
        if here(step.link):
            return None, "lu"
        return replace(step, advance=True), ""
    if opened or here(step.link):
        return replace(step, link=following.link, advance=True), "ouvert"
    return step, ""


def _pending(game, steps, state, view, environ):
    seen = game.annexes.marks(ACCOUNT, view.game, "tutoriel")

    def here(link):
        return _on_screen(link, environ, view.turn)

    # Un ordre retiré redevient à préparer, même après avoir quitté la partie.
    for index, step in enumerate(steps):
        if step.order is not None:
            if not _prepared(state.orders, step.order):
                return step
            continue
        key = f"{state.number}/{index}"
        if seen.get(key) == "lu":
            continue
        following = steps[index + 1] if index + 1 < len(steps) else _send(state)
        order = next((s.order for s in steps[index + 1:] if s.order), None)
        prepared = order is not None and _prepared(state.orders, order)
        current, mark = _reading(step, following, seen.get(key) == "ouvert", here, prepared)
        if mark and seen.get(key) != mark and environ["REQUEST_METHOD"] == "GET":
            game.annexes.mark(ACCOUNT, view.game, "tutoriel", key, mark)
        if current:
            return current
    return _send(state)


def lesson(game, scenario, state: Progress, environ) -> Step:
    report = game.source.report(ACCOUNT)
    view = report.knowledge
    account = game.source.turn_account(ACCOUNT, view.turn)
    if view.turn == scenario.TURNS:
        if environ["PATH_INFO"] == "/revoir":
            return Step("Comparez les deux camps", "Choisissez un tour puis un joueur pour lire ses ordres. "
                        "Vous pouvez ensuite rejoindre les parties ouvertes.", "", "", link="/revoir")
        return Step("Votre classement", scenario.finish(report, account) + " Choisissez Revoir la partie "
                    "pour comprendre le résultat.", "", "", link="/classement")
    steps = scenario.steps(report, account, game.source.player_turn(ACCOUNT))
    step = _pending(game, steps, state, view, environ)
    if state.current and step.order:
        return replace(step, why="Envoi reçu. Vous pouvez jouer avec vos choix ou suivre ce conseil. " + step.why)
    if step.link == "/envoi" and environ["PATH_INFO"] == "/envoi" and not step.advance:
        return replace(step, link="")
    return step


def _send(state: Progress) -> Step:
    if state.current:
        return Step("Envoi reçu", "Vos ordres sont prêts. Choisissez « Jouer le tour », puis lisez le résultat.",
                    "Vous pouvez encore changer d’avis avant la clôture.",
                    "Après toute modification, revenez dans Mes ordres et envoyez de nouveau.", link="/envoi")
    if not state.orders:
        return Step("Choisissez la suite du tour", "Votre brouillon est vide. Revenez sur la carte pour préparer "
                    "vos ordres ou choisissez Jouer le tour pour continuer.",
                    "Ouvrez Reprise pour revenir au tour précédent.",
                    "Si vous avez déjà envoyé des ordres, un nouvel envoi vide remplace le précédent.")
    return Step("Relisez et envoyez vos ordres",
                "Dans Mes ordres, vérifiez les destinations et les quantités. Cliquez sur Envoyer et attendez le reçu.",
                "Seul le dernier envoi reçu sera joué. Vous pouvez aussi simuler le tour.",
                "Choisissez Envoyer sous le dernier envoi reçu. Vérifiez le reçu avant de jouer.", link="/envoi")
