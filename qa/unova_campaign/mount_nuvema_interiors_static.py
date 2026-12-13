"""Mount three approved Nuvema interiors on the disposable UR03 pilot, no engine."""
import argparse
from collections import deque
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image
from mount_unova_r01_v5 import ROOT, GAME_CLASSES, need, table, transfers
sys.path.append(str(ROOT / "qa/mapid_lab"))
from unova_lab_windows_fieldwork import stage
from server.ruby_marshal import loads
from stage import serialize

ART = {4000:["interiors-initial-27/nuvema-bedroom-v1/Unova-Quarto-de-Nuvema-V1-mapa-32px.png","ccdfa1d5aa7212845175e8265e07ef49a925583926435c494f1310dbd70bf0f9"],4001:["interiors-initial-27/nuvema-ground-v1/Unova-Terreo-de-Nuvema-V1-mapa-32px.png","930c9c26d21e45b225d20bd6f860d8632ed0fe9f3067b2cee91705286ad31824"],4003:["interiors-initial-27/nuvema-juniper-v1/Unova-Laboratorio-de-Juniper-V1-mapa-32px.png","46932a517b347299298939034cf84645a554f57d3d974dde6d42d4e2c9990176"]}
REGISTRY = {4000: "player_bedroom", 4001: "player_house", 4003: "nuvema_lab"}
CONFIG = {
  4000: dict(size=(18,13), floor=[(1,3,16,11)], blocks=[
      (1,3,2,3),(3,3,5,3),(7,3,9,4),(1,7,2,10),(6,11,10,11),
      (13,10,16,11),(16,4,16,5)], entries=[(8,6),(14,3),(15,3)]),
  4001: dict(size=(22,14), floor=[(1,3,20,12),(10,13,12,13)], blocks=[
      (2,3,3,3),(2,4,2,4),(1,5,2,8),(7,3,8,4),(10,3,12,3),
      (14,3,15,4),(17,3,20,5),(20,7,20,8),(10,8,10,9),
      (13,7,16,9),(18,8,18,9),(14,11,14,11)], entries=[(4,4),(3,4),(11,12),(11,13)]),
  4003: dict(size=(22,15), floor=[(1,3,14,13),(15,8,20,13),(7,14,9,14)], blocks=[
      (2,3,5,6),(1,5,2,9),(6,3,9,6),(10,3,13,5),(12,6,14,9),
      (3,11,4,13),(10,11,12,13)], entries=[(8,13),(8,14),(9,9)]),
}
def cells(bounds):
    x,y,x2,y2=bounds
    return {(i,j) for i in range(x,x2+1) for j in range(y,y2+1)}

def route(allowed, start):
    q=deque([start]); seen={start}
    while q:
        x,y=q.popleft()
        for n in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if n in allowed and n not in seen:
                seen.add(n);q.append(n)
    return seen

