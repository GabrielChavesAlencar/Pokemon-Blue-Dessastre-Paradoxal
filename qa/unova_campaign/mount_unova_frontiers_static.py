"""Sealed QA sectors on four approved BW1 exterior drawings."""
import argparse
from pathlib import Path

from mount_unova_independent_geometry import build, need, route, points, inside, box

SPECS = {
    "white-forest": (4077, "unova:bw:white_forest", "white-forest-v1", (66, 68)),
    "abundant-shrine": (4007, "unova:bw:abundant_shrine", "abundant-shrine-v1", (72, 59)),
    "victory-exterior": (4074, "unova:bw:victory_road", "victory-road-exterior-v1", (77, 58)),
    "league-yard": (4045, "unova:bw:pokemon_league", "pokemon-league-courtyard-v1", (48, 44)),
}

ENTRIES = {
    "white-forest": ((10, 53), {(8, 54), (15, 53)}, "west dry footpath; no ponds, facilities or population events"),
    "abundant-shrine": ((51, 47), {(52, 47), (51, 48), (52, 48)}, "four-cell dry arrival sample; no Surf, Waterfall, shrine or Route 14 transfer"),
    "victory-exterior": ((38, 52), {(31, 53), (46, 53)}, "lowest dry shelf; no descents or cave portals"),
    "league-yard": ((23, 38), {(20, 37), (27, 41)}, "south apron only; stairs, Elite Four and statue disabled"),
}

def compiled(case, g, w, h):
    p = g["geometry"]
    def allowed(x, y):
        if case == "white-forest":
            ox, oy, _, _ = g["guide_crop"]
            dx, dy = g["offset_px"]
            k = g["original_order_projection_K"]
            X, Y = ox + (x*32-dx)/k, oy + (y*32-dy)/k
            return box(X, Y, (154,277,195,290)) and inside(X,Y,p["paths"][1]) and not any(
                abs(X-a) < (5 if style=="ring" else 16) and b-18 < Y < b+5
                for style,a,b,_ in p["tree_anchor_records"])
        if case == "abundant-shrine":
            native = g["native_dimensions"]
            dx,dy = native["offset"]
            k = native["constant_projection"]
            px, py = x*32, y*32
            X,Y = (px-dx)/k,(py-dy)/k
            return box(X,Y,p["route_14_land_visual_band"]["guide_footpath_band"]) and inside(
                X,Y,p["main_floors"][0]) and not any(
                box(px,py,(a-4,b-4,a+tw+4,b+th+4))
                for _,_,_,_,a,b,tw,th in p["intact_native_trunk_anchors"])
        if case == "victory-exterior":
            ox,oy,ex,ey = p["guide_crop_xyxy"]
            X,Y = ox + x*(ex-ox)/w, oy + y*(ex-ox)/w
            need(ey-oy <= h*(ex-ox)/w < ey-oy+8, "unexpected bottom padding in drawing")
            return box(X,Y,(307,722,437,757)) and inside(X,Y,p["central_fan"]) and not any(
                inside(X,Y,cliff) for cliff in p["front_cliff_polys"])
        sx,sy = p["drawing_x_y_scale_identical"]
        X,Y = x*32/sx,y*32/sy
        return box(X,Y,(156,282,228,340)) and inside(X,Y,p["outer_apron"]) and not any(
            inside(X,Y,p[key]) for key in ("pedestal_shape","rocks_west","rocks_east"))

    spawn, ends, scope = ENTRIES[case]
    candidates = points(w,h,lambda x,y: 1<x<w-1 and 1<y<h-1 and allowed(x,y))
    safe = route(candidates,spawn)
    need(spawn in safe and ends<=safe,"Approved dry sector disconnected: "+str(ends-safe))
    need(all(0<x<w-1 and 0<y<h-1 for x,y in safe),"Unexpected exit opened")
    return safe,spawn,{"scope":scope,"reachable_cells":len(safe),
                       "outside_access_open":False,"interior_approaches":sorted(ends)}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case",choices=SPECS,required=True)
    for name in ("archive","stock","work"):
        parser.add_argument("--"+name,type=Path,required=True)
    args = parser.parse_args()
    build(args.case,args.stock,args.work,args.archive,spec=SPECS[args.case],layout_adapter=compiled)
