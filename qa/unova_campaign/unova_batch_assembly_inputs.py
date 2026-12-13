"""Prepare the 125 approved Unova assemblies; no runtime or map-writing."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from PIL import Image

ART = "docs/mapas-aprovados/unova"

def check(png, root, expected, dimensions):
    f = (root / png).resolve(strict=True)
    if not f.is_relative_to(root) or not f.is_file():
        raise ValueError("Missing or escaped image: " + png)
    if sha256(f.read_bytes()).hexdigest() != expected:
        raise ValueError("Image hash mismatch: " + png)
    with Image.open(f) as image:
        if image.format != "PNG" or list(image.size) != dimensions:
            raise ValueError("Image format or size mismatch: " + png)
        image.verify()
    return {"file": png, "sha256": expected, "size_px": dimensions,
            "fits_32px_grid": all(x % 32 == 0 for x in dimensions)}

def build(root):
    root = (root / ART).resolve(strict=True)
    initial = root / "lotes-iniciais"
    final = root / "interiores-lote-47-v1"
    first = json.loads((initial / "manifest.json").read_bytes())
    last = json.loads((final / "index.json").read_bytes())
    units = []
    for m in first["maps"]:
        files = [check(f["file"], initial, f["sha256"], f["dimensions_px"]) for f in m["art"]]
        if m["slug"] == "r01-v3":
            continue  # Also checked; archived alternate, not a second map.
        units.append({"group": m["section"], "slug": m["slug"], "name": m["title"],
                      "files": files, "geometry": m.get("geometry"), "mounted_here": False})
    for m in last["maps"]:
        f = m["png"]
        art = check(f["file"], final, f["sha256"], [f["width_px"], f["height_px"]])
        geometry = m["geometry"]
        if geometry:
            p = final / geometry["file"]
            if sha256(p.read_bytes()).hexdigest() != geometry["sha256"]:
                raise ValueError("Interior geometry mismatch: " + str(p))
        units.append({"group": "interiors_later", "slug": m["slug"], "name": m["title"],
                      "files": [art], "geometry": geometry, "mounted_here": False})
    groups = Counter(u["group"] for u in units)
    if len(units) != 125 or len({(u["group"],u["slug"]) for u in units}) != 125 or sorted(groups.values()) != [18,27,33,47]:
        raise ValueError(f"Unexpected inventory counts: {groups}")
    return {"assemblies": len(units), "groups": dict(groups), "mounted_by_inventory": 0,
            "tested_in_engine_by_inventory": 0, "units": units}

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive-checkout", type=Path, required=True)
    p.add_argument("--receipt", type=Path, required=True)
    a=p.parse_args()
    report=build(a.archive_checkout)
    a.receipt.write_text(json.dumps(report, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    print("UNOVA_125_VISUAL_ASSEMBLY_INPUTS_OK", report["groups"])
