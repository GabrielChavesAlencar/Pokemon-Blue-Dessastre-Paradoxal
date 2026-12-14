"""Detached dry QA sectors for the two ocean routes, a bridge and a city."""
import argparse
import math
from pathlib import Path

from mount_unova_independent_geometry import build, need, route, points, inside, box

SPECS={
    "r17": (4062,"unova:bw:route_17","r17-v1",(120,95)),
    "r18": (4063,"unova:bw:route_18","r18-v1",(95,54)),
    "village": (4075,"unova:bw:village_bridge","village-bridge-v1",(72,34)),
    "mistralton": (4032,"unova:bw:mistralton_city","mistralton-v1",(69,81)),
}

def compiled(case,g,w,h):
    p=g.get("geometry",g)
    def allowed(x,y):
        if case=="r17":
            X,Y=x*10,y*10
            return inside(X,Y,p["sand"]) and not box(X,Y,p["gates"]["r1_east"]["gate_architecture"]) and not any(
                math.hypot(X-a,Y-b)<=c for a,b,c in p["rocks"])
        if case=="r18":
            ox,oy,_,_=p["guide_crop"]
            scale=p["guide_to_native_uniform_scale"]
            X,Y=ox+x*32/scale,oy+y*32/scale
            return Y>=462 and X>=530 and inside(X,Y,p["island"]) and not any(
                inside(X,Y,q) for q in p["plateaus"].values()) and not any(
                math.hypot(X-a,Y-b)<=c for a,b,c in p["bank_rocks"])
        if case=="village":
            s=g["equal_integer_scale_from_primary_guide"]
            ox,oy,_,_=g["primary_ref_crop"]
            dx,dy=g["offset"]
            X,Y=ox+(x*32-dx)/s,oy+(y*32-dy)/s
            return 275<=X<=545 and 132<=Y<=171 and inside(X,Y,p["inhabited_deck"]) and not any(
                box(X,Y,(a,b,a+c,b+d)) for _,a,b,c,d,_ in p["upper_house_drawings"])
        ox,oy,_,_=g["source_guide_crop"]
        sx,sy=g["uniform_scale"]
        X,Y=ox+x*32/sx,oy+y*32/sy
        return inside(X,Y,g["roads"][1]) and not box(X,Y,g["parking"]) and not any(
            inside(X,Y,q) for q in g["cliffs"]+g["ponds"])
    samples={
        "r17": ((110,73),{(111,65),(115,74),(117,75)},"east beach, no currents or departing gate"),
        "r18": ((58,44),{(59,43),(59,46),(58,47)},"southeast dry landing, no stairs or Surf"),
        "village": ((34,14),{(25,14),(45,14)},"upper central deck, no stairs or house doors"),
        "mistralton": ((47,35),{(40,35),(45,43),(51,43)},"central city road, no runway or external gate"),
    }
    spawn,wanted,sector=samples[case]
    safe=route(points(w,h,lambda x,y: 1<x<w-1 and 1<y<h-1 and allowed(x,y)),spawn)
    need(wanted<=safe and spawn in safe,"One or more approved approaches are disconnected")
    need(all(0<x<w-1 and 0<y<h-1 for x,y in safe),"Outside edge unexpectedly open")
    return safe,spawn,{"scope":sector,"reachable_cells":len(safe),"outside_access_open":False,
                       "current_or_surf_enabled":False,"interior_approaches":sorted(wanted)}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=SPECS,required=True)
    for name in ("archive","stock","work"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    build(a.case,a.stock,a.work,a.archive,spec=SPECS[a.case],layout_adapter=compiled)
