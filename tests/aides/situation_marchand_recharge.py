"""Situation partagée : un Marchand livre des MP puis en recharge au même monde (R02 § VI.7 p. 35, NBL-D05, NBL-D28).
"""

from dataclasses import replace

from nebula.partie.known_fleets import DetailedFleet
from nebula.regles.orders import COMPLETE_PROFILE
from nebula.regles.published_names import NamesFreeze, PublishedNames
from nebula.regles.state import FrozenOrdersWithNames
from tests.aides.parties import avec, resoudre
from tests.regles.test_ali_intelligence_turn import MEMBERS
from tests.regles.test_merchant_trade_turn import STATE as TRADE_STATE, reports
from tests.regles.test_radar_projection import change
from tests.regles.test_route_turn import no_draw


STATE = replace(TRADE_STATE, profile=COMPLETE_PROFILE, treasures=(), plunder_grants=(), mp_loading_grants=())


def market(stock, *, a=6, c=4, capacity=10, industries=30):
    # Les deux marchands ne livrent que leur cargaison, B recharge du sol.
    cargos = {"A-vente": a, "C-vente": c}
    fleets = tuple(replace(f, vc=capacity) if f.id == "B-orbite" else replace(f, cargo_mp=cargos[f.id])
                   for f in STATE.fleets)
    return change(avec(STATE, fleets=fleets), "B0", mp=stock, industries=industries)


def published(state):
    # Comme `project_report`, chaque rapport publie les flottes d'autrui en orbite d'un monde où le joueur est présent
    # (ici B0 : les marchands y livrent) ; le dépôt de B en tient compte pour le stock de son monde (NBL-D157).
    def foreign(player):
        present = ({f.world for f in state.fleets if f.owner == player}
                   | {w.id for w in state.worlds if w.owner == player})
        return tuple(DetailedFleet(f.id, f.owner, f.world, f.vc, f.vt) for f in state.fleets
                     if f.owner != player and f.world in present)
    return tuple(replace(report, known_names=PublishedNames(state.game, state.turn - 1, report.knowledge.player, ()),
                         foreign_fleets=foreign(report.knowledge.player))
                 for report in reports(state))


def run(state, *orders, source=no_draw):
    binding = NamesFreeze.bind("a" * 64, tuple(report.known_names for report in published(state)),
                               MEMBERS.values(), game=state.game, turn=state.turn)
    batch = FrozenOrdersWithNames(state.game, state.turn, state.revision, orders, binding)
    return resoudre(state, batch, source)


def scores(result):
    return tuple(result.score(player).total for player in "AC")
