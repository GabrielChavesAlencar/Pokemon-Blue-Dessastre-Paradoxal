"""Draft: mount the approved Map6035 coast and its single Route2 seam in QA."""
from hashlib import sha256
import json
from struct import pack

from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need, obj
from alola_primary_v01_route2_seam import ATLAS, portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import RubyData, loads
from stage import serialize

ROUTE=6011
BEACH=6035
KEY="alola:usum:big_wave_beach"
ART="4b8adbabf88b1d3059fcb85bcf135929ee37c20e77b1fc2af2a598eb2e5eb271"
ROUTE_EDGE,ROUTE_STAND=(0,19),(1,19)
BEACH_EDGE,BEACH_STAND=(45,40),(44,40)
SANDY_APPROACH=(24,37)
ROUTE_PORT,BEACH_PORT=20,1
CRAB_EVENT,CRAB_STAND,CRAB=(21,(15,11),(16,11))

def mount(route_blob,approved,reg,sheet,png,index,names,crab_sprite):
    raw=approved.replace(b"\r\n",b"\n")
    need(sha256(raw).hexdigest()==ART and sha256(png).hexdigest()==ATLAS,
         "approved Big Wave Beach or audited Kanto atlas changed")
    owners=reg["maps"]
    need([k for k,row in owners.items() if row["id"]==BEACH]==[KEY] and
         owners[KEY]["owner"]=="alola" and owners[KEY]["state"]=="reserved" and
         BEACH not in index and "map6035.rxdata" not in {name.casefold() for name in names},
         "Big Wave Beach MapID is not the sole free reserved Alola map")
    data=json.loads(raw)
    need(data["map_id"]==BEACH and data["edition_base"]=="ULTRA_SUN / ULTRA_MOON" and
         data["size"]==[46,43] and data["tile_px"]==32 and data["tileset_sha256"]==ATLAS and
         data["functional_transfers"] is False and data["collisions_validated_in_engine"] is False,
         "unexpected Big Wave Beach metadata")
    anchors={(a["name"],a["target_map_id"]):tuple(a["tile"]) for a in data["visual_anchors"]}
    need(anchors.get(("Rota 2",ROUTE))==BEACH_EDGE and
         anchors.get(("Acesso a Sandy Cave",None))==SANDY_APPROACH,"beach anchors drifted")
    w,h=data["size"]
    layers=data["layers"]
    cap=(len(sheet.attrs["@passages"].data)-20)//2
    need(len(layers)==3 and all(len(layer)==w*h and all(type(t) is int and (t in (0,48) or 384<=t<cap)
         for t in layer) for layer in layers),"beach layers contain unverified tile IDs")
    tiles=[t for layer in layers for t in layer]
    table=RubyData("Table",pack("<5I",3,w,h,3,len(tiles))+pack(f"<{len(tiles)}H",*tiles))
    silent=obj("AudioFile",name=b"",volume=100,pitch=100)
    beach=obj("Map",width=w,height=h,tileset_id=sheet.attrs["@id"],autoplay_bgm=False,bgm=silent,
              autoplay_bgs=False,bgs=silent,encounter_list=[],encounter_step=30,data=table,events={})
    route=loads(route_blob)
    route_layout=layout(route)
    prior=dict(route.attrs["@events"])
    need(route_layout[:2]==(40,36) and 1 in prior and not ({ROUTE_PORT,CRAB_EVENT}&set(prior)) and
         ROUTE_STAND in dry(route,sheet) and BEACH_STAND in dry(beach,sheet) and
         all((event.attrs["@x"],event.attrs["@y"]) not in (ROUTE_STAND,ROUTE_EDGE) for event in prior.values()),
         "route or beach violates approved approach")
    # Keep a testable physical cutoff on the original tilemap. Conservative static
    # passability is preliminary; prove absence of directional bypass in Game.exe.
    route_floor=dry(route,sheet)
    southern=connected((13,34),route_floor-{CRAB})
    need((1,19) in southern and {(23,28),(15,16),(15,24),CRAB_STAND}<=southern and
         not ({(23,7),(34,3),(37,8),(38,3)}&southern) and CRAB in route_floor and
         (34,3) in connected((13,34),route_floor) and crab_sprite and
         all((p.attrs["@x"],p.attrs["@y"]) not in (CRAB,CRAB_STAND) for p in prior.values()),
         "Crabrawler static choke/actor identity drifted")
    floor=dry(beach,sheet)
    legs={f"{name}-{side}":path(*pair,floor) for name,at in
          {"kiosks":(25,18),"sandy-closed":SANDY_APPROACH}.items()
          for side,pair in {"out":(BEACH_STAND,at),"back":(at,BEACH_STAND)}.items()}
    need({k:len(v) for k,v in legs.items()}==
         {"kiosks-out":41,"kiosks-back":41,"sandy-closed-out":23,"sandy-closed-back":23},
         "Big Wave Beach safe dry route changed")
    add_new(route,{ROUTE_PORT:portal(ROUTE_PORT,"Alola V01: Rota 2 para Praia Big Wave",
            ROUTE_EDGE,BEACH,BEACH_STAND,4,"BlueAlolaV01Route2Beach.can_enter?"),
        CRAB_EVENT:ev(CRAB_EVENT,"Alola V01: Crabrawler bloqueia o norte",CRAB,
            [command(355,b"BlueAlolaV01Route2Beach.redirect"),command(0)],crab_sprite,repeats=False)})
    add_new(beach,{BEACH_PORT:portal(BEACH_PORT,"Alola V01: Praia Big Wave para Rota 2",
            BEACH_EDGE,ROUTE,ROUTE_STAND,6,"BlueAlolaV01Route2Beach.can_return?")})
    rb,bb=[serialize(x,extra_classes=CLASSES) for x in (route,beach)]
    r2,b2=loads(rb),loads(bb)
    need(r2==route and b2==beach and layout(r2)==route_layout and
         layout(b2)==(w,h,[tuple(layer) for layer in layers]) and
         all(r2.attrs["@events"][i]==ev for i,ev in prior.items()) and
         set(b2.attrs["@events"])=={BEACH_PORT},"beach mount altered geometry, source events or other exits")
    legs.update({"route-entry-to-crab":path((13,34),CRAB_STAND,route_floor-{CRAB}),
        "route-ambush-to-crab":path((15,24),CRAB_STAND,route_floor-{CRAB}),
        "route-crab-to-west":path(CRAB_STAND,ROUTE_STAND,route_floor-{CRAB}),
        "route-west-to-crab":path(ROUTE_STAND,CRAB_STAND,route_floor-{CRAB})})
    return rb,bb,legs
