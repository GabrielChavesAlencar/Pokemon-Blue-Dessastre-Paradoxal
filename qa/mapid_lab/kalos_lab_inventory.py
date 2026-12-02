"""Count authored layout symbols, not documentation entries or playable maps."""
from hashlib import sha256
from inspect import signature
import json
from pathlib import Path
import re
import subprocess
import sys

SOURCE = "20205a1ef79766b783b72add9989741ad46c3888"
OPENING = ("QUARTO", "TERREO", "VANIVILLE", "R01", "AQUACORDE", "R02", "FLORESTA",
           "R03", "SANTALUNE", "CENTRO", "GINASIO")

def need(ok, message):
    if not ok:
        raise ValueError(message)

def main(root, out):
    need(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip() == SOURCE,
         "Incorrect immutable Kalos source")
    sys.path[:0] = [str(root / "scripts" / "regions"), str(root)]
    import kalos_opening_bundle as bundle
    need(Path(bundle.__file__).resolve().is_relative_to(root), "Kalos builder import escaped pinned checkout")
    flags = tuple(signature(bundle.opening_layouts).parameters)
    opening = bundle.opening_layouts()
    need(set(opening) == set(OPENING), "Pinned opening changed")
    layouts = bundle.opening_layouts(**dict.fromkeys(flags, True))
    inventory = set().union(*(set(bundle.opening_layouts(**{flag:True})) for flag in flags))
    need(set(layouts) == inventory and len(OPENING) < len(layouts) <= 1000,
         "Combined mode dropped or invented a geometry")
    order = (*OPENING, *sorted(set(layouts) - set(OPENING)))
    stats = []
    for name in order:
        need(re.fullmatch(r"[A-Z][A-Z0-9_]*", name), f"Invalid layout symbol: {name}")
        spec = layouts[name]
        rows = spec["local_tile_slots"]
        need(rows and rows[0] and all(len(row) == len(rows[0]) for row in rows),
             f"Invalid geometry dimensions: {name}")
        for row in rows:
            for cell in row:
                tiles = [cell] if type(cell) is int else cell
                need(isinstance(tiles, (list,tuple)) and 1 <= len(tiles) <= 3 and
                     all(type(tile) is int and 0 <= tile <= 65535 for tile in tiles) and any(tiles),
                     f"Invalid tile encoding: {name}")
        role = str(spec["kanto_map_role"])
        need(role.isdecimal() and int(role) > 0, f"Missing source palette role: {name}")
        stats.append({"symbol": name, "width": len(rows[0]), "height": len(rows),
                      "palette_role": role, "opening": name in opening,
                      "geometry_sha256": sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()})
    with out.open("x", encoding="utf-8") as f:
        json.dump({"source": SOURCE, "maps": stats, "reserved": 0, "mounted": 0}, f, indent=2)
    print("MAPID_KALOS_KLR01_AUTHORED_LAYOUTS_INVENTORIED", f"authored={len(stats)} opening=11 reserved=0 mounted=0")
    for s in stats:
        print("KALOS_LAYOUT", s["symbol"], s["width"], s["height"], s["palette_role"], s["geometry_sha256"])

    from registry import validate, reserve
    here = Path(__file__).resolve().parent
    registered = json.loads((here / "extended_registry.json").read_text(encoding="utf-8"))
    candidate = json.loads((here / "kalos_lab_candidate.json").read_text(encoding="utf-8"))
    need(candidate["source"] == SOURCE, "candidate source differs")
    validate(registered)
    expected = dict(registered, maps={k:v for k,v in registered["maps"].items() if v["owner"] != "kalos"})
    projected = []
    for item in stats:
        key = "kalos:xy:" + item["symbol"].lower()
        number = reserve(expected, key, "klr01:authored:" + item["geometry_sha256"])
        projected.append(dict(item, key=key, id=number))
    need(len(projected) == 165 and [m["id"] for m in projected] == list(range(5000,5165)),
         "Kalos reservations no longer occupy the exact established block")
    need(candidate["maps"] == projected and expected == registered, "canonical reservation or geometry mismatch")
    print("MAPID_KALOS_KLR02_165_AUTHORED_COLLISION_FREE_RESERVATIONS_OK", "reserved=165 opening=11 mounted=0")

if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
