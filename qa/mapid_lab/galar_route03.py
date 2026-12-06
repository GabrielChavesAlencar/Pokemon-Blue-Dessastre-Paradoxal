"""Galar B03a: original Route 3 terrain only. No connection or event is active."""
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

MID, KEY = 7013, "galar:swsh:route_03"
SIZE = 58,36
SCHEMA = "blue-mapid-galar-route03-sealed-v1"
MARKER = "MAPID_GALAR_B03A_ROUTE03_SEALED_SOURCE_OK"
RESERVED = ((MID,"route_03","Rota 3","R03"),(7002,"motostoke","Motostoke","C03"),
            (7026,"galar_mine","Galar Mine","named_area"))
MARKS = {
    "motostoke":[56,28], "mine":[19,1], "split":[41,23], "rejoin":[28,22],
    "north_turn":[35,16], "south_turn":[37,29], "plant_view":[37,10],
    "camp":[23,7], "isolated_cliff":[8,13],
}
SEALED = {"motostoke":[57,28], "mine":[19,0], "plant":[37,9], "cliff":[8,9]}
SOLID = {808,809,1665,1668}
GRASS, STONE = 390,401


def validate_ids(registry,candidate):
    check(registry["schema"]=="blue-mapid-lab-extended-v1" and candidate["owner"]=="galar",
          "wrong regional registry")
    for mid,slug,name,code in RESERVED:
        key="galar:swsh:"+slug
        records=registry["maps"]
        own=records.get(key,{})
        entries=[r for r in candidate["maps"] if r["id"]==mid or r["key"]==key]
        check([k for k,r in records.items() if r.get("id")==mid]==[key] and
              own.get("owner")=="galar" and own.get("state")=="reserved" and
              own.get("id")==mid and entries==[{"id":mid,"key":key,"name":name,"source_code":code,
                                                 "state":"reference_only"}],
              f"ambiguous or missing reserved Galar ID {mid}")


def checks(by,dry):
    start,north=map(tuple,(MARKS["motostoke"],MARKS["mine"]))
    roads=by["P"]|by["Q"]
    cliff=by["I"]
    cliff_anchor=tuple(MARKS["isolated_cliff"])
    public=dry-cliff
    check(cliff_anchor in cliff and len(cliff)>=35 and reachable(cliff_anchor,dry)==cliff,
          "mine-only cliff has an unsolicited dry connection")
    check(start in public and len(public)>=500 and reachable(start,dry)==public,
          "route has an orphan clearing or an inaccessible public approach")
    check({tuple(a) for n,a in MARKS.items() if n!="isolated_cliff"}<=roads and
          reachable(start,roads)==roads,"the Motostoke-to-mine road must be one dry network")
    w,h=SIZE
    upper_cut={(36,y) for y in range(0,23)}
    lower_cut={(36,y) for y in range(23,h)}
    check(bool(roads&upper_cut) and bool(roads&lower_cut) and
          north in reachable(start,roads-upper_cut) and north in reachable(start,roads-lower_cut) and
          north not in reachable(start,dry-upper_cut-lower_cut),
          "the two hillside branches must work separately without an unreviewed bypass")
    return len(public),road_distance(start,north,roads)


def geometry(doc):
    check((doc["schema"],doc["id"],doc["key"])==(SCHEMA,MID,KEY) and tuple(doc["size"])==SIZE
          and doc["marks"]==MARKS and doc["sealed"]==SEALED,"wrong Route 3 layout contract")
    w,h=SIZE
    rows=doc["rows"]
    glyphs=".BFGIPQR"
    check(len(rows)==h and all(len(row)==w and set(row)<=set(glyphs) for row in rows),
          "unknown Route 3 tile role")
    by={c:{(x,y) for y,row in enumerate(rows) for x,s in enumerate(row) if s==c} for c in glyphs}
    border={(x,y) for x in range(w) for y in range(h) if x in (0,w-1) or y in (0,h-1)}
    check(by["B"]==border and tuple(SEALED["plant"]) in by["F"] and
          tuple(SEALED["cliff"]) in by["R"],"a physical route limit or visible plant was unsealed")
    check(len(by["F"])==25 and len(by["Q"])==6 and len(by["G"])>=50,
          "missing mine mouth stone, energy plant silhouette, or grass pockets")
    layer=w*h
    cells=[0]*(layer*3)
    for y,row in enumerate(rows):
        for x,c in enumerate(row):
            idx=y*w+x
            cells[idx]=(808+x%2 if c in "BR" else (1665 if (x+y)%2==0 else 1668) if c=="F"
                        else STONE if c=="Q" else 484+(x+y)%4 if c=="P" else 385+(x*3+y*7)%5)
            if c=="G":
                cells[idx+layer]=GRASS
    checks(by,by["."]|by["G"]|by["I"]|by["P"]|by["Q"])
    return cells,by


