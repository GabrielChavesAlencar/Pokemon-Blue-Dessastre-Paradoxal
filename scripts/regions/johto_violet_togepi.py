"""Shared post-Falkner egg gift, without a default Crystal/HGSS venue."""
from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import command, event_page
from johto_authored_well import ART_NAME
from johto_national_park import _attrs, _floor
from johto_opening import add_event
from johto_route42_surf import _graph, _surface
from johto_whirl_island_guard import _exact_transfer
from server.ruby_marshal import text

TOWN = 602
CENTER = "VIOLET_CENTER"
MART = "VIOLET_MART"
# Established source-authored transfers, not inferred ROM coordinates.
VENUES = {
    CENTER: (681, "JH_VIOLET_TOWN_TO_CENTER", "JH_CENTER_TO_VIOLET",
             (32, 30), (9, 12), (9, 13), (32, 31)),
    MART: (695, "JH_HOUSE_695_ENTER", "JH_HOUSE_695_EXIT",
           (47, 38), (9, 12), (9, 13), (47, 39)),
}
ACTOR = "JH_VIOLET_ELM_AIDE_TOGEPI"
CONFLICT = re.compile(r"TOGEPI|ELM[_ ]?AIDE|BlueJohtoVioletTogepi", re.I)


@dataclass(frozen=True)
class Review:
    actor_xy: tuple[int, int]
    stand_xy: tuple[int, int]
    sprite: str
    dry_tags: frozenset[int]
    no_other_aide_gifts: bool


def build(*, approved_venue: str | None, maps: dict, native_tilesets: list,
          available_sprites: frozenset[str], review: Review | None) -> dict:
    sealed = {"status": "SEALED_PENDING_VIOLET_ELM_AIDE_VENUE", "ready": False, "maps": {}, "files": {}}
    if approved_venue is None or review is None:
        return sealed
    if type(approved_venue) is not str or approved_venue not in VENUES:
        raise ValueError("Escolha expressamente o Centro ou a Loja de Violet já existentes")
    if (not isinstance(review, Review) or review.no_other_aide_gifts is not True
            or type(review.sprite) is not str or ART_NAME.fullmatch(review.sprite) is None
            or review.sprite not in available_sprites
            or type(review.dry_tags) is not frozenset or not review.dry_tags
            or any(type(v) is not int or v < 0 for v in review.dry_tags)
            or review.dry_tags & {5, 6, 7, 8, 9, 12}):
        raise ValueError("Exige sprite, chão e ausência de outro ajudante com presente já revisados")
    if not {TOWN, *(venue[0] for venue in VENUES.values())} <= maps.keys():
        return {**sealed, "status": "SEALED_PENDING_BOTH_VIOLET_VENUE_INPUTS"}
    mid, entrance, leave, town_door, spawn, exit_at, town_land = VENUES[approved_venue]
    room = maps[mid]
    if (_exact_transfer(maps[TOWN], entrance, (mid, *spawn, 2)) != town_door
            or _exact_transfer(room, leave, (TOWN, *town_land, 2)) != exit_at):
        raise ValueError("Preserve os limiares e as transferências nativas de volta a Violet")
    occupied = set()
    for candidate in VENUES.values():
        for event in _attrs(maps[candidate[0]])["@events"].values():
            name = text(event.attrs["@name"])
            if CONFLICT.search(name):
                raise ValueError("Já há um ajudante/ovo em Violet")
            for page in event.attrs["@pages"]:
                for op in page.attrs["@list"]:
                    if CONFLICT.search(repr(op.attrs.get("@parameters", ()))):
                        raise ValueError("Já há referência ao presente em Violet")
            if candidate[0] == mid:
                occupied.add((event.attrs["@x"], event.attrs["@y"]))
    actor, stand = review.actor_xy, review.stand_xy
    for pt in (spawn, exit_at, actor, stand):
        _floor(room, native_tilesets, pt)
    if ({spawn, stand, actor} & occupied or len({spawn, exit_at, actor, stand}) != 4
            or sum(abs(a - b) for a, b in zip(actor, stand)) != 1):
        raise ValueError("O ajudante não pode ocupar porta, balcão ou ponto de chegada")
    surface = _surface(room, native_tilesets, frozenset(), review.dry_tags)
    if any(surface.get(pt, ("unknown",))[0] != "dry" for pt in (spawn, exit_at, actor, stand)):
        raise ValueError("A porta e o ajudante precisam ser acessíveis a pé")
    blockers = occupied | {actor}
    if (stand not in _graph(surface, spawn, {"dry"}, blockers)
            or exit_at not in _graph(surface, stand, {"dry"}, blockers - {exit_at})):
        raise ValueError("Preserve acesso físico ao ajudante e retorno livre, mesmo com o ator parado")
    copy = deepcopy(room)
    page = event_page(script="nil", sprite=review.sprite)
    npc = add_event(copy, ACTOR, actor, page)
    eid = npc.attrs["@id"]
    script = f"BlueJohtoVioletTogepi.interact({mid},{eid},{actor[0]},{actor[1]},{stand[0]},{stand[1]})"
    page.attrs["@list"][0] = command(355, script.encode("ascii"))
    return {"status": "SOURCE_ONLY_VIOLET_TOGEPI_NOT_INSTALLED", "ready": False,
            "selected_venue": approved_venue, "maps": {mid: copy}, "files": {},
            "runtime": ("JohtoPilot.rb", "JohtoViolet.rb", "JohtoVioletTogepi.rb")}
