"""Author one original Ilex corridor; no setter for reservations or live maps."""
from __future__ import annotations

import struct
from copy import deepcopy

from build_johto_events import command, event_page
from johto_authored_well import ART_NAME, PROTECTED, TownLanding, _material, _warp
from johto_opening import add_event
from server.ruby_marshal import RubyData, RubyObject

SYMBOL = "JOHTO_ILEX_AUTHORED_CORRIDOR"
RUNTIME = ("JohtoGoldenrod.rb", "JohtoIlexAuthored.rb")
# These coordinates are in this original layout, not in an imported map.
HEADBUTT_TUTOR = (2, 13)
HEADBUTT_APPROACH = (2, 14)
KIMONO_POINT = (11, 4)
KIMONO_APPROACH = (11, 5)
LAYOUT = (
    "#################",
    "########N########",
    "########U########",
    "########T########",
    "####.........####",
    "##.............##",
    "#.......#.......#",
    "#...B...#...D...#",
    "#.......#.......#",
    "#.....t...v.....#",
    "#...............#",
    "#....######.....#",
    "#.......W.......#",
    "#...............#",
    "#.......I.......#",
    "#.......X.......#",
    "#################",
)


def _point(mark: str) -> tuple[int, int]:
    markers = [(x, y) for y, row in enumerate(LAYOUT)
               for x, symbol in enumerate(row) if symbol == mark]
    if len(markers) != 1:
        raise ValueError(f"Marcador Ilex ausente ou duplicado: {mark}")
    return markers[0]


def _hidden_page():
    page = event_page(script="nil", touch=True)
    page.attrs["@trigger"] = 0
    condition = page.attrs["@condition"].attrs
    condition["@self_switch_valid"] = True
    condition["@self_switch_ch"] = b"A"
    return page


def _sprite(name, installed):
    if not isinstance(name, str) or ART_NAME.fullmatch(name) is None or name not in installed:
        raise ValueError("Ilex precisa de três sprites de personagem já disponíveis")


def _exterior(point, occupied, forest_id):
    if (not isinstance(point, TownLanding) or type(point.map_id) is not int
            or point.map_id not in occupied or point.map_id == forest_id
            or any(type(val) is not int or not 0 <= val <= 999 for val in (point.x, point.y))
            or point.direction not in (2, 4, 6, 8)):
        raise ValueError("Cada extremo de Ilex precisa de um retorno já revisado pelo integrador")