def create_layers(raw, allowed, w, h):
    pic=Image.open(BytesIO(raw)).convert("RGBA")
    need(pic.size==(w*32,h*32),"Room dimensions do not match reviewed grid")
    keys={}; tiles=[]; flags=[15]*384; layer=[]
    for y in range(h):
        for x in range(w):
            tile=pic.crop((x*32,y*32,x*32+32,y*32+32))
            passable=(x,y) in allowed
            key=(tile.tobytes(),passable)
            if key not in keys:
                keys[key]=len(tiles)+384
                tiles.append(tile)
                flags.append(0 if passable else 15)
            layer.append(keys[key])
    need(len(tiles)<=1024,"Room atlas exceeds configured cap")
    atlas=Image.new("RGBA",(256,((len(tiles)+7)//8)*32))
    for j,t in enumerate(tiles):
        atlas.paste(t,(j%8*32,j//8*32))
    out=BytesIO(); atlas.save(out,format="PNG")
    reconstructed=Image.new("RGBA",pic.size)
    with Image.open(BytesIO(out.getvalue())) as read:
        for i,k in enumerate(layer):
            x=(k-384)%8*32; y=(k-384)//8*32
            reconstructed.paste(read.crop((x,y,x+32,y+32)),(i%w*32,i//w*32))
    need(reconstructed.tobytes()==pic.tobytes(),"Room atlas changed approved art")
    return layer,flags,out.getvalue()

def mount(room, tiles, mid, archive, town):
    cfg=CONFIG[mid]
    original=deepcopy(room)
    w,h=cfg["size"]
    need([room.attrs["@width"],room.attrs["@height"]]==[w,h],"Wrong original room size")
    rel,expected=ART[mid]
    raw=(archive/rel).read_bytes()
    need(sha256(raw).hexdigest()==expected,"Wrong approved room PNG")
    walk=set.union(set(),*(cells(box) for box in cfg["floor"])) - set.union(set(),*(cells(box) for box in cfg["blocks"]))
    events=room.attrs["@events"]
    if mid==4003:
        need(set(events)=={1,2},"Unknown Juniper event layout")
        e=events[2]
        scripts=[p for page in e.attrs["@pages"] for p in page.attrs["@list"] if p.attrs["@code"]==355]
        need([e.attrs["@x"],e.attrs["@y"]]==[11,3] and any(
            s.attrs["@parameters"]==[b"BlueUnovaOpeningStory.check_in"] for s in scripts),
            "Unexpected Juniper check-in")
        e.attrs["@x"],e.attrs["@y"]=9,8
        need((9,8) in walk and (9,9) in walk,"Juniper interaction footprint blocked")
        walk.remove((9,8))
    entries=set(cfg["entries"])
    need(entries<=walk and entries<=route(walk,cfg["entries"][0]),"Doors or interaction unreachable")
    for event_id,params in transfers(room):
        e=events[event_id]
        need((e.attrs["@x"],e.attrs["@y"]) in entries and params[0]==0,"Unreviewed interior exit")
    need(transfers(original)==transfers(room),"A destination changed")
    for event_id,params in transfers(town):
        if params[:2]==[0,mid]:
            need(tuple(params[2:4]) in entries,"Town arrival no longer valid")
    layer,flags,art=create_layers(raw,walk,w,h)
    i=len(tiles)
    name=f"UnovaApprovedInterior{mid}"
    tile=deepcopy(tiles[room.attrs["@tileset_id"]])
    tile.attrs.update({"@id":i,"@name":name.encode(),"@tileset_name":name.encode(),
        "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"",
        "@passages":table((len(flags),1,1),flags),
        "@priorities":table((len(flags),1,1),[0]*len(flags)),
        "@terrain_tags":table((len(flags),1,1),[0]*len(flags))})
    tiles.append(tile)
    room.attrs.update({"@tileset_id":i,"@data":table((w,h,3),layer+[0]*(2*w*h))})
    ev=deepcopy(room.attrs["@events"])
    if mid==4003:ev[2].attrs["@x"],ev[2].attrs["@y"]=11,3
    need(ev==original.attrs["@events"],"Unexpected event difference")
    new=serialize(room,GAME_CLASSES)
    need(loads(new)==room,"Room binary did not round trip")
    return new,art,{"mapid":mid,"source_sha256":expected,"room_sha256":sha256(new).hexdigest(),
        "atlas_sha256":sha256(art).hexdigest(),"connected_anchors":sorted(entries),"game_exe_tested":False}

def build(stock,work,archive):
    files,cfg=stage(stock,work/"pilot")
    data="Data/Tilesets.rxdata"
    tiles=loads(files[data]); baseline=deepcopy(tiles)
    info=loads(files["Data/MapInfos.rxdata"])
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_text())["maps"]
    town=loads(files["Data/Map4002.rxdata"])
    receipts=[]
    for mid in CONFIG:
        key="unova:bw:"+REGISTRY[mid]
        need(reg[key]["owner"]=="unova" and reg[key]["id"]==mid and mid in info,"Room owner missing")
        rel=f"Data/Map{mid}.rxdata"
        compiled,art,proof=mount(loads(files[rel]),tiles,mid,archive,town)
        out=work/"overlay"; (out/"Data").mkdir(parents=True,exist_ok=True)
        (out/"Graphics/Tilesets").mkdir(parents=True,exist_ok=True)
        (out/rel).write_bytes(compiled)
        (out/f"Graphics/Tilesets/UnovaApprovedInterior{mid}.png").write_bytes(art)
        receipts.append(proof)
    raw=serialize(tiles)
    need(loads(raw)[:len(baseline)]==baseline,"Original tilesets changed")
    (out/data).write_bytes(raw)
    need(set(p.name for p in (out/"Data").iterdir())=={"Map4000.rxdata","Map4001.rxdata","Map4003.rxdata","Tilesets.rxdata"},
         "Overlay touches data outside the three rooms")
    (work/"receipt.json").write_text(json.dumps({"scope":"UR03 disposable existing map ids only",
       "assembled_rooms":receipts,"town_4002_untouched":True,"no_engine_run":True},indent=2))
    print("UNOVA_NUVEMA_INTERIORS_STATIC_OVERLAY_OK", [p["mapid"] for p in receipts])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("stock","work","archive"):
        p.add_argument("--"+arg,required=True,type=Path)
    a=p.parse_args()
    build(a.stock.resolve(strict=True),a.work.resolve(),a.archive.resolve(strict=True))
