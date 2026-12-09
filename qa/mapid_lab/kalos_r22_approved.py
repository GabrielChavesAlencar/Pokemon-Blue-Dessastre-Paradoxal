"""Render approved R22 V1 and verify closed cascade, dry paths and guarded approaches against pinned source; never mount."""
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
PREVIEW="a25b0a5484da8ee75acaae065105701769690d723ebb8e9996e60c261e7df9ee"
RGB="647885d39fc4a9ed2e4ab5f2ce0a3397b2907e8dbaa294f0f0148b2070baf54f"
CELLS="27e7d92389f4a9a5d41b55e7633cdafcbb063f630f7bb83e11826c3ef228159d"
KIT="fc208a684f5c7cf2b06fedda207207dd7465e3b001fed3f2000f81a2d04d42e0"

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(data):
    return sha256(data).hexdigest()

def payload(name, digest):
    parts=sorted(Path(__file__).parent.glob(f"r22-{name}.part[0-9]"))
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


W,H=82,72
DRY={"grass","path","step","tall","flower","threshold"}
GEOM="db6c3c60df5d4e9084deca3023ac5c28b85378bde034729a09983219870cd558"

def box(b):
    a,c,x,y=b
    return {(i,j) for i in range(a,x+1) for j in range(c,y+1)}

def art(plan):
    need(plan["extent"]==[W,H] and len(plan["cells"])==W*H and plan["kit_entries"]==314,"wrong approved grid")
    kit=Image.open(BytesIO(payload("kit.png",KIT))).convert("RGBA")
    need(kit.size==(256,1280),"wrong kit")
    texture=Image.new("RGBA",(W*32,H*32))
    cache={}; dry=set(); tags={}
    for i,(x,y,tag,stack) in enumerate(plan["cells"]):
        need((x,y)==(i%W,i//W) and 1<=len(stack)<=3,"unexpected cell")
        tags[x,y]=tag
        if tag in DRY:
            dry.add((x,y))
        for t in stack:
            need(4400<=t<4714,"unowned tile")
            if t not in cache:
                row,col=divmod(t-4400,8)
                cache[t]=kit.crop((col*32,row*32,col*32+32,row*32+32))
            texture.alpha_composite(cache[t],(x*32,y*32))
    need(sha(texture.convert("RGB").tobytes())==RGB,"approved pixels differ")
    geo=plan["geometry"]; start=(70,26); apron=(6,26)
    gate=plan["ports"]["PORTICO_R21_R22"]
    need(gate["draft_standing"]==[70,26] and gate["draft_trigger"]==[71,26],"visual portal moved")
    need(len(geo["trees"])==55 and sum(t=="tree" for t in tags.values())==660,"tree stamps differ")
    bounds={(x,y) for x,y in dry if any(tags.get(q,"cutout")=="cutout"
            for q in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)))}
    need(bounds=={(71,26)},"extra map boundary")
    dry-={(71,26)}|{tuple(a[2]) for a in plan["actors"].values()}
    core=distances(start,dry)
    need(core.get(apron)==distances(apron,dry).get(start)==70 and core.get((48,31))==27 and (50,31) in core,
         "dry trail differs")
    need(not core.keys() & (box(geo["fall_body"])|box(geo["fall_crest"])|
         box(geo["east_drop"])|box(geo["sealed_cave"])|box([0,25,1,27])|{(57,44),(64,45)}),
         "unapproved water, chamber, island or Santalune crossing")

def source_contract(plan, root):
    import ast
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"invalid source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_final_routes as a
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,a)),"wrong source modules")
    layout=b.opening_layouts(final_routes_mode=True)
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    ids={m["symbol"]:m for m in cat["maps"]}
    gate="PORTICO_R21_R22"
    need(cat["source"]==plan["source"]==PIN and plan["map_geometry"]==[5132,[33,25],GEOM] and
         ids["R22"]["geometry_sha256"]==GEOM and ids["R22"]["id"]==5132 and
         ids[gate]["id"]==5108 and ids["SANTALUNE"]["id"]==5008,"registry mismatch")
    need(set(layout["R22"]["links"])=={gate} and tuple(layout["R22"]["landmarks"]["borda_santalune_sem_saida"])==(30,18),
         "unexpected R22 boundary")
    def port(x,y):
        links=layout[x]["links"]
        rows=[(row.get("event",i),k,row) for i,(k,row) in enumerate(sorted(links.items()),1)]
        num,_,row=next(r for r in rows if r[1]==y)
        return [ids[x]["id"],row["trigger"],row["standing"],num]
    p=plan["ports"][gate]
    need(port("R22",gate)==p["ours"] and port(gate,"R22")==p["other"],"native portal rotated")
    need({str(i):[name,list(pt)] for i,pt,name,_ in a.ACTIONS["R22"]}==
         {i:row[:2] for i,row in plan["actors"].items()},"notice moved")
    page=b.event_page(warp=(5132,1,14,6),touch=True)
    a.gate(page)
    f=plan["source_waterfall"]; rb=(Path(a.__file__).parent/"KalosFinalRoutes.rb").read_text()
    need(f["beacon_event"]==4901 and f["return_event"]==4903 and f["condition_north_facing"] is True and
         [tuple(f[k]) for k in ("crest","ascent","return","lower_landing")]==
         [a.CREST,a.ASCENT,a.UPPER_EXIT,a.LOWER_LANDING] and (gate,"R22") in a.INBOUND_GATES and
         page.attrs["@list"][0].attrs["@parameters"]==[12,b"BlueKalosFinalRoutes.open?"] and
         all(x in rb for x in ("flags && ready? && BlueKalosSnowbelleGym.iceberg_open?",
                               "beacon = events[4901]","[22, 13, 8]","licensed_item(local) && learned_waterfall(selected)")),
         "Iceberg or waterfall contract differs")
    syntax=ast.parse(Path(a.__file__).read_text(encoding="utf-8"))
    fn=next(n for n in syntax.body if isinstance(n,ast.FunctionDef) and n.name=="layouts")
    loops=[n for n in fn.body if isinstance(n,ast.For) and any(isinstance(x,ast.Attribute) and x.attr=="path" and
           isinstance(x.value,ast.Name) and x.value.id=="r22" for x in ast.walk(n))]
    need(len(loops)==1,"original route construction changed")
    paths=ast.literal_eval(loops[0].iter)
    dry=set.union(*(box(b) for b in paths))-{pt for _,pt,_,_ in a.ACTIONS["R22"]}
    dist=distances((1,14),dry)
    need(dist.get(a.LOWER_LANDING)==18 and a.UPPER_EXIT not in dist,"old safe path or cliff changed")

if __name__=="__main__":
    plan=json.loads(payload("cells.json",CELLS)); art(plan)
    if sys.argv[1:]!=["--art-only"]:
        source_contract(plan,Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_R22_APPROVED_V1_TERRAIN_QA_OK "+json.dumps({
            "map":5132,"preview_sha256":PREVIEW,"dry_to_sealed_santalune":70,
            "dry_to_water_view":27,"original_safe_landing_steps":18,"santalune_closed":True,
            "waterfall_hooks_unchanged":True,"original_orientation_unchanged":True,
            "warps_written":0,"native":False,"published":False},sort_keys=True))
