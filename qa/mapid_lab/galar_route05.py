"""B04a Route 5 terrain only. No events or connections are active."""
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

MID, KEY, SIZE = 7015, "galar:swsh:route_05", (78,42)
SCHEMA = "blue-mapid-galar-route05-sealed-v1"
MARKER = "MAPID_GALAR_B04A_ROUTE05_SEALED_SOURCE_OK"
RESERVED = ((MID,"route_05","Rota 5","R05"),(7003,"turffield","Turffield","C04"),
            (7004,"hulbury","Hulbury","C05"),(7049,"bridge_field","Bridge Field","named_area"))
MARKS = {"turffield":[1,19],"hulbury":[76,23],"nursery":[19,13],"doctor_west":[31,19],
         "hop_bridge":[47,19],"camp_low":[12,33],"west_ramp":[8,27],"east_ramp":[28,27],
         "berries_low":[8,32]}
SEALED = {"turffield":[0,19],"hulbury":[77,23],"nursery":[19,12]}
DECK = {(x,y) for x in range(34,60) for y in (18,19,20)}
PARAPET = {(x,y) for x in range(34,60) for y in (17,21)}
RAMPS = {(x,y) for x in (7,8,9,27,28,29) for y in (26,27,28)}
NURSERY = {(x,y) for x in range(17,22) for y in range(8,13)}
POND = {(x,y) for x in range(18,25) for y in range(31,36)}
WATER, WALL, SLOPE = 1072,1668,401
BLOCKED = {808,809,WALL,WATER}


def read(name):
    return json.loads((HERE/name).read_bytes())


def validate_ids(reg,plan):
    check(reg["schema"]=="blue-mapid-lab-extended-v1" and plan["owner"]=="galar","wrong Galar registry")
    for mid,slug,name,src in RESERVED:
        key="galar:swsh:"+slug
        owner=reg["maps"].get(key,{})
        matches=[m for m in plan["maps"] if m["id"]==mid or m["key"]==key]
        check([k for k,m in reg["maps"].items() if m.get("id")==mid]==[key] and
              owner.get("id")==mid and owner.get("owner")=="galar" and owner.get("state")=="reserved" and
              matches==[{"id":mid,"key":key,"name":name,"source_code":src,"state":"reference_only"}],
              f"ambiguous reserved Galar Route 5 destination: {mid}")


def paths(by,dry):
    west,east,daycare,doctor,hop,camp=(tuple(MARKS[k]) for k in
                                 ("turffield","hulbury","nursery","doctor_west","hop_bridge","camp_low"))
    road={p for p in by["P"] if p[1]<=25}|by["X"]
    check(reachable(west,dry)==dry and {west,east,daycare,doctor,hop}<=reachable(west,road),
          "main road cannot rely on the optional low loop or a grass crossing")
    check(east not in reachable(west,dry-DECK) and
          all(east not in reachable(west,dry-{(x,y) for y in (18,19,20)}) for x in range(34,60)),
          "the only east-west crossing must be this complete stone deck")
    cut=dry-RAMPS
    enclosed=reachable(camp,cut)
    check(camp not in reachable(west,cut) and all(y>=28 for x,y in enclosed) and
          (8,32) in enclosed,"the lower detour must be optional and not bypass the bridge")
    ramps=[
        {p for p in RAMPS if p[0]<10},
        {p for p in RAMPS if p[0]>25},
    ]
    check(all(camp in reachable(west,dry-r) for r in ramps),"each low loop ramp must work without the other")
    check(not any((x+dx,y+dy) in dry for x,y in by["Q"]|by["R"]
                  for dx,dy in ((1,0),(-1,0),(0,1),(0,-1))),
          "a water edge has an unsolicited approach")
    return len(dry),road_distance(west,east,road),len(enclosed)


def geometry(doc):
    check((doc["schema"],doc["id"],doc["key"])==(SCHEMA,MID,KEY) and
          tuple(doc["size"])==SIZE and doc["marks"]==MARKS and doc["sealed"]==SEALED,
          "wrong Route 5 identity or landmark contract")
    w,h=SIZE
    chars=".BDFGNPQRUVX"
    rows=doc["rows"]
    check(len(rows)==h and all(len(row)==w and set(row)<=set(chars) for row in rows),"unknown Route 5 glyph")
    by={c:{(x,y) for y,row in enumerate(rows) for x,s in enumerate(row) if s==c} for c in chars}
    edge={(x,y) for x in range(w) for y in range(h) if x in (0,w-1) or y in (0,h-1)}
    check(by["B"]==edge and by["D"]=={tuple(SEALED["nursery"])} and by["N"]|by["D"]==NURSERY,
          "two borders and Nursery facade must stay sealed")
    river={(x,y) for x in range(40,54) for y in range(3,40)}-DECK-PARAPET
    check(by["X"]==DECK and PARAPET<=by["F"] and by["R"]==river and by["Q"]==POND
          and by["U"]==RAMPS,"missing single bridge, parapets or lower detour")
    check(len(by["G"])>=200,"reviewed inert field pockets disappeared")
    plane=w*h
    cells=[0]*(plane*3)
    for y,row in enumerate(rows):
        for x,c in enumerate(row):
            i=y*w+x
            cells[i]=(808+x%2 if c in "BV" else WALL if c in "FDN" else WATER if c in "QR" else
                      688+(x+y)%2 if c=="X" else SLOPE if c=="U" else 484+(x+y)%4 if c=="P" else
                      (485 if (x+y)%5==0 else 385+(2*x+y)%5) if c=="G" else 385+(x+3*y)%5)
            if (x,y) in NURSERY:
                cells[i+plane]=1920+8*(y-8)+(x-17)
    paths(by,by["."]|by["P"]|by["X"]|by["U"]|by["G"])
    return cells,by


