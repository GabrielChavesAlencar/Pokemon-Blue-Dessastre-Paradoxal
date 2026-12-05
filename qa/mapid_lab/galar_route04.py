"""Galar B03a: Route 4 original terrain with no active exits or encounters."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

from galar_postwick_pilot import (
    HERE, KANTO_MAP_ID, PNG_SHA, PNG_SIZE, SHEET_NAMES, TABLE_SHA,
    check, dry_cells, loads, map_bytes, reachable, safe_file, table_values,
)
from galar_rolling_fields import road_distance

MID, KEY, SIZE = 7014, "galar:swsh:route_04", (52,36)
SCHEMA = "blue-mapid-galar-route04-sealed-v1"
MARKER = "MAPID_GALAR_B03A_ROUTE04_SEALED_SOURCE_OK"
RESERVATIONS = ((MID,"route_04","Rota 4","R04"),(7026,"galar_mine","Galar Mine","named_area"),
                (7003,"turffield","Turffield","C04"))
MARKS = {"mine":[35,34],"turffield":[25,1],"mine_aid":[38,32],"camp":[40,23],
         "milo_wooloo_approach":[25,5],"upper_west":[10,10],"lower_west":[12,26],"east":[39,12]}
SEALED = {"mine":[35,35],"turffield":[25,0]}
YARDS = ((4,4,19,16,(19,11),"upper_west"),(4,19,22,31,(22,24),"lower_west"),
         (33,7,43,20,(33,14),"east"))
DEEP_WATER, WALL = 1072,1668
BLOCKED = {808,809,DEEP_WATER,WALL}


def read(name):
    return json.loads((HERE/name).read_bytes())


def validate_ids(reg,candidate):
    check(reg["schema"]=="blue-mapid-lab-extended-v1" and candidate["owner"]=="galar",
          "wrong Galar registry")
    for mid,slug,name,source in RESERVATIONS:
        key="galar:swsh:"+slug
        owner=reg["maps"].get(key,{})
        matches=[r for r in candidate["maps"] if r["id"]==mid or r["key"]==key]
        check([k for k,r in reg["maps"].items() if r.get("id")==mid]==[key] and
              owner.get("owner")=="galar" and owner.get("state")=="reserved" and owner.get("id")==mid and
              matches==[{"id":mid,"key":key,"name":name,"source_code":source,"state":"reference_only"}],
              f"ambiguous reserved Galar Route 4 neighbor: {mid}")


def paths(by,dry):
    start,north=(tuple(MARKS[k]) for k in ("mine","turffield"))
    for k in ("mine","turffield","mine_aid","camp","milo_wooloo_approach"):
        check(tuple(MARKS[k]) in by["P"],"a main-road landmark left the dry road")
    check(reachable(start,dry)==dry and reachable(start,by["P"])==by["P"],
          "main dry road must not need a field or cross water")
    no_gate=dry-by["S"]
    expected=set()
    for x1,y1,x2,y2,gate,name in YARDS:
        rim={(x,y) for x in range(x1,x2+1) for y in range(y1,y2+1)
             if x in (x1,x2) or y in (y1,y2)}
        inside={(x,y) for x in range(x1+1,x2) for y in range(y1+1,y2)}
        yard=tuple(MARKS[name])
        check(gate in by["S"] and rim-{gate}<=by["F"] and inside<=by["G"] and
              reachable(yard,no_gate)==inside,
              "paddock has an unsolicited gap, crossing, or grass encounter tile")
        expected.update(inside)
    check(expected==by["G"] and by["S"]=={row[4] for row in YARDS},
          "field/gate rows fall outside reviewed paddocks")
    river={(x,y) for x in range(46,51) for y in range(4,33)}
    banks={(45,y) for y in range(3,34)}|{(x,y) for x in range(46,51) for y in (3,33)}
    check(by["R"]==river and banks<=by["F"] and
          not any((x+dx,y+dy) in dry for x,y in river for dx,dy in ((1,0),(-1,0),(0,1),(0,-1))),
          "isolated river has a premature approach")
    return road_distance(start,north,by["P"])


def geometry(doc):
    check((doc["schema"],doc["id"],doc["key"])==(SCHEMA,MID,KEY) and
          tuple(doc["size"])==SIZE and doc["marks"]==MARKS and doc["sealed"]==SEALED,
          "wrong Route 4 identity or source landmarks")
    w,h=SIZE
    chars=".BFGPRS"
    rows=doc["rows"]
    check(len(rows)==h and all(len(r)==w and set(r)<=set(chars) for r in rows),"unknown route glyph")
    by={c:{(x,y) for y,row in enumerate(rows) for x,q in enumerate(row) if q==c} for c in chars}
    edge={(x,y) for x in range(w) for y in range(h) if x in (0,w-1) or y in (0,h-1)}
    check(by["B"]==edge and {tuple(a) for a in SEALED.values()}<=by["B"],
          "both genuine mouths and the whole outer edge must stay sealed")
    cells=[0]*(w*h*3)
    for y,row in enumerate(rows):
        for x,c in enumerate(row):
            cells[y*w+x]=(808+x%2 if c=="B" else WALL if c=="F" else DEEP_WATER if c=="R" else
                          401 if c=="S" else 484+(x+y)%4 if c=="P" else
                          (485 if y%4==0 else 385+(2*x+y)%5) if c=="G" else 385+(3*x+y)%5)
    paths(by,by["."]|by["G"]|by["P"]|by["S"])
    return cells,by


def passage(cells,by,passes,pri,tags):
    used=set(cells)-{0}
    check(all(384<=i<min(len(passes),len(pri),len(tags),384+16064//4) for i in used)
          and 390 not in used and all(pri[i]==0 for i in used)
          and all(tags[i]==(6 if i==DEEP_WATER else 0) for i in used)
          and all((passes[i]&15)==(15 if i in BLOCKED else 0) for i in used),
          "wrong Kanto role, grass tag or dry stone/water collision")
    dry=dry_cells(*SIZE,cells,passes)
    check(dry==by["."]|by["G"]|by["P"]|by["S"],"Kanto passage differs from Route 4 model")
    return dry,paths(by,dry)


def serialize(cells,pid):
    raw=map_bytes(*SIZE,cells,pid)
    m=loads(raw)
    d=m.attrs
    check(m.name=="RPG::Map" and d["@tileset_id"]==pid and (d["@width"],d["@height"])==SIZE
          and d["@events"]=={} and d["@encounter_list"]==[] and d["@autoplay_bgm"] is False
          and d["@autoplay_bgs"] is False,"unexpected events, encounters or audio")
    return raw


def frozen_map(doc,atlas,pal,pid):
    check(pal["@id"]==pid and pal["@tileset_name"].decode("ascii") in SHEET_NAMES and
          len(atlas)==PNG_SIZE and sha256(atlas).hexdigest()==PNG_SHA and
          atlas.startswith(b"\x89PNG\r\n\x1a\n") and atlas[12:16]==b"IHDR" and
          struct.unpack_from(">II",atlas,16)==(256,16064) and
          all(sha256(pal[k].data).hexdigest()==v for k,v in TABLE_SHA.items()),
          "not the exact authorized Kanto Outside palette")
    cells,by=geometry(doc)
    dry,steps=passage(cells,by,*(table_values(pal[k])[1] for k in TABLE_SHA))
    raw=serialize(cells,pid)
    return raw,{"marker":MARKER,"id":MID,"size":list(SIZE),"dry":len(dry),"road_steps":steps,
                "paddocks":len(YARDS),"neutral_field_tiles":len(by["G"]),"sealed":len(SEALED),
                "isolated_water":len(by["R"]),"events":0,"encounters":0,"integrated":False,"native":False,
                "atlas_sha256":PNG_SHA,"map_sha256":sha256(raw).hexdigest()}


def stage(game,output,doc):
    game,output=game.resolve(strict=True),output.resolve()
    check(not output.exists() and output.parent.is_dir() and not output.is_relative_to(game)
          and not game.is_relative_to(output),"new detached output required")
    validate_ids(read("extended_registry.json"),read("galar_lab_candidate.json"))
    index=loads(safe_file(game,"Data/MapInfos.rxdata",4_000_000))
    check(isinstance(index,dict) and KANTO_MAP_ID in index and MID not in index and
          not any(re.fullmatch(r"map0*7014\.rxdata",p.name,re.I) for p in (game/"Data").iterdir()),
          "Route 4 slot occupied or Kanto Outside reference absent")
    pid=loads(safe_file(game,f"Data/Map{KANTO_MAP_ID}.rxdata",4_000_000)).attrs["@tileset_id"]
    catalog=loads(safe_file(game,"Data/Tilesets.rxdata",8_000_000))
    check(type(pid) is int and 0<pid<len(catalog) and catalog[pid] is not None and
          catalog[pid].name=="RPG::Tileset","missing mounted Kanto Outside palette")
    pal=catalog[pid].attrs
    art=pal["@tileset_name"].decode("ascii")
    check(art in SHEET_NAMES,"unapproved Kanto graphic path")
    raw,report=frozen_map(doc,safe_file(game,f"Graphics/Tilesets/{art}.png",PNG_SIZE),pal,pid)
    output.mkdir()
    with (output/f"Map{MID}.rxdata").open("xb") as f:
        f.write(raw)
    with (output/"route-04-receipt.json").open("x",encoding="utf8") as f:
        f.write(json.dumps(report,indent=2)+"\n")
    return report


if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("Usage: galar_route04.py <immutable Kanto Lab> <new detached output>")
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2]),read("galar_route04_layout.json")),indent=2))
