"""Connect the approved Hau'oli city arrival after the authentic School departure."""
from hashlib import sha256
import json
from struct import pack

from alola_primary_v01_opening import add_new, command, dry, ev, layout, need, obj
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import RubyData,loads
from stage import serialize

CITY=6001
KEY="alola:usum:hauoli_city"
ROUTE=6010
ART="949b6322ef3717b5b2f7cead7c7580c4e78f9dcd2f0ee13b04ca70b9db75c833"
ATLAS="269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
IN=(84,29)
EXIT=(85,29)
ROUTE_PORT=(2,54)
OUT=(3,54)
PRAIA=(80,35)
PHOTO=(36,22)
ROUTE02=(11,1)
LOOK="AlolaV01LillieKanto"

def transfer(i,name,pos,mapid,arrive,direction,lock=False):
    xs=[command(201,0,mapid,*arrive,direction,0,indent=int(lock))]
    if lock:
        xs=[command(111,12,b"BlueAlolaV01SchoolExit.ready?"),*xs,command(412)]
    e=ev(i,name,pos,[*xs,command(0)],LOOK)
    e.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
    return e

def mount_city(route_blob,approved,registry,outside,png):
    raw=approved.replace(b"\r\n",b"\n")
    need(sha256(raw).hexdigest()==ART and sha256(png).hexdigest()==ATLAS,"unapproved city visual or atlas")
    owners=registry["maps"]
    need([k for k,v in owners.items() if v["id"]==CITY]==[KEY] and owners[KEY]["owner"]=="alola" and
         owners[KEY]["state"]=="reserved","Hau'oli does not own its MapID")
    d=json.loads(raw)
    need(d["map_id"]==CITY and d["size"]==[86,51] and d["tile_px"]==32 and d["tileset_sha256"]==ATLAS and
         d["edition_base"]=="ULTRA_SUN / ULTRA_MOON" and not d["functional_transfers"],"wrong city artwork")
    w,h=d["size"]
    layers=d["layers"]
    cap=(len(outside.attrs["@passages"].data)-20)//2
    need(outside.attrs["@autotile_names"][0].endswith(b"Sea"),"Kanto Sea autotile missing")
    need(len(layers)==3 and all(len(l)==w*h and all(type(t) is int and (t in (0,48) or 384<=t<cap) for t in l)
                                  for l in layers),"out-of-range city tile")
    f=[v for l in layers for v in l]
    td=RubyData("Table",pack("<5I",3,w,h,3,len(f))+pack(f"<{len(f)}H",*f))
    sound=obj("AudioFile",name=b"",volume=100,pitch=100)
    city=obj("Map",width=w,height=h,tileset_id=outside.attrs["@id"],
             autoplay_bgm=False,bgm=sound,autoplay_bgs=False,bgs=sound,encounter_list=[],
             encounter_step=30,data=td,events={})
    route=loads(route_blob)
    q=layout(route)
    before=dict(route.attrs["@events"])
    xy={(e.attrs["@x"],e.attrs["@y"]) for e in before.values()}
    need(q[:2]==(68,65) and q[2][1][2+54*68]==859 and ROUTE_PORT not in xy and
         15 not in before and 14 in before and before[14].attrs["@name"]==b"Alola V01: Tauros",
         "route threshold or Tauros gate changed")
    floor=dry(city,outside)
    legs={"beach":path(IN,PRAIA,floor),"back":path(PRAIA,IN,floor),
          "north":path(IN,ROUTE02,floor),"north-back":path(ROUTE02,IN,floor),"photo":path(IN,PHOTO,floor)}
    add_new(route,{15:transfer(15,"Alola V01: entrada de Hauoli",ROUTE_PORT,CITY,IN,4,True)})
    add_new(city,{1:transfer(1,"Alola V01: de Hauoli aos Arredores",EXIT,ROUTE,OUT,6)})
    rb,cb=(serialize(x,extra_classes=CLASSES) for x in (route,city))
    a,b=loads(rb),loads(cb)
    need(a==route and b==city and layout(a)==q and layout(b)==(w,h,[tuple(l) for l in layers]) and
         all(a.attrs["@events"][i]==e for i,e in before.items()) and b.attrs["@events"].keys()=={1},
         "city mount remapped terrain, an earlier event or a new destination")
    return rb,cb,legs
