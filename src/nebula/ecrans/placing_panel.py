"""Déplacer sur la carte les mondes dont la position n’est pas publiée, à la main ou par le calcul."""

from html import escape

from nebula.partie.annexes import MAX_CELL
from .board_map import layout
from .page_frame import hidden, plural


def place_panel(desk, scene, world, cell) -> str:
    """Mode « Déplacer les mondes » : ceux dont le rapport ne publie pas les coordonnées."""
    ident = "" if world is None else world.id
    start = (f'<form method="post" class="valider" action="{desk.base}/carte/placer">'
             f'{hidden("jeton", desk.ticket("placer"))}{hidden("monde", ident)}')
    step = ("Glissez un monde vers une case libre, ou cliquez-le pour le choisir et entrer ses coordonnées."
            if world is None else
            f"Monde {ident} choisi : glissez-le, cliquez une case libre, ou entrez ses coordonnées." if cell is None
            else
            f"Voici le monde {ident} à sa nouvelle place.")
    save = ("" if cell is None else f'{start}{hidden("x", cell[0])}{hidden("y", cell[1])}'
            '<button class="principal">Garder cette place</button></form>')
    if world is not None and cell is None:
        plan = layout(scene.view.worlds, scene.notes)
        column, row = plan.named(plan.grid[ident])
        save = (f'{start}<label>Colonne <input type="number" name="x" value="{column}" min="-{MAX_CELL}" '
                f'max="{MAX_CELL}" required></label> <label>Ligne <input type="number" name="y" value="{row}" '
                f'min="-{MAX_CELL}" max="{MAX_CELL}" required></label> '
                '<button class="principal">Placer</button></form>')
    return (f'<h2>Déplacer les mondes</h2><p id="placer" data-jeton="{desk.ticket("placer")}">{escape(step)}</p>{save}'
            '<p class="muted">Chaque case porte sa colonne, puis sa ligne. Seuls les mondes sans coordonnées publiées '
            'se déplacent ; les autres restent en place. Cette disposition n’est vue que de vous et ne change rien au '
            f'jeu.</p><p><a class="bouton" href="{desk.link(placer="oui", proposer="oui")}">Placement automatique</a> '
            '<span class="muted">Propose des liaisons droites ou en diagonale. Le calcul prend quelques secondes.'
            f'</span></p>{start}{hidden("automatique", "oui")}<button class="discret">Effacer toutes mes places'
            f'</button></form><p><a class="bouton principal" href="{desk.link(monde=ident or None)}">Terminer</a></p>')


def proposal_panel(desk, proposal) -> str:
    """Placement automatique : rien n'est enregistré tant que le joueur ne garde pas la proposition."""
    count = len(proposal.faults)
    if not proposal.links:
        result = "Aucun monde sans coordonnées n’a de liaison connue : il n’y a rien à aligner."
    elif not count:
        result = "Toutes les liaisons de ces mondes sont droites ou en diagonale, et aucune ne traverse un monde."
    else:
        result = (f"Meilleure solution trouvée : {count} liaison{'s' if count > 1 else ''} sur {proposal.links} "
                  f"rest{'ent' if count > 1 else 'e'} imparfaite{'s' if count > 1 else ''}, en orange sur la carte."
                  + ("" if proposal.sized else " La taille de la carte n’est pas encore connue : une liaison qui "
                                               "passe par un bord peut rester en biais."))
    flaws = "".join(f"<li>{escape(one)} – {escape(other)} : "
                    f"{'en biais' if why == 'oblique' else f'traverse le monde {escape(why)}'}</li>"
                    for (one, other), why in proposal.faults.items())
    mine = any(note.x is not None for note in desk.world_notes.values())
    places = " ".join(f"{ident}:{x}:{y}" for ident, (x, y) in proposal.places.items())
    moved = (f'{plural(proposal.moved, "monde")} {"changent" if proposal.moved > 1 else "change"} de place.'
             if proposal.moved else
             "Le calcul ne trouve pas mieux que votre carte actuelle : rien ne change.")
    replaced = " La garder remplace aussi les places que vous avez choisies." if mine else ""
    return (f'<h2>Placement automatique</h2><p>{moved} '
            f'{result}</p>{f"<ul>{flaws}</ul>" if flaws else ""}'
            f'<p class="{"condition" if mine else "muted"}">Rien n’est encore enregistré. C’est une proposition, '
            f'pas la vraie position des mondes.{replaced}</p>'
            f'<form method="post" class="valider" action="{desk.base}/carte/placer">'
            f'{hidden("jeton", desk.ticket("placer"))}{hidden("places", places)}<button class="principal">'
            f'Garder cette proposition</button></form><p><a class="bouton" href="{desk.link(placer="oui")}">Annuler'
            f'</a></p>')
