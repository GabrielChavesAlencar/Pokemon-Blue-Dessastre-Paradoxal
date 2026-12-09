"""Render approved Aquacorde V1 and verify Aquacorde exterior without moving the active exits against pinned source; never mount."""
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
PREVIEW="18b0688b7e0fdcc528966b2839014073facda94f472751a8eaa08238e64d7ffa"
RGB="7905e48a3c6e7fa6176046385811df2364a736a2160b64436975ff8dcbe648ef"
CELLS="56843a0366ee605fa353bd6dcb410524637f7045b21a89d7049caad883a98fb6"
KIT="580e3edcb2d1c089cef0a0dcc533a191cdd214532f9e7a7e47fc30eb9e827938"

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(data):
    return sha256(data).hexdigest()

def payload(name, digest):
    parts=sorted(Path(__file__).parent.glob(f"aquacorde-{name}.part*"),key=lambda p:int(p.suffix[5:]))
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


W,H=99,159
DRY={"grass","path","plaza","terrace","bridge","step","threshold"}
GEOM="a4f4cadfce4e4a1cab29fa8642ae75c8d67a4353427cf38446f3fec778ad5b10"

def box(b):
    a,c,x,y=b
    return {(i,j) for i in range(a,x+1) for j in range(c,y+1)}

def art(plan):
    need(plan["extent"]==[W,H] and len(plan["cells"])==W*H and plan["kit_entries"]==2893,"wrong approved grid")
    kit=Image.open(BytesIO(payload("kit.png",KIT))).convert("RGBA")
    need(kit.size==(256,11584),"wrong kit")
    texture=Image.new("RGBA",(W*32,H*32))
    cache={}; tags={}
    for i,(x,y,tag,stack) in enumerate(plan["cells"]):
        need((x,y)==(i%W,i//W) and 1<=len(stack)<=3,"unexpected cell")
        tags[x,y]=tag
        for t in stack:
            need(4400<=t<7293,"unowned tile")
            if t not in cache:
                row,col=divmod(t-4400,8)
                cache[t]=kit.crop((col*32,row*32,col*32+32,row*32+32))
            texture.alpha_composite(cache[t],(x*32,y*32))
    need(sha(texture.convert("RGB").tobytes())==RGB,"approved pixels differ")
    dry={p for p,t in tags.items() if t in DRY}
    thresholds={(49,0),(49,158)}
    need({(x,y) for x,y in dry if x in (0,W-1) or y in (0,H-1)}==thresholds,"extra exit")
    legal=dry-thresholds
    s,n=(49,157),(49,1)
    f=distances(s,legal)
    need(f.get(n)==distances(n,legal).get(s)==168,"bridge path changed")
    need(n not in distances(s,legal-{p for p,t in tags.items() if t=="bridge"}),"dry river bypass")
    need(min(f.get(p,9999) for p in ((28,118),(28,122),(25,120),(31,120)))==56,"physical starter approach")
    features=plan["features"]
    need(len(features["houses"])==4 and all(not (box(b)&legal) for b in features["houses"].values()),"facade became an interior")
    trees=features["trees"]
    need(len(trees)==28 and sum(t=="tree" for t in tags.values())==980 and
         all(0<x<x+4<W-1 and 0<y<y+6<H-1 and all(tags[p]=="tree" for p in box((x,y,x+4,y+6)))
             for x,y in trees),"tree footprint differs")

def source_contract(plan, root, r01):
    import ast
    def revision(path):
        return subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True).strip()
    need(revision(root)==PIN and revision(r01)=="1b4b9eb07f9f5eb0c3f11af72fc3e3e55831448f","invalid source profile")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    need(Path(b.__file__).resolve().is_relative_to(root),"wrong source module")
    layout=b.opening_layouts()
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    ids={m["symbol"]:m for m in cat["maps"]}
    need(cat["source"]==plan["source"]==PIN and plan["map_geometry"]==[5004,[27,21],GEOM] and
         ids["AQUACORDE"]["geometry_sha256"]==GEOM and [ids[s]["id"] for s in ("R01","AQUACORDE","R02")]==[5003,5004,5005],"source geometry differs")
    ports=plan["ports"]; view=layout["AQUACORDE"]
    need(set(view["links"])==set(ports)=={"R01","R02"},"port inventory differs")
    def shape(row):
        return [row["trigger"],row["standing"]]
    for name,k in [("R01","source"),("R02","peer")]:
        need(shape(view["links"][name])==ports[name]["ours"][1:] and
             shape(layout[name]["links"]["AQUACORDE"])==ports[name][k][1:],"stock port differs")
    tree=ast.parse((r01/"qa/mapid_lab/kalos_r01_approved.py").read_text(encoding="utf-8"))
    assignments=[i.value for i in tree.body if isinstance(i,ast.Assign) and
                  any(isinstance(t,ast.Name) and t.id=="PORTS" for t in i.targets)]
    need(len(assignments)==1 and list(ast.literal_eval(assignments[0])[5004][1])==[5,1],"approved R01 landing differs")
    module=(root/"scripts/regions/kalos_opening_bundle.py").read_text(encoding="utf-8")
    need('if story and source == "AQUACORDE" and target_area == "R02":\n                    route2_gate(page)' in module,"letter gate wiring differs")
    need(set(plan["actors"])=={"101","102","103","104"} and
         plan["actors"]["101"][3]=="aquacorde_plaza","physical starter contract differs")

if __name__=="__main__":
    plan=json.loads(payload("cells.json",CELLS));art(plan)
    if sys.argv[1:]!=["--art-only"]:
        source_contract(plan,*[Path(p).resolve(strict=True) for p in sys.argv[1:]])
        print("KALOS_AQUACORDE_APPROVED_V1_TERRAIN_QA_OK "+json.dumps({
            "map":5004,"preview_sha256":PREVIEW,"dry_two_way_steps":168,
            "bridge_required":True,"starter_approach_steps":56,"whole_trees":28,"source_pairs":2,
            "route2_gate_unchanged":True,"warps_written":0,"native":False,"published":False},sort_keys=True))
