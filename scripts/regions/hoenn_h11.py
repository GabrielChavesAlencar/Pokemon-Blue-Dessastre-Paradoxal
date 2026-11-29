"""Weather Institute and Fortree campaign events on the existing Hoenn maps."""
import re
import struct

from hoenn_stage8 import AQUA_INSTITUTE
from hoenn_h09 import route115_door
from pilot_hoenn import EVENT_CLASSES, append_event, command, event_page, serialize, table_values
from server.ruby_marshal import RubyData, loads

FIELD = "weather_fortree"
METADATA = "PBS/map_metadata_hoenn_pilot.txt"
FORTREE, GYM, ROUTE119, INSTITUTE, ROUTE120 = 64, 68, 135, 137, 138
SOURCES = (FORTREE, GYM, ROUTE119, INSTITUTE, ROUTE120)
GATE_ROWS = (8, 14, 19)
GATE_COLUMNS = (16, 18)
FORTREE_BRIDGES = {
    2: ((11, 4), (16, 4), (18, 4), (24, 4), (26, 4), (31, 4), (13, 14), (36, 14)),
    0: ((12, 16), (37, 16), (10, 6), (25, 6), (32, 6)),
}
STAIRS = ((19, 3, 47, 4), (47, 3, 19, 4))


def map_path(mapping, key):
    return f"Data/Map{mapping[key]:03}.rxdata"


def paths(mapping):
    return {METADATA, *(map_path(mapping, key) for key in SOURCES)}


def named(world, name):
    events = [event for event in world.attrs["@events"].values()
              if event.attrs["@name"] == name.encode("ascii")]
    if len(events) != 1:
        raise ValueError(f"Evento de H11 ausente ou duplicado: {name}")
    return events[0].attrs


def installed_event(world, name, at, page, apply):
    if apply:
        return world.attrs["@events"][append_event(world, name, *at, page)].attrs
    event = named(world, name)
    if (event["@x"], event["@y"], event["@pages"][0]) != (*at, page):
        raise ValueError(f"Evento instalado de H11 divergente: {name}")
    return event


def gone_page(script=None):
    page = event_page(script=script or "nil", touch=script is not None)
    page.attrs["@condition"].attrs["@self_switch_valid"] = True
    page.attrs["@through"] = True
    if script is None:
        page.attrs["@list"] = [command(0)]
    return page


def retire(event, apply, script=None):
    pages = event["@pages"]
    gone = gone_page(script)
    if apply and len(pages) == 1:
        pages.append(gone)
    elif len(pages) != 2 or pages[1] != gone:
        raise ValueError("Página de retirada de H11 divergente.")


def original_script(world, name, before, after, apply):
    event = named(world, name)
    wanted = [command(355, (before if apply else after).encode("ascii")), command(0)]
    page = event["@pages"][0].attrs
    if page["@list"] != wanted:
        raise ValueError(f"Script de H11 divergente: {name}")
    page["@list"] = [command(355, after.encode("ascii")), command(0)]
    return event


def institute(world, mapping, apply):
    for x, y, dest_x, dest_y in STAIRS:
        page = route115_door((mapping[INSTITUTE], dest_x, dest_y))
        installed_event(world, f"HN11_InstituteStairs_{x}", (x, y), page, apply)
    installed_event(world, "HN11_InstituteRest", (2, 7),
                    event_page(script="BlueHoennPilot.weather_rest"), apply)
    for _, _, _, version, _ in AQUA_INSTITUTE:
        event = original_script(world, f"HN8_AquaInstitute_{version}",
                                f"BlueHoennPilot.weather_aqua({version})",
                                f"BlueHoennPilot.weather_aqua_event({version},@event_id)", apply)
        retire(event, apply)
    event = original_script(world, "HN8_Boss_Shelly", "BlueHoennPilot.weather_shelly",
                            "BlueHoennPilot.weather_shelly_event(@event_id)", apply)
    retire(event, apply)


def route119(world, apply):
    for x, y in ((13, 33), (13, 34)):
        page = event_page(script="BlueHoennPilot.weather_bridge_guard", sprite="NPC_ORAS_Aqua_Grunt_Man")
        event = installed_event(world, f"HN11_WeatherGuard_{y}", (x, y), page, apply)
        retire(event, apply, "BlueHoennPilot.h11_bridge(2)")
    # The southern bridge sits over river and cliff layers. Its stair
    # landings must restore bridge height in both directions.
    lower_columns = (8, 13, 26, 27)
    bridge_events(world, {
        2: ((23, 33), (23, 34), *((x, y) for y in (83, 86) for x in lower_columns)),
        0: ((12, 33), (12, 34), (24, 33), (24, 34),
            *((x, y) for y in (82, 87) for x in lower_columns)),
    }, apply)
    installed_event(world, "HN11_RivalBridge", (26, 31),
                    event_page(script="BlueHoennPilot.rival_119", touch=True), apply)


def bridge_events(world, groups, apply):
    for height, points in groups.items():
        for x, y in points:
            page = event_page(script=f"BlueHoennPilot.h11_bridge({height})", touch=True)
            installed_event(world, f"HN11_Bridge_{x}_{y}", (x, y), page, apply)


