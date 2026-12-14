"""Mount three approved Unova corridor sectors separately, with external gates sealed."""
import argparse
from pathlib import Path
from mount_unova_independent_geometry import build, need, route, points, inside, box

SPECS={
    "nacrene": (4035, "unova:bw:nacrene_city","nacrene-v1",(71,30)),
    "pinwheel": (4044, "unova:bw:pinwheel_forest","pinwheel-exterior-v1",(44,45)),
    "r06": (4051, "unova:bw:route_06","r06-v1",(64,52)),
}

def compiled(case,g,w,h):
    if case=="nacrene":
        p=g["geometry"]
        scale=p["guide_to_visual_uniform_factor"]
        def allowed(x,y):
            px,py=x*32,y*32
            X,Y=px/scale,py/scale
            path=inside(X,Y,p["street"]) or any(inside(X,Y,a) for a in p["pavers"].values())
            buildings=any(box(px,py,(a,b,a+u,b+v)) for item in p["warehouse_fronts"].values()
                          for (a,b),(u,v) in [(item["position_native"],item["box_native"])])
            return path and not buildings and not box(X,Y,p["museum"]["bbox"]) and not box(X,Y,p["drawn_rail"]["ballast_box"])
        spawn,ends=(37,12),{(2,15),(66,23),(39,10)}
        report={"scope":"city street and pavers only","museum_open":False,"rail_open":False,
                "route3_open":False,"pinwheel_open":False}
    elif case=="pinwheel":
        p=g["geometry"]
        ox,oy,_,_=p["reference_crop"]
        scale=p["guide_to_2d_uniform_factor"]
        def allowed(x,y):
            X,Y=ox+x*32/scale,oy+y*32/scale
            return inside(X,Y,p["outline"]) and inside(X,Y,p["roads"])
        spawn,ends=(2,12),{(22,12),(15,8)}
        report={"scope":"upper paved corridor only","skyarrow_open":False,"nacrene_open":False,
                "plasma_ambush_mounted":False}
    else:
        scale=g["uniform_scale_on_native"]
        def allowed(x,y):
            X,Y=x*32/scale,y*32/scale
            deck=any(box(X,Y,q["box"]) for q in g["bridges"] if q["key"]=="Leste-sul")
            dry=not inside(X,Y,g["water"]) and not any(inside(X,Y,q) for q in g["rain_pools"])
            return (deck or dry and inside(X,Y,g["paths"][-1])) and not any(
                inside(X,Y,q) for q in g["cliffs"]) and not any(box(X,Y,q["box"]) for q in g["houses"])
        spawn,ends=(60,42),{(49,42),(52,42)}
        report={"scope":"southern Route 6 path and long bridge only",
                "driftveil_open":False,"chargestone_open":False,"surf_open":False}
    proposed=points(w,h,lambda x,y: 1<x<w-1 and 1<y<h-1 and allowed(x,y))
    mounted=route(proposed,spawn)
    need(ends<=mounted,"Authored corridor endpoints lost: "+str(ends-mounted))
    need(all(0<x<w-1 and 0<y<h-1 for x,y in mounted),"Opened an unapproved border")
    return mounted,spawn,{**report,"reachable_cells":len(mounted),"interior_approaches":sorted(ends)}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=SPECS,required=True)
    for name in ("archive","stock","work"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    build(a.case,a.stock,a.work,a.archive,spec=SPECS[a.case],layout_adapter=compiled)
