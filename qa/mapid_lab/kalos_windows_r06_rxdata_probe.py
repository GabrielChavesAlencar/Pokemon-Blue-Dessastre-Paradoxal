"""Encode R06 QA maps with the project's RGSS serializer. No mount, compile, or installer."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

from PIL import Image

import kalos_windows_r06_cross_approval as source

def vector(values, cls):
    return cls("Table", struct.pack("<5i", 1, len(values), 1, 1, len(values)) +
               struct.pack(f"<{len(values)}H", *values))

def file(out, name, raw, reader=None, expected=None):
    p = out / name
    with p.open("xb") as f:
        f.write(raw)
    check = p.read_bytes()
    source.require(check == raw, "output bytes changed")
    if reader is not None:
        source.require(reader(check) == expected, "native encoding roundtrip changed")
    return sha256(check).hexdigest()

def main(visual, out):
    source.require(visual.is_dir() and out.is_dir() and not list(out.iterdir()), "owned empty scratch required")
    root = Path.cwd()
    pinned = root / "kalos-provenance"
    source.pin(pinned, source.PIN)
    source.pin(root / "proven-r05", source.GOLDEN)
    sys.path[:0] = [str(pinned / "qa/kalos_fossil_windows"), str(pinned / "scripts/regions"), str(pinned)]
    import kalos_opening_bundle as bundle
    import kalos_camphrier as camphrier
    source.require(Path(bundle.__file__).resolve().is_relative_to(pinned), "unexpected serializer")
    src = source.read_json(root)
    dry = source.floors(src)
    source.validate_authored(src, dry, bundle, camphrier)
    events, edges = source.project(source.PAIRS, dry, bundle, camphrier)
    source.paths(source.PAIRS, dry, events)
    # These slots belong to a standalone QA witness, not the game's palette.
    sheets = [None]
    rows = []
    for mid, (width, height) in sorted(source.DIMS.items()):
        grid = json.loads((visual / f"{mid}-grid.json").read_text(encoding="utf-8"))
        cell_rows, roles = grid["rows"], grid["roles"]
        source.require(grid["map_id"] == mid and len(cell_rows) == height and
                       len(roles) > 0 and set(roles) <= {"known_dry", "not_attested_dry"} and
                       all(len(row) == width for row in cell_rows), "staged geometry drift")
        for y, line in enumerate(cell_rows):
            for x, v in enumerate(line):
                source.require(type(v) is int and 0 <= v < len(roles) and
                               (roles[v] == "known_dry") == ((x, y) in dry[mid]), "staged passability drift")
        art_h = 32 * ((len(roles) + 7) // 8)
        source.require(art_h <= 16640, "larger than prior verified Windows atlas")
        full = Image.new("RGBA", (256, art_h))
        for i in range((len(roles) + 1023) // 1024):
            with Image.open(visual / f"{mid}-{i}.png") as page:
                source.require(page.size == (256, min(4096, art_h - i * 4096)), "bad atlas page")
                full.paste(page, (0, i * 4096))
        name = f"QA_Kalos_R06_{mid}"
        full.save(out / f"{name}.png")
        with Image.open(out / f"{name}.png") as reloaded:
            source.require(reloaded.convert("RGBA").tobytes() == full.tobytes(), "atlas merge drift")
        passage = [15] * 384 + [0 if r == "known_dry" else 15 for r in roles]
        slots = len(sheets)
        table = bundle.RubyData
        sheet = bundle.ruby("RPG::Tileset", id=slots, name=name.encode(), tileset_name=name.encode(),
                            autotile_names=[b""] * 7, panorama_name=b"", panorama_hue=0,
                            fog_name=b"", fog_hue=0, fog_opacity=64, fog_blend_type=0,
                            fog_zoom=200, fog_sx=0, fog_sy=0, battleback_name=b"",
                            passages=vector(passage, table), priorities=vector([5] + [0] * (len(passage) - 1), table),
                            terrain_tags=vector([0] * len(passage), table))
        sheets.append(sheet)
        layout = {"local_tile_slots": [[v + 384 for v in row] for row in cell_rows]}
        obj, decoded_dry = bundle.native_map(layout, (
            slots, sheet.attrs["@passages"].data, len(passage),
            set(range(384, len(passage))), "", sheet.attrs["@terrain_tags"],
        ))
        source.require(decoded_dry == dry[mid], "RGSS passability differs from approved witness")
        obj.attrs["@events"] = events[mid]
        blob = bundle.serialize(obj, bundle.EVENT_CLASSES)
        rows.append({"id": mid, "slot": slots, "dry": len(decoded_dry), "atlas_height": art_h,
                     "map_sha256": file(out, f"QA_Map{mid}.rxdata", blob, bundle.loads, obj)})
    palette_hash = file(out, "QA_Tilesets.rxdata", bundle.serialize(sheets), bundle.loads, sheets)
    source.require(len(edges) == 10 and sum(e[-1] for e in edges) == 1, "wrong event seal")
    old = {p for p in dry[5022] if p[0] < 33 and p[1] < 22}
    source.require(not old and (31, 14) not in dry[5022] and (76, 58) in dry[5022],
                   "unexpected old Camphrier footprint relation")
    print("MAPID_WINDOWS_KALOS_R06_QA_RXDATA_OK " + json.dumps({
        "standalone_maps": rows, "palette_sha256": palette_hash, "event_directions": len(edges),
        "old_camphrier_dry_overlap": len(old), "approved_r05_spawn": [76, 58],
        "game_touched": False, "mounted": False, "compiled": False, "native": False,
        "missing": ["append-safe overlay on proven R05", "other outgoing links and actors",
                    "native encounters and terrain behavior", "native disposable Continue and keeper"],
    }, sort_keys=True))

if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
