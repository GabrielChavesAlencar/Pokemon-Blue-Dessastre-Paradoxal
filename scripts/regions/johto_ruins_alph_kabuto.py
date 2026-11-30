"""J19.1 original Ruins of Alph entrance and physical Kabuto mosaic.

Concept only: project's pinned HGSS reference section 7.6; pret/pokeheartgold
1bb969ba758933a0bc319bbf4017ea0a2ffda588 map_headers.h and
scr_seq_0039_D24R0202.s identify the first Kabuto challenge. No cart layout,
media, event coordinates, scores, IDs, source code or encounter table copied.
"""
from __future__ import annotations

import struct
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_national_park import Endpoint
from johto_olivine_services import Material
from johto_opening import add_event
from johto_radio_disguise import _walk
from johto_radio_occupation import _transfer
from johto_route44_ice_mouth import _reject_native_shortcuts
from server.ruby_marshal import RubyData, RubyObject
from stage import table_values

ROUTE = "JOHTO_ROUTE_32"
FOYER = "JOHTO_RUINS_OF_ALPH_ENTRANCE"
KABUTO = "JOHTO_RUINS_OF_ALPH_CHAMBERS"
PREFIX = "JH_J19_ALPH_KABUTO_"
META = "PBS/map_metadata_johto_alph_kabuto.txt"
R32, VIOLET = 629, 602
LAND = ((7, 10, 8), (7, 12, 8))
BACK = ((7, 11), (7, 13))
CHAMBER = (7, 2)
PADS = ((5, 4), (9, 4), (5, 8), (9, 8))
LABELS = ("NW", "NE", "SW", "SE")
INITIAL = ((2, 1), (0, 3), (3, 2), (1, 1))
ROTATIONS = (2, 4, 8, 6)  # approved four-direction sprite sheet artwork
CONSOLE = (11, 10)


