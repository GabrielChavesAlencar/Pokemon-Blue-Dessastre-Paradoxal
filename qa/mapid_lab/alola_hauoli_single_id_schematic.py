"""One shared C02 reference, four sealed authored packs; no playable composition."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alola_hauoli_beachfront import ID,KEY,geometry as beach_geometry,load_plan as beach_plan,source_proof
from alola_hauoli_city_slices import audit as audit_initial_city_plan
from alola_hauoli_civic import geometry as civic_geometry,load_plan as civic_plan
from alola_hauoli_marina import geometry as marina_geometry,load_plan as marina_plan
from alola_hauoli_shopping import geometry as shopping_geometry,load_plan as shopping_plan
from alola_iki_stage import GRASS,HERE,TREE,need
from alola_trainers_school import map_bytes,reach,rectangle

SLICES=("beachfront","shopping","civic","marina")
FIELDS={"schema","key","reference_ids","mode","packing_size","offsets","relations","opened_caps","allow_export"}
OFFSETS={"beachfront":[48,25],"shopping":[0,0],"civic":[0,40],"marina":[48,57]}
RELATIONS={"beachfront_to_shopping":"edge_aligned_sealed","shopping_to_civic":"source_order_schematic_sealed",
           "civic_to_marina":"source_order_schematic_sealed"}


def sources():
    data={}
    for name,load,draw in zip(SLICES,(beach_plan,shopping_plan,civic_plan,marina_plan),
                              (beach_geometry,shopping_geometry,civic_geometry,marina_geometry),strict=True):
        doc=load()
        layers,blocked,report=draw(doc)
        data[name]=(doc,layers,blocked)
    return data


def components(cells):
    todo=set(cells)
    count=0
    while todo:
        found=reach(min(todo),todo)
        todo-=found
        count+=1
    return count


def pack(p,parts,legacy):
    need(type(p) is dict and set(p)==FIELDS and p["schema"]==1 and p["key"]==KEY and
         p["reference_ids"]==[ID] and p["mode"]=="schematic_not_composed_for_game" and
         p["packing_size"]==[90,89] and type(p["opened_caps"]) is int and p["opened_caps"]==0 and
         p["allow_export"] is False,"only one reference and no export/activation permitted")
    need(p["offsets"]==OFFSETS and p["relations"]==RELATIONS,"unapproved parking overlap/orientation or opened seam")
    need(tuple(parts)==SLICES and all(d["reference_id"]==ID and d["key"]==KEY and not any(d["ports"].values())
         and not d.get("events",d.get("event_count",0)) for d,_,_ in parts.values()),"non-C02 or activated sector")
    need(parts["civic"][0]["source_orientation"]=="camera_relative_unresolved","civic alignment still unresolved")
    audit_initial_city_plan(legacy,{k:(parts[k][0],parts[k][2]) for k in ("beachfront","shopping","marina")})
    need(all(p["offsets"][row["slice"]]==row["offset"] for row in
         (legacy["internal"][0]["left"],legacy["internal"][0]["right"])),
         "the one reference-aligned edge changed")

    w,h=p["packing_size"]
    full=rectangle((0,0,w-1,h-1))
    sealed=set(full)
    layers=([GRASS]*(w*h),[TREE]*(w*h),[0]*(w*h))
    occupied=set()
    counts={}
    for key,(part,local,blocked) in parts.items():
        sx,sy=part["size"]
        dx,dy=p["offsets"][key]
        own=rectangle((0,0,sx-1,sy-1))
        region={(x+dx,y+dy) for x,y in own}
        rim=own-rectangle((1,1,sx-2,sy-2))
        need(region<=full and not region&occupied and rim<=blocked,"sector overlap, out-of-bounds or leaky edge")
        need(all(len(l)==sx*sy for l in local),"wrong sector plane")
        occupied|=region
        sealed-={(x+dx,y+dy) for x,y in own-blocked}
        counts[key]=components(own-blocked)
        for i in range(3):
            for yy in range(sy):
                j=(dy+yy)*w+dx
                layers[i][j:j+sx]=local[i][yy*sx:(yy+1)*sx]
    aggregate=components(full-sealed)
    need(counts=={"beachfront":1,"shopping":3,"civic":1,"marina":1} and aggregate==sum(counts.values()),
         "an incorrect cross-slice walk or additional disconnected floor appeared")
    return layers,sealed,{"reference_id":ID,"detached_slices":4,"dark_padding_cells":len(full-occupied),
                          "isolated_floor_components":aggregate,"verified_open_seams":0,
                          "unresolved_civic_seams":2,"added_mapids":0,"exported":False,
                          "mounted":False,"native":False,"installed":False}


def inputs():
    proposal=json.loads((HERE/"alola_hauoli_single_id_schematic.json").read_text(encoding="utf-8"))
    old=json.loads((HERE/"alola_hauoli_city_slices_plan.json").read_text(encoding="utf-8"))
    return proposal,sources(),old


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frlg",type=Path,help="Read-only authenticated FRLG; optional exact cell audit")
    args=ap.parse_args()
    d,parts,old=inputs()
    layers,blocked,report=pack(d,parts,old)
    proxy={"size":d["packing_size"]}
    if args.frlg is None:
        report["schematic_bytes_sha256"]=sha256(map_bytes(proxy,layers,1)).hexdigest()
        marker="MAPID_ALOLA_HAUOLI_SEALED_SINGLE_ID_STATIC_OK"
    else:
        report.update(source_proof(args.frlg.resolve(strict=True),proxy,layers,blocked))
        marker="MAPID_ALOLA_HAUOLI_SEALED_SINGLE_ID_EXACT_PALETTE_OK"
    print(marker,json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
