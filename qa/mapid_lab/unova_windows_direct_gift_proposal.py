"""Digest-only proposal for the physical Nuvema gift on the actual consolidated map."""
from copy import deepcopy
from hashlib import sha1,sha256
import re

from server.ruby_marshal import loads
from scripts.regions.stage import serialize
from scripts.mapid_windows.deployment import need, plain
from build_johto_events import EVENT_CLASSES, event_page, ruby
from compile_sinnoh_playable_j04 import passable_point

MID=4000
GIFT=(8,5)
APPROACH=(8,6)
START=(4000,*APPROACH,2)
ART="Object ball"
ART_GIT="75bea291f75b6ce2ba9c03fd93cc9c060a9b9e7b"
SPECIES=("SNIVY","TEPIG","OSHAWOTT")


def checked_asset(game,rel):
    path=plain(game/rel)
    need(path.is_file() and path.resolve().is_relative_to(game),"source asset is outside the disposable campaign")
    return path.read_bytes()


def audit(game,idx,*,with_bytes=False):
    need(type(idx) is dict and len(idx)==991 and {MID,4001,4002,1074,9032}<=idx.keys() and
         4047 not in idx and 4078 not in idx,"source audit requires the exact 991-map prior baseline")
    art=checked_asset(game,f"Graphics/Characters/{ART}.png")
    need(len(art)==1118 and sha1(f"blob {len(art)}\0".encode("ascii")+art).hexdigest()==ART_GIT,
         "stock gift art is not the pinned author asset")
    candidates=[]
    for path in sorted((game/"PBS").glob("pokemon*.txt")):
        if path.is_file():
            candidates.append(checked_asset(game,path.relative_to(game)).decode("utf-8-sig"))
    need(all(any(re.search(r"^\["+s+r"\]\s*$",text,re.M) for text in candidates) for s in SPECIES),
         "starter species absent from exact source")
    base=checked_asset(game,"Data/Map4000.rxdata")
    room=loads(base)
    previous=deepcopy(room.attrs["@events"])
    need(len(previous)==1,"bedroom source contains unaudited events")
    stair=next(iter(previous.values()))
    point=(stair.attrs["@x"],stair.attrs["@y"])
    transfers=[q.attrs["@parameters"] for p in stair.attrs["@pages"] for q in p.attrs["@list"] if q.attrs["@code"]==201]
    need(len(transfers)==1 and transfers[0][:2]==[0,4001] and point not in (GIFT,APPROACH),
         "bedroom stairs or destination changed")
    foyer=loads(checked_asset(game,"Data/Map4001.rxdata"))
    arrivals=[tuple(cmd.attrs["@parameters"][2:4]) for event in foyer.attrs["@events"].values()
              for page in event.attrs["@pages"] for cmd in page.attrs["@list"]
              if cmd.attrs["@code"]==201 and cmd.attrs["@parameters"][:2]==[0,MID]]
    need(len(arrivals)==1 and arrivals[0] not in (GIFT,APPROACH),"bedroom gift would block the return stairs")
    tiles=loads(checked_asset(game,"Data/Tilesets.rxdata"))
    for x,y in (GIFT,APPROACH):
        passable_point(room,tiles,x,y)
    event_id=max(previous)+1
    page=event_page(script="BlueUnovaMapIDPhysicalGift.play",sprite=ART)
    page.attrs["@direction_fix"]=True
    room.attrs["@events"][event_id]=ruby("RPG::Event",id=event_id,x=GIFT[0],y=GIFT[1],
                                         name=b"Presente inicial de Nuvema",pages=[page])
    projected=serialize(room,EVENT_CLASSES)
    reread=loads(projected)
    events=reread.attrs["@events"]
    need(len(events)==2 and all(events[k]==v for k,v in previous.items()) and
         events[event_id].attrs["@pages"][0].attrs["@trigger"]==0 and
         reread.attrs["@data"]==loads(base).attrs["@data"],
         "proposed physical gift altered terrain, original stairs, or activation")
    report={"checked_source_id":MID,"future_spawn":START,"gift":GIFT,"stairs":point,
            "return_arrival":arrivals[0],"species_level_5":SPECIES,"retained_events":len(previous),
            "added_action_events":1,"projected_map_sha256":sha256(projected).hexdigest(),
            "written":False,"unova_title_enabled":False}
    return (report,projected) if with_bytes else report
