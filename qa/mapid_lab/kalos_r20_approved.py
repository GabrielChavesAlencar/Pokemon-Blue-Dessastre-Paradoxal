"""Render approved R20 V1 and verify schematic forest without mounting passages against pinned source; never mount."""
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
PREVIEW="ea7d6fa905e0913cefadc138472af8174f472ca51390239a0a9b09e85b54a292"
RGB="be69fc83bce9a4b45e15d0812882fbcda99bf9aab095b7786b4b398f02f5ae0c"
CELLS="38430a15d9aacaa96c95857fa2cb3f2268ec234209d33744af3bdff897631b05"
KIT="e429c36e82fb374b974fc14fe9b5025d1e80ba09c0e005360792147a5a4757ac"

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(data):
    return sha256(data).hexdigest()

def payload(name, digest):
    parts=sorted(Path(__file__).parent.glob(f"r20-{name}.part[0-9]"))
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


import ast

W,H=169,135
DRY={"grass","path","tall","flower","step","damp","threshold"}
GEOM="0eaee82a8739b52c680521e09c754810f9d465e5bc88648717d481f48f3bf824"

def art(plan):
    need(plan["extent"]==[W,H] and len(plan["cells"])==5323 and plan["kit_entries"]==186,"wrong approved panel")
    kit=Image.open(BytesIO(payload("kit.png",KIT))).convert("RGBA")
    need(kit.size==(256,768),"wrong kit")
    texture=Image.new("RGBA",(W*32,H*32),(24,34,30,255))
    cache={}; dry={}; owners={}; tags={}; previous=-1
    for x,y,area,tag,stack in plan["cells"]:
        index=y*W+x
        need(0<=x<W and 0<=y<H and index>previous and 1<=area<=11 and 1<=len(stack)<=3,"unexpected cell")
        previous=index
        owners[x,y]=area; tags[x,y]=tag
        if tag in DRY:
            dry[x,y]=area
        for t in stack:
            need(4400<=t<4586,"unowned tile")
            if t not in cache:
                row,col=divmod(t-4400,8)
                cache[t]=kit.crop((col*32,row*32,col*32+32,row*32+32))
            texture.alpha_composite(cache[t],(x*32,y*32))
    need(sha(texture.convert("RGB").tobytes())==RGB,"approved pixels differ")
    for (x,y),area in dry.items():
        need(all(dry.get(next_,area)==area for next_ in ((x-1,y),(x+1,y),(x,y-1),(x,y+1))),
             "visual-only connection became a walkable crossing")
    m=plan["montage"];trees=m["trees"]
    need(set(m["sectors"])==set(map(str,range(1,12))) and len(m["visual_only_edges"])==9 and
         set(m["visual_only_special"])==set("ABCDEFG") and len(trees)==69 and
         sum(t=="tree" for t in tags.values())==69*12,"panel sections changed")
    need(all(all(owners.get((i,j))==n for i in range(x,x+3) for j in range(y,y+4)) for n,x,y in trees),
         "tree spans visual sections")
    for _,_,area,xy in plan["ports"].values():
        need(tags.get(tuple(xy))=="threshold" and owners.get(tuple(xy))==area,"wrong visual threshold")

def source_contract(plan, root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"invalid source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_pokemon_village as v
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,v)),"wrong source modules")
    atlas=b.opening_layouts(pokemon_village_mode=True)
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    ids={m["symbol"]:m for m in cat["maps"]}
    need(cat["source"]==plan["source"]==PIN and plan["map_geometry"]==[5130,[35,29],GEOM] and
         ids["R20"]["geometry_sha256"]==GEOM and all(ids[k]["id"]==v for k,v in
         (("R20",5130),("SNOWBELLE",5142),("VILA_POKEMON",5160))),"registry mismatch")
    need(set(atlas["R20"]["links"])=={"SNOWBELLE","VILA_POKEMON"},"unexpected boundary")
    for dest in ("SNOWBELLE","VILA_POKEMON"):
        def port(x,y):
            row=atlas[x]["links"][y]
            return [ids[x]["id"],row["trigger"],row["standing"],row["event"]]
        p,q,*_=plan["ports"][dest]
        need([port("R20",dest),port(dest,"R20")]==[p,q],"source link differs")
    need({str(i):[name,list(pt)] for i,pt,name,_ in v.ACTIONS["R20"]}==
         {i:row[:2] for i,row in plan["actors"].items()},"source actors differ")
    module=ast.parse(Path(v.__file__).read_text(encoding="utf-8"))
    fn=next(n for n in module.body if isinstance(n,ast.FunctionDef) and n.name=="layouts")
    loops=[n for n in fn.body if isinstance(n,ast.For) and any(isinstance(node,ast.Attribute) and
           node.attr=="path" and isinstance(node.value,ast.Name) and node.value.id=="forest"
           for node in ast.walk(n))]
    need(len(loops)==1,"unknown original forest construction")
    paths=ast.literal_eval(loops[0].iter)
    need([list(x) for x in paths]==plan["source_canonical"]["paths"] and
         [list(x) for x in v.GRASS_RECTS["R20"]]==plan["source_canonical"]["grass"],"source corridor changed")
    terrain={(x,y) for a,c,e,f in paths for x in range(a,e+1) for y in range(c,f+1)}
    terrain-={pt for _,pt,_,_ in v.ACTIONS["R20"]}
    start,finish=(23,1),(1,21)
    need(distances(start,terrain).get(finish)==distances(finish,terrain).get(start)==42,
         "original corridor no longer 42 dry steps")

if __name__=="__main__":
    plan=json.loads(payload("cells.json",CELLS)); art(plan)
    if sys.argv[1:]!=["--art-only"]:
        source_contract(plan,Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_R20_APPROVED_V1_TERRAIN_QA_OK "+json.dumps({
            "map":5130,"preview_sha256":PREVIEW,"visual_clearings":11,
            "original_corridor_steps_each_way":42,"letters_visual_only":True,
            "village_changed":False,"native":False,"warps_written":0,"published":False},sort_keys=True))
