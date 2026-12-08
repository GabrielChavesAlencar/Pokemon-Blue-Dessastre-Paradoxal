"""Prepare precisely one Galar seam for a detached scratch proof, never product."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory

import galar_b01c_corridor as c
import galar_postwick_pilot as p
import galar_route01 as r
import galar_wedgehurst as w

IDS = (7011,7001)
RECORD = [7011,"N",17,7001,"S",16]
LINE = b"7011,North,17,7001,South,16\n"
OPEN_TILE = 490  # existing Kanto road center; Route 1 walk proved it on Windows.
ENDPOINTS = [{"id":7011,"side":"N","walk":[17,1],"cap":[17,0],"expected_block":809,"open_tile":OPEN_TILE},
             {"id":7001,"side":"S","walk":[16,28],"cap":[16,29],"expected_block":808,"open_tile":OPEN_TILE}]
CLOSED = [[7000,0,18],[7000,25,0],[7011,14,25],[7001,19,0],[7001,11,11],[7023,13,17],[7023,14,3]]
VECTORS = {8:(0,-1),2:(0,1)}
MARKER = "MAPID_GALAR_B01C_ROUTE1_WEDGEHURST_DETACHED_SEAM_STATIC_OK"


def digest(raw):
    return sha256(raw).hexdigest()


def validate_plan(doc):
    expected = {"schema":"blue-mapid-galar-b01c-route1-wedgehurst-seam-v1","scope":"detached_scratch_only",
                "route":"route_1_wedgehurst","ids":list(IDS),"connection":RECORD,"enabled_in_product":False,
                "endpoints":ENDPOINTS,"keep_closed":CLOSED}
    p.check(doc == expected and doc["enabled_in_product"] is False,"out-of-scope seam, port or direction")


def walk_model(before,after,fixture):
    """Model only these two border cells; not a claim about native transfers."""
    walkable = {mid:set(fixture[mid][3])|{tuple(ENDPOINTS[i]["cap"])}
                for i,mid in enumerate(IDS)}
    closed = {(mid,x,y) for mid,x,y in CLOSED}
    cur = before
    marks = [cur]
    for d in (8,8,8,2,2,2):
        old,x,y = cur
        dx,dy = VECTORS[d]
        nxt = old,x+dx,y+dy
        if (old,x,y) == (7011,17,0) and d == 8:
            nxt = (7001,16,29)
        elif (old,x,y) == (7001,16,29) and d == 2:
            nxt = (7011,17,0)
        p.check(nxt not in closed and nxt[1:] in walkable[nxt[0]],"seam simulation hits a sealed tile")
        marks.append(nxt)
        cur = nxt
    p.check(marks[3] == after and marks[-1] == before,"reverse traversal lost reciprocal alignment")
    return marks


def project(doc,layout,base):
    validate_plan(doc)
    fixture,coord = c.fixtures(layout)
    p.check(set(base) == set(IDS),"a third map would be modified or an owned endpoint is missing")
    files = {}
    edits = []
    for e in doc["endpoints"]:
        mid = e["id"]
        original = base[mid]
        obj = p.loads(original)
        p.check(obj.name == "RPG::Map","not an RPG::Map fixture")
        props = obj.attrs
        w,h,authored,_,blocked,_ = fixture[mid]
        tid = props["@tileset_id"]
        cap = tuple(e["cap"])
        walk = tuple(e["walk"])
        facing = 8 if e["side"] == "N" else 2
        other = IDS[1-IDS.index(mid)]
        p.check(type(tid) is int and tid > 0 and coord[(mid,other)] == (walk,cap,facing)
                and cap in blocked and original == p.map_bytes(w,h,authored,tid),
                "pristine authored source hashes, layout, border or permissions have changed")
        w0,old = p.table_values(props["@data"])
        p.check(w0 == (3,w,h,3),"invalid terrain layers")
        x,y = cap
        pos = y*w+x
        p.check(old[pos] == e["expected_block"] and old[pos+w*h] == old[pos+2*w*h] == 0,
                "source cap not the reviewed vegetation tile")
        cells = list(old)
        cells[pos] = OPEN_TILE
        updated = p.map_bytes(w,h,cells,tid)
        decoded = p.loads(updated).attrs
        _,rev = p.table_values(decoded["@data"])
        p.check({i for i,(a,b) in enumerate(zip(old,rev,strict=True)) if a != b} == {pos}
                and rev[pos] == OPEN_TILE and
                all(decoded[k] == v for k,v in props.items() if k != "@data")
                and not decoded["@events"] and not decoded["@encounter_list"],
                "terrain patch changed more than its one owned ground tile")
        files[mid] = updated
        edits.append({"id":mid,"xy_layer":[x,y,0],"before":old[pos],"after":rev[pos],
                      "locked_sha256":digest(original),"proposed_sha256":digest(updated)})
    p.check(all(tuple(xy[1:]) in fixture[xy[0]][4] for xy in CLOSED),
            "unrelated forest, Route 2, Wedgehurst or station gates became unsealed")
    walk = walk_model((7011,17,1),(7001,16,28),fixture)
    return files,{"marker":MARKER,"maps_changed":edits,"candidate_connection":RECORD,
                  "hypothetical_waypoints":[list(a) for a in walk],"unrelated_caps_preserved":len(CLOSED),
                  "active_product_connections":0,"windows_native":False,"saves_changed":False}


def stage(game,output):
    """Emit detached maps and a named input for a future explicit native harness."""
    game = game.resolve(strict=True)
    output = output.resolve()
    p.check(not os.path.lexists(output) and output.parent.is_dir() and
            not output.is_relative_to(game) and not game.is_relative_to(output),
            "detached QA output must be new and outside the game")
    reg,catalog = (c.read_doc(name) for name in ("extended_registry.json","galar_lab_candidate.json"))
    c.s.validate_ids(reg,catalog)
    layout = c.layouts()
    check_ins = ("Data/MapInfos.rxdata","Data/Tilesets.rxdata","Data/map_connections.dat")
    old = {name:digest(p.safe_file(game,name,8_000_000)) for name in check_ins}
    connections = p.loads(p.safe_file(game,"Data/map_connections.dat",8_000_000))
    p.check(isinstance(connections,list) and all(isinstance(row,list) and len(row) == 6
            and not set(IDS)&{row[0],row[3]} for row in connections),
            "a candidate ID is already linked or compiled graph is ambiguous")
    with TemporaryDirectory(prefix=".route01-wedgehurst-",dir=output.parent) as temporary:
        work = Path(temporary)
        # Each stage fails closed on a map collision or a mismatched genuine
        # Kanto palette, uses only the installed art, and outputs no index.
        r.stage(game,work/"route1",layout[7011])
        w.stage(game,work/"wedgehurst",layout[7001])
        vanilla = {7011:(work/"route1/Map7011.rxdata").read_bytes(),
                   7001:(work/"wedgehurst/Map7001.rxdata").read_bytes()}
        attrs = p.loads(vanilla[7011]).attrs
        other = p.loads(vanilla[7001]).attrs
        p.check(attrs["@tileset_id"] == other["@tileset_id"],"seam requires the same verified Kanto palette")
        palette = p.loads(p.safe_file(game,"Data/Tilesets.rxdata",8_000_000))[attrs["@tileset_id"]].attrs
        _,passages = p.table_values(palette["@passages"])
        _,priorities = p.table_values(palette["@priorities"])
        p.check(passages[OPEN_TILE]&15 == 0 and priorities[OPEN_TILE] == 0
                and all(passages[e["expected_block"]]&15 == 15 for e in ENDPOINTS),
                "candidate tiles do not match walking ground and closed vegetation")
        files,receipt = project(c.read_doc("galar_b01c_route01_wedgehurst_seam.json"),layout,vanilla)
        p.check(all(digest(p.safe_file(game,name,8_000_000)) == h for name,h in old.items()),
                "input graph, index or palette changed before detached output")
        draft = work/"output"
        draft.mkdir()
        for mid,raw in files.items():
            (draft/f"Map{mid}.rxdata").write_bytes(raw)
        (draft/"PROPOSED_R01_WEDGEHURST_CONNECTION.txt").write_bytes(LINE)
        (draft/"seam-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
        p.check(not output.exists(),"detached output was created by another run")
        draft.rename(output)
    return receipt


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: galar_b01c_route01_wedgehurst_seam.py <immutable Kanto Lab> <new detached output>")
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
