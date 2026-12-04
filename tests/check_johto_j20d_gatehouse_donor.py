"""Read only exact author inputs for the existing Johto Route 35 gatehouse role."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unicodedata

from check_johto_j19_official_terrain_receipt import (
    AUTHOR_SHA256, LEDGER_COMMIT, PREFIX, SIZE, archive_member, member,
)
from johto_j19_dry_candidates import PBS_MEMBER, _author_edges, _surface
from server.ruby_marshal import RubyObject, loads, text


LEDGER_SHA = "d485fd0965d0d016882d40af522de167bd28a6e9c4976861440409ea788ca1a4"
PARK_CONTEXT = {114, 115, 116}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def flexible_title(title):
    return "".join(c for c in unicodedata.normalize("NFKD", title).casefold() if c.isalnum())


def audit(archive, ledger, tool):
    if (archive.is_symlink() or not archive.is_file()
            or archive.stat().st_size != SIZE or sha(archive.read_bytes()) != AUTHOR_SHA256):
        raise ValueError("Only the exact approved author archive may be inspected")
    if ledger.is_symlink() or not ledger.is_file() or ledger.stat().st_size > 64 * 1024:
        raise ValueError("Missing reviewed catalog")
    pinned = ledger.read_bytes()
    if sha(pinned) != LEDGER_SHA:
        raise ValueError("Wrong reviewed catalog digest")
    rows = json.loads(pinned)["maps"]
    if len(rows) != 74 or {row["source_id"] for row in rows} != set(range(79, 153)):
        raise ValueError("The authorized Johto role count must be exactly 74")
    index = loads(member(tool, archive, "MapInfos.rxdata"))
    palettes = loads(member(tool, archive, "Tilesets.rxdata"))
    if type(index) is not dict or type(palettes) is not list:
        raise ValueError("Malformed owner index or tileset catalog")
    edges = _author_edges(archive_member(tool, archive, PBS_MEMBER))
    scope_edges = [row for row in edges if row[0] in PARK_CONTEXT or row[3] in PARK_CONTEXT]
    mapped, close_roles, exact_candidates, other_gates, authored_transfers = {}, [], [], [], []
    files = [PREFIX + f"Map{row['source_id']:03d}.rxdata" for row in rows]
    with tempfile.TemporaryDirectory(prefix="johto-park-read-only-") as work:
        subprocess.run([tool, "x", "-bd", "-y", "-spd", "-o" + work, str(archive), *files],
                       capture_output=True, check=True, timeout=150)
        for row, name in zip(rows, files):
            source = row["source_id"]
            path = Path(work) / name
            if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= 2 * 1024 * 1024:
                raise ValueError("Invalid extracted terrain member: " + name)
            raw = path.read_bytes()
            if sha(raw) != row["sha256"]:
                raise ValueError("Unexpected donor member hash: " + name)
            room, info = loads(raw), index.get(source)
            if (not isinstance(room, RubyObject) or room.name != "RPG::Map"
                    or not isinstance(info, RubyObject) or info.name != "RPG::MapInfo"
                    or room.attrs.get("@tileset_id") != row["tileset"]
                    or text(info.attrs.get("@name")).strip() != row["title"]
                    or type(room.attrs.get("@events")) is not dict):
                raise ValueError("Native author index/geometry identity disagreement: " + name)
            events = room.attrs["@events"]
            parent = info.attrs.get("@parent_id")
            if type(parent) is not int:
                raise ValueError("Native source parent missing: " + name)
            label = flexible_title(row["title"])
            record = {"source_id": source, "stable_id": row["id"], "name": row["title"],
                      "parent_source_id": parent, "width": room.attrs["@width"], "height": room.attrs["@height"],
                      "tileset": row["tileset"], "events": len(events)}
            if "gate" in label or "reception" in label or "contest" in label:
                other_gates.append(record)
                if ("nationalpark" in label or "route35" in label or "contest" in label
                        or parent in PARK_CONTEXT):
                    exact_candidates.append(record)
            if source in PARK_CONTEXT or parent in PARK_CONTEXT:
                close_roles.append(record)
            if source in PARK_CONTEXT:
                surface = _surface(room, palettes)
                record["conservative_dry_cells"] = len(surface.dry_mask)
            mapped[source] = record
            if events:
                # Any unexpected event already contradicts the exact authorized
                # donor census; do not try to derive placements from it.
                authored_transfers.append(source)
    if authored_transfers:
        raise ValueError("Unexpected event-bearing donor source; manual source review needed")
    return {
        "status": "JOHTO_J20D_NATIONAL_PARK_GATEHOUSE_NOT_ESTABLISHED",
        "author_sha256": AUTHOR_SHA256, "ledger_sha256": LEDGER_SHA, "ledger_commit": LEDGER_COMMIT,
        "verified_exact_terrain_members": len(mapped),
        "maps_with_authored_events": len(authored_transfers),
        "park_context_and_children": close_roles,
        "named_or_parent_linked_gatehouse_candidates": exact_candidates,
        "other_named_gate_like_roles": other_gates,
        "incident_authored_pbs_border_edges": scope_edges,
        "gatehouse_is_approved": False, "can_attach_notice": False,
        "not_inferred": ["Gatehouse identity", "door points", "actor position", "native dry traversability"],
        "missing": [
            "Existing reviewed gatehouse identity: source archive/member, native MapInfos parent and central stable owner",
            "Reciprocal Route35 gatehouse doors with target, facing, trigger and dry approach/return reviewed on same binaries",
            "Existing decorative desk event name, ID, exact sprite and reviewed adjacent dry interaction tile",
        ],
        "new_reservations": 0, "map_mutations": 0,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--ledger", type=Path, required=True)
    ns = p.parse_args()
    tool = shutil.which("7zz") or shutil.which("7z")
    if not tool:
        p.exit(1, "Missing installed 7-Zip; do not substitute source.\n")
    print("JOHTO_J20D_PARK_GATEHOUSE_DONOR_AUDIT")
    print(json.dumps(audit(ns.archive, ns.ledger, tool), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
