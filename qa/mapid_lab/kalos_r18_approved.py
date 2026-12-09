"""Render approved R18 V1 and verify valley geometry against pinned source; never mount."""
from base64 import b64decode
from collections import deque
from gzip import decompress
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image

PIN="20205a1ef79766b783b72add9989741ad46c3888"
PREVIEW="c1859767dc487f41365e4473c36c8df3112950ff4f4ca99cadb91ab3fc1e042a"
RGB="2e5b01f8f634b52a82ccf75abe8d0d970dd36817e725fc597fc0a3089bdc4ee8"
CELLS="0d411986ea77115bf51a00c33f6770ef341c00474f55af8059df0bff9161265e"
KIT="190453cdae862fa537c6eb89d9d0f0ef32cb656875ed2669b010af50cb0ac0ee"

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(data):
    return sha256(data).hexdigest()

def payload(name, digest):
    parts=sorted(Path(__file__).parent.glob(f"r18-{name}.part[0-9]"))
    need(parts and [p.suffix for p in parts]==[f".part{i}" for i in range(len(parts))],"missing fixture part")
    data=decompress(b64decode(b"".join(p.read_bytes().strip() for p in parts),validate=True))
    need(sha(data)==digest,"approved fixture digest mismatch")
    return data

def distances(start, allowed):
    need(start in allowed,"origin blocked")
    q=deque([start]); dist={start:0}
    while q:
        x,y=q.popleft()
        for nxt in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if nxt in allowed and nxt not in dist:
                dist[nxt]=dist[x,y]+1
                q.append(nxt)
    return dist


W,H=92,82
DRY={"grass","path","court","bridge","step","tall","flower","damp","threshold"}
GEOM="e54ced663d1a2e347f062d1af6c06769f59d3a5fe390df284e9b0bd52d2d88d5"
MINE="TERMINUS_ENTRADA"

def art(plan):
    need(plan["extent"]==[W,H] and len(plan["cells"])==W*H and plan["kit_entries"]==473,"wrong approved grid")
    kit=Image.open(BytesIO(payload("kit.png",KIT))).convert("RGBA")
    need(kit.size==(256,32*60),"wrong derived kit")
    texture=Image.new("RGBA",(W*32,H*32))
    cache={}; dry=set(); tags={}
    for i,(x,y,tag,stack) in enumerate(plan["cells"]):
        need((x,y)==(i%W,i//W) and 1<=len(stack)<=3,"unexpected cell")
        tags[x,y]=tag
        if tag in DRY:
            dry.add((x,y))
        for t in stack:
            need(4400<=t<4873,"unowned tile")
            if t not in cache:
                row,col=divmod(t-4400,8)
                cache[t]=kit.crop((col*32,row*32,col*32+32,row*32+32))
            texture.alpha_composite(cache[t],(x*32,y*32))
    need(sha(texture.convert("RGB").tobytes())==RGB,"approved pixels differ")
    need(len(plan["geometry"]["trees"])==127 and sum(t=="tree" for t in tags.values())==127*12,
         "whole trees changed")
    gate=(20,0); apron=(20,11); south=(56,81); entry=(56,80)
    need(plan["edging"]=={"anistar_sealed":[20,0],"couriway":[[56,81],[56,80]]},"approved edging changed")
    need({(x,y) for x,y in dry if x in (0,W-1) or y in (0,H-1)}=={south},"unapproved boundary")
    dry=dry-{south}-{tuple(a[2]) for a in plan["actors"].values()}
    core=distances(entry,dry)
    need(core.get(apron)==105 and gate not in dry,"Anistar should not open")
    x0,y0,x1,y1=plan["geometry"]["bridge"]
    need([x0,y0,x1,y1]==[42,33,60,36],"bridge geometry changed")
    need(apron not in distances(entry,dry-{(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)}),
         "unexpected dry bypass")
    mouths=plan["visual_mouths_sealed"]
    expected={"high":62,"central":45,"east":55}
    need(set(mouths)==set(expected),"lost preview facade")
    for key,(door,landing) in mouths.items():
        need(tuple(door) not in dry and core.get(tuple(landing))==expected[key],"visual mouth reach differs")

def source_contract(plan, root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"invalid source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_couriway as c
    import kalos_terminus as t
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,c,t)),"wrong source modules")
    origin=b.opening_layouts(couriway_mode=True)
    mine=b.opening_layouts(terminus_mode=True)
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    ids={m["symbol"]:m for m in cat["maps"]}
    need(cat["source"]==plan["source"]==PIN and plan["map_geometry"]==[5128,[37,27],GEOM] and
         ids["R18"]["geometry_sha256"]==GEOM and
         all(ids[key]["id"]==mid for key,mid in (("R18",5128),("COURIWAY",5043),("ANISTAR",5012),(MINE,5147))),
         "registry mismatch")
    for dest,phase in (("COURIWAY",origin),(MINE,mine)):
        def port(a,z):
            links=phase[a]["links"]
            allocated=[(x.get("event",i),key,x) for i,(key,x) in enumerate(sorted(links.items()),1)]
            need(len({i for i,_,_ in allocated})==len(allocated),"source portal IDs collide")
            event,_,row=next(item for item in allocated if item[1]==z)
            return [ids[a]["id"],row["trigger"],row["standing"],event]
        p,q,_=plan["ports"][dest]
        need(port("R18",dest)==p and port(dest,"R18")==q,"reciprocal source port changed")
    land=origin["R18"]["landmarks"]
    need(set(origin["R18"]["links"])=={"COURIWAY"} and set(mine["R18"]["links"])=={"COURIWAY",MINE} and
         tuple(land["fronteira_anistar_selada"])==(12,0) and tuple(land["ancora_futura_anistar"])==(12,1),
         "unexpected Anistar or mine route")
    need({str(i):[name,list(pt)] for i,pt,name,handler in c.ACTIONS["R18"]}==
         {i:values[:2] for i,values in plan["actors"].items()},
         "source actors changed")
    need(t.EDGES[0]==("R18",MINE) and ("TERMINUS_GALERIA","TERMINUS_ZYGARDE") in t.EDGES,
         "different Terminus stage topology")

if __name__=="__main__":
    plan=json.loads(payload("cells.json",CELLS))
    art(plan)
    if sys.argv[1:]!=["--art-only"]:
        source_contract(plan,Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_R18_APPROVED_V1_TERRAIN_QA_OK "+json.dumps({
            "map":5128,"preview_sha256":PREVIEW,"dry_to_anistar_apron":105,
            "dry_to_mine_aprons":[62,45,55],"bridge_required":True,
            "anistar_closed":True,"closed_preview_mouths":3,"existing_terminus_ports":1,
            "warps_written":0,"events_mounted":False,"native":False,"published":False},sort_keys=True))
