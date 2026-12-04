"""Stage a new, sealed Poco Path terrain in QA using the checked Kanto palette."""
from collections import deque
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

from paldea_cabo_poco import (DIR, HERE, PLAN, RubyObject, anchor_pallet, json_read, loads,
                              need, pack, read, serialize, validate)

ID = 8028
KEY = "paldea:sv:poco_path"
MARKER = "MAPID_PALDEA_A02_POCO_PATH_AUTHORED_STATIC_OK"
SEA = 96
PATTERNS = {
    "lighthouse_exterior": ((1960, 1962, 1964), (1968, 1946, 1972),
                            (1984, 1985, 1988), (1984, 1995, 1988),
                            (1992, 1994, 1996)),
    "tree": ((872, 873, 874), (880, 881, 882), (888, 889, 890)),
    "hedge": ((859, 859),),
    "north_cap": ((1668,),),
    "south_cap": ((1668,),),
    "rock_cap": ((1185,),),
}
TARGETS = {
    "cabo_poco": ("paldea:sv:cabo_poco", 8000),
    "south_province_area_one": ("paldea:sv:province_01", 8012),
    "inlet_grotto_story_descent": ("paldea:sv:inlet_grotto", 8029),
}


def own_slot(registry, candidate):
    taken = validate(registry)
    need(taken.get(ID) == KEY and candidate["owner"] == "paldea", "wrong owner for Poco Path")
    for key, ident in [(KEY, ID), *TARGETS.values()]:
        row = registry["maps"].get(key, {})
        catalog_matches = [p for p in candidate["maps"] if p["key"] == key or p["id"] == ident]
        need(taken.get(ident) == key and row["evidence"] == PLAN and row["state"] == "reserved"
             and len(catalog_matches) == 1 and catalog_matches[0]["key"] == key
             and catalog_matches[0]["id"] == ident and catalog_matches[0]["state"] == "reference_only",
             f"regional slot needs a new owner review: {key}")


def terrain(doc):
    w, h = doc["width"], doc["height"]
    coast = doc["coastline"]
    need((doc["format"], doc["map_id"], doc["key"], w, h) ==
         ("blue-mapid-paldea-poco-path-v1", ID, KEY, 42, 32)
         and len(coast) == h and all(type(x) is int and 26 <= x < w for x in coast),
         "unexpected Poco Path geometry")
    planes = [[0] * (w * h) for _ in range(3)]

    def xy(x, y):
        need(type(x) is int and type(y) is int and 0 <= x < w and 0 <= y < h,
             f"Poco Path coordinate out of bounds: {x},{y}")
        return x + w*y

    for y in range(h):
        for x in range(w):
            i = xy(x,y)
            planes[0][i] = SEA if x >= coast[y] else 385 + (x + y*11 + x*y) % 5
            if x < coast[y] and (x in (0,coast[y]-1) or y in (0,h-1)):
                planes[1][i] = 1185
    for layer, material in (("paths", (484,485,486,487)), ("terrace", (540,541,542,543))):
        for a,b,c,d in doc[layer]:
            need(a <= b and c <= d, "rectangle has reversed bounds")
            for y in range(c,d+1):
                for x in range(a,b+1):
                    i=xy(x,y)
                    need(planes[0][i] != SEA, "dry terrain rectangle overlaps sea")
                    planes[0][i] = material[(x * 11 + y * 17 + x*y) % len(material)]
    for a,b,y in doc["ridges"]:
        need(a <= b, "ridge has reversed bounds")
        for x in range(a,b+1):
            i=xy(x,y)
            need(planes[0][i] != SEA and not planes[1][i], "ridge overlaps another cliff or sea")
            planes[1][i] = 1185 if a==b or a<x<b else 1184 if x==a else 1178
    placed = set()
    for x,y,what in doc["stamps"]:
        for dy,row in enumerate(PATTERNS[what]):
            for dx,tile in enumerate(row):
                i=xy(x+dx,y+dy)
                cap = what.endswith("_cap")
                need(planes[0][i] != SEA and i not in placed and (cap or not planes[1][i]),
                     f"invalid stamp {what} at {x+dx},{y+dy}")
                placed.add(i)
                if what == "lighthouse_exterior" and dy == 0:
                    planes[1][i],planes[2][i] = 1185,tile
                else:
                    planes[1][i] = tile
    return planes


