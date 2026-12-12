"""Galar approved-art opening topology; detached structural RMXP fixture only."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import sys

from galar_postwick_pilot import ROOT, check, loads, map_bytes, table_values

PINS = {
    7000: ("11-postwick-v3", "1fd124dbb19f609bf82f3960990b763130a19f58",
           "a54a6d89f041306fee74028ce673cb916eb1a5202c0bbbdb6745ddae95149f20",
           (51, 33), "postwick", "V3"),
    7011: ("01-rota-01-v2", "f53b138f5bc0026f9d34a9ecf6d007824f417452",
           "f810e481f2ee6fd3c055f4d1110af0ee99edd438e8c33edd728551e3cebfc500",
           (30, 26), "route_01", "V2"),
    7001: ("12-wedgehurst-v1", "8d9e4903441b3a8f1420c6cff8833a26daee12f3",
           "f394fd7299782444f50764df69b0c0e388aa8ed6ce308832d82895d75a8c439b",
           (56, 47), "wedgehurst", "V1"),
}
ORDER = (7000, 7011, 7001)
RECORDS = [(7000, "North", 32, 7011, "South", 14), (7011, "North", 17, 7001, "South", 16)]
CAP = {7000: {(32, 0)}, 7011: {(14, 25), (17, 0)}, 7001: {(16, 46)}}
SEALED = [(7000, 0, 30), (7001, 55, 5)]
OLD = [(7000, 25, 0), (7001, 16, 29), (7001, 11, 11)]
START = (7000, 42, 16)  # QA survey point near the new yard, not an NPC coordinate.
END = (7001, 16, 42)  # QA survey point on the road at the new station frontage.
ROAD, WALL = 490, 809
PLACEHOLDER_TILESET = 1  # no donor atlas attached; the output must not be installed
DIRS = ((1, 0), (0, 1), (-1, 0), (0, -1))
MARKER = "MAPID_GALAR_APPROVED_B01_TOPOLOGY_STRUCTURAL_OK"


def geometry(base):
    out = {}
    for mid, (stem, gitblob, art_hash, size, _, rev) in PINS.items():
        raw = (base / f"{stem}.json").read_bytes()
        blob = __import__("hashlib").sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        check(blob == gitblob, f"unexpected geometry revision for Map{mid}")
        d = json.loads(raw)
        check(d["schema"] == "mapid-arquivo-geometria-visual-v1" and d["tile_px"] == 32
              and tuple(d["dimensoes_grade"]) == size
              and tuple(d["resolucao_px"]) == tuple(32 * n for n in size)
              and d["versao_visual"] == rev and d["integrado"] is False
              and d["apenas_geometria_visual"] is True and d["sha256_imagem"] == art_hash,
              f"geometry identity differs for Map{mid}")
        art = (base / f"{stem}.png").read_bytes()
        check(sha256(art).hexdigest() == art_hash, f"approved art differs for Map{mid}")
        out[mid] = d["geometria"]
    return out


def registry():
    data = ROOT / "qa" / "mapid_lab"
    reg = json.loads((data / "extended_registry.json").read_bytes())
    cand = json.loads((data / "galar_lab_candidate.json").read_bytes())
    check(cand["owner"] == "galar" and reg["schema"] == "blue-mapid-lab-extended-v1", "wrong registry")
    for mid, (_, _, _, _, slug, _) in PINS.items():
        key = f"galar:swsh:{slug}"
        rows = [r for r in cand["maps"] if r["id"] == mid or r["key"] == key]
        check(len(rows) == 1 and (rows[0]["key"], rows[0]["id"], rows[0]["state"])
              == (key, mid, "reference_only"), f"changed candidate identity {mid}")
        owners = [k for k, row in reg["maps"].items() if row["id"] == mid]
        r = reg["maps"][key]
        check(owners == [key] and r["owner"] == "galar" and r["state"] == "reserved",
              f"changed ownership for {mid}")


def centerline(points):
    """Deterministic four-neighbor projection of the approved visual centerline."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        count = max(abs(x1-x0), abs(y1-y0))
        if not count:
            continue
        prev = (x0, y0)
        yield prev
        for i in range(1, count + 1):
            nxt = (round(x0 + i * (x1-x0) / count), round(y0 + i * (y1-y0) / count))
            if prev[0] != nxt[0] and prev[1] != nxt[1]:
                yield (nxt[0], prev[1])
            yield nxt
            prev = nxt


def terrain(d):
    r = d[7011]
    w, h = PINS[7011][3]
    check(len(r["rows"]) == h and all(len(s) == w and set(s) <= set("BPRG.") for s in r["rows"]),
          "invalid Route1 marker grid")
    for side, cap, walk, dest in (("south", [14,25], [14,24], 7000), ("north", [17,0], [17,1], 7001)):
        check(r["approaches"][side] == {"to": dest, "walk": walk, "cap": cap, "enabled": False}
              and r["rows"][cap[1]][cap[0]] == "B" and r["rows"][walk[1]][walk[0]] == "P",
              "Route1 approved cap/stand differs")
    paths = {7011: {(x,y) for y,row in enumerate(r["rows"]) for x,c in enumerate(row) if c=="P"}}
    grass = {(x,y) for y,row in enumerate(r["rows"]) for x,c in enumerate(row) if c=="G"}
    check(len(paths[7011]) == 76 and len(grass) == 42 and not paths[7011] & grass,
          "approved dry/grass markers differ")
    check(d[7000]["scene_role_positions"] == "Rota 1:32,0;Slumbering Weald:0,30"
          and d[7001]["scene_role_positions"] == "Rota 1:16,46;Rota 2:55,5",
          "approved town frontier anchors differ")
    for mid in (7000, 7001):
        w, h = PINS[mid][3]
        buildings = {(x,y) for _, left, top, cols, rows, _ in d[mid]["site_footprints"]
                     for x in range(left, left+cols) for y in range(top, top+rows)}
        paths[mid] = {(x,y) for line in d[mid]["roads"] for x,y in centerline(line)
                      if 0 < x < w-1 and 0 < y < h-1 and (x,y) not in buildings}
    for mid, cells in paths.items():
        cells.update(CAP[mid])
    return paths, grass


