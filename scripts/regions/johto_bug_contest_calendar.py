"""Optional read-only contest board on an existing National Park wall.

Official HGSS schedule evidence: pret/pokeheartgold
1bb969ba758933a0bc319bbf4017ea0a2ffda588, R35/R36 National Park gate
scripts check weekdays 2, 4, 6. The project's v21.1 engine clock provides
weekday; this source never starts, mounts or claims the native contest.
"""
from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import command, event_page
from johto_authored_well import ART_NAME
from johto_ecruteak_approach import _named_commands
from johto_national_park import EVENT_PREFIX, PARK, PINNED, ROUTE35, _attrs, _floor
from johto_opening import add_event
from johto_route42_surf import _graph, _surface
from johto_whirl_island_guard import _event, _exact_transfer
from server.ruby_marshal import text


PREFIX = "JH_J20_PARK_CALENDAR_"


@dataclass(frozen=True)
class Review:
    board_xy: tuple[int, int]
    reading_xy: tuple[int, int]
    certified_sprite: str
    dry_tags: frozenset[int]


def _earlier_corridor(park, route, park_id, route_id, tilesets):
    outgoing = EVENT_PREFIX + f"{route_id}_TO_{park_id}"
    _event(route, outgoing)
    ops = _named_commands(route, outgoing, 355)
    if len(ops) != 1 or len(ops[0]) != 1:
        raise ValueError("O corredor anterior ao parque permanece obrigatório")
    args = re.fullmatch(
        rf"BlueJohtoNationalPark\.forward\({route_id},{park_id},([0-9]+),([0-9]+),[2468]\)", text(ops[0][0]))
    if args is None:
        raise ValueError("A chegada física conhecida ao parque não foi comprovada")
    stand = tuple(map(int, args.groups()))
    _floor(park, tilesets, stand)
    backward = EVENT_PREFIX + f"{park_id}_TO_{route_id}"
    ret = _event(park, backward).attrs
    ops = ret["@pages"][0].attrs["@list"]
    p = ops[0].attrs.get("@parameters", ()) if ops else ()
    if len(p) != 6 or p[:2] != [0, route_id]:
        raise ValueError("O quadro não pode substituir a porta anterior de volta")
    back = _exact_transfer(park, backward, tuple(p[1:5]))
    _floor(route, tilesets, tuple(p[2:4]))
    return stand, back


def build(*, stage_rows: list[dict], park, route35, native_tilesets: list,
          approved_native_sign_sprites: frozenset[str], review: Review | None) -> dict:
    """Stage only an informative board; the two prior map transitions survive."""
    sealed = {"status": "SEALED_PENDING_PARK_CALENDAR_LOCATION", "maps": {}, "files": {}, "ready": False}
    if review is None:
        return sealed
    keys = (ROUTE35, PARK)
    known = {key: PINNED[key] for key in keys}
    ids = {key: value[1] for key, value in known.items()}
    rows = [(row.get("symbol"), (row.get("source_id"), row.get("destination_id")))
            for row in stage_rows if row.get("symbol") in known or row.get("destination_id") in ids.values()]
    if len(rows) != len(known) or dict(rows) != known:
        raise ValueError("Somente o Parque Nacional e a Rota 35 físicos e já identificados podem ser usados")
    if (not isinstance(review, Review) or not isinstance(review.certified_sprite, str)
            or ART_NAME.fullmatch(review.certified_sprite) is None
            or review.certified_sprite not in approved_native_sign_sprites
            or not review.dry_tags or review.dry_tags & {5, 6, 7, 8, 9, 12}
            or any(type(n) is not int or n < 0 for n in review.dry_tags)
            or any(not isinstance(p, tuple) or len(p) != 2 or any(type(n) is not int for n in p)
                   for p in (review.board_xy, review.reading_xy))):
        raise ValueError("Use parede, piso e arte já autorizados, sem nova geografia")
    park_id = ids[PARK]
    entrance, back = _earlier_corridor(park, route35, park_id, ids[ROUTE35], native_tilesets)
    attrs = _attrs(park)
    occupied = set()
    for item in attrs["@events"].values():
        ptr = item.attrs
        if text(ptr["@name"]).startswith(PREFIX):
            raise ValueError("Não duplicar o quadro do parque")
        occupied.add((ptr["@x"], ptr["@y"]))
    x, y = review.board_xy
    sx, sy = review.reading_xy
    if (abs(x - sx) + abs(y - sy) != 1 or not 0 < x < attrs["@width"] - 1
            or not 0 < y < attrs["@height"] - 1
            or {review.board_xy, review.reading_xy} & (occupied | {entrance, back})):
        raise ValueError("O quadro não pode ocupar rota, porta, ponto de chegada ou outro evento")
    _floor(park, native_tilesets, review.reading_xy)
    terrain = _surface(park, native_tilesets, frozenset(), review.dry_tags)
    if (terrain.get(review.board_xy) != ("dry", 15) or
            any(terrain.get(p, ("unknown",))[0] != "dry" for p in (entrance, review.reading_xy)) or
            entrance in occupied or review.reading_xy not in _graph(terrain, entrance, {"dry"}, occupied)):
        raise ValueError("Quadro só em parede já sólida e legível da trilha existente")
    copy = deepcopy(park)
    board_page = event_page(script="nil", sprite=review.certified_sprite)
    board = add_event(copy, PREFIX + "PENDING_NAME", review.board_xy, board_page)
    eid = board.attrs["@id"]
    board.attrs["@name"] = (PREFIX + str(eid)).encode("ascii")
    script = f"BlueJohtoBugContestCalendar.read({park_id},{eid},{x},{y},{sx},{sy})"
    board_page.attrs["@list"][0] = command(355, script.encode("ascii"))
    return {"status": "SOURCE_ONLY_PARK_CALENDAR_NOT_INSTALLED", "ready": False, "maps": {park_id: copy},
            "files": {}, "runtime": ("JohtoPilot.rb", "JohtoBugContestCalendar.rb"),
            "reads_calendar_only_no_contest_or_registration": True}
