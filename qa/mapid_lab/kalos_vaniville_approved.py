"""Render approved Vaniville V1 and verify Vaniville exterior without moving the active exits against pinned source; never mount."""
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
PREVIEW="0c0a6e6761bf22c634b38f72722e93590ba05167bb6a554761dbe34c968f5a2a"
RGB="d33f5bf943121be4ec4e99717823c17cdfd8188abaecb73583c72718521ef27e"
CELLS="c4b16bbe28a21af0245b41826e71bbd8699f84dd2817a94240efd50c0890a043"
KIT="2b8c787bbd0decf18166d57a3bc0c83a24e3fedceb7dc98329b4e81f4d00f382"

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(data):
    return sha256(data).hexdigest()

def payload(name, digest):
    parts=sorted(Path(__file__).parent.glob(f"vaniville-{name}.part[0-9]"))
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


W,H=69,53
DRY={"grass","path","plaza","threshold","hero_door"}
GEOM="0cf89873a34bdb844965ea2b8b9a9f5c0ec01a0c422b4a5b89b97840445d52fb"

def box(b):
    a,c,x,y=b
    return {(i,j) for i in range(a,x+1) for j in range(c,y+1)}

def art(plan):
    need(plan["extent"]==[W,H] and len(plan["cells"])==W*H and plan["kit_entries"]==1020,"wrong approved grid")
    kit=Image.open(BytesIO(payload("kit.png",KIT))).convert("RGBA")
    need(kit.size==(256,4096),"wrong kit")
    texture=Image.new("RGBA",(W*32,H*32))
    cache={}; dry=set(); tags={}
    for i,(x,y,tag,stack) in enumerate(plan["cells"]):
        need((x,y)==(i%W,i//W) and 1<=len(stack)<=3,"unexpected cell")
        tags[x,y]=tag
        if tag in DRY:
            dry.add((x,y))
        for t in stack:
            need(4400<=t<5420,"unowned tile")
            if t not in cache:
                row,col=divmod(t-4400,8)
                cache[t]=kit.crop((col*32,row*32,col*32+32,row*32+32))
            texture.alpha_composite(cache[t],(x*32,y*32))
    need(sha(texture.convert("RGB").tobytes())==RGB,"approved pixels differ")
    door=(43,15); home=(43,16); mouth=(30,1); north=(30,2)
    expected={tuple(v) for v in plan["scenic_closed_doors"]}
    need(expected=={(15,17),(58,15)} and tags.get(door)=="hero_door" and not (expected & dry),
         "another interior was implied")
    bounds={(x,y) for x,y in dry if any(tags.get(q,"cutout")=="cutout"
            for q in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)))}
    need(bounds=={mouth} and {p for p,t in tags.items() if t=="hero_door"}=={door},
         "extra exit or door")
    obj=plan["objects"]
    need(len(obj["trees"])==4 and sum(t=="tree" for t in tags.values())==48,"tree stamps differ")
    for name,footprint in obj["houses"].items():
        need(dry&box(footprint)<=({door} if name=="hero" else set()),"a facade became traversable")
    need(not dry&(box(obj["mat"])|{tuple(obj["ball"])}),"porch props became traversable")
    dry-={door,mouth}
    found=distances(home,dry)
    need(found.get(north)==distances(north,dry).get(home)==59 and found.get((31,48))==44 and
         found.get((58,16))==23 and (15,18) in found,"house and plaza distances differ")

def source_contract(plan, root, r01):
    import ast
    def revision(path):
        return subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True).strip()
    approved="1b4b9eb07f9f5eb0c3f11af72fc3e3e55831448f"
    need(revision(root)==PIN and revision(r01)==approved,"invalid source profile")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    need(Path(b.__file__).resolve().is_relative_to(root),"wrong source module")
    layout=b.opening_layouts()
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    ids={m["symbol"]:m for m in cat["maps"]}
    need(cat["source"]==plan["source"]==PIN and plan["map_geometry"]==[5002,[19,14],GEOM] and
         ids["VANIVILLE"]["geometry_sha256"]==GEOM and ids["VANIVILLE"]["id"]==5002 and
         ids["TERREO"]["id"]==5001 and ids["R01"]["id"]==5003,"Vaniville ownership changed")
    view=layout["VANIVILLE"]
    ports=plan["ports"]
    def shape(row):
        return [row["trigger"],row["standing"]]
    need(set(view["links"])==set(ports)=={"TERREO","R01"} and
         all(shape(view["links"][name])==ports[name]["source_ours"] for name in ports),
         "south MapID exit or house contract changed")
    need(shape(layout["R01"]["links"]["VANIVILLE"])==ports["R01"]["r01_pre_overlay_other"] and
         shape(layout["TERREO"]["links"]["VANIVILLE"])==ports["TERREO"]["source_other"] and
         set(layout["TERREO"]["links"])=={"QUARTO","VANIVILLE"},"neighbor geometry differs")
    tree=ast.parse((r01/"qa/mapid_lab/kalos_r01_approved.py").read_text(encoding="utf-8"))
    assignments=[i.value for i in tree.body if isinstance(i,ast.Assign) and
                 any(isinstance(t,ast.Name) and t.id=="PORTS" for t in i.targets)]
    need(len(assignments)==1 and list(ast.literal_eval(assignments[0])[5002][1])==
         ports["R01"]["r01_approved_other_standing"]==[5,25],"approved Route 1 landing differs")

if __name__=="__main__":
    plan=json.loads(payload("cells.json",CELLS));art(plan)
    if sys.argv[1:]!=["--art-only"]:
        source_contract(plan,*[Path(p).resolve(strict=True) for p in sys.argv[1:]])
        print("KALOS_VANIVILLE_APPROVED_V1_TERRAIN_QA_OK "+json.dumps({
            "map":5002,"preview_sha256":PREVIEW,"dry_house_arch_steps":59,"dry_plaza_steps":44,
            "source_pairs":2,"other_house_doors_closed":2,"r01_inbound_preserved":True,
            "source_orientation_unchanged":True,"warps_written":0,"native":False,"published":False},
            sort_keys=True))
