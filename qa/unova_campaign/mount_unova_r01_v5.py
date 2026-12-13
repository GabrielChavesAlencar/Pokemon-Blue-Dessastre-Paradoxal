"""Assemble the exact approved Route 1 V5 only in a new QA overlay.

Requires both the approved raw PNG (not the side-by-side board) and an
existing BW1 QA mount. It never overwrites the selected game or any save.
"""
from collections import deque
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import argparse
import json
from pathlib import Path
import re
from struct import pack
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/"scripts/regions")]
from server.ruby_marshal import RubyData, loads
from stage import serialize

G=ROOT/"qa/mapid_lab/unova-r01-v5-geometry.json"
G_SHA="473619a6d6fdb588f3125912bba1c1afa850a1aa97d9553360bd9210329a01cf"
MID,NUVEMA,ACCUMULA=4004,4002,4005
TILESET="UnovaRoute01ApprovedV5"
ROUTE_PX=32
DRY=set(".:gNA")
GAME_CLASSES={"RPG::Event","RPG::Event::Page","RPG::Event::Page::Condition",
              "RPG::Event::Page::Graphic","RPG::EventCommand","RPG::MoveRoute","RPG::MoveCommand"}
W,H=64,96

def need(value,message):
    if not value:
        raise ValueError(message)

def geo():
    raw=G.read_bytes().replace(b"\r\n",b"\n")
    need(sha256(raw).hexdigest()==G_SHA,"Not the approved V5 geometry")
    a=json.loads(raw)
    need(a["id"]==MID and a["draft_size"]==[W,H] and
         a["native_size"]==[30,24] and all(a["native_policies"].values()),"Unexpected V5 identity")
    return a

def table(shape,cells):
    w,h,z=shape
    need(len(cells)==w*h*z,"Table cell count mismatch")
    return RubyData("Table",pack("<5I",1 if h==z==1 else 3,w,h,z,len(cells))+pack(f"<{len(cells)}H",*cells))

