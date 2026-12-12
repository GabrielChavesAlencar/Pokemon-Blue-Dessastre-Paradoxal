"""Stage the approved Totem room with guarded transport only; no battle or encounters."""
from copy import deepcopy
from hashlib import sha1
import json
from struct import pack

from alola_primary_v01_opening import add_new, dry, layout, need, obj
from alola_primary_v01_route2_seam import portal
from alola_primary_v01_verdant_gallery import ART, ATLAS, eligible
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from registry import reserve, validate
from server.ruby_marshal import RubyData, loads
from stage import serialize

MAP=6097
KEY="alola:usum:verdant_totem_chamber"
EVIDENCE="qa:alola:verdant-totem-chamber:cbb24aa2d5c5db35deb4d1914a61d877607aae21"
GALLERY=6032
DOOR,FRONT=(20,4),(20,5)
ARRIVAL,EXIT,PEDESTAL=(11,17),(11,18),(11,9)
ENTRY_NAME="Alola V01: Galeria para camara do Totem"
EXIT_NAME="Alola V01: Camara do Totem para galeria"

def reserve_room(registry,index,files,previous):
    staged=deepcopy(registry)
    validate(staged)
    need(KEY not in staged["maps"] and MAP not in index and f"map{MAP}.rxdata" not in files,
         "Totem chamber QA MapID already has an owner")
    need(tuple(r.get("id") for _,r in previous)==(6094,6095,6096),"earlier temporary leases missing")
    for key,row in previous:
        need(key not in staged["maps"] and reserve(staged,key,row["evidence"])==row["id"] and staged["maps"][key]==row,
             "earlier Alola temporary lease drift")
    need(reserve(staged,KEY,EVIDENCE)==MAP,"Totem chamber is no longer the next free candidate")
    return staged["maps"][KEY]

def mount(blob,raw,cave_sheet,claim):
    raw=raw.replace(b"\r\n",b"\n")
    need(sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest()==ART and eligible(cave_sheet) and
         [claim.get(k) for k in ("id","owner","state","evidence")]==[MAP,"alola","reserved",EVIDENCE],
         "chamber needs approved art, pinned masks and the exact temporary lease")
    doc=json.loads(raw)
    need(doc["map_id"]==GALLERY and len(doc["sectors"])==2 and not doc["functional_transfers"] and
         not doc["runtime_validated"],"unexpected Verdant candidate scope")
    room=doc["sectors"][1]
    w,h=22,19
    layers=room["layers"]
    cap=(len(cave_sheet.attrs["@passages"].data)-20)//2
    need(room["size"]==[w,h] and room["atlas_sha256"]==ATLAS and room["tile_px"]==32 and
         {tuple(x["tile"]) for x in room["anchors"]}=={ARRIVAL,PEDESTAL} and len(layers)==3 and
         all(len(l)==w*h and all(type(i) is int and (i in (0,48) or 384<=i<cap) for i in l) for l in layers),
         "incorrect chamber terrain or anchors")
    flat=[i for l in layers for i in l]
    tile_table=RubyData("Table",pack("<5I",3,w,h,3,len(flat))+pack(f"<{len(flat)}H",*flat))
    audio=obj("AudioFile",name=b"",volume=100,pitch=100)
    cave=obj("Map",width=w,height=h,tileset_id=cave_sheet.attrs["@id"],autoplay_bgm=False,bgm=audio,
             autoplay_bgs=False,bgs=audio,encounter_list=[],encounter_step=30,data=tile_table,events={})
    gallery=loads(blob)
    prior=dict(gallery.attrs["@events"])
    old=layout(gallery)
    floor=dry(gallery,cave_sheet)
    need(old[:2]==(36,29) and set(prior)=={1,2,3,4,5,6} and not gallery.attrs["@encounter_list"] and
         old[2][2][3*36+20]==539 and {FRONT,DOOR}<=floor and
         layers[2][7*w+11]==436 and {ARRIVAL,PEDESTAL}<=dry(cave,cave_sheet) and layers[0][18*w+11]==666,
         "incorrect gallery predecessor, chamber staircase or pedestal")
    blocked={(e.attrs["@x"],e.attrs["@y"]) for e in prior.values()}|{DOOR}
    g=path((29,22),FRONT,floor-blocked)
    cf=dry(cave,cave_sheet)
    legs={"gallery":g,"in":path(ARRIVAL,PEDESTAL,cf),"out":path(PEDESTAL,ARRIVAL,cf)}
    add_new(gallery,{7:portal(7,ENTRY_NAME,DOOR,MAP,ARRIVAL,8,"BlueAlolaV01VerdantChamber.can_enter?")})
    add_new(cave,{1:portal(1,EXIT_NAME,EXIT,GALLERY,FRONT,2,"BlueAlolaV01VerdantChamber.can_return?")})
    out,cb=[serialize(m,extra_classes=CLASSES) for m in (gallery,cave)]
    gc,cc=loads(out),loads(cb)
    need(gc==gallery and cc==cave and layout(gc)==old and all(gc.attrs["@events"][k]==e for k,e in prior.items()) and
         layout(cc)==(w,h,[tuple(l) for l in layers]) and set(cc.attrs["@events"])=={1},
         "chamber stage changed older map content or installed an encounter")
    return out,cb,legs
