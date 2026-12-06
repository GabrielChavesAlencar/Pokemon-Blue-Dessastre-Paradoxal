"""AL01i: original Trainers' School yard, sealed and isolated from the game."""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import re
import struct
import tempfile

from alola_iki_stage import DIRT, DIRT_LEFT, DIRT_RIGHT, GRASS, HERE, HOUSE, TREE, PALETTE_HASHES, need, plans, read
from server.ruby_marshal import RubyData, RubyObject, loads
from stage import serialize

ID = 6030
KEY = "alola:usum:trainers_school"
FIELDS = {"schema","kind","reference_id","key","size","ports","anchors","facade_origin",
          "courts","grassy_enclosure","decorations","enabled_events"}
PORTS = {"south":{"key":"alola:usum:route_01","enabled":False},
         "school_door":{"key":"internal:pending_trainers_school","enabled":False}}
ANCHORS = {"route_approach":[17,27],"school_door_stand":[17,11],"west_court_center":[10,17],
           "east_court_center":[25,17],"fenced_grass_entry":[4,20],"fenced_grass_point":[3,12]}


def load_plan():
    d = json.loads((HERE / "alola_trainers_school_layout.json").read_text(encoding="utf8"))
    registry = json.loads((HERE / "alola_lab_candidate.json").read_text(encoding="utf8"))
    owners = [r for r in registry["maps"] if r["id"] == ID or r["key"] == KEY]
    need(len(owners) == 1 and (owners[0]["id"],owners[0]["key"],owners[0]["state"]) ==
         (ID,KEY,"reference_only"),"School AP01 reference owner changed; do not allocate")
    _,kanto = plans()
    need(kanto == 276,"Kanto Outside role changed")
    return d,kanto


def rectangle(box):
    x0,y0,x1,y1 = box
    return {(x,y) for y in range(y0,y1+1) for x in range(x0,x1+1)}


def reach(start, floor):
    found, todo = {start}, deque([start])
    while todo:
        x,y = todo.popleft()
        for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if p in floor and p not in found:
                found.add(p)
                todo.append(p)
    return found


def geometry(d):
    need(type(d) is dict and d.keys() == FIELDS and
         (d["schema"],d["reference_id"],d["key"],d["kind"],d["size"]) ==
         (1,ID,KEY,"blue_authored_sealed_school_exterior",[36,29]),
         "unexpected school scope, geometry or reservation")
    need(type(d["enabled_events"]) is int and d["enabled_events"] == 0 and
         d["ports"] == PORTS and all(p["enabled"] is False for p in d["ports"].values()) and
         d["anchors"] == ANCHORS,"scope must keep both thresholds sealed and events absent")
    need(d["courts"] == {"west":[7,14,13,20],"east":[22,14,28,20]} and
         d["facade_origin"] == [12,7] and d["grassy_enclosure"] == [2,8,5,19],
         "authored twin courts or west fenced-grass footprint changed")
    w,h = d["size"]
    ground,objects = [GRASS]*(w*h),[0]*(w*h)
    full = rectangle((0,0,w-1,h-1))
    rim = full - rectangle((1,1,w-2,h-2))
    blocked = set()
    zone = rectangle(d["grassy_enclosure"])
    walk = rectangle((15,11,19,27)) | rectangle((7,16,28,18)) | {(4,20),(4,21),(5,21),(6,21),(7,21),(7,20)}
    courts = {k:rectangle(box) for k,box in d["courts"].items()}

    def place(p,t,solid=True):
        x,y = p
        i = x + y*w
        need(p in full and not objects[i] and p not in walk,"wall overlaps authored walk or object")
        objects[i] = t
        if solid:
            blocked.add(p)

    for p in rim:
        place(p,TREE)
    enclosure = rectangle((1,7,6,20)) - zone - {(4,20)} - rim
    for p in enclosure:
        place(p,TREE)
    for raw in d["decorations"]:
        need(type(raw) is list and len(raw)==2 and all(type(n) is int for n in raw),
             "decorations must be typed coordinate pairs")
        p = tuple(raw)
        need(not any(p in band for band in courts.values()) and p not in zone,
             "trees cannot fill a court or grass")
        place(p,TREE)
    ox,oy = d["facade_origin"]
    for dy,row in enumerate(HOUSE):
        # Reuse only already audited wall/roof pieces, extending the school instead of
        # using the smaller town house silhouette. The roof overhang is passable.
        wide = row[:2] + (row[2],)*7 + row[3:]
        for dx,tile in enumerate(wide):
            place((ox+dx,oy+dy),tile,dy != 0)
    for x,y in walk | courts["west"] | courts["east"]:
        ground[x+y*w] = DIRT
    for box in d["courts"].values():
        for y in range(box[1],box[3]+1):
            ground[box[0]+y*w],ground[box[2]+y*w] = DIRT_LEFT,DIRT_RIGHT
    layers = (ground,objects,[0]*(w*h))
    finish(d,layers,blocked)
    return layers,blocked


