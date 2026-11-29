"""Connect the Lilycove services and the Route 122 landing to the campaign."""
import struct

from hoenn_h11 import installed_event, normalize_doors, original_script, retire
from pilot_hoenn import EVENT_CLASSES, event_page, serialize, table_values
from server.ruby_marshal import RubyData, loads


FIELD = "lilycove_services"
CITY, HARBOR, STORE, MOTEL, MUSEUM, CONTEST, ROUTE121, ROUTE122, PYRE = 69, 70, 72, 73, 74, 75, 139, 141, 206
SOURCES = (CITY, HARBOR, STORE, MOTEL, MUSEUM, CONTEST, ROUTE121, ROUTE122, PYRE)
CLERK = "NPC_DPP_PokeMart_Man"
EVENTS = (
    (STORE, "Directory", (5, 6), CLERK, "lilycove_directory"),
    (STORE, "Supplies", (30, 5), CLERK, "lilycove_shop(:SUPPLIES)"),
    (STORE, "Battle", (57, 5), CLERK, "lilycove_shop(:BATTLE)"),
    (STORE, "Machines", (82, 5), CLERK, "lilycove_shop(:MACHINES)"),
    (STORE, "Training", (108, 5), CLERK, "lilycove_shop(:TRAINING)"),
    (STORE, "Drinks", (14, 28), CLERK, "lilycove_shop(:DRINKS)"),
    (MOTEL, "Motel", (8, 24), CLERK, "lilycove_motel"),
    (MOTEL, "GuestWing", (27, 24), "", "lilycove_display(:GUEST_WING)"),
    (MUSEUM, "Curator", (13, 8), CLERK, "lilycove_display(:CURATOR)"),
    (MUSEUM, "Exhibit", (42, 9), "", "lilycove_display(:EXHIBIT)"),
    (CONTEST, "ContestDesk", (16, 5), "", "lilycove_contest"),
    (ROUTE121, "PyrePier", (29, 15), "", "lilycove_display(:PYRE_PIER)"),
)


def map_path(mapping, key):
    return f"Data/Map{mapping[key]:03}.rxdata"


def paths(mapping):
    return {map_path(mapping, key) for key in SOURCES}


def pyre_landing(world, apply):
    data = world.attrs["@data"]
    (width, height, _), tiles = table_values(data.data, 3)
    # Open the shore directly south of the stair. Keep the adjacent cliffs.
    slots = [22 + width * (32 + height * layer) for layer in range(3)]
    shore, landing = (95, 0, 260), (385, 0, 0)
    if tuple(tiles[i] for i in slots) != (shore if apply else landing):
        raise ValueError("A margem sul de Mt. Pyre mudou na Rota 122.")
    if apply:
        contents = bytearray(data.data)
        for slot, tile in zip(slots, landing):
            struct.pack_into("<H", contents, 20 + 2 * slot, tile)
        world.attrs["@data"] = RubyData("Table", bytes(contents))


def process(read, mapping, apply):
    worlds = {key: loads(read(map_path(mapping, key))) for key in SOURCES}
    for world in worlds.values():
        normalize_doors(world, apply)
    for key, name, point, sprite, handler in EVENTS:
        installed_event(worlds[key], f"HN12_{name}", point,
                        event_page(script=f"BlueHoennPilot.{handler}", sprite=sprite), apply)

    rival = original_script(worlds[CITY], "HN8_rival_lilycove", "BlueHoennPilot.rival_lilycove",
                            "BlueHoennPilot.rival_lilycove", apply)
    retire(rival, apply)
    original_script(worlds[HARBOR], "HN8_NPC_70_10_12", "BlueHoennPilot.harbor_stage8",
                    "BlueHoennPilot.lilycove_harbor", apply)
    original_script(worlds[CONTEST], "HN8_NPC_75_16_4", "BlueHoennPilot.contest_stage8",
                    "BlueHoennPilot.lilycove_contest", apply)
    pyre_landing(worlds[ROUTE122], apply)
    original_script(worlds[PYRE], "HN9_SourceWarp_206_16_21",
                    "BlueHoennPilot.stage9_transfer(206,141,22,29)",
                    "BlueHoennPilot.stage9_transfer(206,141,22,30)", apply)
    return worlds


def overlay(read, mapping):
    return {map_path(mapping, key): serialize(world, EVENT_CLASSES)
            for key, world in process(read, mapping, True).items()}


def verify(read, mapping):
    process(read, mapping, False)
