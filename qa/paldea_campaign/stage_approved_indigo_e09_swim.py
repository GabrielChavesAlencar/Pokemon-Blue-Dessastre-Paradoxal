"""Certify only the local E09 water passage in an exact detached Underdepths overlay."""
import argparse
from collections import Counter
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import struct
from PIL import Image

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES
from mount_approved_cabo_poco_path import loads,serialize,table
from paldea_cabo_poco import RubyData,table as unpack
from stage_approved_opening_art import require
from stage_approved_indigo_zero_entry import DEPTHS,DEPTHS_SHA,digest,member,pinned_zip,route

STAGE_SHA="ab3ce2410df66f817ca130105abaf13a63052cec1e95bbf51234ec6a3c017f8e"
ART="cavernas/e09-espiral-lago-e-arvore-cristal/mapa.png"
ART_SHA="715903cb5156012bf67c7eda51b6b8ea902897d9c497458a8779de0e50c5a74b"
TABLES="Data/Tilesets.rxdata"
ORIGIN=(36,43)
WET=387
FOCUS_WATER=(35,52,30,46)
FOCUS_BANK=(43,51,32,40)
WATER_SEEDS=((40,38),) # clear water west of the crystal island; the eastern edge is actual land
BANK_SEEDS=((49,37),(48,36),(48,38))

def adjacent(p):
    x,y=p
    return {(x-1,y),(x+1,y),(x,y-1),(x,y+1)}

def subset(cells,start):
    out={start} if start in cells else set()
    frontier=set(out)
    while frontier:
        following=set().union(*(adjacent(p) for p in frontier))&cells-out
        out|=following
        frontier=following
    return out

def swatches(image,seeds,rule):
    out=set()
    for x,y in seeds:
        cx,cy=x*32,y*32
        counts=Counter(image.crop((cx+7,cy+7,cx+25,cy+25)).getdata())
        p,n=counts.most_common(1)[0]
        require(n>=120 and rule(p),"A surveyed E09 water or bank swatch is visually ambiguous at "+str((x,y,p,n)))
        out.add(p)
    return out

def signed_cells(image,window,colors,tolerance=8):
    x0,x1,y0,y1=window
    def near(p): return any(sum(abs(a-b) for a,b in zip(p,q))<=tolerance for q in colors)
    return {(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)
            if all(near(image.getpixel((x*32+a,y*32+b))) for a,b in
                   ((10,10),(16,10),(22,10),(10,16),(16,16),(22,16),(10,22),(16,22),(22,22)))}

def compile_route(prior,wet,dry_candidates):
    # Neither body is passable on foot; do not paint new ground between them.
    old=subset(prior,ORIGIN)
    require(ORIGIN in old,"No authenticated E09 left shore")
    water=wet-prior-dry_candidates
    bank=dry_candidates-prior-water
    if not bank or not water: return None
    paths=[]
    for a in sorted(water):
        left=adjacent(a)&prior
        if len(left)!=1 or not left<=old or adjacent(a)&bank: continue
        launch,=left
        for b in sorted(water):
            if not 3<=abs(a[0]-b[0])+abs(a[1]-b[1])<=24: continue
            if adjacent(b)&prior or len(adjacent(b)&bank)!=1: continue
            finish,=adjacent(b)&bank
            pocket=subset(bank,finish)
            if len(pocket)<4 or pocket&subset(prior|pocket,ORIGIN): continue
            # Reject any other wet tile that would create an unintended dismount.
            rest={p for p in water if not adjacent(p)&(prior|pocket)}
            line=route(rest|{a,b},a,b)
            if not line or not 4<=len(line)<=24: continue
            if {(p,k) for p in line for k in adjacent(p)&(prior|pocket)}!={(a,launch),(b,finish)}:
                continue
            paths.append((len(line),launch,finish,line,pocket))
    return min(paths,key=lambda p:(p[0],p[1],p[2])) if paths else None

