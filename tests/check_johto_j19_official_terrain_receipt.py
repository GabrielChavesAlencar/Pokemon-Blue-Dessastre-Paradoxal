"""Read-only J16/J19 author terrain witness, with no campaign activation."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "regions"))
from johto_j19_dry_candidates import PBS_MEMBER, inspect_candidates
from johto_j19_approach_candidates import inspect_approaches
from johto_j19_terrain_semantics import audit as audit_semantics, SCRIPT_BYTES
from johto_j19_mapid_bindings import AUTHOR_SHA256, LEDGER_COMMIT, bindings_from_reviewed_ledger
from server.ruby_marshal import RubyObject, loads, text

SIZE = 8_330_075
PREFIX = "Remastered Kanto Johto Map Pack/Data/"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def archive_member(tool, archive, path):
    completed = subprocess.run([tool, "x", "-so", "-bd", "-y", "-spd", str(archive), path],
                               check=True, capture_output=True, timeout=40)
    if not 0 < len(completed.stdout) <= 2 * 1024 * 1024:
        raise ValueError("Missing or oversized data member: " + path)
    return completed.stdout


def member(tool, archive, name):
    return archive_member(tool, archive, PREFIX + name)


def receipt(archive, ledger, tool, *, inspect_dry=False, native_engine=None, approaches=False):
    archive = archive.resolve(strict=True)
    if not archive.is_file() or archive.stat().st_size != SIZE or sha(archive.read_bytes()) != AUTHOR_SHA256:
        raise ValueError("Unexpected source bytes; do not substitute archive")
    bindings = bindings_from_reviewed_ledger(ledger.read_bytes())
    info = loads(member(tool, archive, "MapInfos.rxdata"))
    palettes = loads(member(tool, archive, "Tilesets.rxdata"))
    if type(info) is not dict or type(palettes) is not list:
        raise ValueError("Unexpected author map index or palettes")
    witnessed, rooms = [], {}
    for b in bindings:
        name = f"Map{b.source_id:03d}.rxdata"
        raw = member(tool, archive, name)
        if sha(raw) != b.source_sha256:
            raise ValueError("Author map differs from the pinned ledger: " + name)
        room = loads(raw)
        record = info.get(b.source_id)
        if (not isinstance(room, RubyObject) or room.name != "RPG::Map"
                or not isinstance(record, RubyObject) or record.name != "RPG::MapInfo"
                or not 0 < b.source_tileset < len(palettes) or not isinstance(palettes[b.source_tileset], RubyObject)
                or palettes[b.source_tileset].name != "RPG::Tileset" or room.attrs.get("@tileset_id") != b.source_tileset
                or type(room.attrs.get("@events")) is not dict or room.attrs["@events"] != {}):
            raise ValueError("Unexpected authored index, tileset or campaign event bytes: " + name)
        width, height = room.attrs.get("@width"), room.attrs.get("@height")
        if (type(width) is not int or type(height) is not int or width <= 0 or height <= 0 or width * height > 250_000
                or not text(record.attrs.get("@name")).strip()):
            raise ValueError("Unexpected source map dimensions or identity: " + name)
        rooms[b.role] = room
        witnessed.append({"role": b.role, "source_id": b.source_id, "stable_id": b.map_id, "source_sha256": b.source_sha256,
                          "tileset": b.source_tileset, "width": width, "height": height, "event_count": 0})
    report = {
        "status": "JOHTO_J16_J19_OFFICIAL_TERRAIN_ONLY",
        "ledger_commit": LEDGER_COMMIT,
        "source_sha256": AUTHOR_SHA256,
        "terrain": witnessed,
        "campaign_inputs_not_in_archive": [
            "composed J16/J19 native map event overlays and their staged SHA256 receipt",
            "reviewed per-map owner/source identity and physical endpoint/passability evidence",
            "Ice Depths authored metadata plus exact pending runtime registration bytes and independent digest",
            "legacy detached proof if it is the chosen input: johto-stage.json, MapInfos, Tilesets, selected maps, effective target inventory",
        ],
        "runtime_enabled": False,
        "can_install": False,
    }
    if inspect_dry or native_engine is not None or approaches:
        report["dry_geometry"] = inspect_candidates(bindings, rooms, palettes,
                                                    archive_member(tool, archive, PBS_MEMBER))
    if native_engine is not None:
        with native_engine.open("rb") as engine:
            scripts = engine.read(SCRIPT_BYTES + 1)
        report["cave_terrain_semantics"] = audit_semantics(rooms, palettes, scripts, report["dry_geometry"])
    if approaches:
        report["local_approaches"] = inspect_approaches(rooms, palettes, bindings, report["dry_geometry"])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--dry-candidates", action="store_true")
    parser.add_argument("--native-engine-scripts", type=Path)
    parser.add_argument("--approach-candidates", action="store_true")
    args = parser.parse_args()
    tool = shutil.which("7zz") or shutil.which("7z")
    if tool is None:
        parser.exit(1, "Missing installed 7-Zip tooling; no fallback download.\n")
    try:
        result = receipt(args.archive, args.ledger, tool, inspect_dry=args.dry_candidates,
                         native_engine=args.native_engine_scripts, approaches=args.approach_candidates)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Johto author-source witness failed ({exc if isinstance(exc, ValueError) else type(exc).__name__}); no fallback or staging.\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