def verify_walk(doc, planes, passage):
    w,h = doc["width"],doc["height"]
    landmarks = {k:tuple(v) for k,v in doc["landmarks"].items()}

    def permits(p, mask):
        x,y=p
        return (0 <= x < w and 0 <= y < h and
                all(not row[x+y*w] or not (passage[row[x+y*w]] & mask) for row in planes))

    def visit(start):
        seen={start}
        opened=deque([start])
        while opened:
            p=opened.popleft()
            for dx,dy,out,into in DIR:
                q=(p[0]+dx,p[1]+dy)
                if q not in seen and permits(p,out) and permits(q,into):
                    seen.add(q)
                    opened.append(q)
        return seen

    start = landmarks["arrival_from_cabo_poco"]
    seen = visit(start)
    need(all(permits(p,15) and p in seen and start in visit(p) for p in landmarks.values()),
         "landmark cannot be reached and returned from")
    need(all(0<x<w-1 and 0<y<h-1 and planes[0][x+y*w]!=SEA for x,y in seen),
         "reachable edge or sea escaped the closed terrain fixture")
    need(len(doc["edges"]) == len(TARGETS) and {e["role"] for e in doc["edges"]} == set(TARGETS),
         "sealed edge inventory changed")
    for e in doc["edges"]:
        a,b=tuple(e["approach"]),tuple(e["blocked"])
        d=(b[0]-a[0],b[1]-a[1])
        direction=next((into for dx,dy,_,into in DIR if d==(dx,dy)),None)
        need(permits(a,15) and a in seen and direction is not None and
             not permits(b,direction) and b not in seen
             and TARGETS[e["role"]][0] == e["target_key"], f"missing cap: {e['role']}")
    return len(seen)


def prepare(read_file, mode, doc, registry, candidate):
    own_slot(registry,candidate)
    old,palette,passage,art=anchor_pallet(read_file,mode,expected_open_id=ID)
    planes=terrain(doc)
    reach=verify_walk(doc,planes,passage)
    m=pack(doc,palette,planes)
    entry=RubyObject("RPG::MapInfo", {"@name":b"Poco Path","@parent_id":0,"@expanded":False,
        "@scroll_x":doc["width"]*16,"@scroll_y":doc["height"]*16,
        "@order":max(info.attrs["@order"] for info in old.values())+1})
    index=serialize({**old, ID:entry})
    need(loads(index) == {**old, ID:entry}, "Poco Path rewrote the prior map index")
    return {"Data/Map8028.rxdata":m,"Data/MapInfos.rxdata":index}, {
        "marker":MARKER,"map_id":ID,"walkable_cells_static":reach,"palette_id":palette,
        "palette_graphic":art,"map_sha256":hashlib.sha256(m).hexdigest(),"events":0,
        "functional_transfers":0,"closed_transitions":doc["edges"],
        "native_gameplay_tested":False,"campaign_playable":False,
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kanto-root", type=Path, required=True)
    p.add_argument("--mode", choices=("source","installed"), required=True)
    p.add_argument("--out", type=Path, required=True)
    ns=p.parse_args()
    root,out=ns.kanto_root.resolve(strict=True),ns.out.resolve()
    need(not os.path.lexists(root/"Data/Map8028.rxdata"), "Poco Path physical slot already occupied")
    need(not os.path.lexists(ns.out) and not out.is_relative_to(root) and not root.is_relative_to(out),
         "output must be a new separate stage")
    files,proof=prepare(lambda rel:read(root,rel),ns.mode,json_read(HERE/"paldea_poco_path_layout.json"),
                        json_read(HERE/"extended_registry.json"),json_read(HERE/"paldea_lab_candidate.json"))
    with tempfile.TemporaryDirectory(prefix=".blue-paldea-poco-stage-",dir=out.parent) as scratch:
        stage=Path(scratch)/"payload"
        (stage/"Data").mkdir(parents=True)
        for name,raw in files.items():
            (stage/name).write_bytes(raw)
        with (stage/"receipt.json").open("x",encoding="utf8") as f:
            json.dump(proof,f,ensure_ascii=False,indent=2)
            f.write("\n")
        need(not os.path.lexists(out),"staging destination became occupied")
        stage.rename(out)
    print(MARKER)


if __name__ == "__main__":
    main()
