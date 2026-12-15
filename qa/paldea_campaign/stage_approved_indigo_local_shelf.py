"""Sign only an original local E07 or E08 corridor, never an atlas seam or a battle."""
import argparse
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
import struct

from PIL import Image

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES
from mount_approved_cabo_poco_path import serialize
from paldea_cabo_poco import RubyData
from stage_approved_opening_art import require
from stage_approved_indigo_zero_entry import DEPTHS,digest,member,pinned_zip,route

CHAMBER="ab3ce2410df66f817ca130105abaf13a63052cec1e95bbf51234ec6a3c017f8e"
SHELVES={
 "E07": ("cavernas/e07-galeria-alta-do-noivern/mapa.png",
   "8778f1b30dfbd3d9201e955407b8dfa5e5f9e23b569811ee97aeca8f8009c210",
   148,(61,53),(11,38),(33,9),
   ((14,39),(11,30),(20,16),(33,9)), (9,42,8,43),
   ((12,38),), (10,14,37,40), (30,75)),
 "E08": ("cavernas/e08-desvio-paradox-underdepths/mapa.png",
   "e56615be50bd898aee47c50461ea11e8c8e13acf2ada28910bba78fe1c5db863",
   215,(68,46),(9,34),(21,27),
   ((14,36),(19,34),(21,27)), (9,24,25,39),
   ((10,34),), (8,13,31,39), (14,40))
}
POINTS=((10,10),(16,10),(22,10),(10,16),(16,16),(22,16),(10,22),(16,22),(22,22))

def color(art,where):
    x,y=where
    p,n=Counter(art.crop((32*x+8,32*y+8,32*x+24,32*y+24)).getdata()).most_common(1)[0]
    return p if n>=95 and 88<=p[0]<=174 and 8<=p[1]-p[0]<=50 and 12<=p[2]-p[1]<=59 else None

def sign(art,window,seeds,radius):
    palette={p for xy in seeds if (p:=color(art,xy))}
    x0,x1,y0,y1=window
    def similar(p): return any(sum(abs(c-d) for c,d in zip(p,q))<=radius for q in palette)
    def all_same_floor(x,y):
        center=sum(similar(art.getpixel((32*x+u,32*y+v))) for u,v in POINTS)
        spread=sum(similar(art.getpixel((32*x+u,32*y+v))) for u in range(5,30,4) for v in range(5,30,4))
        return center==9 and spread>=41
    return {(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1) if all_same_floor(x,y)},sorted(palette)

def probe(code,archive,index,tiles,w,h):
    file,sha,delta,dim,anchor,shelf,swatches,crop,apron,lip,lens=SHELVES[code]
    ordered=[f"E{i:02}" for i in range(5,int(code[1:]))]
    shift=sum(index[key]["tiles"][0]+6 for key in ordered)
    raw=(archive/file).read_bytes()
    require(shift==delta and index[code]["file"]==file and index[code]["sha256"]==sha and digest(raw)==sha,
        "Wrong signed atlas slice "+code)
    im=Image.open(BytesIO(raw)).convert("RGB")
    require(im.size==tuple(v*32 for v in dim),"Unexpected original scale")
    before={(j%w-shift,j//w) for j,v in enumerate(tiles[:w*h])
            if v==385 and shift<=j%w<shift+dim[0] and j//w<dim[1]}
    require(anchor in before,"Signed local native anchor missing "+code)
    lane,colors=sign(im,crop,swatches,12)
    joining,edges=sign(im,lip,apron,11)
    all_floor=before|lane|joining
    result=route(all_floor,anchor,shelf)
    reached=sorted(p for p in lane|joining if route(all_floor,anchor,p))
    print("INDIGO_LOCAL_SHELF_PROBE",code,"old",len(before),"lane",len(lane),"lip",len(joining),"sample colors",colors,edges,
          "target signed",shelf in lane,"reached",len(reached),"start edge",sorted(p for p in lane|joining if p[1]>=36),
          "path",result,flush=True)
    if not result or not lens[0]<=len(result)<=lens[1] or shelf not in lane: return None
    require(all(delta+1<=delta+x<delta+dim[0]-1 and 0<y<dim[1]-1 for x,y in result),"No external seams")
    return code,shift,result,{(x+shift,y) for x,y in result if (x,y) not in before}

def run(chamber,archive,out):
    require(not out.exists(),"Require fresh, detached QA output")
    with pinned_zip(chamber,CHAMBER) as player:
        data=member(player,DEPTHS)
        proof=json.loads(member(player,"indigo-glimmora-receipt.json"))
    require(proof["qa_only"] and proof["closed_beyond_first_boss"] and proof["patched_files"][DEPTHS]==digest(data),
      "Require pinned E06/E10 preimage")
    index={m["index"]:next(f for f in m["files"] if f["file"].endswith("mapa.png")) for m in
        json.loads((archive/"index.json").read_text(encoding="utf8"))["maps"]
        if m.get("index") in ("E05","E06","E07","E08")}
    model,(w,h),cells=read_cells(data)
    original=list(cells)
    old_events=model.attrs["@events"].copy()
    found=probe("E07",archive,index,cells,w,h) or probe("E08",archive,index,cells,w,h)
    receipt={"qa_only":True,"native_gameplay":False,"before":digest(data),"mounted":bool(found),
       "external_seams_added":False,"events_armed":False,"original_art_resampled":False}
    out.mkdir()
    if found:
        code,shift,trail,new=found
        for x,y in new:
            i=x+y*w
            require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"Signed planes would be overwritten")
            cells[i]=385
        model.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
        encoded=serialize(model,EVENT_CLASSES)
        replay,shape,copy=read_cells(encoded)
        require(shape==(w,h) and copy==cells and replay.attrs["@events"]==old_events and
           {z for z,(a,b) in enumerate(zip(original,copy)) if a!=b}=={x+y*w for x,y in new},
           "Structural change outside signed passage")
        (out/"Data").mkdir()
        (out/DEPTHS).write_bytes(encoded)
        receipt.update({"sector":code,"path":[(x+shift,y) for x,y in trail],"new_floor_cells":sorted(new),
           "after":digest(encoded),"sprite_cue_and_story_require_separate_event_receipt":True})
        print("INDIGO_LOCAL_SHELF_PRESERVED_OK", code,len(trail),len(new),flush=True)
    else:
        print("INDIGO_LOCAL_SHELF_SEALED_ORIGINAL_MISSING_CONTINUITY",flush=True)
    (out/"indigo-local-shelf-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("chamber","archive","out"): p.add_argument(key,type=Path)
    a=p.parse_args()
    run(a.chamber,a.archive,a.out)
