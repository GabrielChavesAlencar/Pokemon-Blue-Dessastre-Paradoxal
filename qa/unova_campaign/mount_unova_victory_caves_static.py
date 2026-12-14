"""Compose the outdoor Victory Road and seven exact approved cave drawings."""
import argparse
from hashlib import sha256
from pathlib import Path
from PIL import Image

from mount_unova_independent_geometry import ROOT, read_json, need, points, route, box, mount_image
from mount_unova_gate_and_league_sectors_static import existing, late_source
from mount_unova_frontiers_static import compiled as original_mask

# Source-space dry areas, visually reviewed on the pinned approved sheets.
# A canvas may show multiple independent cave segments; do not join them.
PATCHES={
    1:(361,372,471,449), 2:(102,252,179,290), 3:(146,321,298,347),
    4:(231,988,318,1028), 5:(137,202,191,266), 6:(281,105,363,153),
    7:(137,112,256,171),
}
def caves(late):
    result=[]
    for n,bounds in PATCHES.items():
        slug=f"unova-victory-road-{n}f"
        raw,g,dig=late_source(late,slug)
        need(bool(g) and 0<bounds[0]<bounds[2]<raw.width and 0<bounds[1]<bounds[3]<raw.height,
             "Source panel or dry coordinates changed")
        def allowed(x,y):
            X,Y=int(x*32),int(y*32)
            if not box(X,Y,bounds) or X+16>raw.width or Y+16>raw.height:
                return False
            samples=[raw.getpixel((X+a,Y+b)) for a in (-8,-4,0,4,8) for b in (-8,-4,0,4,8)]
            return sum(A==255 and R>=86 and R>G+6 and G>B+4 and R>B+16 for R,G,B,A in samples)>=23
        cand=points(raw.width//32,raw.height//32,allowed)
        land=max((route(cand,o) for o in sorted(cand)),key=len,default=set())
        need(len(land)>=3,"No dry walking fragment verified in "+slug)
        result.append((slug,raw,land,min(land),dig,None))
    return result

def build(initial,late,stock,work):
    mid=4074
    k="unova:bw:victory_road"
    reg=read_json(ROOT/"qa/mapid_lab/extended_registry.json")["maps"]
    witness=(Path(__file__).parent/"un07_victory_road_neutral_layout.py").read_text()
    need([key for key,v in reg.items() if v["id"]==mid]==[k] and reg[k]["owner"]=="unova" and
         reg[k]["state"]=="reserved" and "4074" in witness and "victory_road" in witness,
         "Victory Road existing parent not proven")
    sectors=[existing(initial,"victory-road-exterior-v1",(77,58),"victory-exterior",original_mask)]+caves(late)
    sizes=[((im.width+31)//32,(im.height+31)//32) for _,im,*_ in sectors]
    # Stack exact source pixels, with a wall-only guard between distinct silhouettes.
    W=max(w for w,_ in sizes)+4
    H=sum(h+3 for _,h in sizes)+1
    canvas=Image.new("RGBA",(32*W,32*H))
    y=2
    walk=set()
    out=[]
    for (slug,im,cells,spawn,dig,_),(w,h) in zip(sectors,sizes):
        x=(W-w)//2
        b=(x*32,y*32,x*32+im.width,y*32+im.height)
        canvas.paste(im,b[:2])
        need(canvas.crop(b).tobytes()==im.tobytes(),"Approval pixels changed during composition")
        moved={(a+x,b+y) for a,b in cells}
        need(not moved&walk,"Two Victory Road sectors overlap")
        walk.update(moved)
        out.append({"sector":slug,"source_sha256":dig,"crop_px":b,"spawn":(spawn[0]+x,spawn[1]+y),
                    "alignment_guard_px":[w*32-im.width,h*32-im.height],"dry_cells":len(cells),
                    "opened_transfers":0})
        y+=h+3
    for rec in out:
        need(len(route(walk,rec["spawn"]))==rec["dry_cells"],"Accidental entrance between cave sectors")
    return mount_image(mid,"Victory Road",canvas,walk,out[0]["spawn"],{"sectors":out,"new_mapids":0,
        "digest_kind":"rgba_canvas_bytes","sequel_only_paths":False,"surf_or_stairs_enabled":False,
        "source_pixels_rescaled":False},stock,work,sha256(canvas.tobytes()).hexdigest())

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=("victory",),required=True)
    for n in ("initial","late","stock","work"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    build(a.initial,a.late,a.stock,a.work)
