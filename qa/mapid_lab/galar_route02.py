"""B02a: authored R02 terrain only, using the authentic existing Kanto atlas."""
from hashlib import sha256
import json
import re
from pathlib import Path
import struct
import sys

from galar_postwick_pilot import (
    HERE, KANTO_MAP_ID, PERIMETER_TILES, PNG_SHA, PNG_SIZE, SHEET_NAMES,
    TABLE_SHA, check, dry_cells, loads, map_bytes, reachable, safe_file, table_values,
)
from galar_wedgehurst import GOLD, validate_ids as wedgehurst_ids

ID=7012
KEY="galar:swsh:route_02"
SIZE=(52,42)
WATER,STONE,GRASS=1072,401,390
FACADE=(39,7,7,5)
MARKS={"wedgehurst_approach":[8,40],"grass_path":[10,35],"west_bank":[21,23],
       "stone_bridge":[24,23],"east_bank":[27,23],"magnolia_approach":[42,12],
       "courtyard":[42,21],"optional_island":[12,9],"optional_nw_shore":[3,5]}
SEALED={"wedgehurst":[8,41],"magnolia_door":[42,11]}
MARKER="MAPID_GALAR_B02A_ROUTE02_SEALED_SOURCE_OK"


def validate_ids(registry,candidate):
    wedgehurst_ids(registry,candidate)
    for mid,key,source in ((ID,KEY,"R02"),(7025,"galar:swsh:professor_magnolia_home","named_area")):
        row=registry["maps"].get(key,{})
        entries=[r for r in candidate["maps"] if r["id"]==mid or r["key"]==key]
        check(row.get("id")==mid and row.get("owner")=="galar" and row.get("state")=="reserved"
              and [k for k,r in registry["maps"].items() if r.get("id")==mid]==[key]
              and len(entries)==1 and entries[0]["key"]==key and entries[0]["id"]==mid
              and entries[0]["source_code"]==source and entries[0]["state"]=="reference_only",
              f"ambiguous route/future identity {mid}")


def verify_water_boundary(dry,by):
    start=tuple(MARKS["wedgehurst_approach"])
    house=tuple(MARKS["magnolia_approach"])
    land=reachable(start,dry)
    check(house in land and tuple(MARKS["courtyard"]) in land and
          not (house in reachable(start,dry-by["H"])), "dry route bypasses water/stone bridge")
    check(not (land & (by["I"]|by["O"]|by["M"]|by["W"]|by["B"]|by["F"])),
          "future lake, shore, house or perimeter became part of dry route")
    for key,char in (("optional_island","I"),("optional_nw_shore","O")):
        anchor=tuple(MARKS[key])
        check(anchor in dry and by[char] <= reachable(anchor,dry),
              "bad optional area: must be a real dry island, even while unreachable")
    return land


def geometry(doc):
    w,h=doc["size"]
    rows=doc["rows"]
    glyphs=".BFGHIO MPQW".replace(" ","")
    check((doc["schema"],doc["id"],doc["key"])==("blue-mapid-galar-route02-sealed-v1",ID,KEY)
          and (w,h)==SIZE and len(rows)==h and all(len(row)==w and set(row)<=set(glyphs) for row in rows)
          and doc["marks"]==MARKS and doc["sealed"]==SEALED,"unreviewed Route 2 layout or anchors")
    by={c:set() for c in glyphs}
    xx,yy,width,ht=FACADE
    field=w*h
    cells=[0]*(field*3)
    for y,row in enumerate(rows):
        for x,c in enumerate(row):
            by[c].add((x,y))
            idx=y*w+x
            floor=385+(3*x+7*y)%5
            if c=="B":floor=808+x%2
            if c=="W":floor=WATER
            if c in "HQ":floor=STONE
            if c=="P":floor=484+((x+y)%4)
            if c=="G":cells[idx+field]=GRASS
            if c=="F":cells[idx+field]=1668 if rows[y][x-1]=="F" or rows[y][x+1]=="F" else 1665
            if c=="M":
                check(xx<=x<xx+width and yy<=y<yy+ht,"a second facade or misplaced Magnolia cell")
                off=x-xx
                col=off if off<2 else 4-(width-1-off) if off>=width-2 else 2
                floor=808+x%2
                cells[idx+field]=GOLD[y-yy][col]   # sealed window facade, not a linked door
            cells[idx]=floor
    edge={(x,y) for x in range(w) for y in range(h) if x in (0,w-1) or y in (0,h-1)}
    check(edge<=by["B"] and len(by["M"])==width*ht and
          tuple(SEALED["magnolia_door"]) in by["M"] and tuple(SEALED["wedgehurst"]) in by["B"],
          "perimeter, future connection or Magnolia facade is no longer fully sealed")
    check(by["H"]=={(x,y) for x in range(22,27) for y in (22,23,24)} and
          len(by["G"])>=100 and len(by["W"])>=500 and len(by["Q"])>=30,
          "missing reviewed bridge, grass, lake or courtyard")
    lake={p for p in by["W"] if p[1]<22}
    check(lake <= reachable(tuple(MARKS["optional_island"]),lake|by["I"]),
          "main lake or optional island not connected to water")
    path=by["P"]|by["H"]|by["Q"]
    check({tuple(v) for k,v in MARKS.items() if not k.startswith("optional_")}<=path and
          reachable(tuple(MARKS["wedgehurst_approach"]),path)==path,
          "stone/dirt route must be fully connected without crossing the tall grass")
    verify_water_boundary(set.union(*(by[c] for c in ".PHQGIO")),by)
    return cells,by


