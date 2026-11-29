"""Original Route 39 Moomoo Farm: source-only barn with optional milk quest."""
from __future__ import annotations

import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_national_park import Endpoint, _attrs, _floor
from johto_olivine_approach import PINNED, ROUTE39, _physical_pbs
from johto_opening import add_event
from johto_route42_surf import _graph, _surface
from server.ruby_marshal import RubyData, RubyObject, text

SYMBOL = "JOHTO_ROUTE_39_MOOMOO_BARN_AUTHORED"
PREFIX = "JH_J12_MOOMOO_"
METADATA = "PBS/map_metadata_johto_moomoo_farm.txt"
ITEMS = frozenset(("ORANBERRY", "MOOMOOMILK"))
LAYOUT = (
    "#################",
    "#...............#",
    "#.##..###..##...#",
    "#........M......#",
    "#...W..........C#",
    "#...............#",
    "#.##.........##.#",
    "#......I........#",
    "#......X........#",
    "#################",
)


def _point(mark):
    matches = [(x, y) for y, row in enumerate(LAYOUT) for x, ch in enumerate(row) if ch == mark]
    if len(matches) != 1:
        raise ValueError("Marco único do estábulo ausente ou repetido: " + mark)
    return matches[0]


def _barn(template, floor, wall):
    width, height = len(LAYOUT[0]), len(LAYOUT)
    if any(len(row) != width for row in LAYOUT):
        raise ValueError("Planta autoral do estábulo fora das dimensões")
    cells = [wall if ch == "#" else floor for row in LAYOUT for ch in row]
    cells += [0] * (2 * width * height)
    table = struct.pack("<5I", 3, width, height, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(template)
    room.attrs.update({"@width": width, "@height": height, "@data": RubyData("Table", table),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for key in ("@bgm", "@bgs"):
        audio = room.attrs.get(key)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def _route_access(route, native_tilesets, endpoint, native_route_walk, dry_tags):
    if not isinstance(endpoint, Endpoint) or endpoint.facing not in (2, 4, 6, 8):
        raise ValueError("O estábulo exige entrada e retorno externos revisados")
    if set(native_route_walk) != {"North", "South"}:
        raise ValueError("Preserve as duas bordas físicas da Rota 39")
    if not dry_tags or any(type(tag) is not int or tag < 0 for tag in dry_tags):
        raise ValueError("Forneça as etiquetas nativas revisadas de solo seco da Rota 39")
    attrs = _attrs(route)
    occupied = set()
    for evt in attrs["@events"].values():
        if text(evt.attrs["@name"]).startswith(PREFIX):
            raise ValueError("A fazenda já possui eventos; não os sobrescreva")
        occupied.add((evt.attrs["@x"], evt.attrs["@y"]))
    north, south = native_route_walk["North"], native_route_walk["South"]
    points = (endpoint.trigger, endpoint.landing, north, south)
    for point in points:
        _floor(route, native_tilesets, point)
    if (len(set(points)) != len(points) or occupied.intersection(points)
            or north[1] != 0 or south[1] != attrs["@height"] - 1):
        raise ValueError("Os pontos da fazenda conflitam com as bordas ou eventos existentes")
    terrain = _surface(route, native_tilesets, frozenset(), dry_tags)
    if any(terrain.get(point, ("unknown",))[0] != "dry" for point in points):
        raise ValueError("A fazenda e seu retorno precisam de trajeto confirmado em terra")
    # A traveler between R38 and Olivine must never be forced into the Barn.
    safe_walk = _graph(terrain, endpoint.landing, {"dry"}, occupied | {endpoint.trigger})
    if not {north, south} <= safe_walk:
        raise ValueError("A entrada da fazenda ocupa o único caminho ao redor da Rota 39")
    if endpoint.trigger not in _graph(terrain, endpoint.landing, {"dry"}, occupied):
        raise ValueError("A porta é inalcançável pelo piso da Rota 39")


def build(*, route, route_row: dict, native_tilesets: list, route_endpoint: Endpoint,
          native_route_walk: dict[str, tuple[int, int]], reviewed_dry_tags: frozenset[int],
          effective_pbs: dict[str, bytes], registered_items: frozenset[str],
          template, room_tileset, floor: int, wall: int, reserved_binding: dict[str, int],
          occupied_ids: frozenset[int], approved_character_names: frozenset[str],
          miltank_sprite: str, keeper_sprite: str, vendor_sprite: str) -> dict:
    """Build real event pages only after a free authoritative slot is supplied.

    The integrator must provide the corridor's exact native N/S border walking
    witnesses and approved materials; mount both maps+runtime atomically later.
    No files, inventory or global save data are touched while preparing this plan.
    """
    source, route_id = PINNED[ROUTE39]
    if (route_row.get("symbol"), route_row.get("source_id"), route_row.get("destination_id")) != (
            ROUTE39, source, route_id) or route_id not in occupied_ids:
        raise ValueError("A Fazenda Moomoo deve ligar à identidade nativa da Rota 39")
    if set(reserved_binding) != {SYMBOL}:
        raise ValueError("Forneça apenas a reserva oficial do estábulo Moomoo")
    mid = reserved_binding[SYMBOL]
    if type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED or mid in occupied_ids:
        raise ValueError("O estábulo precisa de uma reserva própria livre fora da faixa legada")
    # Earlier source composer can add one/both native rows under its own
    # canonical filename. Include the pending bytes as effective PBS.
    if _physical_pbs(effective_pbs, allow_owned=True):
        raise ValueError("Prepare primeiro as bordas completas do corredor de Olivine")
    for path, blob in effective_pbs.items():
        if path.casefold() == METADATA.casefold():
            raise ValueError("O arquivo da Fazenda Moomoo já existe")
        if META_PATTERN.fullmatch(path) and any(
                (head := META_HEADER.fullmatch(line)) and int(head[1]) == mid
                for line in blob.decode("utf-8-sig").splitlines()):
            raise ValueError("Já existe metadado no ID reservado do estábulo")
    if not ITEMS <= registered_items:
        raise ValueError("Os itens nativos Oran Berry e Moomoo Milk precisam constar no catálogo")
    for sprite in (miltank_sprite, keeper_sprite, vendor_sprite):
        if not isinstance(sprite, str) or ART_NAME.fullmatch(sprite) is None or sprite not in approved_character_names:
            raise ValueError("Use os três sprites nativos e autorizados do estábulo")
    _route_access(route, native_tilesets, route_endpoint, native_route_walk, reviewed_dry_tags)
    _material(template, room_tileset, floor, wall)
    inside, outside = _barn(template, floor, wall), deepcopy(route)

    for mark, key, method, sprite in (
            ("M", "MILTANK", "feed", miltank_sprite),
            ("W", "KEEPER", "keeper", keeper_sprite),
            ("C", "VENDOR", "vendor", vendor_sprite)):
        add_event(inside, PREFIX + key, _point(mark), event_page(
            script=f"BlueJohtoMoomooFarm.{method}({mid})", sprite=sprite))
    add_event(inside, PREFIX + "EXIT", _point("X"),
              _warp(route_id, route_endpoint.landing, route_endpoint.facing))
    add_event(outside, PREFIX + "ENTER", route_endpoint.trigger, _warp(mid, _point("I"), 8))

    metadata = (f"[{mid:03d}]\nName = Fazenda Moomoo - Estábulo\n"
                "SnapEdges = true\nBicycle = false\n").encode("utf-8")
    return {"maps": {route_id: outside, mid: inside}, "logical_ids": {ROUTE39: route_id, SYMBOL: mid},
            "labels": {mid: "Fazenda Moomoo - Estábulo"},
            "files": {METADATA: metadata}, "runtime": ("JohtoPilot.rb", "JohtoMoomooFarm.rb"),
            "required_items": tuple(sorted(ITEMS)), "ready": False}
