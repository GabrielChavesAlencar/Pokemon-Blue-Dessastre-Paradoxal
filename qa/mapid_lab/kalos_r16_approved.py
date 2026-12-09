"""Render approved R16 V1 and verify closed geometry against pinned source; never mount."""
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
PREVIEW="ddab115e2c38091208e1759014cc57841be30adee40b8311eb4786236ac27ca0"
RGB="112c85240f618bb0348fbfdacedd204adeb52fd3fd0485dc099114af19a2658e"
CELLS="9cb89e20eb84e3bbef84a0cf18c81f982bb0ea766bf2167e9814cb64c84779dc"
KIT="8f93156f0422272be02bd6d50f62f0cc8ba479830a9916193df3e5b10aa00526"
GEOM="14a6e61fcadbfcfbb5ea3126b2597572b021c1bd264ddc10cfcd68d43765c77f"
DRY={"grass","path","leaf","tall","court","bankwalk","step","threshold","annex","stand","push_target","boulder"}
W,H=83,54

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(data):
    return sha256(data).hexdigest()

def payload(name, digest):
    parts=sorted(Path(__file__).parent.glob(f"r16-{name}.part[0-9]"))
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

def art(plan):
    need(plan["draft"]==[W,H] and len(plan["cells"])==W*H and plan["kit_entries"]==450,"wrong grid")
    kit=Image.open(BytesIO(payload("kit.png",KIT))).convert("RGBA")
    need(kit.size==(256,32*57),"wrong kit")
    texture=Image.new("RGBA",(W*32,H*32))
    cache={}; dry=set()
    for i,(x,y,tag,stack) in enumerate(plan["cells"]):
        need((x,y)==(i%W,i//W) and 1<=len(stack)<=3,"unexpected cell")
        if tag in DRY:
            dry.add((x,y))
        for t in stack:
            need(4400<=t<4850,"unowned tile")
            if t not in cache:
                row,col=divmod(t-4400,8)
                cache[t]=kit.crop((col*32,row*32,col*32+32,row*32+32))
            texture.alpha_composite(cache[t],(x*32,y*32))
    need(sha(texture.convert("RGB").tobytes())==RGB,"approved pixels differ")
    entry=(78,1); edge=(78,0); west=(0,38); water=(54,0)
    door=(72,6); apron=(72,8)
    need(len(plan["trees"])==43 and len(plan["grass_masks"])==8,"changed tree or grass grouping")
    need({(x,y) for x,y in dry if x in (0,W-1) or y in (0,H-1)}=={edge},"unapproved boundary")
    actors={tuple(row[2]) for row in plan["old_and_draft_actors"].values()}
    orig,target,stand=map(tuple,plan["strength_event_identity"]["draft_unbound_points"])
    need((orig,target,stand)==((77,8),(77,7),(77,9)),"boulder counterfactual changed")
    closed=dry-actors-{edge,orig}
    pre=distances(entry,closed); model=distances(entry,(closed|{orig})-{target})
    need([pre.get(p) for p in ((19,34),(2,38),stand)]==[98,115,11],"dry approaches differ")
    need(not {west,water,door,orig,target,apron}&pre.keys() and model.get(apron)==17 and door not in model,
         "unapproved hotel, water or west bypass")

def source_contract(plan, source):
    need(subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN,"invalid source")
    sys.path[:0]=[str(source/"qa/kalos_fossil_windows"),str(source/"scripts/regions"),str(source)]
    import kalos_opening_bundle as b
    import kalos_lost_hotel as h
    need(all(Path(m.__file__).resolve().is_relative_to(source) for m in (b,h)),"wrong source modules")
    early=b.opening_layouts(autumn_routes_mode=True)
    hotel=b.opening_layouts(lost_hotel_mode=True)
    need(plan["source"]==PIN and plan["map_geometry"]==[5125,[29,23],GEOM],"route provenance changed")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    ids={m["symbol"]:m for m in cat["maps"]}
    need(cat["source"]==PIN and ids["R16"]["id"]==5125 and ids["R16"]["geometry_sha256"]==GEOM and
         ids["R15"]["id"]==5124 and ids["LOST_HOTEL_NORTE"]["id"]==5094 and ids["LOST_HOTEL_SUL"]["id"]==5095,
         "registry mismatch")
    for dest,table,mid in (("R15",hotel,5124),("LOST_HOTEL_SUL",hotel,5095)):
        before,_,back,_=plan["ports"][dest]
        first=table["R16"]["links"][dest]
        return_port=table[dest]["links"]["R16"]
        need([first["trigger"],first["standing"],first["event"]]==before and
             [mid,return_port["trigger"],return_port["standing"]]==back[:3],"old port changed: "+dest)
    need(set(early["R16"]["links"])=={"R15"} and set(hotel["R16"]["links"])=={"R15","LOST_HOTEL_SUL"},
         "unexpected western or north hotel link")
    need(h.ACTIONS["R16"][0]==(3601,(25,10),"HOTEL_R16_BOULDER",None) and
         h.ACTIONS["LOST_HOTEL_SUL"][0][2]=="HOTEL_PUNK_TEO" and
         "pbPushThisBoulder; BlueKalosLostHotel.confirm_push(get_self)" in h.BOULDER_SCRIPT,
         "changed Strength ownership")
    page=b.event_page(warp=(5095,11,15,8),touch=True)
    h.gate(page,"south")
    need(page.attrs["@list"][0].attrs["@parameters"]==[12,b"BlueKalosLostHotel.south_open?"],"south gate differs")

if __name__=="__main__":
    plan=json.loads(payload("cells.json",CELLS))
    art(plan)
    if sys.argv[1:]!=["--art-only"]:
        source_contract(plan,Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_R16_APPROVED_V1_TERRAIN_QA_OK "+json.dumps({
            "map":5125,"preview_sha256":PREVIEW,"dry_fishing":98,"dry_west":115,
            "dry_strength":11,"hypothetical_apron":17,"actual_south_door_closed":True,
            "r15_return_preserved":True,"west_closed":True,"warps_written":0,
            "events_mounted":False,"native":False,"published":False},sort_keys=True))
