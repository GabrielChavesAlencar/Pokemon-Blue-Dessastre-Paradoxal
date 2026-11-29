"""Original Cianwood pharmacy; pending route overlay and native quest item."""
from __future__ import annotations

import re
import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_national_park import Endpoint, _attrs, _floor
from johto_opening import add_event
from johto_route42_surf import _graph, _surface
from server.ruby_marshal import RubyData, RubyObject, text

CIANWOOD = "JOHTO_CIANWOOD_CITY"
NATIVE = (86, 607)  # pinned source v1 symbol and legacy Johto destination
SYMBOL = "JOHTO_CIANWOOD_PHARMACY_AUTHORED"
PREFIX = "JH_J12_CIANWOOD_PHARMACY_"
ITEM = "SECRETPOTION"
LABEL = "Farmácia de Cianwood"
META = "PBS/map_metadata_johto_cianwood_pharmacy.txt"
ITEM_PBS = "PBS/items_johto_cianwood_pharmacy.txt"
ITEM_FAMILY = re.compile(r"PBS/items(?:_[^/]+)?\.txt", re.I)
SECTION = re.compile(r"^\s*\[\s*([^\]]+?)\s*\]\s*$")
INERT = frozenset(("", "0", "none"))
LAYOUT = (
    "#################",
    "#.....#####.....#",
    "#.......P.......#",
    "#...............#",
    "#...........B...#",
    "#..##...........#",
    "#...............#",
    "#.......I.......#",
    "#.......X.......#",
    "#################",
)


def _point(mark):
    points = [(x, y) for y, row in enumerate(LAYOUT) for x, ch in enumerate(row) if ch == mark]
    if len(points) != 1:
        raise ValueError("Marco autoral da farmácia ausente ou repetido: " + mark)
    return points[0]


def _item_patch(pbs, room_id):
    """Preserve an exact compatible native registration; never redefine it."""
    if len({path.casefold() for path in pbs}) != len(pbs):
        raise ValueError("PBS efetivo contém nome repetido")
    definitions = []
    for path, blob in pbs.items():
        if path.casefold() in (ITEM_PBS.casefold(), META.casefold()):
            raise ValueError("A farmácia já dispõe de PBS próprio; não o sobrescreva")
        if META_PATTERN.fullmatch(path):
            for row in blob.decode("utf-8-sig").splitlines():
                match = META_HEADER.fullmatch(row)
                if match and int(match[1]) == room_id:
                    raise ValueError("O ID do interior já está presente no map_metadata")
        if not ITEM_FAMILY.fullmatch(path):
            continue
        selected = None
        for row in blob.decode("utf-8-sig").splitlines():
            line = row.partition("#")[0].strip()
            if not line:
                continue
            match = SECTION.fullmatch(line)
            if match:
                selected = {} if match[1].casefold() == ITEM.casefold() else None
                if selected is not None:
                    if match[1] != ITEM:
                        raise ValueError("Identidade de SecretPotion precisa ser exatamente SECRETPOTION")
                    definitions.append(selected)
                continue
            if selected is None:
                continue
            name, sep, value = line.partition("=")
            key = name.strip().casefold()
            if not sep or key in selected:
                raise ValueError("Registro existente da Poção Secreta é ambíguo")
            selected[key] = value.strip().casefold()
    if len(definitions) > 1:
        raise ValueError("Há mais de um cadastro nativo da Poção Secreta")
    if definitions:
        entry = definitions[0]
        flags = {value.strip() for value in entry.get("flags", "").split(",")}
        if ("keyitem" not in flags or entry.get("price") != "0"
                or entry.get("pocket") != "keyitems"
                or entry.get("fielduse", "") not in INERT or entry.get("battleuse", "") not in INERT
                or "move" in entry or "sellprice" in entry and entry["sellprice"] != "0"):
            raise ValueError("A Poção Secreta existente não é um item-chave inerte de missão")
        return {}
    record = ("[SECRETPOTION]\nName = Poção Secreta\nNamePlural = Poções Secretas\n"
              "Pocket = KeyItems\nPrice = 0\nFlags = KeyItem\n"
              "Description = Remédio preparado em Cianwood a pedido de Jasmine para Amphy.\n")
    return {ITEM_PBS: record.encode("utf-8")}


