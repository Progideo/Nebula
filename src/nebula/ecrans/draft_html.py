"""Le formulaire d'un ordre à préparer, et les remarques du contrôle des ordres."""

from html import escape
from typing import Optional

from nebula.partie.drafts import Draft
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import OwnPosturedFleet
from nebula.partie.known_worlds import BlackHoleIntel
from nebula.partie.order_choices import OrderChoice
from nebula.partie.order_families import FLEET_SCOUTING, OPTIONAL_QUANTITY, REQUIRED_QUANTITY, WORLD_TO_MERCHANT_FLEET
from nebula.partie.order_review.diagnostic import Diagnostic
from nebula.partie.order_review.exposure import WeightOneExposure
from nebula.regles.espionage import CATEGORIES, LABELS
from nebula.regles.orders import (
    BATTERY_FLEET_FIRES, COMBAT_ACTIONS, DIRECTIONAL_DECLARATIONS, FLEET_BUILD_TYPES, POSTURES, ROBOT_TRANSFORMS,
    VESSEL_TRANSFERS, WORLD_FIRE_ACTIONS, Action, Order, WorldNameOrder,
)
from .diagnostic_texts import DIAGNOSTICS
from .meva_form import meva_fields
from .order_help import HELP, QUANTITIES, TARGETS
from .order_labels import ACTIONS
from .page_frame import hidden

# Ordres dont le titre se complète par la flotte ou le monde qui les reçoit.
_NAMED = (OPTIONAL_QUANTITY | COMBAT_ACTIONS | frozenset(POSTURES) | FLEET_SCOUTING | WORLD_FIRE_ACTIONS
          | {Action.GIFT_WORLD, Action.GIFT_FLEET, Action.MOVE, Action.CONVERT_VC_TO_VT, Action.ROBOT_ATTACK,
             Action.DROP_BOMB, Action.BUILD_BOMB})


def draft_fields(view: Knowledge, draft: Draft, operation: str, order: Optional[str] = None) -> str:
    """Les champs cachés de tout formulaire du brouillon : le serveur refuse une page restée sur un état dépassé."""
    fields = [hidden("operation", operation), hidden("rapport", view.turn), hidden("revision", draft.revision),
              hidden("jeton", draft.token)]
    if order is not None:
        fields.append(hidden("ordre", order))
    return "".join(fields)


def order_form(route: str, view: Knowledge, draft: Draft, choice: OrderChoice, edit: Optional[Order]) -> str:
    """Le formulaire d'un ordre nouveau, ou de l'ordre `edit` à modifier."""
    if choice.action is Action.MEVA:
        fields = meva_fields(view, choice, edit)
    else:
        fields = [*_name_field(choice, edit), *_gift_note(view, choice), *_target_field(view, choice, edit),
                  *_quantity_field(choice, edit), *(f"<small>{escape(note)}</small>" for note in notes(view, choice))]
    operation, button = (("ajouter", "Ajouter au brouillon") if edit is None else
                         ("modifier", "Enregistrer la modification"))
    return (
        f'<form method="post" action="{route}" class="order-form"><fieldset>'
        f'<legend>{escape(_title(view, choice))}</legend>'
        f'{draft_fields(view, draft, operation, None if edit is None else edit.id)}'
        f'{hidden("action", choice.action.value)}{hidden("sujet", choice.subject)}'
        f'{"".join(fields)}<button>{button}</button></fieldset></form>'
    )


def _title(view, choice):
    action, title = choice.action, ACTIONS[choice.action]
    if action is Action.MEVA:
        world = next(f.world for f in view.own_fleets if f.id == choice.subject)
        return f"Mettre en valeur {world} · flotte {choice.subject}"
    if action in _NAMED:
        return f"{title} {choice.subject}"
    if action in VESSEL_TRANSFERS and not VESSEL_TRANSFERS[action].source_world:
        return f"{title} · {choice.subject}"
    return title


def _name_field(choice, edit):
    if choice.action is Action.NAME_WORLD:
        name = edit.name if isinstance(edit, WorldNameOrder) else ""
        yield f'<label>Nom du monde <input name="nom" type="text" value="{escape(name)}" required></label>'