def build(*, template, tileset, floor: int, wall: int, twig_tile: int,
          reserved_binding: dict[str, int], occupied_ids: frozenset[int],
          azalea_return: TownLanding, route34_return: TownLanding,
          woodcutter_sprite: str, bird_sprite: str, tree_sprite: str,
          installed_character_names: frozenset[str],
          headbutt_tutor_sprite: str | None = None,
          kimono_guide_sprite: str | None = None) -> dict:
    """Build one map and two exterior event pages, without mounting anything.

    reserved_binding must come from the central allocator for this specific
    symbolic key. Existing Azalea and Route 34 lands are pre-reviewed inputs.
    Bind both exterior doors and the corridor in the same future transaction.
    A reviewed installed sprite explicitly opts in to the local Headbutt tutor;
    omitting it preserves the original map, event identifiers and paths.
    An independent reviewed sprite opts in to the Kimono Girl side scene.
    """
    if set(reserved_binding) != {SYMBOL}:
        raise ValueError("É necessária a reserva explícita do corredor autoral de Ilex")
    mid = reserved_binding[SYMBOL]
    if type(mid) is not int or not 1 <= mid <= 999 or mid in occupied_ids or mid in PROTECTED:
        raise ValueError("O ID autorizado de Ilex não está livre para uma nova sala")
    for point in (azalea_return, route34_return):
        _exterior(point, occupied_ids, mid)
    if azalea_return.map_id == route34_return.map_id:
        raise ValueError("Azalea e Rota 34 não podem ser o mesmo extremo de Ilex")
    for name in (woodcutter_sprite, bird_sprite, tree_sprite):
        _sprite(name, installed_character_names)
    if headbutt_tutor_sprite is not None:
        _sprite(headbutt_tutor_sprite, installed_character_names)
    if kimono_guide_sprite is not None:
        _sprite(kimono_guide_sprite, installed_character_names)
    _material(template, tileset, floor, wall)
    _material(template, tileset, twig_tile, wall)
    if twig_tile == floor:
        raise ValueError("Use um tile passável e visível para os galhos de Ilex")

    width, height = len(LAYOUT[0]), len(LAYOUT)
    if any(len(row) != width for row in LAYOUT):
        raise ValueError("Planta de Ilex tem largura incoerente")
    cells = [wall if symbol == "#" else twig_tile if symbol in ("t", "v") else floor
             for row in LAYOUT for symbol in row]
    cells += [0] * (width * height * 2)
    data = struct.pack("<5I", 3, width, height, 3, len(cells))
    data += struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(template)
    room.attrs.update({"@width": width, "@height": height, "@data": RubyData("Table", data),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for field in ("@bgm", "@bgs"):
        audio = room.attrs.get(field)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""

    add_event(room, "JH_ILEX_WOODCUTTER", _point("W"), event_page(
        script=f"BlueJohtoIlexAuthored.woodcutter({mid})", sprite=woodcutter_sprite))
    for index, (bird_marker, twig_marker, side) in enumerate((("B", "t", 6), ("D", "v", 4))):
        x, y = _point(bird_marker)
        # The twig draws the bird's attention to the opposite direction
        # from the intended approach. Coordinates derive only from our map.
        approach_x = x - 1 if side == 6 else x + 1
        bird_page = event_page(script="nil", sprite=bird_sprite)
        bird_page.attrs["@graphic"].attrs["@direction"] = 2
        bird_page.attrs["@direction_fix"] = True
        bird = add_event(room, f"JH_ILEX_BIRD_{index}", (x, y), bird_page)
        eid = bird.attrs["@id"]
        call = f"BlueJohtoIlexAuthored.bird({mid},{eid},{index},{approach_x},{y},{side})"
        bird_page.attrs["@list"][0] = command(355, call.encode("ascii"))
        bird.attrs["@pages"].append(_hidden_page())
        # The twig is a walk-on event, so it changes the puzzle before the
        # player presses the action button facing the bird from behind.
        add_event(room, f"JH_ILEX_TWIG_{index}", _point(twig_marker), event_page(
            script=f"BlueJohtoIlexAuthored.twig({mid},{eid},{index})", touch=True))

    tree_page = event_page(script="nil", sprite=tree_sprite)
    tree = add_event(room, "JH_ILEX_CUT_TREE", _point("T"), tree_page)
    tree_page.attrs["@list"][0] = command(
        355, f"BlueJohtoIlexAuthored.cut_tree({mid},{tree.attrs['@id']})".encode("ascii"))
    tree.attrs["@pages"].append(_hidden_page())
    add_event(room, "JH_ILEX_TO_AZALEA", _point("X"), _warp(
        azalea_return.map_id, (azalea_return.x, azalea_return.y), azalea_return.direction))
    out = (route34_return.map_id, route34_return.x, route34_return.y, route34_return.direction)
    north_page = event_page(
        script=f"BlueJohtoIlexAuthored.exit_north({mid},{','.join(map(str, out))})",
        touch=True)
    add_event(room, "JH_ILEX_TO_ROUTE34", _point("N"), north_page)

    # Append after all old events so their native IDs never move.
    if headbutt_tutor_sprite is not None:
        x, y = HEADBUTT_TUTOR
        sx, sy = HEADBUTT_APPROACH
        events = room.attrs["@events"].values()
        if (LAYOUT[y][x] != "." or LAYOUT[sy][sx] != "." or any(
                (event.attrs["@x"], event.attrs["@y"]) in (HEADBUTT_TUTOR, HEADBUTT_APPROACH)
                for event in events)):
            raise ValueError("Tutor de Headbutt requer o recuo livre do corredor autoral")
        page = event_page(script="nil", sprite=headbutt_tutor_sprite)
        npc = add_event(room, "JH_ILEX_HEADBUTT_TUTOR", HEADBUTT_TUTOR, page)
        event_id = npc.attrs["@id"]
        page.attrs["@list"][0] = command(
            355, f"BlueJohtoIlexAuthored.headbutt_tutor({mid},{event_id},{x},{y})".encode("ascii"))

    if kimono_guide_sprite is not None:
        kx, ky = KIMONO_POINT
        sx, sy = KIMONO_APPROACH
        if (LAYOUT[ky][kx] != "." or LAYOUT[sy][sx] != "."
                or any((e.attrs["@x"], e.attrs["@y"]) in (KIMONO_POINT, KIMONO_APPROACH)
                       for e in room.attrs["@events"].values())):
            raise ValueError("A cena de Ilex precisa de um recuo livre na planta autoral")
        kimono_page = event_page(script="nil", sprite=kimono_guide_sprite)
        guide = add_event(room, "JH_ILEX_KIMONO_GUIDE", KIMONO_POINT, kimono_page)
        gid = guide.attrs["@id"]
        kimono_page.attrs["@list"][0] = command(
            355, f"BlueJohtoIlexAuthored.kimono_guide({mid},{gid},{kx},{ky})".encode("ascii"))
        guide.attrs["@pages"].append(_hidden_page())
        # Same exit/transfer and existing numeric event identity, with one
        # optional observer for this distinct scene.
        args = ",".join(map(str, (mid, *out, gid, kx, ky)))
        north_page.attrs["@list"][0] = command(
            355, f"BlueJohtoIlexAuthored.exit_north({args})".encode("ascii"))

    ax, ay = _point("I")
    rx, ry = _point("U")
    return {
        "maps": {mid: room}, "logical_ids": {SYMBOL: mid}, "labels": {mid: "Floresta Ilex"},
        "runtime": RUNTIME,
        "azalea_entrance_page": event_page(
            script=f"BlueJohtoIlexAuthored.enter({azalea_return.map_id},{mid},{ax},{ay},8)", touch=True),
        "route34_entrance_page": event_page(
            script=f"BlueJohtoIlexAuthored.reenter({route34_return.map_id},{mid},{rx},{ry},2)", touch=True),
    }
