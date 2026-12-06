"""Galar B03b: Turffield exterior only. All physical destinations stay sealed."""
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

MID, KEY, SIZE = 7003, "galar:swsh:turffield", (62,44)
SCHEMA = "blue-mapid-galar-turffield-sealed-v1"
MARKER = "MAPID_GALAR_B03B_TURFFIELD_EXTERIOR_SOURCE_OK"
RESERVED = ((MID,"turffield","Turffield","C04"),(7014,"route_04","Rota 4","R04"),
            (7015,"route_05","Rota 5","R05"))
MARKS = {"route_4":[36,42],"route_5":[60,24],"stadium":[39,17],"center":[31,37],
         "western_viewpoint":[15,14],"western_walk":[24,22],"east_bridge":[52,24]}
SEALED = {"route_4":[36,43],"route_5":[61,24],"stadium":[39,16],"center":[31,36]}
WATER,WALL,PAVING = 1072,1668,401
BASE_BLOCKED = {808,809,WALL,WATER}
BRIDGE = {(x,y) for x in range(50,55) for y in (23,24,25)}
STADIUM = {(x,y) for x in range(32,47) for y in range(9,17)}
CENTER = {(x,y) for x in range(29,34) for y in range(32,37)}
TERRACE = {(x,y) for x in range(6,20) for y in range(31,34)}


def read(name):
    return json.loads((HERE/name).read_bytes())


def validate_ids(reg,plan):
    check(reg["schema"]=="blue-mapid-lab-extended-v1" and plan["owner"]=="galar","unrecognized registrar")
    for mid,slug,name,source in RESERVED:
        key="galar:swsh:"+slug
        record=reg["maps"].get(key,{})
        entries=[r for r in plan["maps"] if r["id"]==mid or r["key"]==key]
        check([k for k,r in reg["maps"].items() if r.get("id")==mid]==[key] and
              record.get("owner")=="galar" and record.get("id")==mid and record.get("state")=="reserved"
              and entries==[{"id":mid,"key":key,"name":name,"source_code":source,"state":"reference_only"}],
              f"ambiguous Galar exterior reservation: {mid}")


def paths(by,dry):
    south,east,view,stadium,center=(tuple(MARKS[k]) for k in
                                   ("route_4","route_5","western_viewpoint","stadium","center"))
    road=by["P"]|by["X"]
    public=reachable(south,dry)
    check(TERRACE<=dry and public==dry-TERRACE and reachable((6,31),dry)==TERRACE,
          "an extra terrace is isolated or the ornamental enclosure was opened")
    check(len(public)>=1800 and reachable(south,road)==road and
          {tuple(v) for v in MARKS.values()}<=road,"missing reviewed dry approach")
    check(east not in reachable(south,dry-BRIDGE),"there is an unreviewed dry ford to Route 5")
    targets=(view,stadium,center,east)
    return len(public),tuple(road_distance(south,p,road) for p in targets)


def stadium_art(x,y):
    if y in (9,10,11):
        return 1989 if x==32 else 1991 if x==46 else 1990
    if y in (12,15,16):
        return 1992 if x==32 else 1996 if x==46 else 2000
    return 1994 if x%2 else 1995


def geometry(doc):
    check((doc["schema"],doc["id"],doc["key"])==(SCHEMA,MID,KEY) and
          tuple(doc["size"])==SIZE and doc["marks"]==MARKS and doc["sealed"]==SEALED,
          "wrong Turffield exterior identity")
    w,h=SIZE
    glyphs=".BCDFPQRSX"
    rows=doc["rows"]
    check(len(rows)==h and all(len(row)==w and set(row)<=set(glyphs) for row in rows),"unknown exterior glyph")
    by={c:{(x,y) for y,row in enumerate(rows) for x,s in enumerate(row) if s==c} for c in glyphs}
    border={(x,y) for x in range(w) for y in range(h) if x in (0,w-1) or y in (0,h-1)}
    check(by["B"]==border and by["D"]=={tuple(SEALED[k]) for k in ("stadium","center")},
          "both route caps and both building doors must remain sealed")
    check(by["S"]==STADIUM-by["D"] and by["C"]==CENTER-by["D"],"wrong exterior landmark footprints")
    water={(x,y) for x in (51,52,53) for y in range(1,43)}-BRIDGE
    banks={(x,y) for x in (50,54) for y in range(1,43)}-BRIDGE
    check(by["X"]==BRIDGE and by["R"]==water and banks<=by["F"],
          "route requires one dry bridge and continuous protected canal")
    check(len(by["Q"])==24 and all(x<19 and y<12 for x,y in by["Q"]),
          "west hill geoglyph marker cannot enter town or disappear")
    plane=w*h
    cells=[0]*(plane*3)
    for y,row in enumerate(rows):
        for x,c in enumerate(row):
            i=y*w+x
            cells[i]=(808+x%2 if c=="B" else WALL if c in "CFQSD" else WATER if c=="R" else
                      PAVING if c=="X" else 484+(x+y)%4 if c=="P" else 385+(3*x+y)%5)
            if (x,y) in STADIUM:
                cells[i+plane]=stadium_art(x,y)
            elif (x,y) in CENTER:
                cells[i+plane]=1960+8*(y-32)+(x-29)
            elif c=="Q":
                cells[i+plane]=PAVING
    paths(by,by["."]|by["P"]|by["X"])
    return cells,by


