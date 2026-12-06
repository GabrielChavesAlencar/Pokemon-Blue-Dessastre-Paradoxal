"""B03a: first Galar Mine original cave terrain; every doorway is sealed."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

from galar_postwick_pilot import HERE, check, dry_cells, loads, map_bytes, reachable, safe_file, table_values
from galar_rolling_fields import road_distance

MID, KEY, SIZE = 7026, "galar:swsh:galar_mine", (52,42)
SCHEMA = "blue-mapid-galar-mine01-sealed-v1"
MARKER = "MAPID_GALAR_B03A_FIRST_MINE_SEALED_SOURCE_OK"
KANTO_CAVE = 306  # Mt. Moon 1F in the Kanto MapID Lab; FRLG source Map036, palette 6.
ATLAS_NAMES = {"Caves","FRLG_Preview_Caves","FRLG_Pilot_Caves","BlueLab_kanto_Caves"}
ATLAS_SHA = "0e62c5731b40a9be632cf43a8d5bd28618008d9a4787204380a2fc6c27924e90"
TABLE_SHA = {
    "@passages":"e8f58e51740374837ca11e286c2c4fb80a89c4a06ae523dce782883cf866c135",
    "@priorities":"c229c717784b06fd39f87d2fa2e7c50792bb7249fc4df1003aba1e51342b6a43",
    "@terrain_tags":"6970fde21dc7262b39002abf74c3911032c6422aaafff54fb0b6f7505be0a6a2",
}
RESERVED = ((7013,"route_03","Rota 3","R03"),(7014,"route_04","Rota 4","R04"),
            (MID,"galar_mine","Galar Mine","named_area"),(7027,"galar_mine_2","Galar Mine No. 2","named_area"))
MARKS = {"route_3":[37,40],"route_4":[37,1],"route_3_cliff":[10,40],"first_fork":[24,31],
         "second_fork":[28,14],"lower_track":[38,26],"upper_track":[35,10],"lower_bridge":[32,22],
         "upper_bridge":[32,14],"ore_alcove":[16,14],"north_battle_approach":[37,6]}
SEALED = {"route_3":[37,41],"route_4":[37,0],"route_3_cliff":[10,41]}
BRIDGE = {(x,y) for x in range(31,34) for y in range(15,22)}
PASSABLE = {539,609,610,611,613,657,666}
BLOCKED = {494,505,521,529,557,565,1597,1605}
WALL_TAGS = {505,521,529}


def read(name):
    return json.loads((HERE/name).read_bytes())


def validate_ids(reg,candidate):
    check(reg["schema"]=="blue-mapid-lab-extended-v1" and candidate["owner"]=="galar","wrong Galar registry")
    for mid,slug,name,source in RESERVED:
        key="galar:swsh:"+slug
        own=reg["maps"].get(key,{})
        collisions=[k for k,r in reg["maps"].items() if r.get("id")==mid]
        candidate_rows=[r for r in candidate["maps"] if r["id"]==mid or r["key"]==key]
        check(collisions==[key] and own.get("id")==mid and own.get("owner")=="galar"
              and own.get("state")=="reserved" and
              candidate_rows==[{"id":mid,"key":key,"name":name,"source_code":source,"state":"reference_only"}],
              f"incorrect or conflicting reserved mine identity: {mid}")


def routes(by,dry):
    south,north,side=(tuple(MARKS[k]) for k in ("route_3","route_4","route_3_cliff"))
    check({tuple(v) for v in MARKS.values()}<=dry and reachable(south,dry)==dry and len(dry)>=750,
          "disconnected or missing mine landmark")
    check(north not in reachable(south,dry-BRIDGE) and side in reachable(south,dry-BRIDGE),
          "the bridge must be the only dry crossing, never on the side outlet route")
    for y in range(16,21):
        check(north not in reachable(south,dry-{(x,y) for x in range(31,34)}),
              "a dark gap row can be bypassed")
    lo,hi=(tuple(MARKS[k]) for k in ("lower_track","upper_track"))
    beds=[reachable(pos,by["T"]) for pos in (lo,hi)]
    check(lo in by["T"] and hi in by["T"] and not beds[0]&beds[1]
          and set.union(*beds)==by["T"] and all(len(s)>=12 for s in beds),
          "the two static track beds must remain separate")
    return road_distance(south,north,dry),road_distance(south,side,dry)


def geometry(doc):
    check((doc["schema"],doc["id"],doc["key"])==(SCHEMA,MID,KEY) and tuple(doc["size"])==SIZE
          and doc["marks"]==MARKS and doc["sealed"]==SEALED,"wrong first mine identity or landmarks")
    w,h=SIZE
    glyphs=".ABOPTVWX"
    rows=doc["rows"]
    check(len(rows)==h and all(len(r)==w and set(r)<=set(glyphs) for r in rows),"invalid mine glyphs")
    by={g:{(x,y) for y,r in enumerate(rows) for x,c in enumerate(r) if c==g} for g in glyphs}
    border={(x,y) for x in range(w) for y in range(h) if x in (0,w-1) or y in (0,h-1)}
    check(by["B"]==border and {tuple(a) for a in SEALED.values()}<=by["B"],"all three mouths must stay sealed")
    check(by["X"]==BRIDGE and len(by["O"])+len(by["A"])>=10,"missing plank bridge or mineral outcrops")
    cells=[0]*(w*h*3)
    for y,row in enumerate(rows):
        for x,c in enumerate(row):
            n=y*w+x
            cells[n]=(494 if c in "BV" else (505,521,529)[(x+y)%3] if c=="W" else
                      (557,565)[(x+y)%2] if c=="O" else (1597,1605)[(x+y)%2] if c=="A" else
                      539 if c=="X" else (657,666)[(x+y)%2] if c=="T" else
                      (609,611,613)[(x+y)%3] if c=="P" else 610)
    routes(by,by["."]|by["P"]|by["T"]|by["X"])
    return cells,by


def verify_roles(cells,by,passages,priorities,tags):
    used=set(cells)-{0}
    check(used==PASSABLE|BLOCKED and all(384<=i<min(len(passages),len(priorities),len(tags)) for i in used),
          "the cave uses a tile outside the reviewed atlas")
    check(all(passages[i]==0 for i in PASSABLE) and all(passages[i]==15 for i in BLOCKED)
          and all(priorities[i]==0 for i in used) and
          all(tags[i]==(4 if i in WALL_TAGS else 0) for i in used),"Kanto cave tile roles differ")
    dry=dry_cells(*SIZE,cells,passages)
    check(dry==by["."]|by["P"]|by["T"]|by["X"],"Kanto cave passage differs from the mask")
    return dry,routes(by,dry)


def serialize(cells,pid):
    raw=map_bytes(*SIZE,cells,pid)
    m=loads(raw)
    a=m.attrs
    check(m.name=="RPG::Map" and a["@tileset_id"]==pid and (a["@width"],a["@height"])==SIZE and
          a["@events"]=={} and a["@encounter_list"]==[] and a["@autoplay_bgm"] is False and
          a["@autoplay_bgs"] is False,"unexpected script, encounter or audio in sealed mine")
    return raw


def frozen_map(doc,atlas,pal,pid):
    check(pal["@id"]==pid and pal["@tileset_name"].decode("ascii") in ATLAS_NAMES and
          len(atlas)==95424 and sha256(atlas).hexdigest()==ATLAS_SHA and
          atlas.startswith(b"\x89PNG\r\n\x1a\n") and atlas[12:16]==b"IHDR" and
          struct.unpack_from(">II",atlas,16)==(256,6368) and
          all(sha256(pal[k].data).hexdigest()==v for k,v in TABLE_SHA.items()),
          "wrong exact Kanto Caves palette")
    cells,by=geometry(doc)
    dry,(through,side)=verify_roles(cells,by,*(table_values(pal[k])[1] for k in TABLE_SHA))
    raw=serialize(cells,pid)
    return raw,{"marker":MARKER,"id":MID,"size":list(SIZE),"dry":len(dry),"main_steps":through,
                "cliff_steps":side,"bridge_tiles":len(by["X"]),"track_impressions":len(by["T"]),
                "sealed":len(SEALED),"events":0,"encounters":0,"integrated":False,"native":False,
                "atlas_sha256":ATLAS_SHA,"map_sha256":sha256(raw).hexdigest()}


def stage(game,output,doc):
    game,output=game.resolve(strict=True),output.resolve()
    check(not output.exists() and output.parent.is_dir()
          and not output.is_relative_to(game) and not game.is_relative_to(output),"new detached output required")
    validate_ids(read("extended_registry.json"),read("galar_lab_candidate.json"))
    index=loads(safe_file(game,"Data/MapInfos.rxdata",4_000_000))
    check(isinstance(index,dict) and KANTO_CAVE in index and MID not in index and
          not any(re.fullmatch(r"map0*7026\.rxdata",p.name,re.I) for p in (game/"Data").iterdir()),
          "mine slot already occupied or Kanto cave absent")
    kanto=loads(safe_file(game,f"Data/Map{KANTO_CAVE}.rxdata",4_000_000))
    pid=kanto.attrs["@tileset_id"]
    list_=loads(safe_file(game,"Data/Tilesets.rxdata",8_000_000))
    check(type(pid) is int and 0<pid<len(list_) and list_[pid] is not None and
          list_[pid].name=="RPG::Tileset","Kanto cave has no mounted tileset")
    pal=list_[pid].attrs
    name=pal["@tileset_name"].decode("ascii")
    check(name in ATLAS_NAMES,"unapproved cave atlas path")
    raw,receipt=frozen_map(doc,safe_file(game,f"Graphics/Tilesets/{name}.png",95424),pal,pid)
    output.mkdir()
    with (output/f"Map{MID}.rxdata").open("xb") as f:
        f.write(raw)
    with (output/"galar-mine-01-receipt.json").open("x",encoding="utf8") as f:
        f.write(json.dumps(receipt,indent=2)+"\n")
    return receipt


if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("Usage: galar_mine01.py <immutable Kanto> <new detached output>")
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2]),read("galar_mine01_layout.json")),indent=2))