def actual_passage(cells,by,passes,tags):
    w,h=SIZE
    check(all(384<=t<min(len(passes),len(tags),384+16064//4) for t in set(cells)-{0})
          and tags[WATER]==6 and tags[GRASS]==2 and tags[STONE]==0 and
          all(passes[t]&15==15 for t in (*PERIMETER_TILES,WATER)),
          "Kanto role passability/terrain palette differs")
    dry=dry_cells(w,h,cells,passes)
    check((by["P"]|by["H"]|by["Q"]|by["G"]|by["I"]|by["O"])<=dry and
          not dry&(by["B"]|by["W"]|by["M"]|by["F"]),"atlas passage does not match author layout")
    return verify_water_boundary(dry,by)


def frozen_map(doc,atlas,pal,pid):
    # Can be called with the exact source archive in a read-only review. On
    # assembly stage() still finds and authenticates the currently mounted
    # Pallet palette before this method is reachable.
    name=pal["@tileset_name"].decode("ascii")
    check(name in SHEET_NAMES and pal["@id"]==pid,"wrong installed Kanto palette")
    check(len(atlas)==PNG_SIZE and sha256(atlas).hexdigest()==PNG_SHA and
          atlas.startswith(b"\x89PNG\r\n\x1a\n") and atlas[12:16]==b"IHDR" and
          struct.unpack_from(">II",atlas,16)==(256,16064) and
          all(sha256(pal[k].data).hexdigest()==v for k,v in TABLE_SHA.items()),
          "wrong real Kanto atlas, passage, priority or tags")
    cells,by=geometry(doc)
    land=actual_passage(cells,by,table_values(pal["@passages"])[1],table_values(pal["@terrain_tags"])[1])
    raw=map_bytes(*SIZE,cells,pid)
    obj=loads(raw)
    check(obj.attrs["@tileset_id"]==pid and obj.attrs["@events"]=={} and
          obj.attrs["@encounter_list"]==[] and (obj.attrs["@width"],obj.attrs["@height"])==SIZE,
          "map serialization violated terrain-only contract")
    return raw,{"marker":MARKER,"id":ID,"size":list(SIZE),"native":False,"integrated":False,"events":0,
                "maps_written":0,"grass":len(by["G"]),"stone_bridge":len(by["H"]),
                "lake":len(by["W"]),"dry_component":len(land),
                "map_sha256":sha256(raw).hexdigest(),"atlas_sha256":PNG_SHA}


def stage(game,output,doc):
    game=game.resolve(strict=True)
    output=output.resolve()
    check(not output.exists() and output.parent.is_dir() and not output.is_relative_to(game)
          and not game.is_relative_to(output),"new scratch outside game required")
    validate_ids(*(json.loads((HERE/p).read_bytes()) for p in ("extended_registry.json","galar_lab_candidate.json")))
    idx=loads(safe_file(game,"Data/MapInfos.rxdata",4_000_000))
    check(KANTO_MAP_ID in idx and ID not in idx and
          not any(re.fullmatch(r"map0*7012\.rxdata",f.name,re.IGNORECASE) for f in (game/"Data").iterdir()),
          "Route 2 already has a map index/physical file or Pallet is absent")
    pid=loads(safe_file(game,"Data/Map276.rxdata",4_000_000)).attrs["@tileset_id"]
    palettes=loads(safe_file(game,"Data/Tilesets.rxdata",8_000_000))
    check(type(pid) is int and 0<pid<len(palettes) and palettes[pid].name=="RPG::Tileset","unexpected palette")
    p=palettes[pid].attrs
    name=p["@tileset_name"].decode("ascii")
    check(name in SHEET_NAMES,"unexpected palette graphic")
    raw,receipt=frozen_map(doc,safe_file(game,f"Graphics/Tilesets/{name}.png",PNG_SIZE),p,pid)
    output.mkdir()
    with (output/"Map7012.rxdata").open("xb") as f:
        f.write(raw)
    receipt["maps_written"]=1
    with (output/"route02-receipt.json").open("x",encoding="utf8") as f:
        json.dump(receipt,f,indent=2);f.write("\n")
    return receipt


if __name__=="__main__":
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2]),
                          json.loads((HERE/"galar_route02_layout.json").read_bytes())),indent=2))
