"""Compile sealed entrance samples from the approved late gym artwork."""
import argparse
from pathlib import Path
from mount_unova_independent_geometry import build, need, points, route, box, inside

SPECS={
    "skyla":(4033,"unova:bw:mistralton_gym","unova-mistralton-gym-skyla",(18,26)),
    "brycen":(4025,"unova:bw:icirrus_gym","unova-icirrus-gym-brycen",(45,33)),
    "iris":(4042,"unova:bw:opelucid_gym","unova-opelucid-gym-iris",(26,22)),
}
ENTRIES={
    "skyla":((8,23),{(9,22),(8,24)},"southern walkway below all launch paths"),
    "brycen":((14,28),{(13,28),(14,29)},"south dry entry island with no ice motion or switches"),
    "iris":((11,20),{(10,20),(11,19)},"southern floor without entering any dragon-spine route"),
}
def compiled(case,g,w,h):
    v=g["visual_geometry"]
    p=v["reference_coordinate_space"]
    a={"skyla":"south_threshold","brycen":"south_entry","iris":"south_entry"}[case]
    anchor=v["visual_anchors"][a]
    dx,dy=(n-m for n,m in zip(anchor["preview_xy"],anchor["original_xy"]))
    def allowed(x,y):
        X,Y=x*32-dx,y*32-dy
        if case=="skyla":
            return box(X,Y,(249,710,326,801)) and box(X,Y,p["walkways"][2]) and inside(
                X,Y,p["shell"]) and not any(box(X,Y,q) for q in p["pit_edges"])
        if case=="brycen":
            return box(X,Y,p["dry_floor_islands"][0]) and inside(X,Y,p["main_platforms"][0]) and not any(
                box(X,Y,q) for q in p["stair_boxes"])
        return box(X,Y,(327,606,386,665)) and inside(X,Y,p["floor"]) and not any(
            box(X,Y,q) for q in p["supports"])
    spawn,ends,scope=ENTRIES[case]
    safe=route(points(w,h,lambda x,y: 1<x<w-1 and 1<y<h-1 and allowed(x,y)),spawn)
    need(spawn in safe and ends<=safe,"Dry entry approaches not proven: "+str(ends-safe))
    need(all(0<x<w-1 and 0<y<h-1 for x,y in safe),"Opened an external boundary")
    return safe,spawn,{"scope":scope,"outside_access_open":False,"interior_approaches":sorted(ends),
                       "map_identity_from_existing_registry":True,"new_mapids":0}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=SPECS,required=True)
    for n in ("archive","stock","work"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    build(a.case,a.stock,a.work,a.archive,spec=SPECS[a.case],layout_adapter=compiled,late_source=True)
