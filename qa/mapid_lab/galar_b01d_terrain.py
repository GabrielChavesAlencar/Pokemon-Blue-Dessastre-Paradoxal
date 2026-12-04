"""B01d detached player home and early Weald. No events, story, actors or exits."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct
import sys
from tempfile import TemporaryDirectory

from galar_postwick_pilot import (
    HERE, PNG_SHA, PNG_SIZE, SHEET_NAMES, TABLE_SHA, PERIMETER_TILES,
    check, dry_cells, loads, map_bytes, reachable, safe_file, table_values,
)
import galar_wedgehurst_station as station

IDS = {"home":7021, "weald":7022}
KEYS = {"home":"galar:swsh:player_home", "weald":"galar:swsh:slumbering_weald"}
MARKS_HOME = {"family":[5,7],"vestibule":[12,11],"kitchen":[20,7],"bedroom":[29,10]}
CAPS_HOME = {"postwick":[12,12],"implied_door":[12,0]}
MARKS_WEALD = {"postwick":[33,17],"east_bank":[21,16],"bridge":[19,16],"west_bank":[17,16],
               "north_bend":[8,11],"fog_boundary":[7,1]}
CAPS_WEALD = {"postwick":[34,17],"untouched_depth":[7,0]}
WATER = 1072
FURNISHINGS = {"S":(1569,1570),"F":(1538,1539),"K":(1569,1570),
               "D":(1593,1601),"T":(1538,1539)}
RUG = {"1":1245,"2":1246,"3":1247}


def read_doc(name):
    return json.loads((HERE/name).read_bytes())


def validate_ids(registry,candidate):
    station.validate_ids(registry,candidate)
    records = registry["maps"]
    for name,mid in IDS.items():
        k = KEYS[name]
        v = records.get(k,{})
        c = [row for row in candidate["maps"] if row.get("id") == mid or row.get("key") == k]
        check(v.get("owner") == "galar" and v.get("id") == mid and v.get("state") == "reserved"
              and [key for key,row in records.items() if row.get("id") == mid] == [k]
              and len(c) == 1 and c[0].get("id") == mid and c[0].get("key") == k
              and c[0].get("source_code") == "named_area" and c[0].get("state") == "reference_only",
              f"authored B01d map ID {mid} is no longer exclusively reserved")


def read_shape(doc,key,shape,symbols,marks,caps):
    rows = doc["rows"]
    w,h = doc["size"]
    check(doc["id"] == IDS[key] and doc["key"] == KEYS[key] and (w,h) == shape
          and doc["marks"] == marks and doc["caps"] == caps and len(rows) == h
          and all(len(row) == w and set(row) <= set(symbols) for row in rows),
          f"{key} map identity, author grid or reviewed landmarks differ")
    check(rows[-1] == "B"*w and all(row[0] == row[-1] == "B" for row in rows),
          f"{key} shell edge is not sealed")
    return w,h,rows


def home(doc):
    w,h,rows = read_shape(doc,"home",(34,13),".BNSTKDF123",MARKS_HOME,CAPS_HOME)
    check(rows[0] == "B"+"N"*(w-2)+"B", "home north wall or implied door opened")
    for x in (8,16,25):
        check(all(rows[y][x] == ("." if y in (7,8) else "B") for y in range(1,h-1)),
              "horizontal four-room layout was changed")
    check(rows[11][11:14] == "123" and rows[2].count("K") >= 5
          and rows[4].count("D")+rows[5].count("D") == 4
          and rows[2][:8].count("S") == 3,"missing hall rug, family room, kitchen or bedroom")
    land,solid = set(),set()
    layer = w*h
    data = [0]*(layer*3)
    for y,row in enumerate(rows):
        for x,c in enumerate(row):
            i = y*w+x
            if c in ".123":
                data[i] = RUG.get(c,760)
                land.add((x,y))
            else:
                solid.add((x,y))
                if c in "NB":
                    data[i] = 416 if c == "N" else 542
                else:
                    data[i] = 760
                    data[i+layer] = FURNISHINGS[c][x%2]
    start = tuple(MARKS_HOME["vestibule"])
    check({tuple(v) for v in MARKS_HOME.values()} <= land and reachable(start,land) == land and
          {tuple(v) for v in CAPS_HOME.values()} <= solid,
          "four domestic rooms or the closed street threshold were not preserved")
    return w,h,data,land,solid


def weald(doc):
    w,h,rows = read_shape(doc,"weald",(35,26),".BPGHR",MARKS_WEALD,CAPS_WEALD)
    check(rows[0] == "B"*w, "past the initial fog boundary must remain closed")
    check(all(rows[y][18:21] == ("HHH" if y in (16,17) else "RRR")
              for y in range(1,h-1)), "the forest bridge, brook, or original direction changed")
    layer = w*h
    data = [0]*(layer*3)
    trail,bridge,solid = set(),set(),set()
    for y,row in enumerate(rows):
        for x,c in enumerate(row):
            i = y*w+x
            if c == "B":
                data[i] = 808+x%2
                solid.add((x,y))
            elif c == "R":
                data[i] = WATER
            elif c in "PH":
                data[i] = 490 if c == "P" else 540
                trail.add((x,y))
                if c == "H":
                    bridge.add((x,y))
            else:
                data[i] = 385+(3*x+7*y)%5
                if c == "G":
                    data[i+layer] = 390+(x+y)%2
    start,end = (tuple(MARKS_WEALD[n]) for n in ("postwick","fog_boundary"))
    check({tuple(v) for v in MARKS_WEALD.values()} <= trail and reachable(start,trail) == trail
          and end not in reachable(start,trail-bridge) and len(bridge) == 6
          and {tuple(v) for v in CAPS_WEALD.values()} <= solid,
          "the first west-then-north route, return, or brook/bridge barrier is wrong")
    check(sum(row.count("G") for row in rows) >= 65,"the two tall grass approaches vanished")
    return w,h,data,trail,bridge,solid


def geometry(spec):
    check(spec["schema"] == "blue-mapid-galar-b01d-home-and-weald-terrain-v1" and
          set(spec["maps"]) == set(IDS),"unexpected authored B01d contents")
    return {"home":home(spec["maps"]["home"]),"weald":weald(spec["maps"]["weald"])}


def stage(game,output,spec):
    game = game.resolve(strict=True)
    output = output.resolve()
    check(not os.path.lexists(output) and output.parent.is_dir() and
          not game.is_relative_to(output) and not output.is_relative_to(game),"choose new scratch outside game")
    validate_ids(read_doc("extended_registry.json"),read_doc("galar_lab_candidate.json"))
    shapes = geometry(spec)
    index = loads(safe_file(game,"Data/MapInfos.rxdata",4_000_000))
    check({276,278} <= set(index) and not set(IDS.values())&set(index) and not any(
        re.fullmatch(r"map0*(?:7021|7022)\.rxdata",p.name,re.IGNORECASE)
        for p in (game/"Data").iterdir()),"missing two Kanto roles or B01d ID collision")
    cat = loads(safe_file(game,"Data/Tilesets.rxdata",8_000_000))
    sealed = {}
    receipt = {"native":False,"integrated":False,"map_files":{},"events":0}
    for k,mid in IDS.items():
        source = 278 if k == "home" else 276
        donor = loads(safe_file(game,f"Data/Map{source}.rxdata",4_000_000)).attrs
        tid = donor["@tileset_id"]
        check(type(tid) is int and 0 < tid < len(cat) and cat[tid] is not None
              and cat[tid].name == "RPG::Tileset","incorrect Kanto palette index")
        a = cat[tid].attrs
        name = a["@tileset_name"].decode("ascii")
        allowed = ({station.ATLAS,"FRLG_Preview_"+station.ATLAS,"FRLG_Pilot_"+station.ATLAS,
                    "BlueLab_kanto_"+station.ATLAS} if k == "home" else SHEET_NAMES)
        check(a["@id"] == tid and name in allowed,"not an authenticated Kanto palette role")
        fixlen,fixsum = (station.PNG_SIZE,station.PNG_SHA) if k == "home" else (PNG_SIZE,PNG_SHA)
        png = safe_file(game,f"Graphics/Tilesets/{name}.png",fixlen)
        check(len(png) == fixlen and sha256(png).hexdigest() == fixsum and
              png.startswith(b"\x89PNG\r\n\x1a\n") and png[12:16] == b"IHDR","palette fingerprint differs")
        pw,ph = struct.unpack_from(">II",png,16)
        _,flags = table_values(a["@passages"])
        _,pri = table_values(a["@priorities"])
        w,h,cells,path,*_,walls = shapes[k]
        used = set(cells)-{0}
        check(pw == 256 and ph%32 == 0 and
              all(384 <= t < min(len(flags),len(pri),384+ph//4) for t in used),"unknown Kanto tile")
        if k == "home":
            _,slots = table_values(donor["@data"])
            check(used <= set(slots),"an interior tile was not used in the verified Kanto source role")
        else:
            _,tags = table_values(a["@terrain_tags"])
            check(tags[WATER] == 6 and all(flags[t]&15 == 15 for t in PERIMETER_TILES) and
                  all(sha256(a[n].data).hexdigest() == wanted for n,wanted in TABLE_SHA.items()),
                  "Weald exterior palette or water/trees no longer authentic")
        physical = dry_cells(w,h,cells,flags)
        check(path <= physical and not (walls & physical),"native atlas disagrees with the intended dry/walled cells")
        sealed[mid] = map_bytes(w,h,cells,tid)
        receipt["map_files"][mid] = {"id":mid,"size":[w,h],"sha256":sha256(sealed[mid]).hexdigest(),
                                     "authored_path_cells":len(path)}
    with TemporaryDirectory(prefix=".galar-b01d-",dir=output.parent) as tmp:
        out = Path(tmp)/"staged"
        out.mkdir()
        for mid,raw in sealed.items():
            (out/f"Map{mid}.rxdata").write_bytes(raw)
        (out/"b01d-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
        out.rename(output)
    return receipt


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: galar_b01d_terrain.py <Kanto MapID Lab> <new scratch output>")
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2]),
                          read_doc("galar_b01d_terrain_layouts.json")),indent=2))