def verify_palette(cells,by,p,priorities,tags):
    w,h=SIZE
    n=w*h
    floor=set(cells[:n])
    overlays=set(cells[n:2*n])-{0}
    used=floor|overlays
    check(390 not in used and all(384<=t<min(len(p),len(priorities),len(tags),384+16064//4) for t in used)
          and all((p[t]&15)==(15 if t in BASE_BLOCKED else 0) and priorities[t]==0 for t in floor)
          and all((p[t]&15) in (0,15) and priorities[t] in (0,1) for t in overlays)
          and all(tags[t]==(6 if t==WATER else 0) for t in used),
          "mounted Kanto roles, walls or facade priorities differ")
    dry=dry_cells(*SIZE,cells,p)
    check(dry==by["."]|by["P"]|by["X"],"actual Kanto passage differs from the reviewed exterior")
    return paths(by,dry)


def serialize(cells,pid):
    raw=map_bytes(*SIZE,cells,pid)
    m=loads(raw)
    a=m.attrs
    check(m.name=="RPG::Map" and a["@tileset_id"]==pid and (a["@width"],a["@height"])==SIZE
          and a["@events"]=={} and a["@encounter_list"]==[] and a["@autoplay_bgm"] is False and
          a["@autoplay_bgs"] is False,"a terrain-only exterior cannot have gameplay or audio")
    return raw


def frozen_map(doc,atlas,pal,pid):
    check(pal["@id"]==pid and pal["@tileset_name"].decode("ascii") in SHEET_NAMES and
          len(atlas)==PNG_SIZE and sha256(atlas).hexdigest()==PNG_SHA and atlas.startswith(b"\x89PNG\r\n\x1a\n") and
          atlas[12:16]==b"IHDR" and struct.unpack_from(">II",atlas,16)==(256,16064) and
          all(sha256(pal[k].data).hexdigest()==v for k,v in TABLE_SHA.items()),
          "not the exact existing Kanto Outside palette")
    cells,by=geometry(doc)
    public,steps=verify_palette(cells,by,*(table_values(pal[k])[1] for k in TABLE_SHA))
    raw=serialize(cells,pid)
    return raw,{"marker":MARKER,"id":MID,"size":list(SIZE),"public_dry":public,
                "isolated_terrace":len(TERRACE),"path_steps":dict(zip(("view","stadium","center","east"),steps)),
                "bridge_tiles":len(by["X"]),"water_tiles":len(by["R"]),"glyph_tiles":len(by["Q"]),
                "sealed":len(SEALED),"events":0,"encounters":0,"integrated":False,"native":False,
                "atlas_sha256":PNG_SHA,"map_sha256":sha256(raw).hexdigest()}


def stage(game,output,doc):
    game,output=game.resolve(strict=True),output.resolve()
    check(not output.exists() and output.parent.is_dir() and not output.is_relative_to(game)
          and not game.is_relative_to(output),"new detached output required")
    validate_ids(read("extended_registry.json"),read("galar_lab_candidate.json"))
    ix=loads(safe_file(game,"Data/MapInfos.rxdata",4_000_000))
    check(isinstance(ix,dict) and KANTO_MAP_ID in ix and MID not in ix and
          not any(re.fullmatch(r"map0*7003\.rxdata",p.name,re.I) for p in (game/"Data").iterdir()),
          "reserved exterior already exists or Kanto source is missing")
    pid=loads(safe_file(game,f"Data/Map{KANTO_MAP_ID}.rxdata",4_000_000)).attrs["@tileset_id"]
    cat=loads(safe_file(game,"Data/Tilesets.rxdata",8_000_000))
    check(type(pid) is int and 0<pid<len(cat) and cat[pid] is not None and
          cat[pid].name=="RPG::Tileset","missing mounted Kanto palette")
    pal=cat[pid].attrs
    art=pal["@tileset_name"].decode("ascii")
    check(art in SHEET_NAMES,"unexpected mounted palette path")
    raw,receipt=frozen_map(doc,safe_file(game,f"Graphics/Tilesets/{art}.png",PNG_SIZE),pal,pid)
    output.mkdir()
    with (output/f"Map{MID}.rxdata").open("xb") as f:
        f.write(raw)
    with (output/"turffield-receipt.json").open("x",encoding="utf8") as f:
        f.write(json.dumps(receipt,indent=2)+"\n")
    return receipt


if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("Usage: galar_turffield.py <immutable Kanto Lab> <new detached output>")
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2]),read("galar_turffield_layout.json")),indent=2))
