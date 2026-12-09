"""Render approved R17 V1 panorama and verify closed snow geometry against pinned source; never mount."""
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
PREVIEW="5343100662ce4a3a40eb4ba24beaf3a2fa8f3f4e3b9e68ea6e1a498cce751bd6"
RGB="d791d8a35b0519064a2abaf493353cb2c164d130dcc972a4a244aa675ef02c5f"
CELLS="7d53b76d8a705c7ef23be2d85297e86629f19aa4f0935005b53b8ab1b88ea4f7"
KIT="75b8eae3b066400d7a6de1454abbfac433f0adce894418aeccb4884d9033a9f3"

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(data):
    return sha256(data).hexdigest()

def payload(name, digest):
    parts=sorted(Path(__file__).parent.glob(f"r17-{name}.part[0-9]"))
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


W,H=92,72
DRY={"dry","dry_platform","threshold"}
SNOW={"deep_snow","ice_ridge","drift","snow_channel","snowbank","snow_rock"}
PORTAO="R17_PORTAO"
TRILHA="R17_TRILHA_BAIXA"
EXPECT={
    PORTAO:[5126,[25,19],"9242b72e18f809b95c51f6913922118e2e7a9e56337d0a7533c4958d212ab8ad"],
    TRILHA:[5127,[35,23],"10a82a2f8e866b2d5f700756dd5c781cc37529e72d404e14c110d952d4b92733"],
}

def art(plan):
    need(plan["draft"]==[W,H] and len(plan["cells"])==W*H and plan["kit_entries"]==469 and
         plan["composite_only"] is True,"right draft is a panorama only")
    kit=Image.open(BytesIO(payload("kit.png",KIT))).convert("RGBA")
    need(kit.size==(256,32*59),"wrong derived kit")
    texture=Image.new("RGBA",(W*32,H*32))
    cache={}; dry=set(); tags={}
    for i,(x,y,tag,stack) in enumerate(plan["cells"]):
        need((x,y)==(i%W,i//W) and 1<=len(stack)<=2,"unexpected cell")
        tags[x,y]=tag
        if tag in DRY:
            dry.add((x,y))
        for t in stack:
            need(4400<=t<4869,"unowned tile")
            if t not in cache:
                row,col=divmod(t-4400,8)
                cache[t]=kit.crop((col*32,row*32,col*32+32,row*32+32))
            texture.alpha_composite(cache[t],(x*32,y*32))
    need(sha(texture.convert("RGB").tobytes())==RGB,"approved pixels differ")
    need(len(plan["trees"])==5 and sum(t=="tree" for t in tags.values())==60,"trees changed")
    need(sum(t in SNOW for t in tags.values())==3983,"snow area changed")
    west=(0,24); east=(91,55); near_east=(90,55); plateau=(29,26); deep=(30,26)
    need(plan["proposed_exits"]=={"west":[[0,24],[1,24]],"east_decorative":[91,55]} and
         plan["proposed_plateau_and_closed_deep"]==[[29,26],[30,26]],"panorama ports differ")
    need({(x,y) for x,y in dry if x in (0,W-1) or y in (0,H-1)}=={west},"unapproved boundary")
    steps=distances((1,24),dry-{west})
    need(steps.get(plateau)==32 and not {deep,east,near_east}&steps.keys(),"unapproved crossing")

def source_contract(plan, root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"invalid source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_route17_trail as r
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,r)),"wrong source modules")
    before=b.opening_layouts(frost_cavern_mode=True)
    current=b.opening_layouts(route17_trail_mode=True)
    late=b.opening_layouts(anistar_mode=True)
    need(plan["source"]==PIN and plan["maps"]==EXPECT and plan["old_plateau_and_boundary"]==[[29,17],[30,17]],
         "map ownership changed")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    ids={m["symbol"]:m for m in cat["maps"]}
    need(cat["source"]==PIN and all(ids[key]["id"]==row[0] and ids[key]["geometry_sha256"]==row[2]
         for key,row in EXPECT.items()) and ids["DENDEMILLE"]["id"]==5046 and ids["ANISTAR"]["id"]==5012,
         "registry mismatch")
    def port(a,b):
        row=current[a]["links"][b]
        return [ids[a]["id"],row["trigger"],row["standing"]]+([row["event"]] if "event" in row else [])
    for key,a,z in (("DENDEMILLE","DENDEMILLE",PORTAO),("GATE_TRAIL",PORTAO,TRILHA)):
        p,q,_=plan["ports"][key]
        first,back=port(a,z),port(z,a)
        need(first[:len(p)]==p and back[:len(q)]==q,"adjacent source port changed: "+key)
    trail=current[TRILHA]
    need(PORTAO not in before["DENDEMILLE"]["links"] and set(trail["links"])=={PORTAO} and
         tuple(trail["landmarks"]["plato_seco"])==(29,17) and
         tuple(trail["landmarks"]["frente_neve_profunda"])==(30,17),"old snowy boundary changed")
    a=late["ANISTAR"]
    need(not {PORTAO,TRILHA}&a["links"].keys() and tuple(a["landmarks"]["fronteira_r17_selada"])==(0,13) and
         tuple(a["landmarks"]["retorno_r17_planejado"])==(1,13),"Anistar has unexpected portal")
    for section,key in (("gate",PORTAO),("trail",TRILHA)):
        need(plan["actors"][section]=={str(i):[name,list(pt)] for i,pt,name,handler in r.ACTIONS[key]},
             "source actor ownership changed")
    page=b.event_page(warp=(5126,1,13,6),touch=True)
    need(r.GATE==("DENDEMILLE",PORTAO),"gate edge changed")
    r.gate(page)
    need(page.attrs["@list"][0].attrs["@parameters"]==[12,b"BlueKalosRoute17Trail.open?"],"Frost Cavern guard changed")

if __name__=="__main__":
    plan=json.loads(payload("cells.json",CELLS))
    art(plan)
    if sys.argv[1:]!=["--art-only"]:
        source_contract(plan,Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_R17_APPROVED_V1_TERRAIN_QA_OK "+json.dumps({
            "maps":[5126,5127],"preview_sha256":PREVIEW,"dry_to_plateau":32,"snow_cells":3983,
            "anistar_closed":True,"mamoswine_active":False,"stock_ice_used":False,"warps_written":0,
            "events_mounted":False,"native":False,"published":False},sort_keys=True))