def _access(city, tilesets, endpoint, keep_clear, dry_tags):
    if not isinstance(endpoint, Endpoint) or endpoint.facing not in (2, 4, 6, 8):
        raise ValueError("A farmácia precisa de porta e retorno externos revisados")
    if not keep_clear or not dry_tags or any(type(tag) is not int or tag < 0 for tag in dry_tags):
        raise ValueError("Forneça destinos já revisados da cidade e os TerrainTags secos")
    used = set()
    for evt in _attrs(city)["@events"].values():
        attrs = evt.attrs
        if text(attrs["@name"]).startswith(PREFIX):
            raise ValueError("Cianwood já possui a farmácia autoral")
        used.add((attrs["@x"], attrs["@y"]))
    points = (endpoint.trigger, endpoint.landing, *keep_clear)
    for point in points:
        _floor(city, tilesets, point)
    if len(set(points)) != len(points) or used.intersection(points):
        raise ValueError("A entrada e o retorno não podem interferir em eventos ou destinos anteriores")
    surface = _surface(city, tilesets, frozenset(), dry_tags)
    if any(surface.get(point, ("unknown",))[0] != "dry" for point in points):
        raise ValueError("A farmácia e os pontos preservados precisam estar em piso seco")
    if not set(keep_clear) <= _graph(surface, endpoint.landing, {"dry"}, used | {endpoint.trigger}):
        raise ValueError("O novo evento de porta interromperia um acesso anterior")
    if endpoint.trigger not in _graph(surface, endpoint.landing, {"dry"}, used):
        raise ValueError("A porta da farmácia precisa ser alcançável pelo piso da cidade")


def _room(template, floor, wall):
    width, height = len(LAYOUT[0]), len(LAYOUT)
    if any(len(row) != width for row in LAYOUT):
        raise ValueError("Planta da farmácia inconsistente")
    cells = [wall if c == "#" else floor for row in LAYOUT for c in row]
    cells += [0] * (2 * width * height)
    table = struct.pack("<5I", 3, width, height, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(template)
    room.attrs.update({"@width": width, "@height": height, "@data": RubyData("Table", table),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        sound = room.attrs.get(field)
        if isinstance(sound, RubyObject) and sound.name == "RPG::AudioFile":
            sound.attrs["@name"] = b""
    return room


def build(*, city, city_row: dict, native_tilesets: list, city_endpoint: Endpoint,
          keep_clear: tuple[tuple[int, int], ...], reviewed_dry_tags: frozenset[int],
          effective_pbs: dict[str, bytes], template, room_tileset, floor: int, wall: int,
          reserved_binding: dict[str, int], occupied_ids: frozenset[int],
          approved_character_names: frozenset[str], pharmacist_sprite: str, board_sprite: str) -> dict:
    """Stage the city door, original pharmacy, item registry and owned metadata.

    All exterior positions and the symbolic binding come from approved data.
    This function does not author marine access or install/write anything.
    """
    src, city_id = NATIVE
    if (city_row.get("symbol"), city_row.get("source_id"), city_row.get("destination_id")) != (
            CIANWOOD, src, city_id) or city_id not in occupied_ids:
        raise ValueError("A porta precisa da identidade histórica da cidade de Cianwood")
    if set(reserved_binding) != {SYMBOL}:
        raise ValueError("Forneça a reserva autorizada da farmácia")
    mid = reserved_binding[SYMBOL]
    if type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED or mid in occupied_ids:
        raise ValueError("A farmácia precisa de um ID aprovado, ainda livre e fora da faixa legada")
    for sprite in (pharmacist_sprite, board_sprite):
        if not isinstance(sprite, str) or ART_NAME.fullmatch(sprite) is None or sprite not in approved_character_names:
            raise ValueError("Use sprites nativos e autorizados para atendente e quadro")
    pbs = _item_patch(effective_pbs, mid)
    _access(city, native_tilesets, city_endpoint, keep_clear, reviewed_dry_tags)
    _material(template, room_tileset, floor, wall)
    inside, outside = _room(template, floor, wall), deepcopy(city)
    add_event(inside, PREFIX + "PHARMACIST", _point("P"), event_page(
        script=f"BlueJohtoCianwoodPharmacy.dispense({mid})", sprite=pharmacist_sprite))
    add_event(inside, PREFIX + "BOARD", _point("B"), event_page(
        script=f"BlueJohtoCianwoodPharmacy.guide({mid})", sprite=board_sprite))
    add_event(inside, PREFIX + "EXIT", _point("X"), _warp(
        city_id, city_endpoint.landing, city_endpoint.facing))
    add_event(outside, PREFIX + "ENTER", city_endpoint.trigger, _warp(mid, _point("I"), 8))
    pbs[META] = (f"[{mid:03d}]\nName = {LABEL}\nSnapEdges = true\nBicycle = false\n").encode("utf-8")
    return {"maps": {city_id: outside, mid: inside}, "logical_ids": {CIANWOOD: city_id, SYMBOL: mid},
            "labels": {mid: LABEL}, "room_parent_ids": {mid: city_id}, "files": pbs,
            "runtime": ("JohtoPilot.rb", "JohtoOlivineLighthouse.rb", "JohtoCianwoodPharmacy.rb"),
            "required_item": ITEM, "ready": False}
