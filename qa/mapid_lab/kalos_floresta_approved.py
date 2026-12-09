"""Render approved Floresta de Santalune V1 and verify Santalune Forest without moving the active exits against pinned source; never mount."""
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
PREVIEW="d81cf3471f3f9950a1e121bce469f5a983a37431f67f6f3cbbc72d3bd38780e9"
RGB="74b18be6a175090b7843e1dd0b48d38477df55d0eabefd216a159016c71b6591"
CELLS="52b874e510aaafa60fa88b5657325c1aec7c2b638b698b993de85eb10ad0a874"
KIT="ef6fd15576b54de05e0a7e70cb96a2bbbb3b21992d0af8e2a054727913df689e"

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(data):
    return sha256(data).hexdigest()

def payload(name, digest):
    parts=sorted(Path(__file__).parent.glob(f"floresta-{name}.part*"),key=lambda p:int(p.suffix[5:]))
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


W,H=85,82
DRY={"trail","trail2","tall","grass","threshold"}
GEOM="12db16d29c193174bd6dc401b95bce38a35ba162ac08704019513f5554918bd4"

def art(plan):
    need(plan["extent"]==[W,H] and len(plan["cells"])==W*H and plan["kit_entries"]==252,"wrong approved grid")
    kit=Image.open(BytesIO(payload("kit.png",KIT))).convert("RGBA")
    need(kit.size==(256,1024),"wrong kit")
    texture=Image.new("RGBA",(W*32,H*32))
    cache={}; tags={}
    for i,(x,y,tag,stack) in enumerate(plan["cells"]):
        need((x,y)==(i%W,i//W) and 1<=len(stack)<=3,"unexpected cell")
        tags[x,y]=tag
        for t in stack:
            need(4400<=t<4652,"unowned tile")
            if t not in cache:
                row,col=divmod(t-4400,8)
                cache[t]=kit.crop((col*32,row*32,col*32+32,row*32+32))
            texture.alpha_composite(cache[t],(x*32,y*32))
    need(len(cache)==252 and sha(texture.convert("RGB").tobytes())==RGB,"approved pixels differ")
    dry={p for p,t in tags.items() if t in DRY}
    thresholds={(18,0),(46,81)}
    need({(x,y) for x,y in dry if x in (0,W-1) or y in (0,H-1)}==thresholds,"extra exit")
    contacts={tuple(row[2]) for row in plan["actors"].values()}
    legal=dry-thresholds-contacts
    s,n=(46,80),(18,1)
    f=distances(s,legal)
    need(f.get(n)==distances(n,legal).get(s)==209,"forest path changed")
    need(len(contacts)==3 and all({(x+1,y),(x-1,y),(x,y+1),(x,y-1)}&f.keys()
                                 for x,y in contacts),"source actor lost access")
    trees=plan["trees"]
    need(len(trees)==75 and sum(w==5 for _,_,w,_ in trees)==26 and
         sum(t=="tree" for t in tags.values())==sum(w*h for _,_,w,h in trees) and
         all(0<x<x+w<=W-1 and 0<y<y+h<=H-1 and
             all(tags[i,j]=="tree" for i in range(x,x+w) for j in range(y,y+h))
             for x,y,w,h in trees),"tree footprint differs")

def source_contract(plan, root, r03):
    import ast
    def revision(path):
        return subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True).strip()
    need(revision(root)==PIN and revision(r03)=="25b59d096b79f270e45ab4ff32b7801c22f68432","invalid source profile")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    need(Path(b.__file__).resolve().is_relative_to(root),"wrong source module")
    layout=b.opening_layouts()
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    ids={m["symbol"]:m for m in cat["maps"]}
    need(cat["source"]==plan["source"]==PIN and plan["map_geometry"]==[5006,[31,29],GEOM] and
         ids["FLORESTA"]["geometry_sha256"]==GEOM and [ids[s]["id"] for s in ("R02","FLORESTA","R03")]==[5005,5006,5007],"source geometry differs")
    ports=plan["ports"]; view=layout["FLORESTA"]
    need(set(view["links"])==set(ports)=={"R02","R03"},"port inventory differs")
    def shape(row):
        return [row["trigger"],row["standing"]]
    for name in ("R02","R03"):
        need(shape(view["links"][name])==ports[name]["ours"][1:] and
             shape(layout[name]["links"]["FLORESTA"])==ports[name]["peer_source"][1:],"stock port differs")
    tree=ast.parse((r03/"qa/mapid_lab/kalos_r03_approved.py").read_text(encoding="utf-8"))
    assignments={i.targets[0].id:ast.literal_eval(i.value) for i in tree.body if isinstance(i,ast.Assign)
                 and isinstance(i.targets[0],ast.Name) and i.targets[0].id in ("PORTS","OLD","FAR")}
    for label,key in (("PORTS","peer_approved"),("OLD","peer_source"),("FAR","ours")):
        need([list(x) for x in assignments[label][5006]]==ports["R03"][key][1:],"R03 landing differs")
    need({k:v[:2] for k,v in plan["actors"].items()}==
         {"201":["Joey",[7,20]],"202":["Anna",[14,16]],"203":["Lise",[24,10]]},"actor identities drifted")

if __name__=="__main__":
    plan=json.loads(payload("cells.json",CELLS));art(plan)
    if sys.argv[1:]!=["--art-only"]:
        source_contract(plan,*[Path(p).resolve(strict=True) for p in sys.argv[1:]])
        print("KALOS_FLORESTA_APPROVED_V1_TERRAIN_QA_OK "+json.dumps({
            "map":5006,"preview_sha256":PREVIEW,"dry_two_way_steps":209,
            "whole_trees":75,"expanded_canopies":26,"actor_contacts":3,"source_pairs":2,
            "r03_approved_pair_preserved":True,"warps_written":0,"native":False,"published":False},sort_keys=True))
