"""Compile the approved Hau'oli Tourist Bureau without remapping a city seam."""
from copy import deepcopy
from hashlib import sha256
import json
from struct import pack

from alola_primary_v01_opening import add_new, command, dry, ev, layout, need, obj
from alola_primary_v01_outskirts_center import KEY as CENTER_KEY, EVIDENCE as CENTER_EVIDENCE, MAP as CENTER
from alola_primary_v01_school_interior import KEY as SCHOOL_KEY, EVIDENCE as SCHOOL_EVIDENCE, MAP as SCHOOL
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from registry import reserve, validate
from server.ruby_marshal import RubyData,loads,text
from stage import serialize

KEY="alola:usum:hauoli_tourist_bureau"
MAP=6096
CITY=6001
ART="c700538797c27a40dffda7315b464564cfeab78e213f4ec298066a3c15267fb0"
MATRIX="qa:alola:tourist-bureau:approved-9ff1b388dd3d7870a96fe30ce67738455e38c780"
ATLAS="Interior general"
PNG="4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
DOOR,OUT=(47,10),(47,11)
ENTRY,EXIT=(12,13),(12,14)
STAFF,CLIENT=(11,5),(11,6)
HAU,PLAYER=(14,11),(13,11)
WELCOME,BEACH=(79,35),(80,35)
CRACK,PHOTO=(50,14),(50,15)
F="AlolaV01LillieKanto"
K="AlolaV01KukuiKanto"

def reserve_bureau(registry,index,files,center_claim,school_claim):
    registry=deepcopy(registry)
    validate(registry)
    need(KEY not in registry["maps"] and CENTER_KEY not in registry["maps"] and SCHOOL_KEY not in registry["maps"] and
         MAP not in index and f"map{MAP}.rxdata" not in files,"a real map or retained lease already uses the candidate")
    need(reserve(registry,CENTER_KEY,CENTER_EVIDENCE)==CENTER and registry["maps"][CENTER_KEY]==center_claim,
         "unexpected earlier Centre reserve")
    need(reserve(registry,SCHOOL_KEY,SCHOOL_EVIDENCE)==SCHOOL and registry["maps"][SCHOOL_KEY]==school_claim,
         "unexpected earlier School reserve")
    need(reserve(registry,KEY,MATRIX)==MAP,"Bureau lease changed")
    return registry["maps"][KEY]

def portal(i,name,pos,target,arrive,direction,guard=None):
    commands=[command(201,0,target,*arrive,direction,0,indent=int(guard is not None))]
    if guard is not None:
        commands=[command(111,12,guard),*commands,command(412)]
    e=ev(i,name,pos,[*commands,command(0)],F)
    e.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
    return e

def mount_bureau(city_blob, approved, claim, outside, inside, png):
    need(claim["id"]==MAP and claim["owner"]=="alola" and claim["state"]=="reserved" and
         claim["evidence"]==MATRIX,"tourist interior has no exact temporary owner")
    raw=approved.replace(b"\r\n",b"\n")
    need(sha256(raw).hexdigest()==ART and sha256(png).hexdigest()==PNG and
         text(inside.attrs["@tileset_name"]).endswith(ATLAS),"bureau approved art or patio atlas changed")
    a=json.loads(raw)
    need(a["map_id"] is None and a["edition_base"]=="Ultra Sun / Ultra Moon" and a["revision"]=="v01" and
         not a["runtime_validated"] and not a["functional_transfers"] and len(a["sectors"])==1,
         "bureau art does not authorize current runtime")
    s=a["sectors"][0]
    w,h=24,15
    ls=s["layers"]
    cap=(len(inside.attrs["@passages"].data)-20)//2
    need(s["size"]==[w,h] and s["atlas"]==ATLAS and s["atlas_sha256"]==PNG and s["tile_px"]==32 and
         len(ls)==3 and all(len(l)==w*h and all(type(t) is int and (t==0 or 384<=t<cap) for t in l)
                             for l in ls),"bad Bureau floor shape")
    flat=[t for l in ls for t in l]
    table=RubyData("Table",pack("<5I",3,w,h,3,len(flat))+pack(f"<{len(flat)}H",*flat))
    quiet=obj("AudioFile",name=b"",volume=100,pitch=100)
    room=obj("Map",width=w,height=h,tileset_id=inside.attrs["@id"],autoplay_bgm=False,bgm=quiet,
             autoplay_bgs=False,bgs=quiet,encounter_list=[],encounter_step=30,data=table,events={})
    city=loads(city_blob)
    original=layout(city)
    pre=dict(city.attrs["@events"])
    occupied={(e.attrs["@x"],e.attrs["@y"]) for e in pre.values()}
    cw,ch,cl=original
    need((cw,ch)==(86,51) and cl[1][47+10*cw]==1986 and DOOR not in occupied and 3 not in pre,
         "the approved tourist frontage shifted")
    yd=dry(city,outside)-occupied
    bd=dry(room,inside)
    need(DOOR not in yd and OUT in yd and {ENTRY,CLIENT,PLAYER,HAU}<=bd and
         STAFF not in bd and EXIT not in bd,"Bureau actor location mismatch")
    f=bd-{HAU}
    need({WELCOME,BEACH,CRACK,PHOTO}<=yd and not {WELCOME,CRACK}&occupied and not {2,4}&pre.keys(),
         "beach greeting or photo point conflicts with approved city access")
    yd=yd-{WELCOME,CRACK}
    legs={"approach":path(BEACH,OUT,yd),"to-photo":path(OUT,PHOTO,yd),
          "hau":path(ENTRY,PLAYER,f),"staff":path(PLAYER,CLIENT,f),"staff-hau":path(CLIENT,PLAYER,f),"back":path(CLIENT,ENTRY,f)}
    add_new(city,{
        2:ev(2,"Alola V01: Lillie: boas-vindas a Hauoli",WELCOME,
             [command(355,b"BlueAlolaV01HauoliStory.greet"),command(0)],F),
        3:portal(3,"Alola V01: Bureau de Turismo",DOOR,MAP,ENTRY,8,
                            b"BlueAlolaV01HauoliStory.can_enter_bureau?"),
        4:ev(4,"Alola V01: Ponto de foto: muro rachado",CRACK,
             [command(355,b"BlueAlolaV01HauoliStory.photo_spot"),command(0)],K),
    })
    add_new(room,{1:portal(1,"Alola V01: saída do Bureau",EXIT,CITY,OUT,2),
                  2:ev(2,"Alola V01: Hau no Bureau",HAU,
                       [command(355,b"BlueAlolaV01HauoliStory.visit_with_hau"),command(0)],K),
                  3:ev(3,"Alola V01: atendente do Poke Finder",STAFF,
                       [command(355,b"BlueAlolaV01HauoliStory.poke_finder"),command(0)],F)})
    cb,rb=(serialize(m,extra_classes=CLASSES) for m in (city,room))
    c,r=loads(cb),loads(rb)
    need(c==city and r==room and layout(c)==original and layout(r)==(w,h,[tuple(l) for l in ls]) and
         all(c.attrs["@events"][i]==e for i,e in pre.items()),"bureau would overwrite an approved city map or event")
    return cb,rb,legs
