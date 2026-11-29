"""After Amphy's durable cure, move Jasmine to an original Olivine Gym room."""
from __future__ import annotations

import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_ecruteak_approach import _named_commands
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_national_park import Endpoint, _attrs
from johto_olivine_approach import OLIVINE, PINNED
from johto_olivine_lighthouse import FOYER, LANTERN, PREFIX as LIGHTHOUSE
from johto_olivine_services import LABELS as SERVICES, PREFIX as SERVICE_EVENT, _city_walk, _existing_town_paths
from johto_opening import add_event
from server.ruby_marshal import RubyData, RubyObject, text

GYM = "JOHTO_OLIVINE_GYM"
PREFIX = "JH_J13_JASMINE_RESIDENCE_"
LABEL = "Ginásio de Olivine"
META = "PBS/map_metadata_johto_olivine_gym.txt"
LAYOUT = (
    "#################",
    "#...#.......#...#",
    "#...#...J...#...#",
    "#...............#",
    "#..###.....###..#",
    "#...............#",
    "#...G...........#",
    "#.##.........##.#",
    "#.......I.......#",
    "#.......X.......#",
    "#################",
)


def _point(mark):
    coords = [(x, y) for y, row in enumerate(LAYOUT) for x, c in enumerate(row) if c == mark]
    if len(coords) != 1:
        raise ValueError("Marco autoral do Ginásio de Olivine duplicado ou ausente: " + mark)
    return coords[0]


