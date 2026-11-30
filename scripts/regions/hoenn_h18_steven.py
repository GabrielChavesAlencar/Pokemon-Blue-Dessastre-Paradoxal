"""Install the original post-League Steven challenge in the existing cave."""

from hoenn_h11 import installed_event
from hoenn_h14_dive import Terrain, event_anchors, map_file
from pilot_hoenn import EVENT_CLASSES, event_page, serialize
from server.ruby_marshal import loads


FIELD = "meteor_falls_steven"
TRAINERS = "PBS/trainers_hoenn_h18_steven.txt"
CAVE = 192
EVENT = "HN18_MeteorSteven"
POSITION = (22, 27)
APPROACH = (22, 28)
PARTY = (
    ("CLAYDOL", 68, "EARTHPOWER,PSYCHIC,LIGHTSCREEN,REFLECT"),
    ("MAGNEZONE", 68, "THUNDERBOLT,FLASHCANNON,VOLTSWITCH,THUNDERWAVE"),
    ("AGGRON", 69, "ROCKSLIDE,IRONHEAD,EARTHQUAKE,PROTECT"),
    ("BRONZONG", 69, "GYROBALL,HYPNOSIS,ZENHEADBUTT,TRICKROOM"),
    ("CRADILY", 69, "GIGADRAIN,ANCIENTPOWER,RECOVER,TOXIC"),
    ("METAGROSS", 71, "METEORMASH,ZENHEADBUTT,BULLETPUNCH,EARTHQUAKE"),
)


def steven_paths(mapping):
    return {map_file(mapping[CAVE]), TRAINERS}


def steven_overlay(read, mapping, *, apply=False):
    path = map_file(mapping[CAVE])
    world = loads(read(path))
    terrain = Terrain(world, loads(read("Data/Tilesets.rxdata")))
    players_route = ((14, 33), (14, 34), APPROACH)
    events = event_anchors(world)
    if (not all(terrain.floor(*point) for point in (*players_route, POSITION)) or
            APPROACH in events or (apply and POSITION in events) or
            events.get((14, 34)) is None or events[(14, 34)].attrs["@name"] != b"HN_DOOR_88_B"):
        raise ValueError("Steven ou a saída do interior de Meteor Falls perdeu a casa auditada.")
    page = event_page(script="BlueHoennPilot.steven_meteor_falls", sprite="NPC_HGSS_Steven_Stone")
    installed_event(world, EVENT, POSITION, page, apply)
    trainers = ("[BLUE_HOENN_CHAMPION,Steven,1801]\n" + "".join(
        f"Pokemon = {species},{level}\n    Moves = {moves}\n"
        for species, level, moves in PARTY
    )).encode("ascii")
    if apply:
        return {path: serialize(world, EVENT_CLASSES), TRAINERS: trainers}
    if read(TRAINERS) != trainers:
        raise ValueError("A equipe pós-Liga de Steven diverge da instalação.")
    return {}