def _gift_note(view, choice):
    """Ce qu'il faut savoir avant de choisir le joueur."""
    if choice.action is Action.GIFT_WORLD:
        yield ("<small>Le monde doit encore vous appartenir au moment du don. Les flottes en orbite ne sont pas "
               "comprises dans le cadeau.</small>")
    elif choice.action is Action.GIFT_FLEET and all(f.id != choice.subject for f in view.own_fleets):
        yield ("<small>Elle n’est pas à vous aujourd’hui : le cadeau vaut seulement si vous la prenez ou la piratez ce "
               "tour.</small>")
    elif choice.action is Action.GIFT_FLEET:
        yield ("<small>La flotte doit encore vous appartenir au moment du don. La flotte passe en paix. Elle arrive "
               "même vide ou devant un Pirate. Elle ne peut ni se déplacer ni tirer pendant ce tour.</small>")
    elif choice.action in DIRECTIONAL_DECLARATIONS:
        yield "<small>Cette déclaration ne donne pas le droit d’écrire au destinataire.</small>"


def _target_field(view, choice, edit):
    if not choice.targets:
        return
    holes = set()
    if choice.action is Action.MOVE:
        holes = {w.id for w in view.worlds if isinstance(w, BlackHoleIntel)} & set(choice.targets)
    own = {f.id for f in view.own_fleets}
    received = choice.action in FLEET_BUILD_TYPES or choice.action is Action.ROBOTS_TO_VC

    def option(target):
        name = LABELS[CATEGORIES[target]] if choice.action is Action.SPY else target
        kind = ""
        if target in choice.neutral_targets:
            kind = " · Flotte neutre"
        elif received and target not in own:
            kind = " · Flotte d’un autre joueur"  # Construire pour un autre est permis (NBL-D384).
        elif target in holes:
            kind = " · Trou noir identifié"
        selected = " selected" if edit is not None and edit.target == target else ""
        return f'<option value="{escape(target)}"{selected}>{escape(name)}{kind}</option>'

    options = "".join(map(option, choice.targets))
    yield (f'<label>{TARGETS.get(choice.action, "Destination")} '
           f'<select name="cible" required>{options}</select></label>')
    if holes:
        yield ("<small>Si vous choisissez un trou noir, la sortie est aléatoire. La flotte peut perdre tous ses "
               "vaisseaux.</small>")
    if choice.neutral_targets and choice.action not in BATTERY_FLEET_FIRES:
        yield ("<small>Armer une flotte neutre peut lui permettre de prendre le monde ou d’en empêcher la "
               "capture.</small>")


def _quantity_field(choice, edit):
    action = choice.action
    if action not in REQUIRED_QUANTITY and action not in OPTIONAL_QUANTITY:
        return
    amount = edit.amount if edit is not None and edit.amount is not None else ""
    required = " required" if action in REQUIRED_QUANTITY else ""
    step = 1
    if action in ROBOT_TRANSFORMS:
        step = ROBOT_TRANSFORMS[action][1]
    elif action is Action.ROBOT_ATTACK:
        step = 2  # Deux robots par VC.
    yield (f'<label>{QUANTITIES.get(action, "Quantité")} <input name="quantite" type="number" min="{step}" '
           f'step="{step}" value="{amount}"{required}></label>')


def notes(view: Knowledge, choice: OrderChoice) -> tuple[str, ...]:
    """L'aide sous le formulaire : celle de l'ordre, puis ce qui dépend du monde ou de la flotte."""
    special = _SPECIAL_NOTES.get(choice.action)
    return (*HELP.get(choice.action, ()), *(special(view, choice) if special is not None else ()))


def _where(choice):
    if choice.vacant_world:
        return "Sur un monde neutre sans population"
    return "Sur le monde d’un autre joueur" if choice.conditional_loading else "Sur votre propre monde"


_UNLOADING_RIGHT = ("L’ordre dépend de la déclaration de déchargeur de populations du propriétaire, en vigueur à cette "
                    "phase.")


