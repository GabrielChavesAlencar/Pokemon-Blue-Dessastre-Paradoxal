"""Playable Mossdeep interiors, gym circuit and Space Center."""

from hoenn_h11 import installed_event, named, original_script, retire
from hoenn_h12_lilycove import map_path
from hoenn_h13_aqua import warp_script
from pilot_hoenn import EVENT_CLASSES, event_page, open_tile, ruby, serialize
from server.ruby_marshal import loads

FIELD = "mossdeep_chapter"
MART, HOUSES, CLUB, SPACE, GYM = 78, 79, 80, 81, 82
SOURCES = (MART, HOUSES, CLUB, SPACE, GYM)
TRAINERS = "PBS/trainers_hoenn_h13_mossdeep.txt"
STEVEN = b"""[BLUE_HOENN_CHAMPION,Steven,1301]
Pokemon = SKARMORY,40
    Moves = AERIALACE,STEELWING,SPIKES,AGILITY
Pokemon = METANG,41
    Moves = PSYCHIC,METALCLAW,REFLECT,ROCKTOMB
Pokemon = AGGRON,42
    Moves = ROCKSLIDE,IRONHEAD,PROTECT,HEADBUTT
"""

RETURNS = (
    (MART, (5, 10), (37, 18), (37, 19)),
    (HOUSES, (43, 27), (67, 25), (67, 26)),
    (HOUSES, (5, 10), (19, 10), (19, 11)),
    (HOUSES, (24, 10), (28, 9), (28, 10)),
    (HOUSES, (43, 10), (49, 6), (49, 7)),
    (HOUSES, (5, 27), (18, 16), (18, 17)),
    (CLUB, (7, 12), (36, 24), (36, 25)),
    (SPACE, (9, 12), (64, 15), (64, 16)),
    (GYM, (8, 40), (38, 9), (38, 10)),
)

# Every station has a route back to the foyer. Circuit B sends power to the
# leaders' platform only after both switches have been activated.
GYM_PANELS = (
    ((15, 36), (23, 14), (11, 38), None),
    ((10, 16), (9, 22), (10, 23), None),
    ((23, 14), (15, 36), (25, 25), None),
    ((3, 37), (22, 28), (23, 28), "mossdeep_panel(:A,23,28)"),
    ((11, 22), (10, 16), (5, 34), None),
    ((25, 24), (11, 22), (24, 13), "mossdeep_panel(:B,24,13)"),
    ((22, 28), (3, 37), (3, 36), None),
    ((23, 10), (9, 34), (8, 39), None),
    ((13, 7), (13, 39), (8, 39), None),
    ((5, 32), (3, 27), (10, 23), None),
    ((13, 39), (13, 7), (10, 15), None),
    ((3, 27), (5, 32), (5, 34), None),
    ((9, 22), (10, 16), (10, 15), None),
)


def paths(mapping):
    return {TRAINERS, *(map_path(mapping, key) for key in SOURCES)}


def revise_warp(world, source, point, old, new, apply, handler=None):
    name = f"HN9_SourceWarp_{source}_{point[0]}_{point[1]}"
    return original_script(world, name, warp_script(source, old), handler or warp_script(source, new), apply)


def add_actor(world, name, point, handler, apply, sprite=""):
    return installed_event(world, f"HN13_{name}", point,
                           event_page(script=f"BlueHoennPilot.{handler}", sprite=sprite), apply)


def soundtrack(world, name, apply):
    song = ruby("RPG::AudioFile", name=name.encode("ascii"), volume=80, pitch=100)
    if apply:
        world.attrs["@bgm"] = song
        world.attrs["@autoplay_bgm"] = True
    elif world.attrs["@bgm"] != song or not world.attrs["@autoplay_bgm"]:
        raise ValueError("A trilha de Mossdeep diverge da instalação.")


