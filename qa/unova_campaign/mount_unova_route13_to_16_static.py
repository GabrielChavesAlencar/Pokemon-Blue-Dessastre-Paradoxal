"""Compile four independent approved route sectors with sealed exits."""
import argparse
import math
from pathlib import Path

from mount_unova_independent_geometry import build, need, route, points, inside, box

SPECS={
    "r13": (4058, "unova:bw:route_13", "r13-v2",(77,61)),
    "r14": (4059, "unova:bw:route_14", "r14-v1",(106,57)),
    "r15": (4060, "unova:bw:route_15", "r15-v1",(71,37)),
    "r16": (4061, "unova:bw:route_16", "r16-v1",(72,38)),
}

def compiled(case,g,w,h):
    m=g["measurements"]
    origin=m.get("guide_crop",m.get("reference_crop"))
    need(origin and abs(w-(origin[2]-origin[0])/10)<=1 and
         abs(h-(origin[3]-origin[1])/10)<=1,"Unexpected change in approved crop scale")
    poly=g.get("guide_geometry",g.get("geometry"))
    def allowed(x,y):
        X,Y=origin[0]+x*10,origin[1]+y*10
        if case=="r13":
            return inside(X,Y,poly["sand"]["southern_spit"]) and not inside(
                X,Y,poly["water"]) and not any(inside(X,Y,q) for q in poly["cliffs"].values())
        if case=="r14":
            return X>=828 and inside(X,Y,poly["beach"]) and not inside(
                X,Y,poly["ocean"]) and not any(inside(X,Y,q) for q in poly["rock"].values()) and not any(
                inside(X,Y,q) for q in poly["river_sections"].values())
        if case=="r15":
            return inside(X,Y,poly["paths"]["low_tan_floor"]) and not any(
                inside(X,Y,q) for q in poly["terraces"].values()) and not any(
                math.hypot(X-a["center"][0],Y-a["center"][1])<=a["radius"]+5
                or a["socket"] and box(X,Y,a["socket"]) for a in poly["boulders"])
        return inside(X,Y,poly["road"]) and not any(
            box(X,Y,q["bounds"]) for q in poly["gates"].values()) and not any(
            box(X,Y,q["roof"]) or box(X,Y,q["front"]) for q in poly["roofs"]) and not box(
            X,Y,poly["boulder"]["bounds"])
    spec={
        "r13": ((69,57), {(68,58),(70,58),(62,53)}, "southern dry sand spit",
                ["Undella","Lacunosa","Giant Chasm","Surf"]),
        "r14": ((94,7), {(85,6),(98,7),(101,6)}, "eastern dry portion of northern beach",
                ["Undella","White Forest","Abundant Shrine","bridges","Waterfall"]),
        "r15": ((47,29), {(42,28),(51,30),(56,31)}, "lower path, away from boulders and terraces",
                ["Marvelous Bridge","White Forest","Transfer Lab","Strength sockets"]),
        "r16": ((40,30), {(8,25),(30,31),(62,20)}, "main road, no external gates",
                ["Nimbasa","Marvelous Bridge","Lostlorn Forest","Strength boulder"]),
    }
    spawn,ends,section,closed=spec[case]
    candidates=points(w,h,lambda x,y: 1<x<w-1 and 1<y<h-1 and allowed(x,y))
    safe=route(candidates,spawn)
    need(ends<=safe and spawn in safe,"Authored sector disconnected: "+str(ends-safe))
    need(all(0<x<w-1 and 0<y<h-1 for x,y in safe),"Outside border opened")
    return safe,spawn,{"scope":section,"closed_access":closed,"reachable_cells":len(safe),
                       "interior_approaches":sorted(ends)}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=SPECS,required=True)
    for name in ("archive","stock","work"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    build(a.case,a.stock,a.work,a.archive,spec=SPECS[a.case],layout_adapter=compiled)
