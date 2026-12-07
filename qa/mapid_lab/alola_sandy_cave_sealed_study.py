"""AL01y Sandy Cave: no-ID in-memory terrain study, all ports disabled.

The USUM reference proves a cave south of Big Wave Beach with a small island
in a broad pool. The geometry below is independently authored, not copied.
References: https://archives.bulbagarden.net/wiki/File:Sandy_Cave_USUM.png
https://bulbapedia.bulbagarden.net/wiki/Sandy_Cave
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import unittest

from alola_iki_stage import HERE, need, read
from alola_trainers_school import map_bytes, reach, rectangle
from registry import parse, validate
from server.ruby_marshal import loads, text

KEY = "alola:usum:sandy_cave"
SIZE = (32, 22)
# Source table keys only; never clone a source map or allocate an Alola ID.
SEAFOAM_REFERENCE = {"seafoam_1f": 193, "seafoam_b1f": 194, "seafoam_b2f": 195,
                     "seafoam_b3f": 196, "seafoam_b4f": 197}
RIM = rectangle((0,0,31,21)) - rectangle((1,1,30,20))
POOL = rectangle((2,3,29,19))
SHELVES = {
    "beach_entry_shelf": ((13,1,18,5),(15,2)),
    "central_island": ((12,9,17,13),(14,11)),
    "outer_ledge": ((24,10,29,15),(25,13)),
    "sealed_nook": ((26,17,29,19),(27,18)),
}
ROCK_CAPS = {"beach":(15,0), "ledge":(27,16)}
DAM = rectangle((24,16,29,16))


def plan():
    box = rectangle((0,0,31,21))
    floors = set().union(*(rectangle(coords) for coords,_ in SHELVES.values()))
    result = {point: "#" for point in box}
    result.update({point:"~" for point in POOL - floors - DAM})
    result.update({point:"." for point in floors})
    return result


def validate_plan(p):
    box = rectangle((0,0,31,21))
    need(set(p)==box and set(p.values())=={"#",".","~"}, "bad cave shape")
    need(all(p[x]=="#" for x in RIM|DAM|set(ROCK_CAPS.values())), "a capped face opened")
    floors = {pt for pt,role in p.items() if role=="."}
    water = {pt for pt,role in p.items() if role=="~"}
    expected = POOL - floors - DAM
    need(water==expected and len(water)>len(box)//2-len(RIM), "lost cave-water role")
    remaining = set(floors)
    for name,(coords,anchor) in SHELVES.items():
        wanted = rectangle(coords)
        need(reach(anchor,floors)==wanted and wanted<=remaining, "joined or damaged dry area: "+name)
        remaining.difference_update(wanted)
    need(not remaining, "unexpected additional dry area")
    return floors,water


def verify_unallocated():
    registry = parse((HERE/"extended_registry.json").read_bytes())
    validate(registry)
    candidate = json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))
    need(KEY not in registry["maps"] and all(row["key"]!=KEY for row in candidate["maps"]),
         "Sandy Cave gained an ID; re-review plan instead of silently assuming ownership")
    for table in (registry["maps"], {x["key"]:x for x in candidate["maps"]}):
        need(table.get("alola:usum:big_wave_beach",{}).get("id")==6035,
             "Big Wave Beach reference changed; do not open")


def ram_arrays(item):
    raw = item.data
    dim,w,h,d,count = struct.unpack_from("<5I",raw)
    need(dim in (1,3) and count==w*h*d and len(raw)==20+2*count,
         "invalid native table")
    return (w,h,d), struct.unpack_from("<%dH"%count,raw,20)


def source_roles(root):
    """Derive visual role IDs only from authenticated Kanto source (no map data output)."""
    source_inventory = json.loads((HERE/"kanto_remap_candidate.json").read_text(encoding="utf-8"))
    mappings = source_inventory.get("mappings") or next(
        (item for item in source_inventory.values()
         if isinstance(item,dict) and "kanto:frlg:seafoam_b3f" in item), {})
    need(all(mappings.get("kanto:frlg:"+key,{}).get("source_id")==mid
             for key,mid in SEAFOAM_REFERENCE.items()), "Seafoam source provenance changed")
    tilesets = loads(read(root,"Data/Tilesets.rxdata"))
    for mid in (196,197,195,194,193):
        obj = loads(read(root,f"Data/Map{mid:03d}.rxdata"))
        need(obj.name=="RPG::Map", "invalid Seafoam reference")
        map_data = obj.attrs
        slot = map_data["@tileset_id"]
        need(type(slot) is int and 0<slot<len(tilesets), "unknown native cavity slot")
        ts = tilesets[slot].attrs
        name = text(ts["@tileset_name"])
        need(re.fullmatch(r"[A-Za-z0-9 _-]+",name) is not None, "unsupported source sheet")
        tiles_digest = sha256(read(root,"Graphics/Tilesets/"+name+".png")).hexdigest()
        masks,prior,tags = (ram_arrays(ts[k])[1] for k in ("@passages","@priorities","@terrain_tags"))
        (w,h,d), used = ram_arrays(map_data["@data"])
        need(w==map_data["@width"] and h==map_data["@height"] and d==3, "invalid reference shape")
        wet_slots = {}
        for i,n in enumerate(ts["@autotile_names"]):
            label=text(n)
            if re.search(r"(?:water|sea|surf)",label,re.I) and not re.search(r"waterfall|current",label,re.I):
                need(re.fullmatch(r"[A-Za-z0-9 _-]+",label) is not None, "unsupported source water sheet")
                wet_slots[i+1]=(label,sha256(read(root,"Graphics/Autotiles/"+label+".png")).hexdigest())
        if not wet_slots:
            continue
        first = used[:w*h]
        three = w*h
        wet, walk, wall = Counter(), Counter(), Counter()
        for idx,tile in enumerate(first):
            if not 0<tile<len(masks):
                continue
            x,y=idx%w,idx//w
            # Pick an interior, already-used water variant, never a shoreline,
            # waterfall or current tile. Never copy the surrounding cells.
            group = tile//48
            if (0<x<w-1 and 0<y<h-1 and tile<384 and group in wet_slots and
                    (masks[tile]&15)==15 and prior[tile]==0 and
                    all(first[idx+k]//48==group for k in (-1,1,-w,w))):
                wet[tile]+=1
            if tile>=384 and not used[idx+three] and not used[idx+2*three] and prior[tile]==0 and tags[tile]==0:
                if (masks[tile]&15)==0:
                    walk[tile]+=1
                if (masks[tile]&15)==15:
                    wall[tile]+=1
            for piece in (used[idx+three],used[idx+2*three]):
                if 384 <= piece < len(masks) and (masks[piece]&15)==15 and prior[piece]==0 and tags[piece]==0:
                    wall[piece]+=1
        if wet and walk and wall:
            choose=lambda c: min(c,key=lambda t:(-c[t],t))
            pond=choose(wet)
            label,digest=wet_slots[pond//48]
            return slot, {".":choose(walk), "#":choose(wall),"~":pond}, {
                "kanto_source_map":mid,"kanto_sheet":name,"kanto_sheet_sha256":tiles_digest,
                "kanto_water_sheet":label,"kanto_water_sha256":digest,
            }, masks, prior
    raise ValueError("no pure static water, cave floor and wall combination in pinned Seafoam source")


def audit(root=None):
    verify_unallocated()
    grid = plan()
    floors,water = validate_plan(grid)
    w,h=SIZE
    report = {"key":KEY,"map_id":None,"size":SIZE,"dry_cells":len(floors),"water_cells":len(water),
              "closed_perimeter_tiles":len(RIM),"dry_areas":len(SHELVES),"closed_approaches":len(ROCK_CAPS),
              "events":0,"rides":0,"maps_written":0,"allocated":False,"installed":False,"native":False}
    if root is not None:
        slot, roles, receipt, masks, prior = source_roles(root.resolve(strict=True))
        need(len(set(roles.values()))==3,"duplicate role tile")
        ground = [roles[grid[(x,y)]] for y in range(h) for x in range(w)]
        need(all(prior[tile]==0 and (masks[tile]&15)==(0 if (x,y) in floors else 15)
                 for x,y in grid for tile in (ground[x+y*w],)), "native mask changed authored barrier")
        blob=map_bytes({"size":SIZE},(ground,[0]*(w*h),[0]*(w*h)),slot)
        report.update({"verified_cells":w*h,"kanto_slot":slot,
                       "in_memory_shape_sha256":sha256(blob).hexdigest(),**receipt})
    return report


class TestStudy(unittest.TestCase):
    def test_four_dry_areas(self):
        dry,water=validate_plan(plan())
        self.assertEqual(len(dry),108)
        self.assertGreater(len(water),300)
        self.assertEqual(len(SHELVES),4)

    def test_never_allocates(self):
        self.assertIsNone(audit()["map_id"])
        self.assertEqual(audit()["maps_written"],0)

    def test_external_port_closed(self):
        p=plan()
        p[ROCK_CAPS["beach"]]="."
        with self.assertRaisesRegex(ValueError,"capped"):
            validate_plan(p)

    def test_deep_ledge_closed(self):
        p=plan()
        p[ROCK_CAPS["ledge"]]="."
        with self.assertRaisesRegex(ValueError,"capped"):
            validate_plan(p)

    def test_no_dry_water_shortcut(self):
        p=plan()
        for y in range(6,9):
            p[(15,y)]="."
        with self.assertRaisesRegex(ValueError,"joined"):
            validate_plan(p)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--frlg",type=Path)
    args=parser.parse_args()
    if args.self_test:
        result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TestStudy))
        if not result.wasSuccessful() or result.testsRun!=5:
            raise SystemExit(1)
    print("MAPID_ALOLA_AL01Y_SANDY_CAVE_STUDY_OK "+json.dumps(audit(args.frlg),sort_keys=True))
