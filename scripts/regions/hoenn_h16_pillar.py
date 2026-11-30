"""H16 entrance events for the existing Sky Pillar maps."""

from hoenn_h14_dive import Terrain, event_anchors, map_file
from pilot_hoenn import EVENT_CLASSES, append_event, event_page, serialize
from server.ruby_marshal import loads


SKY_PILLAR_ENTRY_FIELD = "sky_pillar_entry"
EXTERIOR, FIRST_FLOOR = 241, 243
DOORWAYS = (
    (EXTERIOR, None, (14, 6), "HN16_Warp_PillarEntrance", FIRST_FLOOR, (8, 14)),
    (FIRST_FLOOR, (8, 16), (8, 15), "HN10_Warp_243_8_16", EXTERIOR, (14, 7)),
    (FIRST_FLOOR, (30, 16), (30, 15), "HN10_Warp_243_30_16", EXTERIOR, (14, 7)),
)


def sky_pillar_entry_paths(mapping):
    return {map_file(mapping[key]) for key in (EXTERIOR, FIRST_FLOOR)}


def sky_pillar_entry_overlay(read, mapping, *, apply=False):
    paths = {key: map_file(mapping[key]) for key in (EXTERIOR, FIRST_FLOOR)}
    worlds = {key: loads(read(path)) for key, path in paths.items()}
    tiles = loads(read("Data/Tilesets.rxdata"))
    terrain = {key: Terrain(world, tiles) for key, world in worlds.items()}
    if not terrain[EXTERIOR].floor(17, 15) or (17, 15) in event_anchors(worlds[EXTERIOR]):
        raise ValueError("A chegada da gruta ao exterior de Sky Pillar perdeu a casa livre.")
    for source, previous, at, name, dest, arrival in DOORWAYS:
        world = worlds[source]
        events = event_anchors(world)
        if (not terrain[source].floor(*at) or not terrain[dest].floor(*arrival) or
                arrival in event_anchors(worlds[dest])):
            raise ValueError("A passagem de Sky Pillar perdeu o piso ou a chegada livre.")
        x, y = arrival
        page = event_page(script=f"BlueHoennPilot.stage10_transfer({source},{dest},{x},{y})", touch=True)
        page.attrs["@through"] = True
        if apply:
            if at in events:
                raise ValueError("A passagem de Sky Pillar está ocupada.")
            if previous is None:
                append_event(world, name, *at, page)
            else:
                event = events.get(previous)
                if event is None or event.attrs["@name"] != name.encode("ascii"):
                    raise ValueError("A saída legada de Sky Pillar não está no ponto auditado.")
                event.attrs.update({"@x": at[0], "@y": at[1], "@pages": [page]})
        else:
            event = events.get(at)
            if (event is None or event.attrs["@name"] != name.encode("ascii") or
                    serialize(event.attrs["@pages"], EVENT_CLASSES) != serialize([page], EVENT_CLASSES)):
                raise ValueError("A passagem de Sky Pillar diverge da revisão auditada.")
    if apply:
        return {path: serialize(worlds[key], EVENT_CLASSES) for key, path in paths.items()}
    return {}
