"""Prepare the Aqua Hideout panels and the Surf landings for the shared campaign."""
from collections import defaultdict
import json
import struct

from hoenn_h11 import installed_event, named, normalize_doors, original_script, retire
from hoenn_h12_lilycove import map_path
from pilot_hoenn import EVENT_CLASSES, append_event, event_page, open_tile, serialize, table_values
from server.ruby_marshal import RubyData, loads

FIELD = "aqua_hideout_corridor"
LILYCOVE, MOSSDEEP, CENTER, FOYER, PANELS, DOCK = 69, 76, 77, 215, 216, 217
SOURCES = (LILYCOVE, MOSSDEEP, CENTER, FOYER, PANELS, DOCK)
OUTSIDE_FLOOR = (385, 0, 0)
FACILITY_FLOOR = (490, 0, 0)
SEA = (48, 0, 0)

# Offset connections already link the sea. Only the cliff gaps and docks need tiles.
SHORE_TILES = {
    LILYCOVE: (
        ((52, 37), (385, 1064, 0), OUTSIDE_FLOOR),
        *(((x, 37), (385, 1060, 0), OUTSIDE_FLOOR) for x in range(53, 58)),
        ((58, 37), (385, 1065, 0), OUTSIDE_FLOOR),
        ((64, 37), (385, 0, 1053), OUTSIDE_FLOOR),
        ((65, 37), (48, 168, 1368), OUTSIDE_FLOOR),
        ((66, 36), (48, 164, 0), SEA),
        ((66, 37), (48, 144, 0), SEA),
        ((70, 5), (48, 0, 97), OUTSIDE_FLOOR),
        ((70, 6), SEA, OUTSIDE_FLOOR),
    ),
    MOSSDEEP: (
        ((9, 11), (48, 352, 0), SEA),
        *(((x, 11), (421, 336, 0), SEA) for x in range(10, 13)),
        ((13, 11), (421, 336, 304), OUTSIDE_FLOOR),
        ((14, 11), (421, 1059, 0), OUTSIDE_FLOOR),
        ((15, 11), (421, 1065, 0), OUTSIDE_FLOOR),
    ),
    CENTER: (
        ((8, 11), (385, 0, 0), (392, 391, 0)),
    ),
    FOYER: (
        ((14, 28), SEA, FACILITY_FLOOR),
        ((15, 28), (72, 809, 0), FACILITY_FLOOR),
        ((16, 28), (490, 776, 0), FACILITY_FLOOR),
        ((14, 29), SEA, FACILITY_FLOOR),
        ((14, 30), (76, 764, 772), FACILITY_FLOOR),
    ),
    PANELS: (
        ((12, 10), (488, 0, 0), (488, 0, 714)),
        ((32, 14), FACILITY_FLOOR, (490, 0, 714)),
    ),
}

