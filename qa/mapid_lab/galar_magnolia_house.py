"""Author the sealed Magnolia house interior using the reviewed Kanto inside palette."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

import galar_postwick_pilot as p
import galar_wedgehurst_station as st
import galar_route02 as r2
from galar_sonia_lab import KANTO_IDS, PALETTE_TABLES

MID=7025
KEY="galar:swsh:professor_magnolia_home"
SIZE=(24,18)
SCHEMA="blue-mapid-galar-magnolia-house-sealed-v1"
MARKER="MAPID_GALAR_B02A_MAGNOLIA_INTERIOR_SEALED_OK"
MARKS={"entrance":[11,16],"central_aisle":[11,13],"table_south":[11,11],
       "table_west":[8,8],"table_east":[15,8],"kitchen_front":[18,5]}
SEALED={"route_2_door":[11,17]}
TABLE={(x,y) for x in range(9,15) for y in (7,8,9)}
CHAIRS={(9,6),(11,6),(13,6),(10,10),(12,10),(14,10)}
CABINETS={(x,y) for x in range(16,21) for y in (2,3,4)}
SHELVES={(x,y) for x in range(3,9) for y in (2,3)}
CARPET={9:1245,10:1246,11:1246,12:1246,13:1247}


def validate_ids(registry,candidate):
    # Includes exclusive 7025 and Route 2 (7012), the one candidate return.
    r2.validate_ids(registry,candidate)


def shape(doc):
    p.check((doc["schema"],doc["id"],doc["key"])==(SCHEMA,MID,KEY) and
            doc["marks"]==MARKS and doc["sealed"]==SEALED,
            "unreviewed Magnolia house identity or future door")
    w,h=doc["size"]
    rows=doc["rows"]
    glyphs=".WNBTDCFE"
    p.check((w,h)==SIZE and len(rows)==h and all(len(row)==w and set(row)<=set(glyphs) for row in rows),
            "unreviewed house layout")
    by={c:{(x,y) for y,row in enumerate(rows) for x,s in enumerate(row) if s==c}
        for c in glyphs}
    edge={(x,y) for y in range(h) for x in range(w) if x in (0,w-1) or y in (0,h-1)}
    p.check(edge<=by["W"]|by["N"] and tuple(SEALED["route_2_door"]) in by["W"],
            "house boundary or Rota 2 door unsealed")
    p.check(by["T"]==TABLE and by["C"]==CHAIRS and by["D"]==CABINETS and
            by["B"]==SHELVES and by["E"]=={(x,16) for x in CARPET},
            "shared table, kitchen, chairs, shelves or vestibule lost")
    n=w*h
    cells=[0]*(n*3)
    for y,row in enumerate(rows):
        for x,c in enumerate(row):
            i=y*w+x
            floor=(760,769,770)[(x+y)%3]
            ornament=None
            if c=="W": floor=542
            if c=="N": floor=416
            if c=="E": floor=CARPET[x]
            if c=="B": ornament=(1515,1516,1517)[(x+y)%3]
            if c=="T": ornament=(1936,1938,1945)[(x+y)%3]
            if c=="D": ornament=(1794,1796)[x%2]
            if c=="C": ornament=1663 if y==6 else 1675
            if c=="F": ornament=1778
            if ornament is not None:
                floor=521
                cells[i+n]=ornament
            cells[i]=floor
    dry=by["."]|by["E"]
    solid=set.union(*(by[c] for c in "WNBTDCF"))
    start,center,kitchen=(tuple(MARKS[k]) for k in ("entrance","central_aisle","kitchen_front"))
    poses={tuple(MARKS[k]) for k in ("table_south","table_west","table_east")}
    p.check({tuple(v) for v in MARKS.values()}<=dry and p.reachable(start,dry)==dry and
            {center,kitchen}<=p.reachable(start,dry-poses),
            "room cannot approach or skirt the table while standing spaces are occupied")
    return cells,dry,solid


def passage(doc,flags):
    cells,dry,hard=shape(doc)
    p.check(p.dry_cells(*SIZE,cells,flags)==dry and not dry&hard,
            "source collision differs from sealed Magnolia geometry")
    return cells,dry,hard


def source_map(doc,atlas,pal,pid,lab,house):
    # Verify the already delivered Kanto sheet and usage in both existing
    # rooms. No copying geometry, dialogue, events or actors from any donor.
    allowed={st.ATLAS,*("FRLG_"+tag+"_"+st.ATLAS for tag in ("Preview","Pilot")),"BlueLab_kanto_"+st.ATLAS}
    p.check(pal["@id"]==pid and pal["@tileset_name"].decode("ascii") in allowed and
            lab["@tileset_id"]==house["@tileset_id"]==pid and
            len(atlas)==st.PNG_SIZE and sha256(atlas).hexdigest()==st.PNG_SHA and
            atlas.startswith(b"\x89PNG\r\n\x1a\n") and atlas[12:16]==b"IHDR" and
            all(sha256(pal[key].data).hexdigest()==value for key,value in PALETTE_TABLES.items()),
            "installed palette differs from authenticated Kanto lab/home role")
    _,a=p.table_values(lab["@data"])
    _,b=p.table_values(house["@data"])
    _,flags=p.table_values(pal["@passages"])
    sw,sh=struct.unpack_from(">II",atlas,16)
    cells,dry,hard=passage(doc,flags)
    p.check(sw==256 and sh%32==0 and (set(cells)-{0})<=set(a)|set(b) and
            all(384<=x<min(384+sh//4,len(flags)) for x in set(cells)-{0}),
            "tile did not occur in either exact Kanto donor role")
    raw=p.map_bytes(*SIZE,cells,pid)
    result=p.loads(raw).attrs
    p.check(result["@events"]=={} and result["@encounter_list"]==[] and result["@tileset_id"]==pid,
            "not a fully inert room")
    return raw,{"marker":MARKER,"id":MID,"size":list(SIZE),"palette_id_at_review":pid,
                "atlas_sha256":st.PNG_SHA,"map_sha256":sha256(raw).hexdigest(),
                "walkable_cells":len(dry),"solid_cells":len(hard),"sealed_landmarks":len(SEALED),
                "events":0,"warps":0,"story_active":False,"maps_written":0,
                "native":False,"integrated":False}


def stage(game,out,doc):
    game=game.resolve(strict=True)
    out=out.resolve()
    p.check(not out.exists() and out.parent.is_dir() and not out.is_relative_to(game)
            and not game.is_relative_to(out),"only new scratch outside game")
    validate_ids(*(json.loads((p.HERE/k).read_bytes()) for k in ("extended_registry.json","galar_lab_candidate.json")))
    index=p.loads(p.safe_file(game,"Data/MapInfos.rxdata",4_000_000))
    p.check(set(KANTO_IDS)<=set(index) and MID not in index and not any(
        re.fullmatch(r"map0*7025\.rxdata",x.name,re.IGNORECASE) for x in (game/"Data").iterdir()),
        "Kanto lab/home unavailable or Magnolia ID/file already exists")
    labels=[index[i].attrs["@name"].decode("utf-8-sig").casefold() for i in KANTO_IDS]
    p.check("oak" in labels[0] and ("player" in labels[1] or "jogador" in labels[1]),
            "mounted Kanto labels do not match the existing laboratory/home roles")
    a,b=(p.loads(p.safe_file(game,f"Data/Map{i}.rxdata",4_000_000)).attrs for i in KANTO_IDS)
    pal_id=a["@tileset_id"]
    catalog=p.loads(p.safe_file(game,"Data/Tilesets.rxdata",8_000_000))
    p.check(type(pal_id)is int and 0<pal_id<len(catalog) and catalog[pal_id].name=="RPG::Tileset",
            "invalid mounted lab palette index")
    pal=catalog[pal_id].attrs
    name=pal["@tileset_name"].decode("ascii")
    p.check(name in {st.ATLAS,"FRLG_Preview_"+st.ATLAS,"FRLG_Pilot_"+st.ATLAS,"BlueLab_kanto_"+st.ATLAS},
            "untrusted Kanto interior tileset path")
    raw,proof=source_map(doc,p.safe_file(game,f"Graphics/Tilesets/{name}.png",st.PNG_SIZE),pal,pal_id,a,b)
    out.mkdir()
    with (out/"Map7025.rxdata").open("xb") as f:
        f.write(raw)
    proof["maps_written"]=1
    with (out/"magnolia-house-receipt.json").open("x",encoding="utf8") as f:
        json.dump(proof,f,indent=2);f.write("\n")
    return proof


if __name__=="__main__":
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2]),
                           json.loads((p.HERE/"galar_magnolia_house_layout.json").read_bytes())),indent=2))
