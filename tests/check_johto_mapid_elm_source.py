"""Touch only the pinned author exterior and tracked legacy Elm event recipes."""
import argparse
import json
from pathlib import Path
import shutil
import sys

from check_johto_j19_official_terrain_receipt import AUTHOR_SHA256, SIZE, member
from check_johto_j20d_gatehouse_donor import LEDGER_SHA, sha
from johto_j19_dry_candidates import _surface, _table
from johto_mapid_elm_activation import LAB, TOWN, propose
from server.ruby_marshal import loads, text


def verify(archive, ledger, tool):
    if (archive.is_symlink() or ledger.is_symlink() or not archive.is_file()
            or archive.stat().st_size != SIZE or sha(archive.read_bytes()) != AUTHOR_SHA256
            or not ledger.is_file() or ledger.stat().st_size > 65536 or sha(ledger.read_bytes()) != LEDGER_SHA):
        raise ValueError("Native Elm investigation requires the exact authorized input")
    rows = json.loads(ledger.read_text())["maps"]
    town, = (row for row in rows if row["source_id"] == 79)
    if town["id"] != 1002 or any("elm" in row["title"].lower() for row in rows):
        raise ValueError("Unexpected role; do not guess about Elm lab")
    raw = member(tool, archive, "Map079.rxdata")
    town_row = loads(member(tool, archive, "MapInfos.rxdata"))[79]
    room = loads(raw)
    if (sha(raw) != town["sha256"] or text(town_row.attrs["@name"]).strip() != town["title"]
            or room.attrs["@tileset_id"] != town["tileset"]):
        raise ValueError("Native New Bark provenance changed")
    pal = loads(member(tool, archive, "Tilesets.rxdata"))
    shape, tiles = _table(room.attrs["@data"], 3)
    dry = _surface(room, pal)
    _, flags = _table(pal[town["tileset"]].attrs["@passages"], 1)
    _, tags = _table(pal[town["tileset"]].attrs["@terrain_tags"], 1)
    _, priorities = _table(pal[town["tileset"]].attrs["@priorities"], 1)
    out = {}
    for name, (x,y) in {"legacy_entry": (5,21), "legacy_return_floor": (5,22),
                         "trusted_travel_arrival": (13,35)}.items():
        w,h,layers = shape
        out[name] = {"point": [x,y], "dry": dry.dry_mask.get((x,y)),
                     "layers": [[t,flags[t],tags[t],priorities[t]]
                                for t in (tiles[x+w*(y+h*z)] for z in range(layers))]}
    root = Path(__file__).resolve().parents[1]
    warps = json.loads((root/"data/regions/johto-stage07-warps.json").read_text(encoding="utf8"))
    story = json.loads((root/"data/regions/johto-stage08-story.json").read_text(encoding="utf8"))
    proposal = propose(warps, story, {TOWN: 1002})
    for changes in ({TOWN:674,LAB:676}, {TOWN:1002,LAB:1002}):
        try:
            propose(warps, story, changes)
        except ValueError:
            pass
        else:
            raise AssertionError("Historical alias or owner conflict accepted")
    try:
        propose(warps, story, {TOWN:1002}, lab_bytes=b"not a map", approved_existing_role={})
    except ValueError:
        pass
    else:
        raise AssertionError("Fabricated Elm room accepted")
    try:
        propose(warps, story, {TOWN:1002, LAB:1900}, lab_bytes=b"no reviewed generated artifact",
                approved_existing_role={"provenance":"BLUE_AUTHORED_ELM_PINNED_QA_REGENERATED"},
                regeneration_review_digest="0"*64)
    except ValueError:
        pass
    else:
        raise AssertionError("Unsigned regeneration or fixture ID self-approved")
    return {"marker":"JOHTO_ELM_MAPID_SOURCE_SEALED", "registry_roles":len(rows),
            "map":town["id"],"dimensions":shape, "exterior_not_approved_coordinates":out, **proposal}

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--archive",type=Path,required=True)
    parser.add_argument("--ledger",type=Path,required=True)
    a=parser.parse_args()
    tool=shutil.which("7z") or shutil.which("7zz")
    if not tool:
        sys.exit("7-Zip needed")
    print(json.dumps(verify(a.archive,a.ledger,tool),separators=(",",":")))