def _room(index, mat, dry_tags):
    if not isinstance(mat, Material):
        raise ValueError("Os dois interiores exigem materiais nativos aprovados")
    _material(mat.template, mat.tileset, mat.floor, mat.wall)
    _, tags = table_values(mat.tileset.attrs["@terrain_tags"].data, 1)
    if mat.floor >= len(tags) or tags[mat.floor] not in dry_tags:
        raise ValueError("O mosaico e os recuos só usam solo seco revisado")
    w, h = (15, 13) if index == 0 else (15, 15)
    floor = {(x, y) for x in range(2, 13) for y in range(2, h - 1)}
    floor -= {(4, 5), (10, 5), (4, 9), (10, 9)}
    if index == 1:
        floor -= {(3, 3), (11, 3), (3, 8), (11, 8)}
    values = [mat.floor if (x, y) in floor else mat.wall for y in range(h) for x in range(w)]
    tiles = values + [0] * (w * h * 2)
    grid = struct.pack("<5I", 3, w, h, 3, len(tiles)) + struct.pack(f"<{len(tiles)}H", *tiles)
    room = deepcopy(mat.template)
    room.attrs.update({"@width": w, "@height": h, "@data": RubyData("Table", grid),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = room.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def build(*, route_row: dict, effective_maps: dict[int, object], effective_pbs: dict[str, bytes],
          native_tilesets: list, reviewed_dry_tags: frozenset[int], route_access,
          reviewed_route_walk: tuple, materials: dict[str, Material], reservations: dict[str, int],
          approved_reservations: dict[str, int], piece_sprites: dict[str, str],
          control_sprite: str, approved_art: frozenset[str]) -> dict:
    if (route_row.get("symbol"), route_row.get("source_id"), route_row.get("destination_id")) != (ROUTE, 108, R32):
        raise ValueError("Use a Rota 32 já conhecida de Johto, não copie IDs de cartucho ou Kanto")
    if (set(reservations) != {FOYER, KABUTO} or reservations != approved_reservations or set(materials) != {FOYER, KABUTO}
            or R32 not in effective_maps or VIOLET not in effective_maps):
        raise ValueError("Exige os dois símbolos oficiais aprovados e a vizinhança Johto nativa")
    mid = [reservations[role] for role in (FOYER, KABUTO)]
    if len(set(mid)) != 2 or any(type(n) is not int or not 1 <= n <= 999 or n in PROTECTED or n in effective_maps for n in mid):
        raise ValueError("Não atribua números novos ou sobreponha mapas")
    if (not reviewed_dry_tags or set(reviewed_dry_tags) & {6, 7, 8, 9, 12}
            or any(type(t) is not int or t < 0 for t in reviewed_dry_tags)):
        raise ValueError("As caminhadas e saídas exigem os tiles secos revisados")
    if (set(piece_sprites) != set(LABELS) or len(set(piece_sprites.values())) != 4
            or any(not isinstance(s, str) or not ART_NAME.fullmatch(s) or s not in approved_art
                   for s in (*piece_sprites.values(), control_sprite))):
        raise ValueError("São necessários quatro mosaicos autorais distintos com direções revisadas")
    route = effective_maps[R32]
    violet_return, _ = _transfer(route, "JH_ROUTE32_VIOLET", VIOLET)
    # Full set of author-reviewed public anchors, including the old south
    # path, remains reachable even if the new approach event is triggered.
    if not isinstance(route_access, Endpoint) or route_access.facing not in (2, 4, 6, 8) or not reviewed_route_walk:
        raise ValueError("A porta das ruínas requer ponto, pouso e rotas públicas revisados")
    _walk(route, native_tilesets, reviewed_dry_tags, (route_access.landing, *reviewed_route_walk),
          (route_access.trigger, violet_return))
    _reject_native_shortcuts(effective_pbs, effective_maps, set(mid), {R32})
    for path, data in effective_pbs.items():
        if path.casefold() == META.casefold():
            raise ValueError("Não substitua metadados autorais")
        if META_PATTERN.fullmatch(path):
            for row in data.decode("utf-8-sig").splitlines():
                h = META_HEADER.fullmatch(row)
                if h and int(h[1]) in mid:
                    raise ValueError("Uma das salas já possui metadado efetivo")
    maps = {R32: deepcopy(route)}
    maps.update({target: _room(i, materials[role], reviewed_dry_tags)
                 for i, (target, role) in enumerate(zip(mid, (FOYER, KABUTO)))})
    gates = []
    for i, (current, at) in enumerate(((R32, route_access.trigger), (mid[0], CHAMBER))):
        e = add_event(maps[current], PREFIX + f"GO{i}", at, event_page(
            script=f"BlueJohtoAlphKabuto.enter({i})", touch=True))
        gates.append([current, e.attrs["@id"], list(at), [mid[i], *LAND[i]]])
    add_event(maps[mid[0]], PREFIX + "BACK0", BACK[0], _warp(R32, route_access.landing, route_access.facing))
    add_event(maps[mid[1]], PREFIX + "BACK1", BACK[1], _warp(mid[0], (7, 3), 2))
    chips = []
    ordered = [piece_sprites[key] for key in LABELS]
    for i, at in enumerate(PADS):
        piece, turn = INITIAL[i]
        page = event_page(script=f"BlueJohtoAlphKabuto.tile({i})", sprite=ordered[piece])
        page.attrs.update({"@walk_anime": False, "@step_anime": False, "@direction_fix": True})
        page.attrs["@graphic"].attrs["@direction"] = ROTATIONS[turn]
        evt = add_event(maps[mid[1]], PREFIX + f"PAD{i}", at, page)
        chips.append(evt.attrs["@id"])
    console = add_event(maps[mid[1]], PREFIX + "CONSOLE", CONSOLE, event_page(
        script="BlueJohtoAlphKabuto.console", sprite=control_sprite))
    names = ("Ruínas de Alph - Entrada", "Ruínas de Alph - Câmara de Kabuto")
    info = "".join(f"[{j:03d}]\nName = {name}\nSnapEdges = true\nBicycle = false\n\n"
                   for j, name in zip(mid, names)).encode("utf-8")
    return {"maps": maps, "files": {META: info}, "logical_ids": {ROUTE: R32, FOYER: mid[0], KABUTO: mid[1]},
            "runtime": ("JohtoAlphKabuto.rb",), "room_parent_ids": {mid[0]: R32, mid[1]: mid[0]},
            "pending_registration": {"method": "BlueJohtoAlphKabuto.register", "gates": gates, "pads": chips,
                                     "console": console.attrs["@id"], "sprites": ordered},
            "no_unown_encounters_or_report": True, "ready": False}