def stage(chamber,terrain,archive,out):
    require(not out.exists(),"Expected a fresh output")
    with pinned_zip(chamber,STAGE_SHA) as z:
        original=member(z,DEPTHS)
        previous=json.loads(member(z,"indigo-glimmora-receipt.json"))
    with pinned_zip(terrain,DEPTHS_SHA) as z:
        tile_body=member(z,TABLES)
        tiles_exact=json.loads(member(z,"manifest.json"))
    require(previous["qa_only"] and previous["isolated_final_chamber"]["physically_connected_to_e09"]==False and
      digest(original)==previous["patched_files"][DEPTHS] and digest(tile_body)==tiles_exact["files"][TABLES],
      "Unexpected post-chamber collision or tileset source")
    arts=json.loads((archive/"index.json").read_text(encoding="utf8"))["maps"]
    index={m["index"]:m for m in arts if "index" in m}
    sheets=[next(f for f in index[f"E{i:02}"]["files"] if f["file"].endswith("mapa.png"))
            for i in range(5,10)]
    offset=sum(n["tiles"][0]+6 for n in sheets[:-1])
    require(offset==289 and sheets[-1]["file"]==ART and sheets[-1]["sha256"]==ART_SHA,
      "Unexpected E09 atlas placement")
    art_raw=(archive/ART).read_bytes()
    require(digest(art_raw)==ART_SHA,"Original approved map did not match")
    im=Image.open(BytesIO(art_raw)).convert("RGB")
    require(im.size==(83*32,60*32),"E09 source scale changed")
    model,(w,h),cells=read_cells(original)
    baseline=list(cells)
    size=w*h
    occupants=deepcopy(model.attrs["@events"])
    prior={(j%w-offset,j//w) for j,a in enumerate(cells[:size]) if a==385 and offset<=j%w<offset+83}
    require(not model.attrs["@encounter_list"] and ORIGIN in prior,"Unexpected native E09 preimage")
    water_c=swatches(im,WATER_SEEDS,lambda p:45<=p[0]<=100 and 20<=p[1]-p[0]<=70 and 10<=p[2]-p[1]<=50)
    bank_c=swatches(im,BANK_SEEDS[:2],lambda p:95<=p[0]<=164 and 14<=p[1]-p[0]<=45 and 12<=p[2]-p[1]<=40)
    wet=signed_cells(im,FOCUS_WATER,water_c)
    bank=signed_cells(im,FOCUS_BANK,bank_c,tolerance=21)
    print("E09 ORIGINAL WATER PROBE",sorted(water_c),sorted(bank_c),len(wet),len(bank),"existing shore",sorted(prior))
    found=compile_route(prior,wet,bank)
    require(found is not None,"No exact deck-to-island water corridor: leave E09 and other routes sealed")
    _,take,landing,surf,dry=found
    require(not (dry&set(surf)),"Bank and water collision intersect")
    for group,tile in ((surf,WET),(dry,385)):
        for x,y in group:
            i=x+offset+y*w
            require(cells[i]==384 and cells[i+size]==cells[i+2*size]==0,"Unrelated signed collision plane would change")
            cells[i]=tile
    model.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
    m_out=serialize(model,EVENT_CLASSES)
    result,new_shape,floor=read_cells(m_out)
    require(new_shape==(w,h) and result.attrs["@events"]==occupants and floor==cells and
            {i for i,(a,b) in enumerate(zip(baseline,floor)) if a!=b}=={x+offset+y*w for x,y in set(surf)|dry},
            "An encounter, event or unrelated floor changed")
    old=loads(tile_body)
    updated=deepcopy(old)
    slot=model.attrs["@tileset_id"]
    tile=updated[slot]
    require(tile.attrs["@tileset_name"]==b"PaldeaApprovedGeometry8057" and
      [i for i,v in enumerate(updated) if v and v.attrs["@tileset_name"]==b"PaldeaApprovedGeometry8057"]==[slot],
      "The Surf tag is not private to Map8057")
    for role,suffix in (("@passages",[15,15]),("@priorities",[0,0]),("@terrain_tags",[0,7])):
        previous=tile.attrs[role]
        require((len(previous.data)-20)//2==386,"Unexpected private tileset shape")
        tile.attrs[role]=table(list(unpack(previous,1,386,1,1))+suffix)
    ts_out=serialize(updated)
    require(loads(ts_out)==updated and len(updated)==len(old) and
      all(o==n for i,(o,n) in enumerate(zip(old,updated)) if i!=slot),"Unrelated tileset changed")
    global_pos=lambda p:(p[0]+offset,p[1])
    proof={"water":[global_pos(p) for p in surf],"bank":[global_pos(p) for p in sorted(dry)],
      "approaches":[[global_pos(take),global_pos(surf[0])],[global_pos(landing),global_pos(surf[-1])]]}
    engine=Path(__file__).with_name("paldea_indigo_e09_swim.rb").read_text(encoding="utf8")
    runtime=("BLUE_PALDEA_E09_SWIM={water:"+json.dumps(proof["water"])+
        ".map(&:freeze).freeze,approaches:"+json.dumps(proof["approaches"])+
        ".map { |a| a.map(&:freeze).freeze }.freeze}.freeze\n"+engine)
    result_files={DEPTHS:m_out,TABLES:ts_out,"paldea-indigo-e09-swim-runtime.rb":runtime.encode()}
    for rel,data in result_files.items():
        p=out/rel
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data)
    receipt={**proof,"mapid":8057,"art_sha256":ART_SHA,"tileset_slot":slot,"native_terrain_tag":7,
             "walking_passage":15,"engine_tested":False,"physical_endpoints_only":True,
             "no_E08_or_E10_seams":True,"story_uses_actual_swim_and_paradox_receipts":True,
             "old_table":digest(tile_body),"old_map":digest(original),"files":{k:digest(v) for k,v in result_files.items()}}
    (out/"indigo-e09-water-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8")
    print("PALDEA_INDIGO_E09_LOCAL_SWIM_STATIC_OK",len(surf),len(dry),proof["approaches"])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("chamber","terrain","archive","out"): p.add_argument(n,type=Path)
    o=p.parse_args()
    stage(o.chamber,o.terrain,o.archive,o.out)
