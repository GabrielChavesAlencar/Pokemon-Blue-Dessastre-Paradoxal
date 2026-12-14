"""Separate approved city roads and the west Driftveil Drawbridge deck for QA."""
import argparse
from pathlib import Path
from mount_unova_independent_geometry import build, need, points, route, box, inside

SPECS = {
    "castelia": (4010,"unova:bw:castelia_city","castelia-v1",(74,66)),
    "nimbasa": (4038,"unova:bw:nimbasa_city","nimbasa-v1",(63,30)),
    "driftveil": (4019,"unova:bw:driftveil_city","driftveil-city-v1",(56,29)),
    "drawbridge": (4020,"unova:bw:driftveil_drawbridge","driftveil-drawbridge-v1",(311,81)),
}
ENTRIES = {
    "castelia": ((34,50),{(33,49),(36,51)},"central coastal promenade; no piers, doors, Plasma or Skyarrow"),
    "nimbasa": ((26,25),{(25,23),(28,27)},"south approach; regional gates and canals closed"),
    "driftveil": ((11,9),{(9,9),(18,9)},"north mainland roadway; no bridge, entrances or docks"),
    "drawbridge": ((100,45),{(92,44),(132,45)},"west deck only; stops short of hinge; no exit or lowering switch"),
}

def compiled(case, g, w, h):
    p = g.get("geometry",g)
    def allowed(x,y):
        if case=="castelia":
            sx,sy=p["map_render_scale_xy"]
            X,Y=x*32/sx,y*32/sy
            return box(X,Y,(328,492,383,519)) and inside(X,Y,p["promenade"]) and not any(
                inside(X,Y,q) for q in p["original_ramp_aprons"].values()) and not any(
                inside(X,Y,q["q"]) for q in p["landmark_buildings"].values())
        if case=="nimbasa":
            ox,oy,_,_=p["guide_frame"]
            sx,sy=p["guide_to_artist_uniform"]
            X,Y=ox+x*32/sx,oy+y*32/sy
            return box(X,Y,(305,255,345,304)) and inside(X,Y,p["lower_city"]) and not any(
                box(X,Y,q["bbox"]) for q in p["landmarks_visual_only"].values())
        sx,sy=g["source_to_authored_uniform_scale"]
        X,Y=x*32/sx,y*32/sy
        if case=="driftveil":
            return box(X,Y,(68,72,145,79)) and inside(X,Y,g["land_boundaries"]["roads"][0]) and inside(
                X,Y,g["coastal_masks"]["mainland"]) and not any(
                abs(X-a)<6 and abs(Y-b)<6 for a,b in g["trees_source_coords"])
        deck=p["north_deck"]+list(reversed(p["south_deck"]))
        return box(X,Y,(748,366,1244,397)) and inside(X,Y,deck) and X<p["hinge"]["x"]-64
    start, targets, scope=ENTRIES[case]
    safe=route(points(w,h,lambda x,y: 1<x<w-1 and 1<y<h-1 and allowed(x,y)),start)
    need(start in safe and targets<=safe,"Disjoint authored land: "+str(targets-safe))
    need(all(0<x<w-1 and 0<y<h-1 for x,y in safe),"Invalid border access")
    return safe,start,{"scope":scope,"outside_access_open":False,"interior_approaches":sorted(targets)}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=SPECS,required=True)
    for n in ("archive","stock","work"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    build(a.case,a.stock,a.work,a.archive,spec=SPECS[a.case],layout_adapter=compiled)
