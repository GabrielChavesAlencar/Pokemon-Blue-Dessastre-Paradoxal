"""Gate the existing Petalburg Gym doors and room battles."""

from hoenn_stage8 import NORMAN_GYM_DOORS, TRAINERS_STAGE8
from pilot_hoenn import EVENT_CLASSES, command, serialize
from server.ruby_marshal import loads

GYM = 20
ROOM_ACTORS = tuple((x, y, kind, name) for key, x, y, kind, name, *_ in TRAINERS_STAGE8 if key == GYM)


def gym_path(mapping):
    return f"Data/Map{mapping[GYM]:03}.rxdata"


def paths(mapping):
    return {gym_path(mapping)}


def _script_event(world, name, at, trigger, wanted, original=None):
    events = [event.attrs for event in world.attrs["@events"].values() if event.attrs["@name"] == name.encode("ascii")]
    if len(events) != 1:
        raise ValueError(f"Evento de Petalburg ausente ou duplicado: {name}")
    event = events[0]
    if (event["@x"], event["@y"]) != at or len(event["@pages"]) != 1:
        raise ValueError(f"Posição ou páginas de Petalburg divergentes: {name}")
    page = event["@pages"][0].attrs
    ops = page["@list"]
    expected = wanted if original is None else original
    if page["@trigger"] != trigger or ops != [command(355, expected.encode("ascii")), command(0)]:
        raise ValueError(f"Evento de Petalburg divergente: {name}")
    if original is not None:
        page["@list"] = [command(355, wanted.encode("ascii")), command(0)]


def _gym(world, apply=False):
    for x, y, target_x, target_y in NORMAN_GYM_DOORS:
        original = f"BlueHoennPilot.norman_gym_warp({target_x},{target_y})"
        wanted = f"BlueHoennPilot.norman_room_door({x},{y},{target_x},{target_y})"
        _script_event(world, f"HN8_NormanDoor_{x}_{y}", (x, y), 1, wanted, original if apply else None)
    for x, y, kind, name in ROOM_ACTORS:
        original = f'BlueHoennPilot.battle_stage3(:{kind},"{name}",20)'
        wanted = f'BlueHoennPilot.norman_room_battle("{name}")'
        _script_event(world, f"HN8_Trainer_20_{x}_{y}", (x, y), 0, wanted, original if apply else None)
    _script_event(world, "HN8_Boss_Norman", (6, 4), 0, "BlueHoennPilot.qa7_gym_battle(:BALANCE)")


def verify(read, mapping):
    _gym(loads(read(gym_path(mapping))))


def overlay(read, mapping):
    path = gym_path(mapping)
    world = loads(read(path))
    _gym(world, apply=True)
    updated = {path: serialize(world, EVENT_CLASSES)}
    verify(updated.__getitem__, mapping)
    return updated
