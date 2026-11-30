"""Source-only native Whirlpool field cells for the four reviewed Route 41 mouths."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import event_page
from johto_authored_well import ART_NAME
from johto_national_park import _attrs
from johto_opening import add_event
from johto_route42_surf import Shore, _graph, _shore, _surface
from johto_whirl_island_guard import HM, PROOF, _event
from johto_whirl_island_paths import IDS, PREFIX, ROUTE41, SIDES
from server.ruby_marshal import text

CARDINAL = {2: (0, 1), 4: (-1, 0), 6: (1, 0), 8: (0, -1)}


@dataclass(frozen=True)
class Whirlpool:
    obstacle: tuple[int, int]
    approach: tuple[int, int]
    opened_side: tuple[int, int]
    facing: int


def _point(value):
    return isinstance(value, tuple) and len(value) == 2 and all(type(v) is int for v in value)


def _open_page():
    page = event_page(script="nil", touch=True)
    page.attrs["@trigger"] = 0
    page.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
    return page


def build(*, sealed: dict, native_tilesets: list, cells: dict[str, Whirlpool],
          egress_shores: dict[str, Shore], open_coast_anchor: tuple[int, int],
          preserve_open_water: frozenset[tuple[int, int]],
          dry_tags: frozenset[int], surf_tags: frozenset[int],
          whirl_sprite: str, approved_character_names: frozenset[str],
          hm_item: str, registered_hm_moves: dict[str, str]) -> dict:
    """Provide exactly four physical obstacle events, not a warp or live config.

    All positions must be supplied by authorized Route 41 geography review.
    The outside waters of every old exit must remain connected while all
    four Whirlpool obstacles are still closed, even for an old cave save.
    """
    if (sealed.get("ready") is not False or sealed.get("requires_future_whirlpool_binding") is not True
            or sealed.get("legendary_enabled") is not False or set(sealed["sealed_routes"]) != SIDES):
        raise ValueError("Use o plano anterior das quatro entradas seladas e saídas seguras")
    if set(cells) != SIDES or set(egress_shores) != SIDES:
        raise ValueError("Forneça exatamente os quatro redemoinhos e as quatro margens de saída")
    if (hm_item not in HM or registered_hm_moves.get(hm_item) != "WHIRLPOOL"
            or not isinstance(whirl_sprite, str) or ART_NAME.fullmatch(whirl_sprite) is None
            or whirl_sprite not in approved_character_names):
        raise ValueError("Whirlpool exige a HM e a arte nativas confirmadas, sem misturar o HM06 de Kanto")
    if (not dry_tags or not surf_tags or 0 in surf_tags or dry_tags & surf_tags
            or any(type(tag) is not int or tag < 0 for tag in dry_tags | surf_tags)):
        raise ValueError("Forneça tags disjuntas de piso seco e água em que o Surf funciona")
    mid = IDS[ROUTE41][1]
    if sealed["logical_ids"].get(ROUTE41) != mid or mid not in sealed["maps"]:
        raise ValueError("A origem é exclusivamente a Rota 41 física conhecida")
    map42 = sealed["maps"][mid]
    occupied = set()
    for event in _attrs(map42)["@events"].values():
        current = event.attrs
        if text(current["@name"]).startswith(PROOF):
            raise ValueError("A Rota 41 já contém um Whirlpool autoral")
        occupied.add((current["@x"], current["@y"]))
    detailed = {}
    triplets = set()
    for side, cell in cells.items():
        if (not isinstance(cell, Whirlpool) or cell.facing not in CARDINAL or not
                all(_point(v) for v in (cell.obstacle, cell.approach, cell.opened_side))):
            raise ValueError("O bloqueio e suas duas margens aquáticas precisam de posições revisadas")
        dx, dy = CARDINAL[cell.facing]
        x, y = cell.obstacle
        if (cell.approach != (x - dx, y - dy) or cell.opened_side != (x + dx, y + dy)):
            raise ValueError("O jogador deve poder enfrentar e atravessar o redemoinho no sentido físico")
        picked = {cell.obstacle, cell.approach, cell.opened_side}
        if picked & (triplets | occupied):
            raise ValueError("Um Whirlpool bloqueia evento ou outra boca")
        triplets.update(picked)
        route = sealed["sealed_routes"][side]
        _event(map42, PREFIX + side + "_SEALED", route["sealed_event_id"])
        shore = egress_shores[side]
        if (not isinstance(shore, Shore) or route["native_escape"][0] != mid
                or tuple(route["native_escape"][1:3]) != shore.land):
            raise ValueError("O retorno do guardião precisa apontar à mesma margem antiga")
        detailed[side] = shore
    surface = _surface(map42, native_tilesets, surf_tags, dry_tags)
    if not _point(open_coast_anchor) or not preserve_open_water or not all(_point(v) for v in preserve_open_water):
        raise ValueError("Indique as testemunhas aquáticas revisadas da costa já navegável")
    protected = {open_coast_anchor, *preserve_open_water}
    protected.update(shore.water for shore in detailed.values())
    blockers = {cell.obstacle for cell in cells.values()}
    if protected & (blockers | occupied):
        raise ValueError("Os redemoinhos não podem bloquear a saída ou a travessia costeira nativa")
    if any(surface.get(v, ("unknown",))[0] != "water" for v in protected | triplets):
        raise ValueError("O efeito exige água Surf real, originalmente navegável quando limpo")
    for shore in detailed.values():
        _shore(surface, shore, occupied | blockers)
    water_before = _graph(surface, open_coast_anchor, {"water"}, occupied | blockers)
    if not protected <= water_before or not {cell.approach for cell in cells.values()} <= water_before:
        raise ValueError("As quatro margens de retorno e os acessos aos redemoinhos precisam ficar seguros")
    for cell in cells.values():
        one_open = _graph(surface, cell.approach, {"water"}, occupied | (blockers - {cell.obstacle}))
        if cell.obstacle not in one_open or cell.opened_side not in one_open:
            raise ValueError("Um bloqueio não libera percurso físico depois da ação")

    route = deepcopy(map42)
    registry = {}
    for side, cell in sorted(cells.items()):
        # Native solid obstacle while closed. The authorized movement
        # replaces that exact event's state, not water/bridge tile data.
        effect = add_event(route, PROOF + side, cell.obstacle,
                           event_page(script="nil", sprite=whirl_sprite))
        effect_id = effect.attrs["@id"]
        effect.attrs["@pages"][0].attrs["@list"][0].attrs["@parameters"] = [
            f"BlueJohtoWhirlpoolField.interact({mid},:{side},{effect_id})".encode("ascii")]
        effect.attrs["@pages"].append(_open_page())
        registry[side] = [effect_id, list(cell.obstacle), list(cell.approach),
                           list(cell.opened_side), cell.facing]
    return {"maps": {mid: route}, "logical_ids": {ROUTE41: mid}, "files": {}, "ready": False,
            "native_whirlpool_field_source": "JOHTO_J14_WHIRLPOOL_ROUTE41_V1",
            "runtime": ("JohtoPryce.rb", "JohtoWhirlpoolField.rb"),
            "pending_registration": {"method": "BlueJohtoWhirlpoolField.register",
                                     "hm": hm_item, "obstacles": registry},
            "no_transport_or_legendary": True}
