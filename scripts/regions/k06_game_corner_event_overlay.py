"""Compose K06 Game Corner native event pages; never select or write MapIDs."""
from __future__ import annotations

import copy

from pilot import command, new_event

CITY = 114
CORNER = 129
ENTRY = 131
GUARD = 54
POSTER = 52

# Source event IDs and topology only. No donor event command is installed.
ROUTES = {
    (CITY, 12): CORNER,
    (CITY, 13): CORNER,
    (CORNER, 20): CITY,
    (CORNER, 31): CITY,
    (CORNER, POSTER): ENTRY,
    (ENTRY, 6): CORNER,
}


def _point(point, shape):
    return (isinstance(point, (list, tuple)) and len(point) == len(shape) == 2
            and all(type(c) is int and 0 <= c < size for c, size in zip(point, shape)))


def compose(installed_city, donor_maps, warps, verified_destinations, guard_sprite):
    """Return new copies of event dictionaries. Caller owns full install checks."""
    if set(donor_maps) != {CITY, CORNER, ENTRY} or set(verified_destinations) != set(donor_maps):
        raise ValueError("Wrong scope for Game Corner")
    if (any(type(d) is not int or not 0 < d <= 999 for d in verified_destinations.values())
            or len(set(verified_destinations.values())) != 3):
        raise ValueError("Expected distinct destination IDs supplied by caller")
    if not isinstance(guard_sprite, bytes) or not guard_sprite:
        raise ValueError("Guard sprite must already exist in the fixture")
    rowset = {}
    for row in warps:
        key = row["source"], row["event"]
        if key in rowset or ROUTES.get(key) != row["destination"]:
            raise ValueError("Unexpected or duplicate Game Corner transfer")
        rowset[key] = row
    if set(rowset) != set(ROUTES):
        raise ValueError("Expected six door and entry transfers")
    maps = {source: data.attrs for source, data in donor_maps.items()}
    shapes = {source: (attrs["@width"], attrs["@height"]) for source, attrs in maps.items()}
    city = installed_city.attrs
    if (city["@width"], city["@height"]) != shapes[CITY]:
        raise ValueError("Celadon layout differs from the checked source topology")
    events = {CITY: copy.deepcopy(city["@events"]), CORNER: {}, ENTRY: {}}
    triggers = {(sid, tuple(row["at"])) for (sid, _), row in rowset.items()}
    if len(triggers) != len(rowset):
        raise ValueError("Game Corner transfers share an event position")

    def place(source, eid, name, ops, trigger, sprite=b""):
        event = maps[source]["@events"][eid]
        at = (event.attrs["@x"], event.attrs["@y"])
        if not _point(at, shapes[source]):
            raise ValueError("Event anchor outside Game Corner map")
        local = events[source]
        if eid in local or any((x.attrs["@x"], x.attrs["@y"]) == at for x in local.values()):
            raise ValueError("New event conflicts with an existing event")
        authored = new_event(event, ops, trigger, sprite)
        authored.attrs["@name"] = name
        local[eid] = authored

    for (source, event_id), row in rowset.items():
        target = row["destination"]
        at, arrival = row["at"], row["xy"]
        donor = maps[source]["@events"][event_id].attrs
        if (not _point(at, shapes[source]) or tuple(at) != (donor["@x"], donor["@y"])
                or not _point(arrival, shapes[target]) or (target, tuple(arrival)) in triggers
                or type(row["direction"]) is not int or row["direction"] not in (0, 2, 4, 6, 8)):
            raise ValueError("Invalid source or arrival position")
        params = (0, verified_destinations[target], *arrival, row["direction"], 0)
        if (source, event_id) == (CORNER, POSTER):
            ops = [
                command(111, 12, b"BlueKantoGameCorner.poster_open?(get_self)"),
                command(201, *params, indent=1),
                command(412),
            ]
            place(source, event_id, b"Blue Game Corner Poster", ops, 0)
        else:
            place(source, event_id, b"Blue Game Corner Transfer", [command(201, *params)], 1)
    place(CORNER, GUARD, b"Blue Game Corner Guard",
          [command(355, b"BlueKantoGameCorner.challenge(get_self)")], 0, guard_sprite)
    return events
