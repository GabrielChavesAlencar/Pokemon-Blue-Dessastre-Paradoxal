"""Render approved R19 V1 and verify marsh geometry against pinned source; never mount."""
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
PREVIEW="8d128fec7d83cbf86356a59ddb97e5bcdd7b115fd3c6ef419c93ba3febb855e7"
RGB="1e7a81daa0de304485c2845a2a9db2e9ded257cc8ddaf746fcb45a270367c140"
CELLS="83ff7e4a69163fa5fd28c4d0151ee42c26d58d9eb2911cf1cafae400fd4820f0"
KIT="a231f5a351994cadd32a69882fb8f67996749a7a43bc6c20664512e39d3fb003"

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(data):
    return sha256(data).hexdigest()

def payload(name, digest):
    parts=sorted(Path(__file__).parent.glob(f"r19-{name}.part[0-9]"))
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


W,H=83,68
DRY={"grass","path","bridge","step","tall","flower","threshold"}
GEOM="3dd50aaaf266a8c9e2924e3fd151398c84f95ba01f05c45fc0aa0e07d69f5e21"

def box(b):
    a,c,x,y=b
    return {(i,j) for i in range(a,x+1) for j in range(c,y+1)}

def art(plan):
    need(plan["extent"]==[W,H] and len(plan["cells"])==W*H and plan["kit_entries"]==303,"wrong approved grid")
    kit=Image.open(BytesIO(payload("kit.png",KIT))).convert("RGBA")
    need(kit.size==(256,1216),"wrong kit")
    texture=Image.new("RGBA",(W*32,H*32))
    cache={}; dry=set(); tags={}
    for i,(x,y,tag,stack) in enumerate(plan["cells"]):
        need((x,y)==(i%W,i//W) and 1<=len(stack)<=3,"unexpected cell")
        tags[x,y]=tag
        if tag in DRY:
            dry.add((x,y))
        for t in stack:
            need(4400<=t<4703,"unowned tile")
            if t not in cache:
                row,col=divmod(t-4400,8)
                cache[t]=kit.crop((col*32,row*32,col*32+32,row*32+32))
            texture.alpha_composite(cache[t],(x*32,y*32))
    need(sha(texture.convert("RGB").tobytes())==RGB,"approved pixels differ")
    geo=plan["geometry"]
    need(len(geo["trees"])==103 and sum(t=="tree" for t in tags.values())==103*12,"tree stamps differ")
    need(geo["main_bridge"]==[27,44,53,47] and geo["secondary_bridge"]==[25,14,31,15],"bridge shape differs")
    edges={(56,0),(0,53)}; start=(56,1); finish=(1,53)
    need({(x,y) for x,y in dry if x in (0,W-1) or y in (0,H-1)}==edges,"extra map boundary")
    need([plan["ports"][k]["draft_standing"] for k in ("COURIWAY","SNOWBELLE")]==[list(start),list(finish)],
         "proposal landings changed")
    dry-=edges|{tuple(a[2]) for a in plan["actors"].values()}
    core=distances(start,dry)
    need(core.get(finish)==distances(finish,dry).get(start)==131,"dry route differs")
    need(finish not in distances(start,dry-box(geo["main_bridge"])) and not core.keys()&box(geo["secondary_bridge"]),
         "unexpected bridge bypass")

def source_contract(plan, root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"invalid source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_snowbelle_approach as a
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,a)),"wrong source modules")
    layout=b.opening_layouts(snowbelle_approach_mode=True)
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    ids={m["symbol"]:m for m in cat["maps"]}
    need(cat["source"]==plan["source"]==PIN and plan["map_geometry"]==[5129,[37,27],GEOM] and
         ids["R19"]["geometry_sha256"]==GEOM and all(ids[k]["id"]==v for k,v in
         (("R19",5129),("COURIWAY",5043),("SNOWBELLE",5142))),"registry mismatch")
    need(set(layout["R19"]["links"])=={"COURIWAY","SNOWBELLE"},"unexpected boundary")
    for dest in ("COURIWAY","SNOWBELLE"):
        def port(x,y):
            row=layout[x]["links"][y]
            return [ids[x]["id"],row["trigger"],row["standing"],row["event"]]
        source=plan["ports"][dest]
        need(port("R19",dest)==source["ours"] and port(dest,"R19")==source["other"],"paired source port differs")
    need({str(i):[name,list(pt)] for i,pt,name,_ in a.ACTIONS["R19"]}==
         {i:row[:2] for i,row in plan["actors"].items()},"source actors differ")
    rb=(Path(a.__file__).parent/"KalosSnowbelleApproach.rb").read_text()
    need(plan["actors"]["4604"]==["R19_BRIDGE_SIGN",[17,16],[37,46]] and
         all(x in rb for x in ("marker = events[4604]", '[marker.x, marker.y] == [17, 16]',
                              'actor.pbFacingEvent(true).equal?(marker)')),"bridge interaction guard differs")

if __name__=="__main__":
    plan=json.loads(payload("cells.json",CELLS))
    art(plan)
    if sys.argv[1:]!=["--art-only"]:
        source_contract(plan,Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_R19_APPROVED_V1_TERRAIN_QA_OK "+json.dumps({
            "map":5129,"preview_sha256":PREVIEW,"steps_each_way":131,"main_bridge_required":True,
            "optional_bridge_traversable":False,"existing_pairs":2,"bridge_event_4604_unchanged":True,
            "warps_written":0,"events_mounted":False,"native":False,"published":False},sort_keys=True))