def verify_palette(cells,by,p,pri,tags):
    w,h=SIZE
    n=w*h
    base=set(cells[:n])
    overlays=set(cells[n:2*n])-{0}
    used=base|overlays
    check(390 not in used and all(384<=t<min(len(p),len(pri),len(tags),384+16064//4) for t in used)
          and all((p[t]&15)==(15 if t in BLOCKED else 0) and pri[t]==0 for t in base)
          and all((p[t]&15) in (0,15) and pri[t] in (0,1) for t in overlays)
          and all(tags[t]==(6 if t==WATER else 0) for t in used),
          "Kanto exact deck, water, neutral-field or facade role changed")
    dry=dry_cells(*SIZE,cells,p)
    check(dry==by["."]|by["P"]|by["X"]|by["U"]|by["G"],"passage differs from sealed authored route")
    return paths(by,dry)


def serialize(cells,pid):
    raw=map_bytes(*SIZE,cells,pid)
    runtime=loads(raw)
    a=runtime.attrs
    check(runtime.name=="RPG::Map" and a["@tileset_id"]==pid and (a["@width"],a["@height"])==SIZE
          and a["@events"]=={} and a["@encounter_list"]==[] and a["@autoplay_bgm"] is False
          and a["@autoplay_bgs"] is False,"unexpected Route 5 game content")
    return raw


def frozen_map(doc,atlas,pal,pid):
    check(pal["@id"]==pid and pal["@tileset_name"].decode("ascii") in SHEET_NAMES and
          len(atlas)==PNG_SIZE and sha256(atlas).hexdigest()==PNG_SHA and atlas.startswith(b"\x89PNG\r\n\x1a\n") and
          atlas[12:16]==b"IHDR" and struct.unpack_from(">II",atlas,16)==(256,16064) and
          all(sha256(pal[k].data).hexdigest()==v for k,v in TABLE_SHA.items()),
          "wrong exact Kanto Outside palette")
    cells,by=geometry(doc)
    n,steps,low=verify_palette(cells,by,*(table_values(pal[k])[1] for k in TABLE_SHA))
    raw=serialize(cells,pid)
    return raw,{"marker":MARKER,"id":MID,"size":list(SIZE),"dry":n,"road_steps":steps,
                "lower_loop_dry":low,"deck_tiles":len(DECK),"ramps":2,"isolated_pond":len(POND),
                "neutral_fields":len(by["G"]),"sealed":len(SEALED),"events":0,"encounters":0,
                "new_ids":0,"integrated":False,"native":False,"atlas_sha256":PNG_SHA,
                "map_sha256":sha256(raw).hexdigest()}


def stage(game,output,doc):
    game,output=game.resolve(strict=True),output.resolve()
    check(not output.exists() and output.parent.is_dir() and not output.is_relative_to(game)
          and not game.is_relative_to(output),"new detached output required")
    validate_ids(read("extended_registry.json"),read("galar_lab_candidate.json"))
    ix=loads(safe_file(game,"Data/MapInfos.rxdata",4_000_000))
    check(isinstance(ix,dict) and KANTO_MAP_ID in ix and MID not in ix and
          not any(re.fullmatch(r"map0*7015\.rxdata",p.name,re.I) for p in (game/"Data").iterdir()),
          "Route 5 already exists or Kanto reference is missing")
    pid=loads(safe_file(game,f"Data/Map{KANTO_MAP_ID}.rxdata",4_000_000)).attrs["@tileset_id"]
    cat=loads(safe_file(game,"Data/Tilesets.rxdata",8_000_000))
    check(type(pid) is int and 0<pid<len(cat) and cat[pid] is not None and cat[pid].name=="RPG::Tileset",
          "unavailable mounted Kanto palette")
    pal=cat[pid].attrs
    art=pal["@tileset_name"].decode("ascii")
    check(art in SHEET_NAMES,"unexpected graphics path")
    raw,receipt=frozen_map(doc,safe_file(game,f"Graphics/Tilesets/{art}.png",PNG_SIZE),pal,pid)
    output.mkdir()
    with (output/f"Map{MID}.rxdata").open("xb") as f:
        f.write(raw)
    with (output/"route-05-receipt.json").open("x",encoding="utf8") as f:
        f.write(json.dumps(receipt,indent=2)+"\n")
    return receipt


if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("Usage: galar_route05.py <immutable Kanto Lab> <new detached output>")
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2]),read("galar_route05_layout.json")),indent=2))
