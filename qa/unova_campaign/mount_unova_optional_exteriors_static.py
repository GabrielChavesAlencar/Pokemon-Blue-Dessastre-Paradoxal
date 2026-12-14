"""Sealed dry samples outside the core BW1 route."""
import argparse
from pathlib import Path
from mount_unova_independent_geometry import build, need, points, route, box, inside

SPECS={
    "moor":(4034,"unova:bw:moor_of_icirrus","icirrus-moor-v2",(72,58)),
    "marvelous":(4030,"unova:bw:marvelous_bridge","marvelous-bridge-v1",(100,12)),
    "anville":(4008,"unova:bw:anville_town","anville-town-v1",(62,62)),
    "giant-chasm":(4023,"unova:bw:giant_chasm","giant-chasm-exterior-v1",(75,57)),
}
ENTRIES={
    "moor":((29,34),{(29,33),(30,35)},"dry shelf only; no mire, seasons or Route 8 connection"),
    "marvelous":((32,6),{(16,5),(46,6)},"west span agency-free; no booths, gate or post-League unlock"),
    "anville":((10,51),{(7,50),(13,53)},"arrival platform; no subway, trains, below-deck route or stairs"),
    "giant-chasm":((49,42),{(49,44),(51,43)},"dry lower valley sample; no pond trigger, threshold or Kyurem"),
}
def compiled(case,g,w,h):
    p=g.get("geometry",g.get("art_geometry",{}))
    def allowed(x,y):
        if case=="moor":
            f=g["projection"]
            dx,dy=f["art_offset"]
            k=f["source_to_native_uniform_integer_scale"]
            X,Y=(x*32-dx)/k,(y*32-dy)/k
            return box(X,Y,(446,511,482,561)) and inside(X,Y,p["green_clearing_shelves"]) and not any(
                abs(X-a)<16 and abs(Y-b)<14 for a,b in p["trunk_base_anchors"]) and not any(
                abs(X-a)<rw and abs(Y-b)<rh for a,b,rw,rh,_ in p["flower_patches"])
        if case=="marvelous":
            dx,dy=g["offset_px"]
            k=g["uniform_projection"]
            X,Y=(x*32-dx)/k,(y*32-dy)/k
            return box(X,Y,(180,61,614,96)) and inside(X,Y,p["decks_center"]) and X<g["reference_crops"]["stitch_at_x"]
        if case=="anville":
            ox,oy,_,_=g["reference"]["guide_crop"]
            dx,dy=g["board"]["offset_px"]
            k=g["board"]["uniform_projection"]
            X,Y=ox+(x*32-dx)/k,oy+(y*32-dy)/k
            return box(X,Y,(224,448,293,507)) and box(X,Y,p["arrival_platform"]) and not box(
                X,Y,p["west_stair"]) and not any(abs(X-a)<10 and abs(Y-b)<11 for a,b,*_ in p["whole_tree_anchors"])
        dx,dy=g["isotropic_offset"]
        k=g["uniform_factor"]
        X,Y=(x*32-dx)/k,(y*32-dy)/k
        return box(X,Y,(754,690,930,795)) and inside(X,Y,p["floor"]) and not (
            inside(X,Y,p["pond_water"]) or inside(X,Y,p["grass_samples"]["green"]) or
            inside(X,Y,p["grass_samples"]["shade"]) or any(
            abs(X-a)<22 and b-23<Y<d+9 for a,b,_,d,*_ in p["whole_native_trees"]) or any(
            abs(X-a)<d+8 and abs(Y-b)<d+8 for a,b,d in p["rock_details"]))
    start,ends,scope=ENTRIES[case]
    safe=route(points(w,h,lambda x,y: 1<x<w-1 and 1<y<h-1 and allowed(x,y)),start)
    need(start in safe and ends<=safe,"Disconnected approach: "+str(ends-safe))
    if case=="giant-chasm":
        need((46,42) not in safe,"Grass-edge cell must stay blocked in the dry sample")
    need(all(0<x<w-1 and 0<y<h-1 for x,y in safe),"Unexpected external border access")
    return safe,start,{"scope":scope,"outside_access_open":False,"interior_approaches":sorted(ends)}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=SPECS,required=True)
    for n in ("stock","work","archive"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    build(a.case,a.stock,a.work,a.archive,spec=SPECS[a.case],layout_adapter=compiled)