def png_layers(raw,g):
    from PIL import Image
    need(sha256(raw).hexdigest()==g["map_png_sha256"],
         "Provide the original approved Route 1 V5 map PNG, not a comparison or thumbnail")
    img=Image.open(BytesIO(raw)).convert("RGBA")
    need(img.size==(W*ROUTE_PX,H*ROUTE_PX),"V5 image was resized or cropped")
    originals=[]; indexes={}; flags=[15]*384; pri=[0]*384; tags=[0]*384; base=[]
    for y,row in enumerate(g["model"]["terrain_grid"]):
        for x,cell in enumerate(row):
            tile=img.crop((x*32,y*32,x*32+32,y*32+32))
            status=(0 if cell in DRY else 15, 2 if cell=="g" else 0)
            key=(tile.tobytes(),status)
            if key not in indexes:
                indexes[key]=384+len(originals)
                originals.append(tile);flags.append(status[0]);tags.append(status[1]);pri.append(0)
            base.append(indexes[key])
    rows=(len(originals)+7)//8
    need(0<rows<=128,"Exact atlas exceeds 4096px: no resampling, split only after separate validation")
    png=Image.new("RGBA",(256,rows*32))
    for pos,tile in enumerate(originals):
        png.paste(tile,(pos%8*32,pos//8*32))
    out=BytesIO(); png.save(out,format="PNG")
    return base,flags,pri,tags,out.getvalue()

def commands(event):
    for page in event.attrs["@pages"]:
        yield from page.attrs["@list"]

def transfers(m):
    records=[]
    for i,event in m.attrs["@events"].items():
        for c in commands(event):
            if c.attrs.get("@code")!=201:
                continue
            p=c.attrs["@parameters"]
            records.append((i,p))
    return records

def warp(m,i,target,old):
    e=m.attrs["@events"][i]
    candidates=[c.attrs["@parameters"] for c in commands(e)
                if c.attrs["@code"]==201 and c.attrs["@parameters"][:2]==[0,target]]
    need(len(candidates)==1 and candidates[0][2:4]==list(old),"Unknown event or old landing")
    return candidates[0]

def pos(ev):
    return [ev.attrs["@x"],ev.attrs["@y"]]

def reach(f,p):
    out={p};q=deque(out)
    while q:
        x,y=q.popleft()
        for n in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if n in f and n not in out:
                out.add(n);q.append(n)
    return out

def wire(g,route,peers):
    """Update only Route 1 coordinates and the two incoming landing parameters."""
    r=deepcopy(route); around={i:deepcopy(m) for i,m in peers.items()}
    need([r.attrs["@width"],r.attrs["@height"]]==g["native_size"],"Route 1 is not the tested original map")
    need(set(r.attrs["@events"])=={1,2,3} and set(around)=={NUVEMA,ACCUMULA},"Route 1 event set differs")
    route_warps=transfers(r)
    need(len(route_warps)==2 and all(p[0]==0 for _,p in route_warps),"Unexpected Route 1 warp")
    patch={}
    for name,p in g["ports"].items():
        peer,event_id,peer_id=p["map"],p["event"],p["peer_event"]
        event=r.attrs["@events"][event_id]; incoming=around[peer].attrs["@events"][peer_id]
        need(pos(event)==p["native"][0] and pos(incoming)==p["peer_native"][0],"One of the tested door cells changed")
        new_threshold,new_arrival=p["draft"]
        need(abs(new_threshold[0]-new_arrival[0])+abs(new_threshold[1]-new_arrival[1])==1,
             "Arrival is not adjacent to its own threshold")
        warp(r,event_id,peer,p["peer_native"][1])  # outgoing destination stays identical
        dest=warp(around[peer],peer_id,MID,p["native"][1])
        expected=deepcopy(around[peer])
        warp(expected,peer_id,MID,p["native"][1])[2:4]=new_arrival
        dest[2:4]=new_arrival
        need(expected==around[peer],"Unexpected peer delta")
        event.attrs["@x"],event.attrs["@y"]=new_threshold
        patch[name]={"event":event_id,"at":new_threshold,"incoming_map":peer,
                     "incoming_event":peer_id,"arrival":new_arrival}
    gauge=g["gauge"]
    actor=r.attrs["@events"][gauge["event"]]
    need(pos(actor)==gauge["native"] and any(c.attrs["@code"]==355 and
        gauge["callback"].encode() in b" ".join(a for a in c.attrs["@parameters"] if isinstance(a,bytes))
        for c in commands(actor)),"Canal gauge callback changed")
    actor.attrs["@x"],actor.attrs["@y"]=gauge["draft"]
    floor={(x,y) for y,row in enumerate(g["model"]["terrain_grid"]) for x,v in enumerate(row) if v in ".:g"}
    start=tuple(patch["nuvema"]["arrival"]);end=tuple(patch["accumula"]["arrival"])
    need(start in floor and end in floor,"An arrival is on collision")
    reached=reach(floor,start)
    need(len(reached)==606 and end in reached and all(x>=30 for x,y in reached),
         "V5 corridor is disconnected or opens Route 17 to the west")
    need(transfers(r)==route_warps,"Outgoing warps changed")
    return r,around,patch

def compile_overlay(game,out,art):
    root=game.resolve(strict=True);dest=out.resolve()
    need(not out.is_symlink() and not dest.exists() and not dest.is_relative_to(root) and
         not root.is_relative_to(dest),"Use a new directory beside the disposable QA game")
    g=geo()
    data=root/"Data"
    need(data.is_dir() and not data.is_symlink(),"QA Data directory is not regular")
    base,flags,pri,tags,atlas=png_layers(art.read_bytes(),g)
    index=loads((data/"MapInfos.rxdata").read_bytes())
    need({NUVEMA,MID,ACCUMULA}<=set(index),"Original Unova corridor is missing")
    for mid in index:
        f=data/f"Map{mid:03}.rxdata"
        need(f.is_file() and not f.is_symlink(),"Incomplete QA map index")
        m=loads(f.read_bytes())
        actual={(mid,i) for i,p in transfers(m) if p[:2]==[0,MID]}
        expected={(NUVEMA,3),(ACCUMULA,1)}&{(mid,1),(mid,3)}
        need(actual==expected,"Unaccounted direct transfer into Route 1")
    common=loads((data/"CommonEvents.rxdata").read_bytes())
    need(not any(c.attrs["@code"]==201 and c.attrs["@parameters"][:2]==[0,MID]
         for e in common if e for c in e.attrs["@list"]),"Common event also transfers into Route 1")
    r,peers,patch=wire(g,loads((data/"Map4004.rxdata").read_bytes()),
        {i:loads((data/f"Map{i}.rxdata").read_bytes()) for i in (NUVEMA,ACCUMULA)})
    tiles=loads((data/"Tilesets.rxdata").read_bytes())
    need(not any(t and t.attrs.get("@tileset_name")==TILESET.encode() for t in tiles),"A V5 atlas already exists")
    template=deepcopy(tiles[r.attrs["@tileset_id"]])
    idx=len(tiles)
    template.attrs.update({"@id":idx,"@name":TILESET.encode(),"@tileset_name":TILESET.encode(),
        "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@passages":table((len(flags),1,1),flags),
        "@priorities":table((len(pri),1,1),pri),"@terrain_tags":table((len(tags),1,1),tags)})
    tiles.append(template)
    r.attrs.update({"@width":W,"@height":H,"@tileset_id":idx,
        "@data":table((W,H,3),base+[0]*(2*W*H))})
    payload={f"Data/Map{k}.rxdata":serialize(v,GAME_CLASSES) for k,v in {**peers,MID:r}.items()}
    payload["Data/Tilesets.rxdata"]=serialize(tiles)
    name=f"Graphics/Tilesets/{TILESET}.png"
    need(not (root/name).exists(),"An existing atlas would be overwritten")
    payload[name]=atlas
    proof={"geometry_sha256":G_SHA,"approved_png_sha256":g["map_png_sha256"],
           "existing_map_ids":[NUVEMA,MID,ACCUMULA],"relocated_bindings":patch,
           "played_in_engine":False,"source_untouched":True,
           "changed_base_files":{p:sha256((root/p).read_bytes()).hexdigest() for p in payload if (root/p).is_file()},
           "candidate_sha256":{p:sha256(v).hexdigest() for p,v in payload.items()}}
    payload["qa-unova-r01-v5.json"]=(json.dumps(proof,ensure_ascii=False,indent=2)+"\n").encode()
    need(dest.parent.is_dir(),"Overlay destination parent does not exist")
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix="unova-r01-v5-") as t:
        staged=Path(t)/"overlay"
        for p,v in payload.items():
            f=staged/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(v)
        need(not dest.exists(),"Another process created the output")
        staged.rename(dest)
    return proof

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--qa-base",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--approved-png",required=True,type=Path)
    a=p.parse_args()
    try:
        print(json.dumps(compile_overlay(a.qa_base,a.out,a.approved_png),indent=2,ensure_ascii=False))
    except (ValueError, KeyError, OSError, TypeError, IndexError) as e:
        p.exit(1,f"Unova Rota 1: {e}\n")
