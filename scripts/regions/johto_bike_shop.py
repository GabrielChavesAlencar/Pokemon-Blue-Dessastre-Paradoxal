"""Goldenrod Bicycle Shop: source-only room and narrow owned PBS patch."""
from __future__ import annotations

import re
import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, TownLanding, _material, _warp
from johto_opening import add_event
from johto_whitney_gym import CITY_KEY, CITY_LEGACY_ID, CITY_SOURCE
from server.ruby_marshal import RubyData, RubyObject

SYMBOL = "JOHTO_GOLDENROD_BIKE_SHOP_AUTHORED"
MAP_HEADER = re.compile(r"^\s*\[\s*([0-9]+)\s*\]\s*(?:#.*)?$")
VALUE = re.compile(r"^\s*([A-Za-z]+)\s*=\s*([^#]+?)(?:\s+#.*)?$")
LAYOUT = (
    "#################",
    "#...............#",
    "#.B...........B.#",
    "#...............#",
    "#....##C##......#",
    "#...............#",
    "#...S...........#",
    "#...............#",
    "#.......I.......#",
    "#.......X.......#",
    "#################",
)


def _point(mark: str) -> tuple[int, int]:
    return next((x, y) for y, row in enumerate(LAYOUT) for x, cell in enumerate(row) if cell == mark)


def metadata_for_store(city_metadata: bytes, store_id: int) -> bytes:
    """Keep pre-existing sections verbatim; only Goldenrod's own block changes.

    The caller supplies Johto-owned map_metadata PBS, not arbitrary base
    metadata. Explicit native restrictions are not overwritten. The caller
    must check native metadata files for duplicates at the merge boundary.
    """
    if type(store_id) is not int or not 1 <= store_id <= 999 or store_id in PROTECTED:
        raise ValueError("A Loja de Bicicletas precisa de um ID autorizado fora dos IDs legados")
    encoding = "utf-8-sig" if city_metadata.startswith(b"\xef\xbb\xbf") else "utf-8"
    source = city_metadata.decode(encoding)
    lines = source.splitlines(keepends=True)
    headers = [(i, int(m[1])) for i, s in enumerate(lines)
               if (m := MAP_HEADER.fullmatch(s.rstrip("\r\n")))]
    gold = [i for i, mid in headers if mid == CITY_LEGACY_ID]
    if len(gold) != 1 or any(mid == store_id for _, mid in headers):
        raise ValueError("Stub PBS não contém uma seção única de Goldenrod ou o ID da loja já aparece")
    start = gold[0]
    stop = next((i for i, _ in headers if i > start), len(lines))
    fields: dict[str, str] = {}
    for line in lines[start + 1:stop]:
        m = VALUE.fullmatch(line.rstrip("\r\n"))
        if not m:
            continue
        key = m[1].casefold()
        if key in ("name", "bicycle", "bicyclealways", "outdoor") and key in fields:
            raise ValueError("Metadado Goldenrod ambíguo: " + key)
        fields[key] = m[2].strip()
    if "goldenrod" not in fields.get("name", "").casefold():
        raise ValueError("A seção da cidade não corresponde a Goldenrod")
    explicit_bike = fields.get("bicycle", "").casefold()
    if explicit_bike and explicit_bike not in ("true", "yes", "1"):
        raise ValueError("A política atual da cidade não permite bicicletas; nada foi sobrescrito")
    eol = "\r\n" if any(s.endswith("\r\n") for s in lines) else "\n"
    if not explicit_bike and not fields.get("outdoor", "").casefold() in ("true", "yes", "1"):
        # Place directly after the pinned city header, never after another
        # section. Normalize only a missing line break on that header.
        if not lines[start].endswith(("\r", "\n")):
            lines[start] += eol
        lines.insert(start + 1, "Bicycle = true" + eol)
    combined = "".join(lines)
    if combined and not combined.endswith(("\r", "\n")):
        combined += eol
    own = [f"[{store_id:03d}]", "Name = Loja de Bicicletas de Goldenrod",
           "SnapEdges = true", "Bicycle = false"]
    return (combined + eol + eol.join(own) + eol).encode(encoding)


