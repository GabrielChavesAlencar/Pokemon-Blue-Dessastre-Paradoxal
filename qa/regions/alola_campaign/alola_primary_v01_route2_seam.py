"""Mount the approved Route 2 geometry with its one authenticated city transfer."""
from hashlib import sha256
from struct import pack
import json
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need, obj
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import RubyData,loads
from stage import serialize

CITY=6001
ROUTE=6011
KEY="alola:usum:route_02"
ART="0df35de44ea794ea8c6bf4c64d74a957a67b4377b42a59775344af7a1b22591a"
ATLAS="269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
H_STAND,H_WALL=(11,1),(11,0)
R_STAND,R_WALL=(13,34),(13,35)
F="AlolaV01LillieKanto"

def portal(k,name,pos,dest,arrival,direction,guard=None):
    operations=[command(201,0,dest,*arrival,direction,0,indent=int(guard is not None))]
    if guard:
        operations=[command(111,12,guard.encode("ascii")),*operations,command(412)]
    e=ev(k,name,pos,[*operations,command(0)],F)
    e.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
    return e

def mount_route02(city_blob,approved,registry,outside,png,index,file_names):
    raw=approved.replace(b"\r\n",b"\n")
    need(sha256(raw).hexdigest()==ART and sha256(png).hexdigest()==ATLAS,
         "the approved Route 2 drawing or Kanto palette changed")
    owners=registry["maps"]
    need([k for k,v in owners.items() if v["id"]==ROUTE]==[KEY] and
         owners[KEY]["owner"]=="alola" and owners[KEY]["state"]=="reserved" and
         ROUTE not in index and "map6011.rxdata" not in file_names,
         "another registered or mounted map uses Route 2")
    spec=json.loads(raw)
    need(spec["map_id"]==ROUTE and spec["size"]==[40,36] and spec["tile_px"]==32 and
         spec["tileset_sha256"]==ATLAS and spec["edition_base"]=="ULTRA_SUN / ULTRA_MOON" and
         not spec["functional_transfers"],"unexpected approved Route 2 metadata")
    want={6001:(13,35),6035:(0,19),6033:(23,28),6034:(15,16),6032:(37,9),6012:(39,3)}
    need({a["map_id"]:tuple(a["tile"]) for a in spec["visual_anchors"]}==want,
         "Route 2 reference anchors shifted")
    w,h=spec["size"]
    layers=spec["layers"]
    cap=(len(outside.attrs["@passages"].data)-20)//2
    need(len(layers)==3 and all(len(l)==w*h and all(type(t) is int and (t in (0,48) or 384<=t<cap) for t in l)
         for l in layers),"Route 2 has out-of-range tiles")
    flat=[t for l in layers for t in l]
    tilemap=RubyData("Table",pack("<5I",3,w,h,3,len(flat))+pack(f"<{len(flat)}H",*flat))
    silent=obj("AudioFile",name=b"",volume=100,pitch=100)
    route=obj("Map",width=w,height=h,tileset_id=outside.attrs["@id"],autoplay_bgm=False,bgm=silent,
              autoplay_bgs=False,bgs=silent,encounter_list=[],encounter_step=30,data=tilemap,events={})
    city=loads(city_blob)
    prev=dict(city.attrs["@events"])
    city_layout=layout(city)
    f=dry(route,outside)
    c=dry(city,outside)
    need(city_layout[:2]==(86,51) and set(prev)==set(range(1,15)) and H_STAND in c and H_WALL not in c and
         R_STAND in f and R_WALL not in f,"Hauoli/Route 2 physical threshold changed")
    approach={"beach":(1,19),"cemetery":(23,28),"berries":(15,16),"verdant":(37,8),"route3":(38,3)}
    # Geometry may be walked; no side exits are active until their individual story.
    legs={name:path(R_STAND,dest,f) for name,dest in approach.items()}
    legs.update({name+"-back":path(dest,R_STAND,f) for name,dest in approach.items()})
    seal=prev[14]
    page=seal.attrs["@pages"][0]
    need((seal.attrs["@x"],seal.attrs["@y"],seal.attrs["@name"])==
         (*H_WALL,b"Alola V01: limite norte selado") and len(seal.attrs["@pages"])==1 and
         page.attrs["@through"] is False and page.attrs["@graphic"].attrs["@opacity"]==0 and
         [c.attrs["@code"] for c in page.attrs["@list"]]==[0],"north boundary event is not the proven seal")
    city.attrs["@events"][14]=portal(14,"Alola V01: Hauoli para Rota 2",H_WALL,ROUTE,R_STAND,8,
                                     "BlueAlolaV01HauoliNorth.ready?")
    add_new(route,{1:portal(1,"Alola V01: Rota 2 para Hauoli",R_WALL,CITY,H_STAND,2)})
    cb,rb=[serialize(x,extra_classes=CLASSES) for x in (city,route)]
    c2,r2=loads(cb),loads(rb)
    need(c2==city and r2==route and layout(c2)==city_layout and
         layout(r2)==(w,h,[tuple(l) for l in layers]) and r2.attrs["@events"].keys()=={1} and
         all(c2.attrs["@events"][i]==e for i,e in prev.items() if i!=14),
         "Route 2 candidate altered previous story, terrain or adjacent gates")
    return cb,rb,legs
