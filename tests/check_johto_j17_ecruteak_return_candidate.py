"""Return-location planning only: no route, event, map or receipt is written."""
import argparse
from collections import deque
import json
from pathlib import Path
import shutil

from check_johto_j19_official_terrain_receipt import (
    AUTHOR_SHA256, LEDGER_COMMIT, SIZE, archive_member, member,
)
from check_johto_j20d_gatehouse_donor import LEDGER_SHA, sha
from johto_j19_dry_candidates import PBS_MEMBER, DIRECTIONS, _author_edges, _step, _surface, edge_witnesses
from server.ruby_marshal import RubyObject, loads, text

CITY = 84
NEAR_ROADS = {117, 118, 127}


def distances(surface, starts):
    measured = dict.fromkeys(starts, 0)
    queue = deque(starts)
    while queue:
        here = queue.popleft()
        for direction in DIRECTIONS:
            dest = _step(surface, here, direction)
            if dest is not None and dest not in measured:
                measured[dest] = measured[here] + 1
                queue.append(dest)
    return measured


def rank(surface, roads):
    # Need two distinct authored neighboring approaches so a secluded square
    # behind a future blockade cannot be inferred to be the city hub.
    if len(roads) < 2:
        return []
    reach = [distances(surface, starts) for starts in roads.values()]
    rows = []
    w, h = surface.size
    for x, y in set.intersection(*(set(w) for w in reach)):
        if not (3 <= x < w - 3 and 3 <= y < h - 3):
            continue
        square = [(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
        if not all(surface.dry_mask.get(tile) == 0 for tile in square):
            continue
        d = [w[(x, y)] for w in reach]
        rows.append((max(d), sum(d), y, x, d))
    rows.sort()
    return [{"tile": [x, y], "approach_dry_steps": dict(zip(roads, d))} for _, _, y, x, d in rows[:3]]


def inspect(archive, ledger, tool):
    if (not archive.is_file() or archive.is_symlink() or archive.stat().st_size != SIZE
            or sha(archive.read_bytes()) != AUTHOR_SHA256 or not ledger.is_file()
            or ledger.is_symlink() or ledger.stat().st_size > 64 * 1024):
        raise ValueError("Authorized author terrain inputs unavailable")
    raw = ledger.read_bytes()
    if sha(raw) != LEDGER_SHA:
        raise ValueError("Reviewed Johto catalog hash mismatch")
    rows = {a["source_id"]: a for a in json.loads(raw)["maps"]}
    infos = loads(member(tool, archive, "MapInfos.rxdata"))
    tiles = loads(member(tool, archive, "Tilesets.rxdata"))
    edges = _author_edges(archive_member(tool, archive, PBS_MEMBER))
    terrain = {}
    for mid in sorted(NEAR_ROADS | {CITY}):
        binding = rows[mid]
        content = member(tool, archive, f"Map{mid:03d}.rxdata")
        record = infos[mid]
        if (sha(content) != binding["sha256"] or not isinstance(record, RubyObject)
                or record.name != "RPG::MapInfo" or text(record.attrs.get("@name")).strip() != binding["title"]):
            raise ValueError("Map source ID/provenance mismatch")
        room = loads(content)
        if room.attrs.get("@tileset_id") != binding["tileset"]:
            raise ValueError("Native palette mismatch")
        terrain[mid] = _surface(room, tiles)  # rejects maps with any native events
    if (rows[CITY]["id"], rows[CITY]["title"]) != (1006, "Ecruteak City"):
        raise ValueError("Reviewed Ecruteak identity differs")
    approaches, witnesses = {}, {}
    for edge in edges:
        a, sa, oa, b, sb, ob = edge
        if b == CITY:
            a, sa, oa, b, sb, ob = b, sb, ob, a, sa, oa
        if a != CITY or b not in NEAR_ROADS:
            continue
        if b in witnesses:
            raise ValueError("Multiple authored road edges need separate review")
        cells = edge_witnesses(terrain[a], sa, oa, terrain[b], sb, ob)
        witnesses[b] = {"city_side": sa, "road_side": sb, "dry_mutual_seams": len(cells)}
        if cells:
            approaches[b] = list(dict.fromkeys(w["border_a"] for w in cells))
    candidates = rank(terrain[CITY], approaches)
    return {
        "status": "JOHTO_ECRUTEAK_GEOMETRIC_CANDIDATES_ONLY" if candidates else
                  "JOHTO_ECRUTEAK_NO_INDEPENDENT_DRY_CANDIDATE",
        "source_sha256": AUTHOR_SHA256, "ledger_commit": LEDGER_COMMIT,
        "owner_authored_city": {"source": 84, "stable_id": 1006, "size": terrain[CITY].size, "events": 0},
        "road_seams": witnesses, "candidates_not_approved": candidates,
        "requires": ["reviewed mounted Ecruteak event overlay proving unoccupied arrival and orientation",
                     "approved choice of common return, separate verified native Bell Tower roof and Whirl chamber",
                     "same-adventure durable Johto League receipt"],
        "return_binding_approved": False, "routes_enabled": 0, "files_written": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--ledger", required=True, type=Path)
    args = parser.parse_args()
    tool = shutil.which("7z") or shutil.which("7zz")
    if not tool:
        raise SystemExit("7-Zip required")
    print(json.dumps(inspect(args.archive, args.ledger, tool), indent=2, sort_keys=True))
