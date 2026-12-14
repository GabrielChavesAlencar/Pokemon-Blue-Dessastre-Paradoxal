"""Stage approved BW1 sections of Routes 7–9, without new world exits."""
from hashlib import sha256
import argparse
import json
from pathlib import Path

from mount_unova_independent_geometry import ROOT, build, need, route, points, inside, box

SPECS={
    "r07": (4052, "unova:bw:route_07", "r07-v2",(72,68)),
    "r08": (4053, "unova:bw:route_08", "r08-v2",(73,31)),
    "r09": (4054, "unova:bw:route_09", "r09-v1",(61,40)),
}

def transform(crop,scale,x,y):
    return crop[0]+x*32/scale,crop[1]+y*32/scale

def compiled(case,g,w,h):
    if case=="r07":
        raw=(ROOT/"qa/mapid_lab/unova-r07-v1-provenance.json").read_bytes()
        prior=json.loads(raw)
        need(sha256(raw).hexdigest()==g["v1_geometry_sha256"] and prior["map_id"]==4052
             and g["geometry_unchanged_except_facades"] and g["outside_mask_changed_pixels"]==0,
             "V2 facade-only evidence no longer matches the V1 path geometry")
        def allowed(x,y):
            X,Y=transform(prior["reference_crop"],prior["uniform_art_scale"],x,y)
            return inside(X,Y,prior["paths"][0]) and not inside(X,Y,prior["pond"]) and not any(
                inside(X,Y,q) for q in prior["cliffs"]) and not any(
                box(x*32,y*32,q["limits_native_box"]) for q in g["houses"])
        spawn,ends=(23,64),{(22,60),(16,59),(7,56)}
        detail={"scope":"south ground trail only","elevated_walkways_open":False,
                "mistralton_open":False,"celestial_tower_open":False,"twist_mountain_open":False}
    elif case=="r08":
        p=g["entry_landmarks_visual"]["east_Tubeline"]
        def allowed(x,y):
            X,Y=transform(g["reference_crop"],g["uniform_coordinate_scale"],x,y)
            return inside(X,Y,g["outline_overlay"]["V2"]["leste"]) and not any(
                inside(X,Y,q) for q in g["wetland_polygons"].values()) and not any(
                inside(X,Y,q) for q in g["cliffs"]) and not box(X,Y,p["entrance_facade"])
        spawn,ends=(66,18),{(61,20),(66,24)}
        detail={"scope":"east dry apron only","wetlands_open":False,"tubeline_open":False,
                "icirrus_open":False,"moor_open":False}
    else:
        p=g["art_measurements"]
        def allowed(x,y):
            X,Y=transform(g["reference_crop"],g["uniform_art_geometry_scale"],x,y)
            return (inside(X,Y,p["main_road"]) or inside(X,Y,p["tubeline_apron"])) and not any(
                inside(X,Y,q) for q in p["river_edge"]+p["cliff"]) and not box(
                X,Y,p["visible_landmarks"]["Mall"]["front"])
        spawn,ends=(20,21),{(12,21),(54,21),(32,16)}
        detail={"scope":"main road, Tubeline approach and mall forecourt only","tubeline_open":False,
                "mall_open":False,"opelucid_open":False,"challengers_cave_open":False}
    candidates=points(w,h,lambda x,y: 1<x<w-1 and 1<y<h-1 and allowed(x,y))
    mounted=route(candidates,spawn)
    need(spawn in mounted and ends<=mounted,"Approved approaches disconnected: "+str(ends-mounted))
    need(all(0<x<w-1 and 0<y<h-1 for x,y in mounted),"Open world border in QA")
    return mounted,spawn,{**detail,"reachable_cells":len(mounted),"interior_approaches":sorted(ends)}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=SPECS,required=True)
    for name in ("archive","stock","work"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    build(a.case,a.stock,a.work,a.archive,spec=SPECS[a.case],layout_adapter=compiled)
