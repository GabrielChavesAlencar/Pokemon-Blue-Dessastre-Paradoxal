"""Mount authenticated Route 10–12 corridor sectors in separate static QA jobs."""
import argparse
from pathlib import Path

from mount_unova_independent_geometry import build, need, route, points, inside, box

SPECS={
    "r10": (4055, "unova:bw:route_10", "r10-v2",(78,28)),
    "r11": (4056, "unova:bw:route_11", "r11-v1",(68,32)),
    "r12": (4057, "unova:bw:route_12", "r12-v2",(74,30)),
}

def project(origin,scale,x,y):
    return origin[0]+x*32/scale,origin[1]+y*32/scale

def compiled(case,g,w,h):
    if case=="r10":
        p=g["art"]
        def allowed(x,y):
            X,Y=project(g["reference_crop"],g["uniform_scale"],x,y)
            deck=box(X,Y,p["bridges"][1]["rect"])
            trail=inside(X,Y,p["trails"]["main_upper"]) or inside(X,Y,p["trails"]["east_temple"])
            return inside(X,Y,p["silhouette"]) and (deck or trail and
                not inside(X,Y,p["river"]) and not any(inside(X,Y,c) for c in p["cliffs"]))
        spawn,ends=(33,16),{(25,16),(45,16),(60,15)}
        report={"scope":"central bridge and two visible road segments only",
                "opelucid_open":False,"badge_check_open":False,"victory_road_open":False}
    elif case=="r11":
        p=g["polygons_guide"]
        crop=g["measures"]["guide_crop_xyxy"]
        scale=w*32/(crop[2]-crop[0])
        need(scale==h*32/(crop[3]-crop[1]),"Route 11 guide axes drifted")
        def allowed(x,y):
            X,Y=project(crop,scale,x,y)
            trail=box(X,Y,p["guideroad"]) or box(X,Y,p["east_pavement"])
            waters=inside(X,Y,p["upper_river"]) or inside(X,Y,p["lower_river"])
            return (box(X,Y,p["bridge"]) or trail and not waters and
                    not any(inside(X,Y,c) for c in p["cliffs"].values())) and not any(
                    box(X,Y,c) for c in p["gates"].values())
        spawn,ends=(30,16),{(7,16),(48,16),(57,16)}
        report={"scope":"central road and bridge, away from gates",
                "opelucid_open":False,"village_bridge_open":False,"waterfall_open":False}
    else:
        p=g["guide_geometry"]
        crop=g["measures"]["reference_crop_bbox"]
        sx=w*32/(crop[2]-crop[0])
        sy=h*32/(crop[3]-crop[1])
        # Conservative center strip: use the intersection of horizontal and
        # vertical fit estimates rather than guessing exact pixel-edge collision.
        def allowed(x,y):
            for scale in (sx,sy):
                X,Y=project(crop,scale,x,y)
                if not (94<=X<=235 and 168<=Y<=208 and inside(X,Y,p["west_throat"])):
                    return False
            return True
        spawn,ends=(12,15),{(8,15),(19,15),(20,16)}
        report={"scope":"central strip of west fenced throat; meadow and east lane not mounted",
                "village_bridge_open":False,"lacunosa_open":False}
    proposed=points(w,h,lambda x,y: 1<x<w-1 and 1<y<h-1 and allowed(x,y))
    safe=route(proposed,spawn)
    need(ends<=safe and spawn in safe,"Route approvals did not yield all the interior landmarks")
    need(all(0<x<w-1 and 0<y<h-1 for x,y in safe),"Unapproved outside border")
    return safe,spawn,{**report,"reachable_cells":len(safe),"interior_approaches":sorted(ends)}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=SPECS,required=True)
    for name in ("archive","stock","work"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    build(a.case,a.stock,a.work,a.archive,spec=SPECS[a.case],layout_adapter=compiled)
