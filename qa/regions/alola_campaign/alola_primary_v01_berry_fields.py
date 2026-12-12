"""Compile the approved Berry Fields exterior and its one guarded seam (QA only)."""
from hashlib import sha1, sha256
import json
from struct import pack
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need, obj
from alola_primary_v01_route2_seam import ATLAS, portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import RubyData, loads
from stage import serialize

MAP=6034
KEY="alola:usum:berry_fields"
BLOB="4ce1db0cda8005f03bc900a99eb7290da7295eb5"
IN,OUT,ELDER,BIRD=22,1,2,3
R_EDGE,R_STAND=(15,16),(14,16)
B_EDGE,B_STAND=(0,13),(1,13)
O_TILE,O_STAND=(19,12),(19,13)

def mount(route_blob,art,registry,sheet,png,index,file_names,bird_alias):
    art=art.replace(b"\r\n",b"\n")
    need(sha1(f"blob {len(art)}\0".encode("ascii")+art).hexdigest()==BLOB and
         sha256(png).hexdigest()==ATLAS,"Berry Fields artwork or Kanto atlas changed")
    owners=registry["maps"]
    need([k for k,v in owners.items() if v["id"]==MAP]==[KEY] and owners[KEY]["owner"]=="alola"
         and owners[KEY]["state"]=="reserved" and MAP not in index
         and "map6034.rxdata" not in {n.casefold() for n in file_names},
         "Berry Fields must use its single currently free central MapID")
    d=json.loads(art)
    w,h=d["size"]
    layers=d["layers"]
    anchors={a["name"]:tuple(a["tile"]) for a in d["visual_anchors"]}
    need(d["map_id"]==MAP and (w,h)==(36,31) and d["tile_px"]==32 and d["tileset_sha256"]==ATLAS and
         d["functional_transfers"] is False and d["collisions_validated_in_engine"] is False and
         anchors.get("Rota 2")==B_EDGE and anchors.get("Fachada da casa")== (29,11)
         and anchors.get("Três canteiros a oeste") is not None and anchors.get("Dois canteiros a leste") is not None,
         "Berry Fields metadata does not match the approved five-bed version")
    cap=(len(sheet.attrs["@passages"].data)-20)//2
    need(len(layers)==3 and all(len(layer)==w*h and all(type(t) is int and (t in (0,48) or 384<=t<cap)
         for t in layer) for layer in layers),"Berry Fields contains unverified tile IDs")
    values=[t for layer in layers for t in layer]
    table=RubyData("Table",pack("<5I",3,w,h,3,len(values))+pack(f"<{len(values)}H",*values))
    silent=obj("AudioFile",name=b"",volume=100,pitch=100)
    farm=obj("Map",width=w,height=h,tileset_id=sheet.attrs["@id"],autoplay_bgm=False,bgm=silent,
             autoplay_bgs=False,bgs=silent,encounter_list=[],encounter_step=30,data=table,events={})
    route=loads(route_blob)
    prior=dict(route.attrs["@events"])
    orig=layout(route)
    rf, bf=dry(route,sheet),dry(farm,sheet)
    need(orig[:2]==(40,36) and set(prior)=={1,20,21} and {R_STAND,R_EDGE}<=rf and {B_STAND,O_STAND,O_TILE}<=bf,
         "Berry Fields seam or dry actor positions unverified")
    outbound=portal(IN,"Alola V01: Rota 2 para Campos de Frutas",R_EDGE,MAP,B_STAND,6,
                    "BlueAlolaV01BerryFields.can_enter?")
    outbound.attrs["@pages"][0].attrs["@through"]=True
    add_new(route,{IN:outbound})
    add_new(farm,{
        OUT:portal(OUT,"Alola V01: Campos de Frutas para Rota 2",B_EDGE,6011,R_STAND,4,
                   "BlueAlolaV01BerryFields.can_return?"),
        ELDER:ev(ELDER,"Alola V01: Idoso dos Campos",O_TILE,[command(355,b"BlueAlolaV01BerryFields.talk"),command(0)],"AlolaV01KukuiKanto"),
        BIRD:ev(BIRD,"Alola V01: Delibird dos Campos",(20,12),[command(355,b'pbMessage("Deli!")'),command(0)],
                bird_alias,through=True)})
    rb,fb=[serialize(x,extra_classes=CLASSES) for x in (route,farm)]
    r2,f2=loads(rb),loads(fb)
    need(r2==route and f2==farm and layout(r2)==orig and layout(f2)==(w,h,[tuple(v) for v in layers]) and
         all(r2.attrs["@events"][i]==v for i,v in prior.items()) and set(f2.attrs["@events"])=={OUT,ELDER,BIRD},
         "Berry Fields changed approved terrain or replaced earlier route events")
    legs={"entry-elder":path(B_STAND,O_STAND,bf-{O_TILE}),
          "elder-entry":path(O_STAND,B_STAND,bf-{O_TILE}),
          "route-west-berry":path((1,19),R_STAND,rf),
          "route-berry-west":path(R_STAND,(1,19),rf)}
    return rb,fb,legs