def build(*, template, tileset, floor: int, wall: int,
          city_row: dict, city, reserved_binding: dict[str, int],
          occupied_ids: frozenset[int], city_return: TownLanding,
          clerk_sprite: str, bicycle_sprite: str, installed_character_names: frozenset[str],
          owned_johto_metadata: bytes) -> dict:
    if set(reserved_binding) != {SYMBOL}:
        raise ValueError("Forneça a reserva oficial da Loja de Bicicletas")
    mid = reserved_binding[SYMBOL]
    if type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED or mid in occupied_ids:
        raise ValueError("A loja precisa de ID próprio, aprovado e ainda desocupado")
    if (city_row.get("symbol"), city_row.get("source_id"), city_row.get("destination_id")) != (
            CITY_KEY, CITY_SOURCE, CITY_LEGACY_ID):
        raise ValueError("A entrada da loja requer a identidade histórica de Goldenrod")
    if not isinstance(city, RubyObject) or city.name != "RPG::Map":
        raise ValueError("Forneça o mapa nativo de Goldenrod")
    if (not isinstance(city_return, TownLanding) or city_return.map_id != CITY_LEGACY_ID
            or city_return.map_id not in occupied_ids or type(city_return.x) is not int
            or type(city_return.y) is not int or not 0 <= city_return.x < city.attrs["@width"]
            or not 0 <= city_return.y < city.attrs["@height"] or city_return.direction not in (2, 4, 6, 8)):
        raise ValueError("O ponto de retorno externo precisa ser revisado pelo integrador")
    for sprite in (clerk_sprite, bicycle_sprite):
        if not isinstance(sprite, str) or ART_NAME.fullmatch(sprite) is None or sprite not in installed_character_names:
            raise ValueError("A loja requer sprites nativos já disponíveis")
    _material(template, tileset, floor, wall)
    metadata = metadata_for_store(owned_johto_metadata, mid)

    width, height = len(LAYOUT[0]), len(LAYOUT)
    if any(len(row) != width for row in LAYOUT):
        raise ValueError("Planta da Loja de Bicicletas inconsistente")
    cells = [wall if c == "#" else floor for row in LAYOUT for c in row]
    cells += [0] * (width * height * 2)
    table = struct.pack("<5I", 3, width, height, 3, len(cells))
    table += struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(template)
    room.attrs.update({"@width": width, "@height": height, "@data": RubyData("Table", table),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = room.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""

    add_event(room, "JH_GOLDENROD_BIKE_CLERK", _point("C"), event_page(
        script=f"BlueJohtoBikeShop.borrow({mid})", sprite=clerk_sprite))
    add_event(room, "JH_GOLDENROD_BIKE_RULES", _point("S"), event_page(
        script=f"BlueJohtoBikeShop.guide({mid})"))
    displays = [(x, y) for y, row in enumerate(LAYOUT) for x, c in enumerate(row) if c == "B"]
    for i, position in enumerate(displays):
        add_event(room, f"JH_GOLDENROD_BIKE_DISPLAY_{i}", position, event_page(
            script=f"BlueJohtoBikeShop.guide({mid})", sprite=bicycle_sprite))
    add_event(room, "JH_GOLDENROD_BIKE_EXIT", _point("X"), _warp(
        city_return.map_id, (city_return.x, city_return.y), city_return.direction))
    return {
        "maps": {mid: room},
        "logical_ids": {SYMBOL: mid},
        "labels": {mid: "Loja de Bicicletas de Goldenrod"},
        "city_entrance_event_name": "JH_GOLDENROD_BIKE_ENTER",
        "city_entrance_page": _warp(mid, _point("I"), 8),
        "updated_owned_metadata": metadata,
        "required_items": ("BICYCLE",),
        "runtime": ("JohtoGoldenrod.rb", "JohtoBikeShop.rb"),
    }