def _room(template, floor, wall):
    width, height = len(LAYOUT[0]), len(LAYOUT)
    if any(len(row) != width for row in LAYOUT):
        raise ValueError("Planta do Ginásio de Olivine fora das dimensões")
    cells = [wall if ch == "#" else floor for row in LAYOUT for ch in row]
    cells += [0] * (2 * width * height)
    table = struct.pack("<5I", 3, width, height, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(template)
    room.attrs.update({"@width": width, "@height": height, "@data": RubyData("Table", table),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for prop in ("@bgm", "@bgs"):
        audio = room.attrs.get(prop)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def _map_event(room, name):
    matches = [event for event in _attrs(room)["@events"].values()
               if text(event.attrs.get("@name")) == name]
    if len(matches) != 1:
        raise ValueError("Evento original ausente ou duplicado: " + name)
    return matches[0]


def _inert_page(conditional=False):
    page = event_page(script="nil", touch=True)
    page.attrs["@trigger"] = 0
    if conditional:
        page.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
    return page


def _lantern(cure_overlay, mid):
    if (cure_overlay.get("ready") is not False or cure_overlay.get("preserves_jasmine_location") is not True
            or cure_overlay.get("logical_ids") != {LANTERN: mid} or set(cure_overlay.get("maps", {})) != {mid}):
        raise ValueError("Use o plano real da cura de Amphy, ainda não instalado")
    lantern = deepcopy(cure_overlay["maps"][mid])
    actor = _map_event(lantern, LIGHTHOUSE + "JASMINE")
    event_id = actor.attrs.get("@id")
    patient = _map_event(lantern, LIGHTHOUSE + "AMPHAROS")
    if type(event_id) is not int or event_id <= 0 or type(patient.attrs.get("@id")) is not int:
        raise ValueError("A atriz original e Amphy precisam manter a identidade de evento existente")
    key = f"BlueJohtoAmphyCure.jasmine({mid},{patient.attrs['@id']})"
    if len(actor.attrs.get("@pages", ())) != 1 or _named_commands(lantern, LIGHTHOUSE + "JASMINE", 355) != [[key.encode("ascii")]]:
        raise ValueError("Jasmine do farol precisa usar a cena de cura original")
    if len(patient.attrs.get("@pages", ())) != 2:
        raise ValueError("Mantenha as duas aparências de Amphy e seu evento")
    actor.attrs["@pages"].append(_inert_page(conditional=True))
    return lantern, event_id


def _services(overlay, city_id, lighthouse_id):
    ids, maps = overlay["logical_ids"], overlay["maps"]
    if overlay.get("ready") is not False or ids.get(OLIVINE) != city_id or city_id not in maps:
        raise ValueError("Use a sobreposição existente de serviços de Olivine")
    city = maps[city_id]
    entries = [(LIGHTHOUSE + "ENTER", lighthouse_id)]
    entries += [(SERVICE_EVENT + key.removeprefix("JOHTO_"), ids.get(key)) for key in SERVICES]
    for name, target in entries:
        commands = _named_commands(city, name, 201)
        if type(target) is not int or len(commands) != 1 or commands[0][:2] != [0, target]:
            raise ValueError("Porta anterior da cidade deve ser preservada: " + name)
    return city, set(maps)


def build(*, city_row: dict, lighthouse: dict, cure_overlay: dict, olivine_services: dict,
          gym_binding: dict[str, int], occupied_ids: frozenset[int], city_endpoint: Endpoint,
          native_tilesets: list, north_landing: tuple[int, int], coast_access: tuple[int, int],
          preserve_points: tuple[tuple[int, int], ...], reviewed_dry_tags: frozenset[int],
          effective_pbs: dict[str, bytes], template, gym_tileset, floor: int, wall: int,
          gym_jasmine_sprite: str, guide_sprite: str, approved_character_names: frozenset[str]) -> dict:
    """Return city entrance, gym room, and sole original Lantern actor overlay.

    The future loader mounts this scoped overlay and explicitly registers the
    derived presentation binding. It never creates a new authority besides
    BlueJohtoAmphyCure.healed?, and there is no battle or prize in this slice.
    """
    src, city_id = PINNED[OLIVINE]
    if (city_row.get("symbol"), city_row.get("source_id"), city_row.get("destination_id")) != (
            OLIVINE, src, city_id) or city_id not in occupied_ids:
        raise ValueError("O ginásio exige a identidade física histórica de Olivine")
    if set(gym_binding) != {GYM}:
        raise ValueError("Forneça apenas a reserva oficial do Ginásio de Olivine")
    mid = gym_binding[GYM]
    _, _, old_lighthouse_ids, old_return = _existing_town_paths(lighthouse)
    lantern_id = lighthouse["logical_ids"][LANTERN]
    lantern, resident_event = _lantern(cure_overlay, lantern_id)
    city, old_services = _services(olivine_services, city_id, lighthouse["logical_ids"][FOYER])
    if (type(mid) is not int or not 1 <= mid <= 999 or mid in old_lighthouse_ids | old_services |
            occupied_ids | PROTECTED):
        raise ValueError("O ginásio precisa de uma reserva livre sem reaproveitar IDs legados")
    if len({path.casefold() for path in effective_pbs}) != len(effective_pbs):
        raise ValueError("PBS efetivo com nomes ambíguos")
    for path, blob in effective_pbs.items():
        if path.casefold() == META.casefold():
            raise ValueError("O ginásio já tem arquivo de metadado próprio")
        if META_PATTERN.fullmatch(path):
            for line in blob.decode("utf-8-sig").splitlines():
                header = META_HEADER.fullmatch(line)
                if header and int(header[1]) == mid:
                    raise ValueError("A reserva do ginásio está ocupada no metadado efetivo")
    for sprite in (gym_jasmine_sprite, guide_sprite):
        if not isinstance(sprite, str) or ART_NAME.fullmatch(sprite) is None or sprite not in approved_character_names:
            raise ValueError("O ginásio precisa de sprites nativos autorizados")
    _city_walk(city, native_tilesets, {GYM: city_endpoint}, north_landing, coast_access,
               old_return, preserve_points, reviewed_dry_tags)
    _material(template, gym_tileset, floor, wall)
    x, y = _point("I")
    city, gym = deepcopy(city), _room(template, floor, wall)
    add_event(city, PREFIX + "ENTER", city_endpoint.trigger, event_page(
        script=f"BlueJohtoJasmineResidence.enter({city_id},{mid},{x},{y})", touch=True))
    add_event(gym, PREFIX + "EXIT", _point("X"), _warp(city_id, city_endpoint.landing, city_endpoint.facing))
    add_event(gym, PREFIX + "GUIDE", _point("G"), event_page(
        script=f"BlueJohtoJasmineResidence.guide({mid})", sprite=guide_sprite))
    leader = add_event(gym, PREFIX + "LEADER", _point("J"), _inert_page())
    welcome = event_page(script=f"BlueJohtoJasmineResidence.welcome({mid})", sprite=gym_jasmine_sprite)
    welcome.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
    leader.attrs["@pages"].append(welcome)
    return {"maps": {city_id: city, lantern_id: lantern, mid: gym}, "logical_ids": {OLIVINE: city_id, LANTERN: lantern_id, GYM: mid},
            "labels": {mid: LABEL}, "room_parent_ids": {mid: city_id},
            "files": {META: (f"[{mid:03d}]\nName = {LABEL}\nSnapEdges = true\nBicycle = false\n").encode("utf-8")},
            "runtime": ("JohtoAmphyCure.rb", "JohtoJasmineResidence.rb"),
            "registration": {"method": "BlueJohtoJasmineResidence.register",
                             "lantern_map": lantern_id, "lantern_jasmine": resident_event,
                             "gym_map": mid, "gym_jasmine": leader.attrs["@id"], "gym_landing": (x, y)},
            "no_battle_or_prize": True, "ready": False}
