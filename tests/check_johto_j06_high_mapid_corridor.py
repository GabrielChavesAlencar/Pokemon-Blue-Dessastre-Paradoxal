"""Dry terrain path evidence for the exact archived New Bark–Violet corridor."""
import argparse
from collections import deque
import json
from pathlib import Path
import shutil

from check_johto_j19_official_terrain_receipt import AUTHOR_SHA256, LEDGER_COMMIT, SIZE, archive_member, member
from check_johto_j20d_gatehouse_donor import LEDGER_SHA, sha
from johto_j19_dry_candidates import PBS_MEMBER, DIRECTIONS, _author_edges, _step, _surface, edge_witnesses
from server.ruby_marshal import RubyObject, loads, text

CORRIDOR = ((79, 1002), (104, 1026), (80, 1003), (105, 1027), (106, 1028), (81, 1004))
WORLD_START = (79, (13, 35))  # Authenticated travel arrival, no story state inferred.
INDEX = {source: rank for rank, (source, _) in enumerate(CORRIDOR)}
MAPID = dict(CORRIDOR)


def path_to(parents, end):
    visited = []
    while end is not None:
        visited.append([MAPID[end[0]], *end[1]])
        end = parents[end]
    return list(reversed(visited))


def route(surfaces, authored):
    links, observed = {}, []
    for (source, dest_id), (target, target_id) in zip(CORRIDOR, CORRIDOR[1:]):
        matched = []
        for a, sa, oa, b, sb, ob in authored:
            if (b, a) == (source, target):
                a, sa, oa, b, sb, ob = b, sb, ob, a, sa, oa
            if (a, b) == (source, target):
                matched.append((sa, oa, sb, ob))
        if len(matched) > 1:
            raise ValueError("Ambiguous author PBS seam")
        cells = edge_witnesses(surfaces[source], matched[0][0], matched[0][1],
                               surfaces[target], matched[0][2], matched[0][3]) if matched else []
        for s in cells:
            left, right = (source, s["border_a"]), (target, s["border_b"])
            links.setdefault(left, []).append(right)
            links.setdefault(right, []).append(left)
        observed.append({"from": dest_id, "to": target_id, "pbs_edge": matched[0] if matched else None,
                         "dry_seams": len(cells)})
    if WORLD_START[1] not in surfaces[WORLD_START[0]].dry_mask:
        raise ValueError("The exact travel start is not a conservative dry tile")

    parents = {WORLD_START: None}
    queue = deque([WORLD_START])
    max_seen, finish = WORLD_START, None
    while queue:
        here = queue.popleft()
        mid, xy = here
        surface = surfaces[mid]
        if INDEX[mid] > INDEX[max_seen[0]]:
            max_seen = here
        width, height = surface.size
        if mid == CORRIDOR[-1][0] and 2 <= xy[0] < width-2 and 2 <= xy[1] < height-2:
            finish = here
            break
        neighbors = list(links.get(here, ()))
        for direction in DIRECTIONS:
            step = _step(surface, xy, direction)
            if step is not None:
                neighbors.append((mid, step))
        for nxt in neighbors:
            if nxt not in parents:
                parents[nxt] = here
                queue.append(nxt)
    full = path_to(parents, finish or max_seen)
    # Traversal steps are reciprocal by construction. Verify with actual reverse edges.
    for (a, ax, ay), (b, bx, by) in zip(full, full[1:]):
        sa, sb = (source_id for mid in (a, b) for source_id, stable in CORRIDOR if stable == mid)
        if sa == sb:
            if not any(_step(surfaces[sb], (bx, by), side) == (ax, ay) for side in DIRECTIONS):
                raise ValueError("Non-reversible terrain step")
        elif (sa, (ax, ay)) not in links.get((sb, (bx, by)), ()):
            raise ValueError("Non-reversible source border")
    return {"full_dry_path": finish is not None, "map_steps": len(full)-1,
            "most_advanced_from_exact_travel_start": MAPID[max_seen[0]],
            "matched_edges": observed, "route_trace": full, "reverse_checked": True}


def verify(archive, ledger, tool):
    if (not archive.is_file() or archive.is_symlink() or archive.stat().st_size != SIZE
            or sha(archive.read_bytes()) != AUTHOR_SHA256 or not ledger.is_file()
            or ledger.is_symlink() or ledger.stat().st_size > 64 * 1024):
        raise ValueError("The exact reviewed archive and ledger are required")
    raw = ledger.read_bytes()
    if sha(raw) != LEDGER_SHA:
        raise ValueError("Approved region ledger mismatch")
    rows = {row["source_id"]: row for row in json.loads(raw)["maps"]}
    infos = loads(member(tool, archive, "MapInfos.rxdata"))
    palettes = loads(member(tool, archive, "Tilesets.rxdata"))
    surfaces = {}
    for source, stable in CORRIDOR:
        row = rows[source]
        raw = member(tool, archive, f"Map{source:03d}.rxdata")
        obj, info = loads(raw), infos[source]
        if (row["id"] != stable or sha(raw) != row["sha256"] or not isinstance(info, RubyObject)
                or info.name != "RPG::MapInfo" or text(info.attrs.get("@name")).strip() != row["title"]
                or obj.attrs.get("@tileset_id") != row["tileset"]):
            raise ValueError("Native terrain ownership changed")
        surfaces[source] = _surface(obj, palettes)  # Reject overlay and any event bytes.
    paths = route(surfaces, _author_edges(archive_member(tool, archive, PBS_MEMBER)))
    return {"marker": "JOHTO_J06_MAPID_CORRIDOR_TERRAIN_ONLY", "ledger_commit": LEDGER_COMMIT,
            "author_sha256": AUTHOR_SHA256, "maps_verified": len(surfaces),
            **paths, "campaign_gates_opened": 0, "writes": 0}


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--archive", type=Path, required=True)
    args.add_argument("--ledger", type=Path, required=True)
    inputs = args.parse_args()
    tool = shutil.which("7z") or shutil.which("7zz")
    if not tool:
        raise SystemExit("7-Zip missing")
    print(json.dumps(verify(inputs.archive, inputs.ledger, tool), separators=(",", ":")))
