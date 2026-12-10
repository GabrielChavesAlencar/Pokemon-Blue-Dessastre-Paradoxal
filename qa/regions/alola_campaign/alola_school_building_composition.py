"""A sealed one-owner campus study; not an atlas, allocation or playable map."""
import argparse
import json
from pathlib import Path

import alola_trainers_school as yard
from alola_iki_stage import GRASS, TREE
from alola_route01_primary_schoolyard_plan import audit as seam
from alola_school_interior_plan import SHAPES, TILES, connected, need, plan

SIZE = (36,77)
OFFSETS = {"1f":(4,33), "2f":(8,57)}
TILE_ORIGIN, TILE_SIZE, ATLAS_COLS = 384, 32, 8


def palette_suffix(outside_height):
    """Private atlas only: append one row, never renumber Outside cells."""
    need(type(outside_height) is int and outside_height>0 and outside_height%TILE_SIZE==0,
         "Outside sheet must have complete 32-pixel rows")
    start=TILE_ORIGIN+ATLAS_COLS*(outside_height//TILE_SIZE)
    old_ids=sorted(set(TILES.values()))
    need(len(old_ids)<=ATLAS_COLS and start+ATLAS_COLS-1<=32767,
         "interior suffix cannot fit one usable tile row")
    return {old:start+i for i,old in enumerate(old_ids)}


def compose(registry, reference, outside_height):
    report=seam(registry,reference)
    need(report["yard"]==6030 and report["native_transfers"]==0,
         "schoolyard source is not the sealed registered owner")
    doc=json.loads((reference/"alola_trainers_school_layout.json").read_text(encoding="utf8"))
    exterior, walls=yard.geometry(doc)
    w,h=SIZE
    ew,eh=doc["size"]
    need(ew==w and eh<h and set(OFFSETS)==set(SHAPES),"incompatible campus extent")
    remap=palette_suffix(outside_height)
    first=min(remap.values())
    need(all(tile<first for layer in exterior for tile in layer),
         "Outside tile already lies in the proposed private suffix")
    merged=([GRASS]*(w*h),[TREE]*(w*h),[0]*(w*h))
    for a,b in zip(merged,exterior,strict=True):
        a[:ew*eh]=b
    used={(x,y) for y in range(eh) for x in range(ew)}
    exterior_floor=yard.finish(doc,exterior,walls)
    floors={"yard":exterior_floor}
    anchors={"yard":{k:tuple(v) for k,v in doc["anchors"].items()}}
    doors={"yard_building":(17,10),"yard_return":(17,28)}
    for label,shape in SHAPES.items():
        left,top=OFFSETS[label]
        fw,fh=shape["size"]
        grid,dry,_=plan(label,shape)
        block={(left+x,top+y) for y in range(fh) for x in range(fw)}
        need(not used&block and all(0<x<w-1 and eh<y<h-1 for x,y in block),
             f"school floor footprint overlaps yard, rim or other floor: {label}")
        used|=block
        floors[label]=set()
        for y,row in enumerate(grid):
            for x,role in enumerate(row):
                coord=(x+left,y+top)
                idx=coord[0]+coord[1]*w
                merged[0][idx],merged[1][idx]=remap[TILES[role]],0
                if role==".":
                    floors[label].add(coord)
        need(len(floors[label])==dry,"school dry tiles did not translate")
        anchors[label]={k:(x+left,y+top) for k,(x,y) in shape["anchors"].items()}
        doors.update({label+"_"+k:(x+left,y+top) for k,(x,y) in shape["doors"].items()})
    floor=set().union(*floors.values())
    yard_reached=connected(anchors["yard"]["route_approach"],floor)
    first_reached=connected(anchors["1f"]["front_inside"],floor)
    second_reached=connected(anchors["2f"]["stair_landing"],floor)
    need(yard_reached==exterior_floor and first_reached<=floors["1f"] and
         second_reached<=floors["2f"] and not first_reached&second_reached and
         not set(doors.values())&floor, "sealed yard, classroom or stair can be bypassed")
    need(anchors["1f"]["mia_approach"] in first_reached and
         anchors["1f"]["upper_landing"] not in first_reached and
         anchors["2f"]["emily_approach"] in second_reached,
         "required trainer approach inaccessible or stair prematurely opened")
    need(all(a[:ew*eh]==b for a,b in zip(merged,exterior,strict=True)),
         "the already-proven yard moved or changed its tiles")
    return merged,{"owner":6030,"size":SIZE,"dry_by_zone":{k:len(v) for k,v in floors.items()},
                   "atlas_suffix":remap,"doors_closed":len(doors),"new_map_ids":0,
                   "native":False,"installed":False,"atlas_generated":False}


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("--registry",type=Path,required=True)
    args.add_argument("--reference",type=Path,required=True)
    ns=args.parse_args()
    registry=json.loads(ns.registry.read_text(encoding="utf8"))
    manifests=[]
    # Derive the minimum complete row from the actual authored exterior IDs.
    # It is only a symbolic lower bound, not the size of the real Outside PNG.
    doc=json.loads((ns.reference/"alola_trainers_school_layout.json").read_text(encoding="utf8"))
    exterior,_=yard.geometry(doc)
    top_tile=max(tile for layer in exterior for tile in layer)
    minimum_rows=(top_tile-TILE_ORIGIN)//ATLAS_COLS+1
    minimum_height=minimum_rows*TILE_SIZE
    try:
        compose(registry,ns.reference,minimum_height-TILE_SIZE)
    except ValueError as error:
        need(str(error)=="Outside tile already lies in the proposed private suffix",
             "undersized symbolic atlas failed for an unrelated reason")
    else:
        raise ValueError("undersized symbolic atlas did not reject the occupied suffix")
    # Real PNG height comes from the authenticated atlas in the Windows run.
    for height in (minimum_height,minimum_height+TILE_SIZE):
        _,info=compose(registry,ns.reference,height)
        manifests.append(info)
    need(tuple(manifests[1]["atlas_suffix"].values())==
         tuple(t+ATLAS_COLS for t in manifests[0]["atlas_suffix"].values()),
         "private atlas IDs do not move with an extra Outside row")
    print(json.dumps({"marker":"ALOLA_PRIMARY_SCHOOL_CAMPUS_SOURCE_OK",
         "symbolic_atlases":len(manifests),"undersized_rejected":True,"max_outside_tile":top_tile,"plan":manifests[0]},sort_keys=True))


if __name__=="__main__":
    main()