def _mp_loading(view, choice):
    if choice.conditional_loading:
        yield "Phase 13 · Le chargement dépend de l’autorisation du propriétaire du monde à cette phase."


def _population_unloading(view, choice):
    yield (f"Phase 5 · {_where(choice)}, avant tout déplacement. Le déchargement s’arrête à 10 au-delà de la "
           "limite de population, émigrés du tour compris. Laissez vide pour tout décharger.")
    if choice.vacant_world:
        yield ("Le monde est pris s’il est encore sans population à cette phase et si vous y amenez le plus de "
               "populations ce tour ; à égalité, il reste neutre.")
        return
    yield ("Sur un monde robotisé, elles combattent les robots : un robot tue 4 populations, et chaque groupe de 4 "
           "populations, même incomplet, détruit un robot.")
    if choice.conditional_loading:
        yield _UNLOADING_RIGHT


def _robot_unloading(view, choice):
    yield (f"Phase 5 · {_where(choice)}, avant tout déplacement. Les robots déchargés sont des robots émigrés, traités "
           "comme une attaque de robots : un robot tue 4 populations et chaque groupe de 4 populations, même "
           "incomplet, tue un robot ; contre des robots, le plus nombreux l’emporte. S’il reste des robots, le monde "
           "est à vous avec ses protections. Laissez vide pour tout décharger.")
    if choice.conditional_loading:
        yield _UNLOADING_RIGHT


def _population_loading(view, choice):
    where = "Depuis le monde d’un autre joueur" if choice.conditional_loading else "Depuis votre propre monde"
    yield (f"Phase 13 · {where}, dans la place restante : les ordres de chargement se servent dans l’ordre de "
           "saisie. Chaque VC porte 1, chaque VT autant que votre niveau CAR. Un monde vidé devient neutre. Laissez "
           "vide pour charger le plus possible.")
    if choice.conditional_loading:
        yield ("L’ordre dépend de la déclaration de chargeur de populations du propriétaire, en vigueur à cette phase. "
               "Plusieurs flottes se servent l’une après l’autre, dans l’ordre de saisie.")


def _posture(view, choice):
    known = next((f for f in view.own_fleets if f.id == choice.subject), None)
    if isinstance(known, OwnPosturedFleet):
        yield f"Dernière posture publiée · {'en paix' if known.peaceful else 'en guerre'}."
    else:
        yield "Posture non publiée dans ce rapport."
    yield "Phase 1 · Cet ordre ne garantit aucune capture."


def _merchant_world(view, choice):
    if not any(w.id == choice.subject and w.seen_turn == view.turn and w.details is not None
               and w.details.owner == view.player for w in view.worlds):
        yield "Pour un monde neutre, préparez aussi l’émigration qui pourrait vous en donner la possession."


_SPECIAL_NOTES = {
    Action.LOAD_MP: _mp_loading, Action.UNLOAD_MP: _mp_loading,
    Action.LOAD_POPULATION: _population_loading, Action.UNLOAD_POPULATION: _population_unloading,
    Action.UNLOAD_ROBOTS: _robot_unloading,
    **dict.fromkeys(POSTURES, _posture), **dict.fromkeys(WORLD_TO_MERCHANT_FLEET, _merchant_world),
}


def diagnostic_item(diagnostic: Diagnostic) -> str:
    tone, title = ("blocking", "Bloquant") if diagnostic.severity == "erreur" else ("condition", "Condition")
    explanation = DIAGNOSTICS.get(diagnostic.code, "Ordre indisponible d’après ce rapport.")
    return f'<li class="{tone}"><strong>{title}</strong> · {escape(explanation)}</li>'


def weight_one_notice(item: WeightOneExposure) -> str:
    """Un monde dont le budget de production pourrait baisser au début du tour (NBL-D263)."""
    return (f"Monde {item.world} : au pire {item.lowest} UP à la phase 1 pour {item.required} UP demandées "
            f"(budget publié : {item.published} UP).")