# Keep the doors and the numbered event IDs. Give the existing pads a fresh
# routing pattern with a return from every arm and a separate storage branch.
# Rows contain source position, previous destination, new destination and panel name.
TRANSFERS = {
    CENTER: (
        ((8, 11), (76, 28, 16), (76, 28, 17), None),
    ),
    FOYER: (
        ((14, 30), (69, 70, 5), (69, 70, 6), None),
        ((23, 3), (216, 31, 3), (216, 31, 4), None),
    ),
    PANELS: (
        ((31, 3), (215, 23, 3), (215, 23, 4), None),
        ((5, 5), (217, 5, 5), (217, 5, 6), None),
        ((14, 3), (217, 14, 3), (217, 14, 4), None),
        ((20, 3), (217, 20, 3), (217, 20, 4), None),
        ((29, 6), (216, 5, 17), (216, 6, 17), "West"),
        ((5, 17), (216, 29, 6), (216, 29, 5), "WestReturn"),
        ((34, 21), (216, 22, 6), (216, 11, 8), "Cargo"),
        ((5, 22), (216, 49, 5), (216, 22, 7), "Service"),
        ((22, 6), (216, 34, 21), (216, 6, 22), "ServiceReturn"),
        ((33, 6), (216, 29, 14), (216, 49, 6), "Storage"),
        ((46, 7), (216, 52, 11), (216, 47, 11), "Upper"),
        ((49, 7), (216, 49, 5), (216, 33, 5), "StorageReturn"),
        ((52, 7), (216, 46, 11), (216, 51, 15), "Lower"),
        ((49, 5), (216, 5, 22), (216, 24, 12), "Lab"),
        ((25, 12), (216, 46, 19), (216, 49, 6), "LabReturn"),
        ((46, 11), (216, 52, 7), (216, 47, 7), "UpperReturn"),
        ((49, 11), (216, 49, 15), (216, 30, 14), "Vault"),
        ((52, 11), (216, 46, 7), (216, 47, 15), "Relay"),
        ((29, 14), (216, 33, 6), (216, 48, 11), "VaultReturn"),
        ((46, 15), (216, 52, 19), (216, 51, 11), "RelayReturn"),
        ((49, 15), (216, 49, 11), (216, 32, 5), "LowerReturn"),
        ((52, 15), (216, 49, 11), (216, 51, 7), "LowerLoop"),
        ((46, 19), (216, 25, 12), (216, 29, 13), "OverflowReturn"),
        ((49, 19), (216, 49, 11), (216, 49, 6), "OverflowStorage"),
        ((52, 19), (216, 46, 15), (216, 6, 22), "OverflowService"),
    ),
    DOCK: (
        ((5, 5), (216, 5, 5), (216, 5, 6), None),
        ((14, 3), (216, 14, 3), (216, 14, 4), None),
        ((20, 3), (216, 20, 3), (216, 20, 4), None),
        ((7, 10), (217, 33, 10), (217, 10, 9), "Workshop"),
        ((10, 10), (217, 33, 19), (217, 7, 9), "WorkshopReturn"),
        ((20, 15), (217, 14, 15), (217, 14, 14), "Gallery"),
        ((14, 15), (217, 20, 15), (217, 19, 15), "GalleryReturn"),
        ((33, 10), (217, 7, 10), (217, 33, 18), "Dock"),
        ((33, 19), (217, 10, 10), (217, 32, 10), "DockReturn"),
    ),
}
NEW_PANELS = (
    ((12, 10), (216, 34, 20), "CargoReturn"),
    ((32, 14), (216, 47, 19), "Overflow"),
)


def paths(mapping):
    return {map_path(mapping, key) for key in SOURCES}


def revise_tiles(world, changes, apply):
    data = world.attrs["@data"]
    (width, height, layers), values = table_values(data.data, 3)
    if layers != 3:
        raise ValueError("Mapa H13 não tem três camadas de piso.")
    updated = bytearray(data.data)
    for (x, y), before, after in changes:
        slots = [x + width * (y + height * layer) for layer in range(layers)]
        if tuple(values[index] for index in slots) != (before if apply else after):
            raise ValueError(f"Piso da transição H13 divergente em {x},{y}.")
        for index, value in zip(slots, after):
            struct.pack_into("<H", updated, 20 + 2 * index, value)
    if apply:
        world.attrs["@data"] = RubyData("Table", bytes(updated))


def warp_script(source, destination):
    target, x, y = destination
    return f"BlueHoennPilot.stage9_transfer({source},{target},{x},{y})"


def revise_warp(world, source, point, before, after, label, apply):
    x, y = point
    old_name = f"HN9_SourceWarp_{source}_{x}_{y}"
    name = f"HN13_Panel_{label}" if label else old_name
    attrs = original_script(world, old_name if apply else name, warp_script(source, before),
                            warp_script(source, after), apply)
    page = attrs["@pages"][0].attrs
    if (attrs["@x"], attrs["@y"], page["@trigger"], page["@through"]) != (x, y, 1, True):
        raise ValueError(f"Gatilho de H13 divergente: {name}.")
    attrs["@name"] = name.encode("ascii")


def added_message(world, name, position, text, apply, sprite="", tile=0):
    page = event_page(script=f"pbMessage(_INTL({json.dumps(text, ensure_ascii=True)}))", sprite=sprite)
    page.attrs["@graphic"].attrs["@tile_id"] = tile
    installed_event(world, name, position, page, apply)