def actual_passage(cells,by,passes,priorities,tags):
    used=(set(cells)-{0})|SOLID
    check(all(384<=i<min(len(passes),len(priorities),len(tags),384+16064//4)
              for i in used),"tile falls outside the reviewed Outside table")
    check(tags[GRASS]==2 and all(tags[t]==0 for t in used-{GRASS}) and
          all(priorities[t]==0 for t in used) and all(passes[t]&15==15 for t in SOLID),
          "wrong exact Kanto palettes for dry grass or blockers")
    dry=dry_cells(*SIZE,cells,passes)
    check(dry==by["."]|by["G"]|by["I"]|by["P"]|by["Q"],"Kanto passage differs from the authored mask")
    return checks(by,dry)


def wrap_map(cells,pid):
    raw=map_bytes(*SIZE,cells,pid)
    m=loads(raw)
    a=m.attrs
    check(m.name=="RPG::Map" and (a["@width"],a["@height"])==SIZE and a["@tileset_id"]==pid and
          a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
          "sealed terrain unexpectedly contains events, encounters or audio")
    return raw


def frozen_map(doc,atlas,pal,pid):
    check(pal["@id"]==pid and pal["@tileset_name"].decode("ascii") in SHEET_NAMES and
          len(atlas)==PNG_SIZE and sha256(atlas).hexdigest()==PNG_SHA and
          atlas.startswith(b"\x89PNG\r\n\x1a\n") and atlas[12:16]==b"IHDR" and
          struct.unpack_from(">II",atlas,16)==(256,16064) and
          all(sha256(pal[key].data).hexdigest()==digest for key,digest in TABLE_SHA.items()),
          "not the exact authorized Kanto palette")
    cells,by=geometry(doc)
    public,distance=actual_passage(cells,by,*(table_values(pal[key])[1] for key in
                                      ("@passages","@priorities","@terrain_tags")))
    raw=wrap_map(cells,pid)
    return raw,{"marker":MARKER,"id":MID,"size":list(SIZE),"dry_public":public,"dry_road_steps":distance,
                "grass":len(by["G"]),"isolated_cliff":len(by["I"]),"sealed_thresholds":len(SEALED),
                "events":0,"encounters":0,"integrated":False,"native":False,"atlas_sha256":PNG_SHA,
                "map_sha256":sha256(raw).hexdigest()}


def read(name):
    return json.loads((HERE/name).read_bytes())


def stage(game,output,doc):
    game,output=game.resolve(strict=True),output.resolve()
    check(not output.exists() and output.parent.is_dir() and
          not output.is_relative_to(game) and not game.is_relative_to(output),"detached output required")
    validate_ids(read("extended_registry.json"),read("galar_lab_candidate.json"))
    ix=loads(safe_file(game,"Data/MapInfos.rxdata",4_000_000))
    check(isinstance(ix,dict) and KANTO_MAP_ID in ix and MID not in ix and
          not any(re.fullmatch(r"map0*7013\.rxdata",p.name,re.IGNORECASE) for p in (game/"Data").iterdir()),
          "Route 3 slot or candidate map already occupied")
    pid=loads(safe_file(game,"Data/Map276.rxdata",4_000_000)).attrs["@tileset_id"]
    catalog=loads(safe_file(game,"Data/Tilesets.rxdata",8_000_000))
    check(type(pid) is int and 0<pid<len(catalog) and
          catalog[pid] is not None and catalog[pid].name=="RPG::Tileset","unknown Kanto palette")
    pal=catalog[pid].attrs
    atlas=pal["@tileset_name"].decode("ascii")
    check(atlas in SHEET_NAMES,"unapproved graphic path")
    raw,report=frozen_map(doc,safe_file(game,f"Graphics/Tilesets/{atlas}.png",PNG_SIZE),pal,pid)
    output.mkdir()
    with (output/"Map7013.rxdata").open("xb") as f:
        f.write(raw)
    with (output/"route-03-receipt.json").open("x",encoding="utf8") as f:
        f.write(json.dumps(report,indent=2)+"\n")
    return report


if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("Usage: galar_route03.py <immutable Kanto> <new detached output>")
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2]),read("galar_route03_layout.json")),indent=2))