def finish(d,layers,blocked):
    w,h = d["size"]
    full = rectangle((0,0,w-1,h-1))
    rim = full - rectangle((1,1,w-2,h-2))
    floor = full - blocked
    start = tuple(d["anchors"]["route_approach"])
    door = tuple(d["anchors"]["school_door_stand"])
    grass = rectangle(d["grassy_enclosure"])
    gate = tuple(d["anchors"]["fenced_grass_entry"])
    need(all(len(layer)==w*h for layer in layers),"wrong layer size")
    need(rim <= blocked and (door[0],door[1]-1) in blocked,"route or school threshold opened")
    need(set(map(tuple,d["anchors"].values())) <= floor and reach(start,floor)==floor,
         "unreachable landmark, court or terrain")
    need(grass <= floor and not (reach(start,floor-{gate}) & grass),"unintended bypass into western grass")
    ground,objects,top = layers
    need(not any(top) and all(ground[x+y*w]==GRASS and not objects[x+y*w] for x,y in grass),
         "fenced zone is not dry grass")
    for name,box in d["courts"].items():
        court = rectangle(box)
        need(court <= floor and all(not objects[x+y*w] and ground[x+y*w] in (DIRT,DIRT_LEFT,DIRT_RIGHT)
                                    for x,y in court),"court obstructed or substitution")
        need(tuple(d["anchors"][name+"_court_center"]) in court,"wrong court marker")
    need(max(x for x,y in rectangle(d["courts"]["west"])) < door[0] <
         min(x for x,y in rectangle(d["courts"]["east"])),"battle courts cannot share the entrance axis")
    return floor


def map_bytes(d,layers,tile_id):
    need(type(tile_id) is int and tile_id>0,"invalid audited palette role")
    w,h = d["size"]
    flat = tuple(t for layer in layers for t in layer)
    table = RubyData("Table",struct.pack("<5I",3,w,h,3,len(flat))+struct.pack(f"<{len(flat)}H",*flat))
    audio = RubyObject("RPG::AudioFile",{"@name":b"","@volume":100,"@pitch":100})
    result = serialize(RubyObject("RPG::Map",{"@tileset_id":tile_id,"@width":w,"@height":h,
        "@autoplay_bgm":False,"@bgm":audio,"@autoplay_bgs":False,"@bgs":audio,
        "@encounter_list":[],"@encounter_step":30,"@data":table,"@events":{}}))
    obj = loads(result)
    need(obj.name=="RPG::Map" and obj.attrs["@events"]=={} and obj.attrs["@encounter_list"]==[]
         and obj.attrs["@data"].data == table.data,"serialization changed the sealed terrain")
    return result


