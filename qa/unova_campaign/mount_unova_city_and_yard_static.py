"""Independent dry sectors for approved Unova cities and the Cold Storage yard."""
import argparse
from pathlib import Path

from mount_unova_independent_geometry import build, need, route, points, inside, box

SPECS={
    "icirrus": (4024,"unova:bw:icirrus_city","icirrus-v1",(62,56)),
    "opelucid": (4041,"unova:bw:opelucid_city","opelucid-white-v2",(80,50)),
    "lacunosa": (4027,"unova:bw:lacunosa_town","lacunosa-town-v1",(56,53)),
    "cold-yard": (4015,"unova:bw:cold_storage","cold-storage-yard-v1",(40,20)),
}

def compiled(case,g,w,h):
    p=g.get("geometry",g)
    def allowed(x,y):
        if case=="icirrus":
            sx,sy=g["uniform_reference_scale"]
            X,Y=x*32/sx,y*32/sy
            return 76<=Y<=205 and inside(X,Y,g["paths"][0]) and not any(
                box(X,Y,q[:4]) for q in g["stairs_not_collisions"].values()) and not any(
                inside(X,Y,q) for q in g["deep_water_masks"]) and not inside(X,Y,g["marsh_outline"])
        if case=="opelucid":
            ox,oy,_,_=p["guide_crop_xyxy"]
            sx,sy=p["guide_to_preview_uniform_xy"]
            X,Y=ox+x*32/sx,oy+y*32/sy
            return Y>=285 and inside(X,Y,p["lower_plaza_street"]) and not inside(
                X,Y,p["fountain_garden_poly_guide_px"]) and not any(
                box(X,Y,q) for q in p["landmark_rectangles_guide_px"].values())
        if case=="lacunosa":
            scale=g["uniform_factor"]
            dx,dy=g["offset"]
            X,Y=(x*32-dx)/scale,(y*32-dy)/scale
            return 310<=Y<=337 and inside(X,Y,p["road"]) and not any(box(
                X,Y,q[1:5]) for q in p["buildings"])
        ox,oy,_,_=g["source_crop_exclusive"]
        sx,sy=g["scale_uniform"]
        X,Y=ox+x*32/sx,oy+y*32/sy
        config=g["configurations_do_not_expose_events"]
        return 169<=X<=495 and 98<=Y<=117 and inside(X,Y,g["roads"]) and inside(
            X,Y,g["inner_blueprint"]) and not any(box(X,Y,q[:4])
            for q in config["warehouse_and_palette"].values()) and not any(
            box(X,Y,q[0]) for q in config["cargo"])
    entries={
        "icirrus": ((14,15),{(15,12),(12,23),(12,27)},"west dry town path, no stairs or marsh"),
        "opelucid": ((25,42),{(8,41),(28,39),(36,31)},"BW1 White lower street and plaza"),
        "lacunosa": ((23,41),{(9,41),(36,41),(47,40)},"lower town road only; postgame gates still closed"),
        "cold-yard": ((14,3),{(9,3),(24,3),(28,3)},"north dry lane, no warehouses or Plasma"),
    }
    spawn,ends,scope=entries[case]
    safe=route(points(w,h,lambda x,y: 1<x<w-1 and 1<y<h-1 and allowed(x,y)),spawn)
    need(ends<=safe and spawn in safe,"Approved sector disconnected: "+str(ends-safe))
    need(all(0<x<w-1 and 0<y<h-1 for x,y in safe),"Unapproved border opened")
    return safe,spawn,{"scope":scope,"reachable_cells":len(safe),"outside_access_open":False,
                       "interior_approaches":sorted(ends)}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=SPECS,required=True)
    for name in ("archive","stock","work"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    build(a.case,a.stock,a.work,a.archive,spec=SPECS[a.case],layout_adapter=compiled)