def conceal_kecleon(world, location, apply):
    event = named(world, f"HN8_Kecleon_{location}")
    graphic = event["@pages"][0].attrs["@graphic"].attrs
    if not graphic["@character_name"] or graphic["@opacity"] != (255 if apply else 0):
        raise ValueError(f"Evento do Kecleon divergente: {location}.")
    if apply:
        graphic["@opacity"] = 0


def fortree(world, mapping, apply):
    bridge_events(world, FORTREE_BRIDGES, apply)
    conceal_kecleon(world, "FORTREE", apply)
    event = named(world, "HN_DOOR_108_A")
    page = event["@pages"][0].attrs
    commands = page["@list"]
    condition = command(111, 12, b"BlueHoennPilot.fortree_gym_entry?")
    target = (mapping[GYM], 17, 25)
    original = event_page(warp=target, touch=True).attrs["@list"]
    door = route115_door(target).attrs["@list"]
    if apply:
        if commands not in (original, door):
            raise ValueError("Entrada original do ginásio de Fortree divergente.")
    body = door[:-1]
    for op in body:
        op.attrs["@indent"] = 1
    guarded = [condition, *body, command(412), command(0)]
    if apply:
        page["@list"] = guarded
    elif commands != guarded:
        raise ValueError("A porta de Fortree não verifica o bloqueio do Kecleon.")


def gym(world, apply):
    original = world.attrs["@data"]
    dimensions, cells = table_values(original.data, 3)
    width, height, _ = dimensions
    grid = list(cells)
    for y in GATE_ROWS:
        for x in GATE_COLUMNS:
            index = x + width * y
            top_layers = (grid[index + width * height], grid[index + 2 * width * height])
            if grid[index] != (839 if apply else 812) or any(top_layers):
                raise ValueError(f"Piso da comporta de Fortree divergente em {x}, {y}.")
            grid[index] = 812
            page = event_page(script=f"BlueHoennPilot.fortree_gate({y},{x})")
            page.attrs["@graphic"].attrs["@tile_id"] = 839
            event = installed_event(world, f"HN11_WinonaGate_{y}_{x}", (x, y), page, apply)
            retire(event, apply)
    if apply:
        data = original.data[:20] + struct.pack(f"<{len(grid)}H", *grid)
        world.attrs["@data"] = RubyData("Table", data)


def metadata(raw, mapping, apply):
    route_header = f"[{mapping[ROUTE119]}]"
    sections = re.split(r"(?=^\[\d+\]\r?$)", raw.decode("utf-8"), flags=re.MULTILINE)
    matches = [i for i, section in enumerate(sections) if section.splitlines()[:1] == [route_header]]
    if len(matches) != 1:
        raise ValueError("Metadados da Rota 119 ausentes ou duplicados.")
    index = matches[0]
    section = sections[index]
    weather = re.findall(r"(?m)^Weather\s*=\s*([^\r\n]+)", section)
    if weather != ([] if apply else ["Rain,100"]):
        raise ValueError("Clima de H11 divergente.")
    if apply:
        sections[index] = section.rstrip("\r\n") + "\nWeather = Rain,100\n"
    return "".join(sections).encode("utf-8")


def normalize_doors(world, apply):
    """Use the final Essentials transfer sequence before hashing new maps."""
    for event in world.attrs["@events"].values():
        if not event.attrs["@name"].startswith(b"HN_DOOR_"):
            continue
        for page in event.attrs["@pages"]:
            ops = page.attrs["@list"]
            if len(ops) != 2 or ops[0].attrs["@code"] != 201 or ops[1] != command(0):
                continue
            args = ops[0].attrs["@parameters"]
            if len(args) != 6 or args[0] != 0 or args[4:] != [2, 0] or ops[0].attrs["@indent"] != 0:
                raise ValueError("Transferência original de H11 divergente.")
            if not apply:
                raise ValueError("Porta de H11 ainda usa o formato anterior à compilação.")
            page.attrs["@list"] = route115_door(tuple(args[1:4])).attrs["@list"]


def process(read, mapping, apply):
    maps = {key: loads(read(map_path(mapping, key))) for key in SOURCES}
    for world in maps.values():
        normalize_doors(world, apply)
    institute(maps[INSTITUTE], mapping, apply)
    route119(maps[ROUTE119], apply)
    fortree(maps[FORTREE], mapping, apply)
    gym(maps[GYM], apply)
    bridge_events(maps[ROUTE120], {2: ((7, 16), (7, 17), (28, 16), (28, 17),
                                      (22, 68), (22, 69), (33, 68), (33, 69)),
                                  0: ((20, 12), (22, 76))}, apply)
    conceal_kecleon(maps[ROUTE120], "ROUTE120", apply)
    pbs = metadata(read(METADATA), mapping, apply)
    if apply:
        return {METADATA: pbs, **{map_path(mapping, key): serialize(world, EVENT_CLASSES)
                                 for key, world in maps.items()}}


def verify(read, mapping):
    process(read, mapping, False)


def overlay(read, mapping):
    writes = process(read, mapping, True)
    verify(writes.__getitem__, mapping)
    return writes