def audit_palette(root,tilesets,tile_id,d,layers,blocked):
    need(type(tile_id) is int and 0<tile_id<len(tilesets),"invalid audited Kanto tile slot")
    palette = tilesets[tile_id].attrs
    name = palette["@tileset_name"].decode("ascii")
    need(re.fullmatch(r"(?:[A-Za-z0-9]+_)*Outside",name),"expected Kanto Outside palette")
    art = read(root,f"Graphics/Tilesets/{name}.png")
    need(hashlib.sha256(art).hexdigest()==PALETTE_HASHES["art"],"Kanto Outside sheet does not match")
    for attr,digest in PALETTE_HASHES.items():
        if attr!="art":
            need(hashlib.sha256(palette[attr].data).hexdigest()==digest,"Kanto Outside table does not match")
    masks,prior = (palette[attr].data for attr in ("@passages","@priorities"))
    w,h=d["size"]
    for i,stack in enumerate(zip(*layers,strict=True)):
        allowed=True
        for t in reversed(stack):
            if not t:
                continue
            need(384<=t and 20+2*(t+1)<=min(len(masks),len(prior)),"tile is outside audited table")
            flags=struct.unpack_from("<H",masks,20+2*t)[0]&15
            need(flags in (0,15),"unsupported directional tile in school")
            if flags==15:
                allowed=False
                break
            if not struct.unpack_from("<H",prior,20+2*t)[0]:
                break
        need(allowed == ((i%w,i//w) not in blocked),"actual tile collision differs")
    return name


def verify_original_palette(source,d,layers,blocked):
    # Read the authenticated source only; never write or copy its map geometry.
    index=loads(read(source,"Data/MapInfos.rxdata"))
    need(5 in index and ID not in index,"missing original role 5 or unexpected school ownership")
    role=loads(read(source,"Data/Map005.rxdata"))
    tile_id=role.attrs["@tileset_id"]
    palette=audit_palette(source,loads(read(source,"Data/Tilesets.rxdata")),tile_id,d,layers,blocked)
    raw=map_bytes(d,layers,tile_id)
    obj=loads(raw)
    need(obj.attrs["@tileset_id"]==tile_id,"verified palette did not round-trip")
    return {"reference_id":ID,"palette":palette,"actual_frlg_palette_slot":tile_id,
            "cells_audited":d["size"][0]*d["size"][1],"written_to_game":False,"native":False,
            "map_sha256":hashlib.sha256(raw).hexdigest()}


def export(game,out,d,kanto,layers,blocked):
    infos = loads(read(game,"Data/MapInfos.rxdata"))
    filename = f"Map{ID}.rxdata"
    need(ID not in infos and not any(p.name.casefold()==filename.casefold() for p in (game/"Data").iterdir())
         and kanto in infos,"existing school owner or missing Kanto role; do not stage")
    donor = loads(read(game,f"Data/Map{kanto:03}.rxdata"))
    tilesets = loads(read(game,"Data/Tilesets.rxdata"))
    tile_id = donor.attrs["@tileset_id"]
    audit_palette(game,tilesets,tile_id,d,layers,blocked)
    need(not out.is_symlink(),"symlink output")
    out=out.resolve()
    need(not out.exists() and not out.is_relative_to(game) and not game.is_relative_to(out),
         "choose a new outside scratch directory")
    payload=map_bytes(d,layers,tile_id)
    index=dict(infos)
    index[ID]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Trainers' School yard","@parent_id":0,
        "@order":max(x.attrs["@order"] for x in infos.values())+1,"@expanded":False,"@scroll_x":0,"@scroll_y":0})
    index_bytes=serialize(index)
    need({k:v for k,v in loads(index_bytes).items() if k!=ID}==infos,"existing index changed")
    receipt={"ref_id":ID,"map_sha256":hashlib.sha256(payload).hexdigest(),
        "existing_records_preserved":len(infos),"native":False,"installed":False,"opened_ports":0}
    with tempfile.TemporaryDirectory(prefix=".alola-school-",dir=out.parent) as staging:
        child=Path(staging)/"overlay"
        (child/"Data").mkdir(parents=True)
        (child/"Data"/filename).write_bytes(payload)
        (child/"Data/MapInfos.rxdata").write_bytes(index_bytes)
        (child/"trainers-school-receipt.json").write_text(json.dumps(receipt,sort_keys=True)+"\n",encoding="utf-8")
        need(not out.exists(),"output appeared during stage")
        child.rename(out)
    return receipt


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--game",type=Path,help="Read-only disposable Kanto baseline")
    cli.add_argument("--output",type=Path,help="New scratch result outside the test game")
    cli.add_argument("--frlg-palette-proof",type=Path,help="Read-only exact verified Kanto source from ensure_source")
    args=cli.parse_args()
    if (args.game is None)!=(args.output is None):
        cli.error("use both --game and --output, or neither")
    d,kanto=load_plan()
    layers,blocked=geometry(d)
    floor=finish(d,layers,blocked)
    if args.frlg_palette_proof is not None:
        if args.game is not None:
            cli.error("palette proof and overlay export are separate modes")
        print("MAPID_ALOLA_TRAINERS_SCHOOL_PALETTE_OK",json.dumps(verify_original_palette(
            args.frlg_palette_proof.resolve(strict=True),d,layers,blocked),sort_keys=True))
        return
    if args.game is not None:
        print("MAPID_ALOLA_TRAINERS_SCHOOL_STAGED",json.dumps(export(
            args.game.resolve(strict=True),args.output,d,kanto,layers,blocked),sort_keys=True))
        return
    simulated=map_bytes(d,layers,1)
    print("MAPID_ALOLA_TRAINERS_SCHOOL_STATIC_OK",json.dumps({"reference_id":ID,"size":d["size"],
        "dry_cells":len(floor),"court_cells":98,"court_count":2,"native":False,"staged":False,
        "installed":False,"opened_ports":0,"events":0,"simulated_map_sha256":hashlib.sha256(simulated).hexdigest()},
        sort_keys=True))


if __name__=="__main__":
    main()