def process(read, mapping, apply):
    worlds = {key: loads(read(map_path(mapping, key))) for key in SOURCES}
    for key, point, old, new in RETURNS:
        revise_warp(worlds[key], key, point, (76, *old), (76, *new), apply)

    for name in ("HN9_NPC_78_3_5", "HN9_ServiceCounter_78"):
        original_script(worlds[MART], name, "BlueHoennPilot.mart", "BlueHoennPilot.mossdeep_mart", apply)
    for tag, point in (("StationRadio", (23, 6)), ("TideNotes", (7, 24)), ("SurveyLog", (42, 24))):
        add_actor(worlds[HOUSES], tag, point, f"mossdeep_note(:{tag.upper()})", apply)
    add_actor(worlds[CLUB], "ClubAttendant", (7, 6), "mossdeep_note(:CLUB)", apply, "NPC_DPP_PokeMart_Man")

    space = worlds[SPACE]
    revise_warp(space, SPACE, (15, 3), (81, 39, 3), (81, 39, 4), apply,
                "BlueHoennPilot.space_access")
    revise_warp(space, SPACE, (39, 3), (81, 15, 3), (81, 15, 4), apply)
    steven = named(space, "HN9_Boss_SpaceSteven")["@pages"][0].attrs["@graphic"].attrs
    if apply:
        if steven["@character_name"] != b"trainer_YOUNGSTER":
            raise ValueError("A arte anterior de Steven diverge da base.")
        steven["@character_name"] = b"NPC_HGSS_Steven_Stone"
    elif steven["@character_name"] != b"NPC_HGSS_Steven_Stone":
        raise ValueError("A arte de Steven foi alterada.")
    retire(add_actor(space, "SpaceTabitha", (33, 10), "space_center_maxie", apply, "NPC_ORAS_Tabitha"), apply)
    for name in ("HN9_Boss_SpaceMaxie", "HN9_Grunt_991", "HN9_Grunt_994"):
        retire(named(space, name), apply)
    soundtrack(space, "BLUE_HOENN_LilycoveMuseum", apply)

    gym = worlds[GYM]
    for point, old, new, handler in GYM_PANELS:
        revise_warp(gym, GYM, point, (GYM, *old), (GYM, *new), apply,
                    f"BlueHoennPilot.{handler}" if handler else None)
    add_actor(gym, "GymSwitchA", (8, 35), "mossdeep_switch(:A)", apply, "NPC_DPP_Scientist")
    add_actor(gym, "GymSwitchB", (26, 27), "mossdeep_switch(:B)", apply, "NPC_DPP_Scientist")
    add_actor(gym, "GymCircuit", (10, 39), "mossdeep_note(:CIRCUIT)", apply)
    for name, sprite in (("Tate", "NPC_B2W2_Tate"), ("Liza", "NPC_B2W2_Liza")):
        attrs = original_script(gym, f"HN9_Boss_{name}", "BlueHoennPilot.qa7_gym_battle(:MIND)",
                                "BlueHoennPilot.mossdeep_gym_leaders", apply)
        graphic = attrs["@pages"][0].attrs["@graphic"].attrs
        if apply:
            graphic["@character_name"] = sprite.encode("ascii")
        elif graphic["@character_name"] != sprite.encode("ascii"):
            raise ValueError(f"A arte de {name} foi alterada.")
    soundtrack(gym, "BLUE_HOENN_Gym", apply)

    tilesets = loads(read("Data/Tilesets.rxdata"))
    city = loads(read(map_path(mapping, 76)))
    checks = [(city, point) for _key, _door, _old, point in RETURNS]
    checks += [(gym, point) for _door, _old, point, _handler in GYM_PANELS]
    checks += [(space, (39, 4)), (space, (15, 4))]
    for world, (x, y) in checks:
        tileset = tilesets[world.attrs["@tileset_id"]]
        if not open_tile(world, tileset, x, y) or any(
                (event.attrs["@x"], event.attrs["@y"]) == (x, y)
                for event in world.attrs["@events"].values()):
            raise ValueError(f"Chegada de Mossdeep bloqueada ou sobreposta em {x},{y}.")
    if not apply and read(TRAINERS) != STEVEN:
        raise ValueError("A equipe de apoio de Steven diverge do PBS.")
    return worlds


def overlay(read, mapping):
    worlds = process(read, mapping, True)
    return {TRAINERS: STEVEN,
            **{map_path(mapping, key): serialize(world, EVENT_CLASSES) for key, world in worlds.items()}}


def verify(read, mapping):
    process(read, mapping, False)
