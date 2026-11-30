"""Original optional trainers in the existing Sootopolis Gym basement."""

from hoenn_h11 import installed_event
from hoenn_h14_dive import Terrain, event_anchors, map_file
from pilot_hoenn import EVENT_CLASSES, event_page, serialize
from server.ruby_marshal import loads


FIELD = "sootopolis_gym_trainers"
TRAINERS = "PBS/trainers_hoenn_h16_sootopolis.txt"
GYM = 87
VERSION = 1687
# Both trainers stand off the central passage from the fall landing to the ladder.
ROSTER = (
    ((33, 24), (34, 24), "SWIMMER_M", "Nereu", (("LANTURN", 39), ("PELIPPER", 40))),
    ((37, 26), (37, 25), "SWIMMER_F", "Iara", (("SEAKING", 39), ("STARMIE", 40))),
)


def gym_trainer_paths(mapping):
    return {map_file(mapping[GYM]), TRAINERS}


def gym_trainer_data():
    return "".join(
        f"[{kind},{name},{VERSION}]\n" +
        "".join(f"Pokemon = {species},{level}\n" for species, level in party)
        for _, _, kind, name, party in ROSTER
    ).encode("ascii")


def gym_trainers_overlay(read, mapping, *, apply=False):
    path = map_file(mapping[GYM])
    world = loads(read(path))
    terrain = Terrain(world, loads(read("Data/Tilesets.rxdata")))
    events = event_anchors(world)
    for point, approach, kind, name, _ in ROSTER:
        if (not terrain.floor(*point) or not terrain.floor(*approach) or
                approach in events or (apply and point in events)):
            raise ValueError(f"O treinador {name} perdeu a casa ou a passagem livre de Sootopolis.")
        script = f'BlueHoennPilot.battle_stage3(:{kind},"{name}",{VERSION})'
        page = event_page(script=script, sprite=f"trainer_{kind}")
        installed_event(world, f"HN16_GymTrainer_{name}", point, page, apply)
    trainer_data = gym_trainer_data()
    if apply:
        return {path: serialize(world, EVENT_CLASSES), TRAINERS: trainer_data}
    if read(TRAINERS) != trainer_data:
        raise ValueError("As equipes do ginásio de Sootopolis divergem da instalação.")
    return {}
