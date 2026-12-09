"""Render approved R21 V1 and verify bridge and guarded approaches against pinned source; never mount."""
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
PREVIEW="c603f15290a0e7325fdd96d3b3335ae1eaac667a4ced990b06654d50555d0985"
RGB="c28630da58ecbc2938a932331ab5f3a72a004bd1914663d402ab0d7dd8f8e4ef"
CELLS="46b01c31cc1635df687bf7d4a4d91727e6c2dd5f2495f2c8458136f8c5a7f655"
KIT="25ba02d59b40cfe9bbdd442ba14d715c2a3d55412194f0941e53ee4604813394"

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(data):
    return sha256(data).hexdigest()

def payload(name, digest):
    parts=sorted(Path(__file__).parent.glob(f"r21-{name}.part[0-9]"))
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


W,H=83,75
DRY={"grass","path","bridge","step","tall","flower","threshold"}
GEOM="083a1d258b8c58e2243806f57a55e9d3daaf94c8e072ea6b68867e97a9c90ad1"

def box(b):
    a,c,x,y=b
    return {(i,j) for i in range(a,x+1) for j in range(c,y+1)}

def art(plan):
    need(plan["extent"]==[W,H] and len(plan["cells"])==W*H and plan["kit_entries"]==322,"wrong approved grid")
    kit=Image.open(BytesIO(payload("kit.png",KIT))).convert("RGBA")
    need(kit.size==(256,1312),"wrong kit")
    texture=Image.new("RGBA",(W*32,H*32))
    cache={}; dry=set(); tags={}
    for i,(x,y,tag,stack) in enumerate(plan["cells"]):
        need((x,y)==(i%W,i//W) and 1<=len(stack)<=3,"unexpected cell")
        tags[x,y]=tag
        if tag in DRY:
            dry.add((x,y))
        for t in stack:
            need(4400<=t<4722,"unowned tile")
            if t not in cache:
                row,col=divmod(t-4400,8)
                cache[t]=kit.crop((col*32,row*32,col*32+32,row*32+32))
            texture.alpha_composite(cache[t],(x*32,y*32))
    need(sha(texture.convert("RGB").tobytes())==RGB,"approved pixels differ")
    geo=plan["geometry"]; start=(81,53); finish=(29,36)
    edges={(82,53),(28,36)}
    need(len(geo["trees"])==97 and sum(t=="tree" for t in tags.values())==1164,"tree stamps differ")
    need(geo["bridge"]==[57,51,61,55],"bridge shape differs")
    need([plan["ports"][k]["draft_standing"] for k in ("SNOWBELLE","PORTICO_R21_R22")]==[list(start),list(finish)],
         "proposal landings changed")
    boundary={(x,y) for x,y in dry if any(tags.get(q,"cutout")=="cutout"
              for q in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)))}
    need(boundary==edges,"unexpected map boundary")
    dry-=edges|{tuple(a[2]) for a in plan["actors"].values()}
    core=distances(start,dry)
    need(core.get(finish)==distances(finish,dry).get(start)==69,"dry route differs")
    need(finish not in distances(start,dry-box(geo["bridge"])),"bridge bypass")
    need(not dry & (box(geo["scenic_house"])|{tuple(p) for p in geo["scenic_strength"]+geo["scenic_pits"]}),
         "unexpectedly traversable scenic obstacle")

def source_contract(plan, root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"invalid source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_final_routes as a
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,a)),"wrong source modules")
    layout=b.opening_layouts(final_routes_mode=True)
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    ids={m["symbol"]:m for m in cat["maps"]}
    gate="PORTICO_R21_R22"
    need(cat["source"]==plan["source"]==PIN and plan["map_geometry"]==[5131,[35,23],GEOM] and
         ids["R21"]["geometry_sha256"]==GEOM and all(ids[k]["id"]==v for k,v in
         (("R21",5131),("SNOWBELLE",5142),(gate,5108))),"registry mismatch")
    need(set(layout["R21"]["links"])=={"SNOWBELLE",gate},"unexpected R21 boundary")
    for dest in ("SNOWBELLE",gate):
        def port(x,y):
            row=layout[x]["links"][y]
            return [ids[x]["id"],row["trigger"],row["standing"],row["event"]]
        p=plan["ports"][dest]
        need(port("R21",dest)==p["ours"] and port(dest,"R21")==p["other"],"native paired port differs")
    need({str(i):[name,list(pt)] for i,pt,name,_ in a.ACTIONS["R21"]}==
         {i:row[:2] for i,row in plan["actors"].items()},"source actors differ")
    page=b.event_page(warp=(5131,33,11,4),touch=True)
    a.gate(page)
    rb=(Path(a.__file__).parent/"KalosFinalRoutes.rb").read_text()
    need(page.attrs["@list"][0].attrs["@parameters"]==[12,b"BlueKalosFinalRoutes.open?"] and
         "flags && ready? && BlueKalosSnowbelleGym.iceberg_open?" in rb,"Iceberg gate differs")

if __name__=="__main__":
    plan=json.loads(payload("cells.json",CELLS)); art(plan)
    if sys.argv[1:]!=["--art-only"]:
        source_contract(plan,Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_R21_APPROVED_V1_TERRAIN_QA_OK "+json.dumps({
            "map":5131,"preview_sha256":PREVIEW,"dry_steps_each_way":69,"bridge_required":True,
            "iceberg_source_gate_preserved":True,"no_direct_victory_road":True,"warps_written":0,
            "native":False,"published":False},sort_keys=True))
