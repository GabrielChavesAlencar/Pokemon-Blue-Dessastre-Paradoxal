"""Galar Sonia lab: original sealed ground hall, no actors, events or transitions."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

import galar_postwick_pilot as p
import galar_wedgehurst_station as st
import galar_route02 as r2

MID=7024
KEY="galar:swsh:sonia_lab"
SIZE=(32,22)
SCHEMA="blue-mapid-galar-sonia-lab-ground-hall-sealed-v1"
MARKER="MAPID_GALAR_B02A_SONIA_LAB_HALL_SEALED_OK"
KANTO_IDS=(277,278)  # verified candidate mapping for FRLG source Map006/Map007
LANDMARKS={"vestibule":[15,20],"central_aisle":[16,14],"stair_approach":[4,11],
           "left_shelves":[10,7],"right_shelves":[24,7],"window_side":[25,9]}
SEALED={"future_street":[15,21],"stair_end":[4,10],"upper_gallery":[15,4]}
VIEW="https://archives.bulbagarden.net/wiki/File:Pokemon_Research_Lab_SwSh.png"
PALETTE_TABLES={"@passages":"0295d5c3d2f4600dd39084eff57eb3a2bc260e901a254479437a171486d3f1bd",
                "@priorities":"67759cb8981c23069c02112aad1c3dbc5c241fdfa0ab6b1358bd279f96311aa2",
                "@terrain_tags":"9240ffca69591dbe3602d230def12a320fdf28bf1bf93734fa84b1ebf69961c9"}
GROUND={"N":416,"W":542,"U":521,"R":529}
STAIR=((1256,1257,1256,1257),(1264,1265,1264,1265),
       (1270,1271,1270,1271),(1272,1273,1272,1273))
CARPET={13:1245,14:1246,15:1246,16:1246,17:1247}


def validate_ids(registry,candidate):
    r2.validate_ids(registry,candidate)
    own=registry["maps"].get(KEY,{})
    expected={"key":KEY,"name":"Laboratório de Sonia","source_code":"named_area","id":MID,
              "state":"reference_only"}
    rows=[r for r in candidate["maps"] if r["id"]==MID or r["key"]==KEY]
    p.check(own.get("state")=="reserved" and own.get("id")==MID and own.get("owner")=="galar"
            and [k for k,v in registry["maps"].items() if v.get("id")==MID]==[KEY] and
            rows==[expected],"ID 7024 is not the unique existing Sonia laboratory reservation")


def shape(doc):
    p.check(doc["schema"]==SCHEMA and doc["id"]==MID and doc["key"]==KEY and
            doc["landmarks"]==LANDMARKS and doc["sealed"]==SEALED and doc["source_view"]==VIEW and
            doc["presentation"]=="original_partial_ground_hall_not_1_to_1","unexpected hall identity/visual scope")
    w,h=doc["size"]
    rows=doc["rows"]
    glyphs=".WNURESBTCDF"
    p.check((w,h)==SIZE and len(rows)==h and all(len(row)==w and set(row)<=set(glyphs) for row in rows),
            "invalid hall grid")
    groups={k:set() for k in glyphs}
    cells=[0]*(w*h*3)
    for y,row in enumerate(rows):
        for x,c in enumerate(row):
            groups[c].add((x,y))
            i=y*w+x
            floor=(760,769,770)[(x+y)%3]
            ornament=None
            if c in GROUND:floor=GROUND[c]
            if c=="E":floor=CARPET[x]
            if c=="S":floor=STAIR[(y-4)%4][(x-3)%4]
            if c=="B":ornament=(1515,1516,1517)[(x+y)%3];floor=521
            if c=="T":ornament=1936 if x==11 else 1938 if x==20 else 1945;floor=521
            if c=="C":ornament=1663 if y==8 else 1675;floor=521
            if c=="D":ornament=(1794,1796)[(x+y)%2];floor=521
            if c=="F":ornament=1778;floor=521
            cells[i]=floor
            if ornament is not None:cells[i+w*h]=ornament
    open_cells=groups["."]|groups["E"]
    hard=set.union(*(v for k,v in groups.items() if k not in ".E"))
    boundary={(x,y) for x in range(w) for y in range(h) if x in (0,w-1) or y in (0,h-1)}
    p.check(boundary<=hard and rows[0]=="W"+"N"*(w-2)+"W" and
            rows[-1]=="W"*w and all(r[0]==r[-1]=="W" for r in rows) and
            {tuple(v) for v in SEALED.values()}<=hard and
            {(x,y) for x in range(1,w-1) for y in (1,2,3)}==groups["U"],
            "street shell or upper gallery has opened")
    p.check(groups["S"]=={(x,y) for x in range(3,7) for y in range(4,11)}
            and groups["R"]=={(x,4) for x in range(7,30)} and
            groups["T"]=={(x,y) for x in range(11,21) for y in (9,10,11)}
            and groups["C"]=={(x,y) for x in (12,14,16,18,20) for y in (8,12)}
            and groups["B"]=={(x,y) for x in (*range(9,14),*range(23,29)) for y in (5,6)},
            "missing or displaced staircase, rail, table, chairs or paired shelf wings")
    p.check({tuple(v) for v in LANDMARKS.values()}<=open_cells and
            p.reachable(tuple(LANDMARKS["vestibule"]),open_cells)==open_cells,
            "an interior approach or the common hall circulation is isolated")
    return cells,open_cells,hard


def passage(doc,flags):
    cells,dry,hard=shape(doc)
    p.check(p.dry_cells(*SIZE,cells,flags)==dry and not dry&hard,
            "source collision differs from sealed hall geometry")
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
                "events":0,"warps":0,"level_1_to_level_2":False,"maps_written":0,
                "native":False,"integrated":False}


def stage(game,out,doc):
    game=game.resolve(strict=True)
    out=out.resolve()
    p.check(not out.exists() and out.parent.is_dir() and not out.is_relative_to(game)
            and not game.is_relative_to(out),"only new scratch outside game")
    validate_ids(*(json.loads((p.HERE/k).read_bytes()) for k in ("extended_registry.json","galar_lab_candidate.json")))
    index=p.loads(p.safe_file(game,"Data/MapInfos.rxdata",4_000_000))
    p.check(set(KANTO_IDS)<=set(index) and MID not in index and not any(
        re.fullmatch(r"map0*7024\.rxdata",x.name,re.IGNORECASE) for x in (game/"Data").iterdir()),
        "Kanto lab/home unavailable or Sonia ID/file already exists")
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
    with (out/"Map7024.rxdata").open("xb") as f:
        f.write(raw)
    proof["maps_written"]=1
    with (out/"sonia-lab-receipt.json").open("x",encoding="utf8") as f:
        json.dump(proof,f,indent=2);f.write("\n")
    return proof


if __name__=="__main__":
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2]),
                           json.loads((p.HERE/"galar_sonia_lab_layout.json").read_bytes())),indent=2))
