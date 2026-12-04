"""Read-only local approach witnesses on authorized Johto source terrain.

A reversible local dead end is not a door. No cross-map destination is
selected when the source has no authored event or admitted PBS connection.
"""
from __future__ import annotations

from collections import deque

from johto_j19_dry_candidates import DIRECTIONS, _step, _surface

APPROACHES = (
    ("Route 44 / Ice Path 1F", "JOHTO_ROUTE_44", "JOHTO_ICE_PATH"),
    ("Route 31 / Dark Cave West", "JOHTO_ROUTE_31", "JOHTO_DARK_CAVE_WEST"),
)
MIN_LOCAL_STEPS = 4
MAX_SAMPLE = 4


def _walk(surface):
    graph = {}
    for point, mask in surface.dry_mask.items():
        if mask == 15:
            continue
        graph[point] = tuple(sorted(next_point for side in DIRECTIONS
                                    if (next_point := _step(surface, point, side)) is not None))
    return graph


def _components(graph):
    sizes = {}
    remaining = set(graph)
    while remaining:
        first = next(iter(remaining))
        group, pending = {first}, deque([first])
        while pending:
            here = pending.popleft()
            for there in graph[here]:
                if here not in graph.get(there, ()):
                    raise ValueError("Ground approach is not reciprocal")
                if there not in group:
                    group.add(there)
                    pending.append(there)
        remaining -= group
        sizes.update(dict.fromkeys(group, len(group)))
    return sizes


def _approach_trace(graph, terminal):
    # Reconstruct one deterministic shortest trace to a point with room to
    # turn, keeping at least four actual reciprocal movement steps.
    parent, distance, pending = {terminal: None}, {terminal: 0}, deque([terminal])
    landing = None
    while pending:
        start = pending.popleft()
        if distance[start] >= MIN_LOCAL_STEPS and len(graph[start]) >= 3:
            landing = start
            break
        for target in graph[start]:
            if target not in parent:
                parent[target] = start
                distance[target] = distance[start] + 1
                pending.append(target)
    if landing is None:
        return None
    trail = []
    while landing is not None:
        trail.append(landing)
        landing = parent[landing]
    return tuple(reversed(trail))


def _wall_count(surface, point):
    return sum(surface.dry_mask.get((point[0] + dx, point[1] + dy)) == 15
               for dx, dy, _, _ in DIRECTIONS.values())


def _preview(surface, terminal, trail):
    # Abstract occupancy only, no artist's bitmap or distributable map.
    x, y = terminal
    points = set(trail)
    width, height = surface.size
    rows = []
    for b in range(max(0, y - 3), min(y + 4, height)):
        line = []
        for a in range(max(0, x - 4), min(x + 5, width)):
            pos = (a, b)
            mask = surface.dry_mask.get(pos)
            line.append("T" if pos == terminal else "A" if pos == trail[-1] else "+" if pos in points
                        else "?" if mask is None else "#" if mask == 15 else ".")
        rows.append("".join(line))
    return {"origin": (max(0, x - 4), max(0, y - 3)), "rows": rows}


def local_approach_candidates(surface):
    graph = _walk(surface)
    component_sizes = _components(graph)
    endpoints = [p for p, v in graph.items() if len(v) == 1]
    wall_adjacent = [p for p in endpoints if _wall_count(surface, p) >= 2]
    shortlist = []
    for terminal in sorted(wall_adjacent):
        path = _approach_trace(graph, terminal)
        if path is None:
            continue
        # Both endpoints are on this one map and no non-local route is inferred.
        shortlist.append({"terminal": terminal, "local_anchor": path[-1], "reciprocal_steps": len(path) - 1,
                          "wall_sides": _wall_count(surface, terminal),
                          "dry_component_cells": component_sizes[terminal], "path": path})
    shortlist.sort(key=lambda x: (-x["wall_sides"], -x["dry_component_cells"], -x["reciprocal_steps"], x["terminal"]))
    sample = [{**entry, "occupancy": _preview(surface, entry["terminal"], entry["path"])}
              for entry in shortlist[:MAX_SAMPLE]]
    return {"map_size": surface.size, "plain_dry_cells": len(graph),
            "largest_plain_dry_component": max(component_sizes.values(), default=0),
            "degree_one_endpoints": len(endpoints), "wall_adjacent_endpoints": len(wall_adjacent),
            "reversible_local_candidates": len(shortlist), "sample": sample,
            "occupancy_legend": "T=local terminal; A=turning anchor; +=reversible path; #=solid; ?=not approved",
            "verified_native_door": False}


def inspect_approaches(rooms, palettes, bindings, geometry):
    if geometry.get("status") != "JOHTO_J16_J19_DRY_CANDIDATES_ONLY" or geometry.get("can_install") is not False:
        raise ValueError("No previous exact author-PBS and terrain witness")
    ids = {row.role: row for row in bindings}
    authored = {frozenset(relation["roles"]) for relation in geometry["existing_author_edges_in_scope"]}
    output = []
    for title, route, cave in APPROACHES:
        sides = []
        for role in (route, cave):
            identity = ids[role]
            measured = local_approach_candidates(_surface(rooms[role], palettes))
            sides.append({"role": role, "source_id": identity.source_id, "stable_id": identity.map_id,
                          "source_sha256": identity.source_sha256, **measured})
        known_pbs_edge = frozenset((route, cave)) in authored
        output.append({"approach": title, "local_measurements": sides, "source_author_pbs_edge": known_pbs_edge,
                       "source_native_event": False, "selected_cross_map_pair": None,
                       "unapproved_reason": (
                           "source PBS edge present; review its declared coordinates separately"
                           if known_pbs_edge else "no authored edge/event ties these local pairs into a cross-map entrance"
                       )})
    return {"status": "JOHTO_J16_J19_LOCAL_APPROACH_CANDIDATES_ONLY", "approaches": output,
            "new_events_emitted": 0, "runtime_enabled": False, "can_install": False}
