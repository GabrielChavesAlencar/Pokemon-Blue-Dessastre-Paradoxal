"""B02c: original two-tier city terrain, no active lift or entrance."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

from galar_east_lake_axewell import validate_ids as east_reservations
from galar_rolling_fields import road_distance
from galar_postwick_pilot import (
    HERE, KANTO_MAP_ID, PERIMETER_TILES, PNG_SHA, PNG_SIZE, SHEET_NAMES, TABLE_SHA,
    check, dry_cells, loads, map_bytes, reachable, safe_file, table_values,
)
from galar_wedgehurst import GOLD

MID, KEY = 7002, "galar:swsh:motostoke"
SCHEMA = "blue-mapid-galar-motostoke-two-tiers-sealed-v1"
SIZE = 62, 46
MARKER = "MAPID_GALAR_B02C_MOTOSTOKE_TWO_TIERS_SOURCE_OK"
WATER, RAMP = 1072, 401
FACADES = ((6,1,7,5),(26,1,9,5),(47,1,11,5),
           (5,10,5,5),(12,39,7,5),(40,33,8,5))
LOWER_NAMES = {
    "wild_area_stair", "lower_center", "east_lift_lower", "west_lift_lower",
    "canalside_walk", "uniform_shop",
}
MARKS = {
    "wild_area_stair":[51,44],"lower_center":[48,37],"east_lift_lower":[51,11],
    "west_lift_lower":[10,21],"canalside_walk":[43,30],"uniform_shop":[15,38],
    "stadium":[52,6],"budew_inn":[30,6],"upper_center":[9,6],"station":[7,15],
    "route_3":[1,7],"outskirts":[60,7],"east_lift_upper":[51,9],"west_lift_upper":[10,19],
}
SEALED = {
    "wild_area":[51,45],"route_3":[0,7],"outskirts":[61,7],
    "east_lift":[51,10],"west_lift":[10,20],"stadium":[52,5],
    "budew_inn":[30,5],"upper_center":[9,5],"station":[7,14],
    "lower_center":[47,37],"uniform_shop":[15,39],
}
LIFT_LOWER = {(x,11) for x in range(49,54)} | {(x,21) for x in range(8,13)}
LIFT_UPPER = {(x,9) for x in range(48,55)} | {(x,19) for x in range(8,13)}


def validate_ids(registry,candidate):
    east_reservations(registry,candidate)
    for mid,slug,name,code in (
        (7013,"route_03","Rota 3","R03"),
        (7028,"motostoke_outskirts","Motostoke Outskirts","named_area"),
    ):
        key="galar:swsh:"+slug
        row=registry["maps"].get(key,{})
        entries=[r for r in candidate["maps"] if r["id"]==mid or r["key"]==key]
        check(row.get("id")==mid and row.get("owner")=="galar" and row.get("state")=="reserved"
              and [k for k,r in registry["maps"].items() if r.get("id")==mid]==[key]
              and entries==[{"id":mid,"key":key,"name":name,"source_code":code,
                              "state":"reference_only"}],
              f"ambiguous reserved Motostoke neighbor: {mid}")


def verify_tiers(dry,by):
    lower,upper=by["L"]|by["T"],by["U"]|by["V"]
    start,base=tuple(MARKS["wild_area_stair"]),tuple(MARKS["east_lift_lower"])
    check(lower|upper==dry and reachable(start,dry)==lower and
          reachable(tuple(MARKS["stadium"]),dry)==upper,
          "elevations do not form two separate dry components")
    check(all(tuple(v) in (lower if key in LOWER_NAMES else upper) for key,v in MARKS.items()),
          "landmark is in the wrong tier")
    check(all(tuple(v) not in dry for v in SEALED.values()), "one reviewed cap opened")
    right_side={p for p in lower if p[0]>=49}
    check(base in reachable(start,right_side),
          "first-visit main road cannot require the optional lower west streets")
    return lower,upper,road_distance(start,base,right_side)


def geometry(doc):
    check((doc["schema"],doc["id"],doc["key"])==(SCHEMA,MID,KEY) and
          tuple(doc["size"])==SIZE and doc["marks"]==MARKS and doc["sealed"]==SEALED,
          "wrong Motostoke terrain or sealed landmarks")
    w,h=SIZE
    glyphs="BFLTU VW".replace(" ","")
    rows=doc["rows"]
    check(len(rows)==h and all(len(row)==w and set(row)<=set(glyphs) for row in rows),
          "unapproved Motostoke city tile role")
    by={c:{(x,y) for y,row in enumerate(rows) for x,s in enumerate(row) if s==c}
        for c in glyphs}
    edge={(x,y) for y in range(h) for x in range(w) if x in (0,w-1) or y in (0,h-1)}
    check(edge <= by["B"] and {tuple(SEALED[k]) for k in
          ("wild_area","route_3","outskirts","east_lift","west_lift")} <= by["B"],
          "tier transitions and map borders must stay sealed")
    check(by["T"]==LIFT_LOWER and by["V"]==LIFT_UPPER,
          "both sealed lift landing pairs must remain distinct")
    check(len(by["W"])>=400 and reachable(min(by["W"]),by["W"])==by["W"],
          "industrial canal must remain connected")
    stamps={}
    for bx,by0,bw,bh in FACADES:
        for y in range(by0,by0+bh):
            for x in range(bx,bx+bw):
                offset=x-bx
                col=offset if offset<2 else 4-(bw-1-offset) if offset>=bw-2 else 2
                stamps[x,y]=GOLD[y-by0][col]
    check(by["F"]==stamps.keys() and {tuple(SEALED[k]) for k in
          ("stadium","budew_inn","upper_center","station","lower_center","uniform_shop")}<=by["F"],
          "a city facade was moved or a nominal door was opened")
    n=w*h
    cells=[0]*(n*3)
    for y,row in enumerate(rows):
        for x,s in enumerate(row):
            i=y*w+x
            cells[i]=(808+x%2 if s in "BF" else WATER if s=="W" else
                      RAMP if s in "TVU" else 484+(x+y)%4)
            if s=="F":
                cells[i+n]=stamps[x,y]
    verify_tiers(by["L"]|by["T"]|by["U"]|by["V"],by)
    return cells,by


def actual_passage(cells,by,passes,tags):
    used=set(cells)-{0}
    check(all(384<=t<min(len(passes),len(tags),384+16064//4) for t in used)
          and tags[WATER]==6 and all(tags[t]==0 for t in used-{WATER})
          and all(passes[t]&15==15 for t in PERIMETER_TILES | {WATER}),
          "wrong Kanto tile roles or walkable canal")
    return verify_tiers(dry_cells(*SIZE,cells,passes),by)


def wrap_map(cells, pid):
    raw = map_bytes(*SIZE,cells,pid)
    world = loads(raw)
    check(world.name == "RPG::Map" and world.attrs["@tileset_id"] == pid and
          (world.attrs["@width"],world.attrs["@height"]) == SIZE and
          world.attrs["@events"] == {} and world.attrs["@encounter_list"] == [] and
          world.attrs["@autoplay_bgm"] is False and world.attrs["@autoplay_bgs"] is False,
          "unexpected serialized events, encounter, audio or map identity")
    return raw


def frozen_map(doc, atlas, pal, pid):
    check(pal["@tileset_name"].decode("ascii") in SHEET_NAMES and pal["@id"] == pid and
          len(atlas) == PNG_SIZE and sha256(atlas).hexdigest() == PNG_SHA and
          atlas.startswith(b"\x89PNG\r\n\x1a\n") and atlas[12:16] == b"IHDR" and
          struct.unpack_from(">II",atlas,16) == (256,16064) and
          all(sha256(pal[k].data).hexdigest() == v for k,v in TABLE_SHA.items()),
          "installed Outside palette differs from the exact verified Kanto source")
    cells, by = geometry(doc)
    lower,upper,distance = actual_passage(cells,by,table_values(pal["@passages"])[1],table_values(pal["@terrain_tags"])[1])
    raw = wrap_map(cells,pid)
    return raw, {"marker":MARKER, "id":MID, "size":list(SIZE), "lower_dry_cells":len(lower), "upper_dry_cells":len(upper),
                 "openings":0, "routes_reserved":len(SEALED), "events":0, "encounters":0,
                 "first_visit_dry_steps":distance, "water":len(by["W"]), "sealed_lifts":2, "facades":len(FACADES),
                 "tracks_or_travel":False, "integrated":False, "native":False,
                 "atlas_sha256":PNG_SHA, "map_sha256":sha256(raw).hexdigest()}


def stage(game, output, doc):
    game, output = game.resolve(strict=True), output.resolve()
    check(not output.exists() and output.parent.is_dir() and
          not output.is_relative_to(game) and not game.is_relative_to(output),
          "new scratch output must be outside the Kanto input")
    validate_ids(*(json.loads((HERE/name).read_bytes())
                   for name in ("extended_registry.json","galar_lab_candidate.json")))
    index = loads(safe_file(game,"Data/MapInfos.rxdata",4_000_000))
    check(isinstance(index,dict) and KANTO_MAP_ID in index and MID not in index and
          not any(re.fullmatch(r"map0*7002\.rxdata",f.name,re.IGNORECASE)
                  for f in (game/"Data").iterdir()), "collision for 7002 or missing Kanto map")
    pid = loads(safe_file(game,"Data/Map276.rxdata",4_000_000)).attrs["@tileset_id"]
    catalog = loads(safe_file(game,"Data/Tilesets.rxdata",8_000_000))
    check(type(pid) is int and 0 < pid < len(catalog) and
          catalog[pid] is not None and catalog[pid].name == "RPG::Tileset","unknown Kanto palette")
    pal = catalog[pid].attrs
    name = pal["@tileset_name"].decode("ascii")
    check(name in SHEET_NAMES, "unapproved graphic path")
    raw,receipt = frozen_map(doc,safe_file(game,f"Graphics/Tilesets/{name}.png",PNG_SIZE),pal,pid)
    output.mkdir()
    with (output/"Map7002.rxdata").open("xb") as f:
        f.write(raw)
    with (output/"motostoke-receipt.json").open("x",encoding="utf8") as f:
        f.write(json.dumps(receipt,indent=2)+"\n")
    return receipt


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: galar_motostoke.py <Kanto MapID Lab game> <new scratch output>")
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2]),
                          json.loads((HERE/"galar_motostoke_layout.json").read_bytes())),indent=2))
