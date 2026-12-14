"""BW1 dry geometry samples awaiting runtime, story and door verification."""
import argparse
from pathlib import Path

from mount_unova_independent_geometry import build, need, points, route, box, inside

SPECS={
    "desert":(4016,"unova:bw:desert_resort","desert-resort-v1",(67,48)),
    "tubeline":(4068,"unova:bw:tubeline_bridge","tubeline-bridge-v1",(41,63)),
    "dreamyard":(4018,"unova:bw:dreamyard","dreamyard-exterior-v1",(56,50)),
    "lostlorn":(4029,"unova:bw:lostlorn_forest","lostlorn-forest-v1",(57,81)),
    "undella":(4071,"unova:bw:undella_town","undella-town-v1",(93,48)),
}
ENTRIES={
    "desert":((63,42),{(64,39),(63,44)},"southeast dry corridor; no connecting gate or encounters"),
    "tubeline":((19,27),{(20,23),(19,41)},"upper pedestrian deck; no Ghetsis, port or lower tracks"),
    "dreamyard":((15,22),{(13,21),(18,22)},"north open ground; no Cut, Plasma, stairs or basement"),
    "lostlorn":((17,66),{(15,65),(19,67)},"center of wooden bridge; no Route 16 or water travel"),
    "undella":((80,19),{(79,18),(84,20)},"dry eastern terrace; Center door, stairs and bay sealed"),
}
def compiled(case,g,w,h):
    p=g.get("geometry",g)
    def allowed(x,y):
        if case=="desert":
            ox,oy,_,_=p["guide_crop"]
            sx,sy=p["viewport_scale"]
            X,Y=ox+x*32/sx,oy+y*32/sy
            return box(X,Y,(632,393,657,463)) and inside(X,Y,p["outline"]) and not any(
                inside(X,Y,p[k]) for k in ("corridor_west_bank","corridor_north_east_bank"))
        if case=="tubeline":
            ox,oy,_,_=g["sources"]["guide"]["crop"]
            sx,sy=p["uniform_projection_xy"]
            X,Y=ox+x*32/sx,oy+y*32/sy
            return box(X,Y,(181,222,201,373)) and box(X,Y,p["upper_deck_guide_px"])
        if case=="dreamyard":
            ox,oy,_,_=g["ref_crop"]
            k=g["source_to_native_uniform_scaling"]
            X,Y=ox+x*32/k,oy+y*32/k
            q=g["masks"]
            return box(X,Y,(152,188,214,220)) and inside(X,Y,q["north_walkable_outline_art_only"]) and not (
                inside(X,Y,q["north_ruin_foundation"]) or any(inside(X,Y,v) for v in q["grass_shapes"]) or
                any(abs(X-a)<8 and abs(Y-b)<8 for a,b in q["tree_bases_guide"]))
        if case=="lostlorn":
            ox,oy,_,_=g["reference_crop"]
            k=g["projection"]["equal_integer_factor"]
            dx,dy=g["projection"]["offset"]
            X,Y=ox+(x*32-dx)/k,oy+(y*32-dy)/k
            return box(X,Y,(124,543,163,563)) and box(X,Y,g["landmarks"]["bridge"])
        ox,oy,_,_=g["reference_crop"]
        k=g["uniform_scale"]
        dx,dy=g["offset"]
        X,Y=ox+(x*32-dx)/k,oy+(y*32-dy)/k
        return box(X,Y,(638,202,699,224)) and inside(X,Y,p["center_east_terrace"]) and not (
            box(X,Y,p["center_facade_bbox"]) or inside(X,Y,p["shallow_and_high_water"]))
    spawn,ends,scope=ENTRIES[case]
    safe=route(points(w,h,lambda x,y: 1<x<w-1 and 1<y<h-1 and allowed(x,y)),spawn)
    need(spawn in safe and ends<=safe,"Disconnected dry scope: "+str(ends-safe))
    need(all(0<x<w-1 and 0<y<h-1 for x,y in safe),"Exterior border accidentally opened")
    return safe,spawn,{"scope":scope,"outside_access_open":False,"interior_approaches":sorted(ends)}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=SPECS,required=True)
    for n in ("stock","work","archive"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    build(a.case,a.stock,a.work,a.archive,spec=SPECS[a.case],layout_adapter=compiled)
