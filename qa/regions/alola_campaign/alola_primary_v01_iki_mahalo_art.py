"""Geometry preflight only: no transfers, actors, installation or save writes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alola_primary_v01_opening import OUTSIDE_SHEET, connected, dry, masks, need
from server.ruby_marshal import loads


BASE = Path(__file__).resolve().parent / "primary_v01"
PIN = {
    6000: ("badc4b67a01ab4180032979116e954e767e37ff10c1cfca334faa15b1abc5106", (40, 38)),
    6028: ("a6ec5a0d8ae4a9b32d92061b3c6a22f33409ff7236151ccf3d040fa94e528890", (55, 39)),
}
# Edge, reciprocal landing pad, arrival facing. Ruins remains closed.
EDGES = {
    6000: [((30, 37), (30, 36), 8), ((17, 0), (17, 1), 2)],
    6028: [((12, 38), (12, 37), 8), ((12, 0), (12, 1), 2),
           ((41, 38), (41, 37), 8), ((41, 0), (41, 1), 2)],
}

def verified_matrix(map_id):
    path = BASE / f"map{map_id}_usum_v01.json"
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    digest, (w, h) = PIN[map_id]
    need(sha256(raw).hexdigest() == digest, f"Map{map_id}: approved artwork hash changed")
    matrix = json.loads(raw)
    need(matrix["map_id"] == map_id and matrix["size"] == [w, h] and
         matrix["tileset_sha256"] == OUTSIDE_SHEET and matrix["tile_px"] == 32 and
         matrix["functional_transfers"] is False and matrix["collisions_validated_in_engine"] is False,
         f"Map{map_id}: not the approved visual matrix")
    l = matrix["layers"]
    need(len(l) == 3 and all(len(row) == w*h and all(type(t) is int and (t == 0 or (map_id == 6028 and t == 48) or 384 <= t < 2392)
         for t in row) for row in l), f"Map{map_id}: invalid visual layers")
    return matrix

def preflight(tiles, atlas, registry):
    from alola_primary_v01_iki_mahalo import native_empty
    need(sha256(atlas.read_bytes()).hexdigest() == OUTSIDE_SHEET, "wrong Kanto sheet")
    maps = json.loads(registry.read_text())["maps"].values()
    for mid in (6000, 6010, 6028, 6029):
        rows = [x for x in maps if x["id"] == mid]
        need(len(rows) == 1 and rows[0]["owner"] == "alola" and rows[0]["state"] == "reserved",
             f"Map{mid}: not a unique existing Alola owner")
    sheet = loads(tiles.read_bytes())[1]
    floor = {}
    for mid, rows in EDGES.items():
        matrix = verified_matrix(mid)
        l = matrix["layers"]
        w, _ = matrix["size"]
        floor[mid] = dry(native_empty(matrix,1),sheet)
        for (x,y),pad,facing in rows:
            stacked = [z[x+w*y] for z in l if z[x+w*y]]
            need(stacked and all(masks(sheet,'@passages',t)&15 == 0 and
                 masks(sheet,'@priorities',t) == 0 for t in stacked) and pad in floor[mid],
                 f"Map{mid}, ({x},{y}): obstructed edge or pad")
            print(f"Map{mid} edge {x},{y} tiles {stacked}; landing {pad}, facing {facing}")
    iki = connected((30,36),floor[6000])
    trail = connected((12,37),floor[6028])
    bridge = connected((41,37),floor[6028])
    need({(30,35),(30,18),(17,13),(7,12),(17,1)} <= iki, "Iki landmarks are split")
    need({(12,28),(12,1)} <= trail and {(41,20),(41,1)} <= bridge and not trail & bridge,
         "Mahalo is not two distinct dry sectors")
    print(f"ALOLA_IKI_MAHALO_ART_PREFLIGHT_ONLY Iki={len(iki)} trail={len(trail)} bridge={len(bridge)}")
    print("Mahalo sector seam must be explicit; Ruins 6029 remains closed. No native or campaign claim.")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for arg in ("tiles", "atlas", "registry"):
        p.add_argument(arg,type=Path)
    a=p.parse_args()
    preflight(a.tiles,a.atlas,a.registry)
