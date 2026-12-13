"""Mount only the approved Route 3 v02 and the reciprocal west entrance."""
from copy import deepcopy
from hashlib import sha256
import json
from struct import pack
from alola_primary_v01_opening import add_new, dry, layout, masks, need, obj
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import RubyData, loads
from stage import serialize

R2,R3=6011,6012
KEY="alola:usum:route_03"
ART="1f2e3a137bfb41079ba8058873b83d3685374334dd5d60410a6ed0d644130af1"
ATLAS="269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
FROM_R2=(39,3)
STAND_R2=(38,3)
FROM_R3=(0,13)
STAND_R3=(1,13)
KUKUI=(38,7)
KUKUI_STAND=(38,8)
ILIMA_STAND=(37,8)

def mount(r_blob,approved,registry,outside,png,index,names):
    raw=approved.replace(b"\r\n",b"\n")
    need(sha256(raw).hexdigest()==ART and sha256(png).hexdigest()==ATLAS,
         "the approved Route 3 v02 artwork or the Kanto sheet changed")
    owners=registry["maps"]
    need([name for name,data in owners.items() if data["id"]==R3]==[KEY] and
         owners[KEY]["owner"]=="alola" and owners[KEY]["state"]=="reserved" and
         R3 not in index and "map6012.rxdata" not in names,"Route 3 already mounted or owned elsewhere")
    spec=json.loads(raw)
    need(spec["map_id"]==R3 and spec["size"]==[43,44] and
         spec["tileset_sha256"]==ATLAS and spec["tile_px"]==32 and
         spec["edition_base"]=="ULTRA_SUN / ULTRA_MOON" and not spec["functional_transfers"],
         "wrong approved Route 3 matrix")
    w,h=spec["size"]
    layers=spec["layers"]
    cap=(len(outside.attrs["@passages"].data)-20)//2
    need(len(layers)==3 and all(len(a)==w*h and all(type(t) is int and (t in (0,48) or 384<=t<cap)
         for t in a) for a in layers),"Route 3 matrix has invalid tiles")
    vals=[t for a in layers for t in a]
    tilemap=RubyData("Table",pack("<5I",3,w,h,3,len(vals))+pack(f"<{len(vals)}H",*vals))
    silent=obj("AudioFile",name=b"",volume=100,pitch=100)
    route=obj("Map",width=w,height=h,tileset_id=outside.attrs["@id"],autoplay_bgm=False,bgm=silent,
              autoplay_bgs=False,bgs=silent,encounter_list=[],encounter_step=30,data=tilemap,events={})
    r2=loads(r_blob)
    events=r2.attrs["@events"]
    previous=deepcopy(events)
    old_layout=layout(r2)
    used={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    floor2=dry(r2,outside)-used
    floor3=dry(route,outside)
    need(old_layout[:2]==(40,36) and set(events)=={1,*range(20,29)} and
         STAND_R2 in floor2 and FROM_R2 not in used and STAND_R3 in floor3 and
         any(a["map_id"]==R2 and tuple(a["tile"])==FROM_R3 for a in spec["visual_anchors"]),
         "the approved Route 2 / Route 3 passage does not match the incoming actors")
    for current,(x,y) in ((r2,FROM_R2),(route,FROM_R3)):
        bw,bh,ls=layout(current)
        ids=[a[x+y*bw] for a in ls if a[x+y*bw]]
        need(ids and all(masks(outside,"@passages",t)&15==0 for t in ids),
             "the visual seam uses an unexpected native collision tile")
    legs={
        "from-kukui":path(KUKUI_STAND,STAND_R2,floor2),
        "to-kukui":path(STAND_R2,KUKUI_STAND,floor2),
        "to-cave":path(KUKUI_STAND,ILIMA_STAND,floor2),
        "from-cave":path(ILIMA_STAND,KUKUI_STAND,floor2),
        "east":path(STAND_R3,(3,13),floor3),
        "west":path((3,13),STAND_R3,floor3),
    }
    add_new(r2,{29:portal(29,"Alola V01: Rota 2 para Rota 3",FROM_R2,R3,STAND_R3,6,
                           "BlueAlolaV01Route3Seam.can_enter?")})
    add_new(route,{1:portal(1,"Alola V01: Rota 3 para Rota 2",FROM_R3,R2,STAND_R2,4,
                            "BlueAlolaV01Route3Seam.can_return?")})
    r2bytes,r3bytes=(serialize(m,extra_classes=CLASSES) for m in (r2,route))
    need(loads(r2bytes)==r2 and loads(r3bytes)==route and layout(r2)==old_layout and
         layout(route)==(w,h,[tuple(a) for a in layers]) and len(route.attrs["@events"])==1 and
         all(events[i]==e for i,e in previous.items()),"seam altered another map event or the approved art")
    return r2bytes,r3bytes,legs