def master_ball(world, apply):
    name = "HN13_Item_MasterBall"
    position = (31, 14)
    if apply:
        event_id = append_event(world, name, *position, event_page(script="nil", sprite="Object_Ball"))
    else:
        event_id = named(world, name)["@id"]
    script = f'BlueHoennPilot.pickup(:MASTERBALL,"AQUA_HIDEOUT_MASTERBALL",{event_id})'
    original_script(world, name, "nil", script, apply)
    if not apply:
        installed_event(world, name, position, event_page(script=script, sprite="Object_Ball"), False)
    retire(named(world, name), apply)


def process(read, mapping, apply):
    worlds = {key: loads(read(map_path(mapping, key))) for key in SOURCES}
    tilesets = loads(read("Data/Tilesets.rxdata"))
    arrivals = defaultdict(set)

    for key, world in worlds.items():
        normalize_doors(world, apply)
        revise_tiles(world, SHORE_TILES.get(key, ()), apply)
    for key, transfers in TRANSFERS.items():
        for point, before, after, label in transfers:
            revise_warp(worlds[key], key, point, before, after, label, apply)
            arrivals[after[0]].add(after[1:])
    for point, destination, label in NEW_PANELS:
        installed_event(worlds[PANELS], f"HN13_Panel_{label}", point,
                        event_page(script=warp_script(PANELS, destination), touch=True), apply)
        arrivals[destination[0]].add(destination[1:])

    for key, versions in ((PANELS, (950, 951, 952)), (DOCK, (953, 954))):
        for version in versions:
            retire(named(worlds[key], f"HN9_Grunt_{version}"), apply)
    master_ball(worlds[PANELS], apply)
    submarine = named(worlds[DOCK], "HN9_Story_Submarine")
    target = (28, 22)
    if (submarine["@x"], submarine["@y"]) != ((19, 22) if apply else target):
        raise ValueError("Gatilho do submarino de H13 fora do cais.")
    submarine["@x"], submarine["@y"] = target
    retire(submarine, apply)
    archie = installed_event(worlds[DOCK], "HN13_ArchieDock", (30, 22),
                            event_page(script="BlueHoennPilot.aqua_dock_archie", sprite="NPC_ORAS_Archie"), apply)
    retire(archie, apply)
    installed_event(worlds[LILYCOVE], "HN13_AquaSeaWatch", (63, 36),
                    event_page(script="BlueHoennPilot.aqua_sea_watch", sprite="trainer_SAILOR"), apply)
    added_message(worlds[MOSSDEEP], "HN13_MossdeepWestPier", (17, 10),
                  "Bem-vindo a Mossdeep! Siga pela passagem à direita até o Centro Pokémon.", apply,
                  sprite="trainer_SAILOR")
    added_message(worlds[PANELS], "HN13_PanelDirectory", (31, 5),
                  "Central de carga. O painel esquerdo leva à ala de serviço. O direito leva ao depósito.",
                  apply, tile=656)

    # Incoming endpoints must be off events as well as dry. The engine processes
    # newly entered touch events even before the player takes their next step.
    arrivals[FOYER].add((14, 29))
    arrivals[CENTER].add((9, 10))
    arrivals[LILYCOVE].add((65, 37))
    arrivals[MOSSDEEP].add((13, 11))
    for key, points in arrivals.items():
        world = worlds[key]
        tileset = tilesets[world.attrs["@tileset_id"]]
        occupied = {(obj.attrs["@x"], obj.attrs["@y"]) for obj in world.attrs["@events"].values()}
        for point in points:
            if point in occupied or not open_tile(world, tileset, *point):
                raise ValueError(f"Chegada sem piso livre em H13: {key} {point}.")
    if apply:
        return {map_path(mapping, key): serialize(world, EVENT_CLASSES) for key, world in worlds.items()}


def overlay(read, mapping):
    return process(read, mapping, True)


def verify(read, mapping):
    process(read, mapping, False)
