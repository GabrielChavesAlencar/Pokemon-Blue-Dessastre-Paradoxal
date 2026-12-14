"""Sealed entrance samples for Route 4 and three BW1 gyms."""
import argparse
from pathlib import Path

from mount_unova_independent_geometry import build, need, route, points, inside, box

SPECS = {
    "route-4": (4049, "unova:bw:route_04", "r04-v1", (72,120)),
    "nacrene-library": (4036, "unova:bw:nacrene_gym", "nacrene-library-v1", (25,35)),
    "castelia-gym": (4011, "unova:bw:castelia_gym", "castelia-gym-v1", (20,24)),
    "nimbasa-gym": (4039, "unova:bw:nimbasa_gym", "nimbasa-gym-v1", (26,20)),
}
ENTRIES = {
    "route-4": ((54,113),{(52,87),(57,96),(56,112)},"south paved road only; old Bianca, Cheren and Juniper guards not changed"),
    "nacrene-library": ((12,32),{(10,30),(14,32)},"south museum vestibule; shelf closed and no stair transfer"),
    "castelia-gym": ((10,21),{(8,20),(11,21)},"south lobby; six metal gates and all battles beyond scope"),
    "nimbasa-gym": ((7,17),{(6,16),(8,17)},"southwest platform only; no vehicle, switch or battle"),
}

def compiled(case,g,w,h):
    def allowed(x,y):
        if case=="route-4":
            p=g["layout"]
            return 84<y<117 and inside(x,y,p["ground_roads"][0]) and not any(
                inside(x,y,poly) for poly in p["pockets_visual_only"])
        if case=="nacrene-library":
            k=g["art"]["common_reference_xy_uniform_factor"]
            X,Y=x*32/k,y*32/k
            p=g["geometry_source_xy"]
            return box(X,Y,(154,473,246,529)) and inside(X,Y,p["contour"]) and not box(
                X,Y,p["stair_bbox"])
        p=g["geometry"]
        if case=="castelia-gym":
            X,Y=x*32,y*32
            return box(X,Y,(245,613,396,718)) and box(X,Y,p["lobby_bb_px"]) and inside(
                X,Y,p["out_px"]) and Y>max(c["baseline"] for c in p["honey_curtains"])
        need(p["coordinates_transform_work_to_art"]=="x-12,y-16","changed platform projection")
        X,Y=x*32+12,y*32+16
        return box(X,Y,(192,536,286,580)) and inside(X,Y,p["platforms"]["southwest_entry"])

    spawn, ends, scope = ENTRIES[case]
    walk=route(points(w,h,lambda x,y: 1<x<w-1 and 1<y<h-1 and allowed(x,y)), spawn)
    need(spawn in walk and ends<=walk,"Approved entrance disconnected: "+str(ends-walk))
    need(all(0<x<w-1 and 0<y<h-1 for x,y in walk),"Unexpected exit opened")
    return walk,spawn,{"scope":scope,"outside_access_open":False,"interior_approaches":sorted(ends)}

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case",choices=SPECS,required=True)
    for name in ("stock","work","archive"):
        parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args()
    build(args.case,args.stock,args.work,args.archive,spec=SPECS[args.case],layout_adapter=compiled)
