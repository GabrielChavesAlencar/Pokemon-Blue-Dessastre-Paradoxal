"""Optional local rematch on a reviewed copy of the existing Route 29 event.

Uses tracked stage10 event JH_ROUTE29_MIKE and its existing route tiers.
There is no authored team, Phone feature, warp or new event/map id.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import command
from johto_national_park import _attrs, _floor
from johto_route42_surf import _surface
from johto_whirl_island_guard import _event
from server.ruby_marshal import text


SOURCE = 104
ROLE = "JOHTO_ROUTE_29"
MID = 625  # Existing staged identity checked by build_johto_routes_stage10.
KEY = "JH_ROUTE29_MIKE"
ORIGINAL = b"BlueJohtoRouteTrainers.battle(:JH_ROUTE29_MIKE)"
ART = "NPC_HGSS_Youngster"


@dataclass(frozen=True)
class Review:
    event_id: int
    actor_xy: tuple[int, int]
    interaction_xy: tuple[int, int]
    reviewed_dry_tags: frozenset[int]


def build(*, stage_rows: list[dict], route29, native_tilesets: list, review: Review | None) -> dict:
    sealed = {"status": "SEALED_PENDING_MIKE_REMATCH_POSITION", "maps": {}, "files": {}, "ready": False}
    if review is None:
        return sealed
    rows = [r for r in stage_rows if r.get("symbol") == ROLE or r.get("source_id") == SOURCE
            or r.get("destination_id") == MID]
    if len(rows) != 1 or tuple(rows[0].get(k) for k in ("symbol", "source_id", "destination_id")) != (ROLE, SOURCE, MID):
        raise ValueError("Não reserve outro MapID nem use outra Rota 29")
    if (not isinstance(review, Review) or type(review.event_id) is not int or review.event_id <= 0
            or not review.reviewed_dry_tags or review.reviewed_dry_tags & {5, 6, 7, 8, 9, 12}
            or any(type(n) is not int or n < 0 for n in review.reviewed_dry_tags)):
        raise ValueError("A revanche requer o evento e piso da prévia já revisados")
    _floor(route29, native_tilesets, review.actor_xy)
    _floor(route29, native_tilesets, review.interaction_xy)
    x, y = review.actor_xy
    sx, sy = review.interaction_xy
    actor = _event(route29, KEY, review.event_id).attrs
    others = _attrs(route29)["@events"]
    if (abs(x - sx) + abs(y - sy) != 1 or (actor["@x"], actor["@y"]) != (x, y)
            or len(actor["@pages"]) != 1 or any(
                (e.attrs["@x"], e.attrs["@y"]) in (review.actor_xy, review.interaction_xy)
                for eid, e in others.items() if eid != review.event_id)):
        raise ValueError("Preserve ator, páginas e caminho existentes de Mikey")
    page = actor["@pages"][0].attrs
    cond = page["@condition"].attrs
    cmds = page["@list"]
    if (page.get("@trigger") != 0 or text(page["@graphic"].attrs["@character_name"]) != ART
            or any(cond.get(k) for k in ("@switch1_valid", "@switch2_valid", "@variable_valid", "@self_switch_valid"))
            or [cmd.attrs.get("@code") for cmd in cmds] != [355, 0]
            or cmds[0].attrs.get("@parameters") != [ORIGINAL]):
        raise ValueError("Não sobreponha uma página já alterada ou sem prova da batalha original")
    terrain = _surface(route29, native_tilesets, frozenset(), review.reviewed_dry_tags)
    if terrain.get(review.interaction_xy, ("unknown",))[0] != "dry":
        raise ValueError("O ponto opcional da revanche exige solo seco")
    result = deepcopy(route29)
    target = _event(result, KEY, review.event_id).attrs["@pages"][0].attrs["@list"]
    payload = f"BlueJohtoMikeyRematch.action({MID},{review.event_id},{x},{y},{sx},{sy})".encode("ascii")
    target[0] = command(355, payload)
    return {"status": "SOURCE_ONLY_MIKE_REMATCH_NOT_INSTALLED", "ready": False,
            "maps": {MID: result}, "files": {},
            "runtime": ("JohtoPilot.rb", "JohtoRouteTrainers.rb", "JohtoEliteSeries.rb", "JohtoMikeyRematch.rb"),
            "same_actor_pbs_and_existing_difficulty_rules": True, "no_new_events_or_ids": True}