def prove(paths):
    borders = set()
    for mid, cells in paths.items():
        w,h = PINS[mid][3]
        for x,y in cells:
            check(0 <= x < w and 0 <= y < h, "off-map walkable point")
            if x in (0,w-1) or y in (0,h-1):
                borders.add((mid,x,y))
    check(borders == {(mid,x,y) for mid,cells in CAP.items() for x,y in cells},
          "unexpected or missing perimeter cap")
    check(all((x,y) not in paths[mid] for mid,x,y in SEALED+OLD), "closed or legacy point open")
    edges = {}
    for a, north, x, b, south, nx in RECORDS:
        check((north,south) == ("North","South"), "invalid directional record")
        by = PINS[b][3][1] - 1
        check((x,1) in paths[a] and (nx,by-1) in paths[b], "unreachable reciprocal standing tile")
        edges[(a,x,0)] = (b,nx,by)
        edges[(b,nx,by)] = (a,x,0)
    check(set(edges) == borders, "border is not an owned connection")

    def route(start, goal):
        queue = deque([start])
        prior = {start: None}
        check(start[1:] in paths[start[0]] and goal[1:] in paths[goal[0]], "survey point blocked")
        while queue and goal not in prior:
            cur = queue.popleft()
            mid,x,y = cur
            nxts = [(mid,x+dx,y+dy) for dx,dy in DIRS if (x+dx,y+dy) in paths[mid]]
            if cur in edges:
                nxts.append(edges[cur])
            for n in nxts:
                if n not in prior:
                    prior[n] = cur
                    queue.append(n)
        check(goal in prior, "first corridor is disconnected")
        seq = [goal]
        while seq[-1] != start:
            seq.append(prior[seq[-1]])
        return seq[::-1]

    there, back = route(START, END), route(END, START)
    order = lambda seq: tuple(p[0] for i,p in enumerate(seq) if i == 0 or seq[i-1][0] != p[0])
    check(order(there) == ORDER and order(back) == ORDER[::-1] and len(there) == len(back),
          "route is not the correct reciprocal corridor")
    check(len(route((7011,14,24),(7011,17,1)))-1 == 26, "Route1 dry course no longer agrees")
    return there, back


def compile_fixture(base, output):
    registry()
    design = geometry(base)
    paths, grass = terrain(design)
    there, back = prove(paths)
    for mid,x,y in SEALED:
        bad = {m: set(cells) for m,cells in paths.items()}
        bad[mid].add((x,y))
        try:
            prove(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("unexpected cap not rejected")
    check(not output.exists() and output.parent.is_dir() and not output.resolve().is_relative_to(ROOT),
          "use a clean runner scratch directory outside the repository")
    output.mkdir()
    proof = {"marker": MARKER, "proof_scope": "detached_structural_only",
             "fixture_tileset_placeholder": PLACEHOLDER_TILESET,
             "game_exe": False, "mounted_in_installer": False,
             "story_events_active": 0, "encounters_active": 0, "save_operations": 0,
             "connections_proposed": RECORDS, "there": there, "back": back,
             "sealed_negative_checks": len(SEALED),
             "route01_grass_reference_cells": len(grass), "maps": []}
    for mid in ORDER:
        w,h = PINS[mid][3]
        cells = [ROAD if (x,y) in paths[mid] else WALL for y in range(h) for x in range(w)] + [0]*(2*w*h)
        raw = map_bytes(w,h,cells,PLACEHOLDER_TILESET)
        item = loads(raw)
        dims, actual = table_values(item.attrs["@data"])
        check(item.name == "RPG::Map" and dims == (3,w,h,3) and list(actual) == cells and
              item.attrs["@events"] == {} and item.attrs["@encounter_list"] == [], "failed binary roundtrip")
        (output / f"DETACHED-Map{mid}.rxdata").write_bytes(raw)
        proof["maps"].append({"id": mid, "width": w, "height": h, "walkable_fixture_cells": len(paths[mid]),
                              "sha256": sha256(raw).hexdigest(), "approved_reference_png": PINS[mid][2]})
    (output / "receipt.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
    print(f"{MARKER} maps={len(ORDER)} reciprocal_seams={len(RECORDS)} "
          f"steps_each_way={len(there)-1} grass_candidates={len(grass)} events=0 native=false installed=false")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: script.py <pinned archive exterior directory> <new detached output>")
    compile_fixture(Path(sys.argv[1]), Path(sys.argv[2]))
