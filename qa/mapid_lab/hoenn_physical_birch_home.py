"""Compose only the exact Hoenn house and porch in memory. No installation or save IO."""
from copy import deepcopy
import hashlib
import json
import struct
from urllib.request import urlopen

from hoenn_physical_birch_source import (
    STOCK, authored_scope, create_route, need, physical_layout, scope_edges, sha,
)
from pilot_hoenn import EVENT_CLASSES, HOME_EXIT_X, HOME_EXIT_Y, PEOPLE, START, append_event, command, event_page, reachable, serialize
from server.ruby_marshal import loads, text

MOM="NPC_GSC_Mom"
BLOB="4fd12f0f1b186898c5599d6249834e3bda7aeca4"
SIZE=8023
HANDLER="BlueMapIDHoennBirchPhysical"
MARKER="MAPID_HOENN_PHYSICAL_HOME_SOURCE_COMPOSITION_ONLY"


def mom_art():
    url=f"https://raw.githubusercontent.com/HazyCrazy/Pokemon-Decades/{STOCK}/Graphics/Characters/{MOM}.png"
    with urlopen(url,timeout=20) as f:
        need(f.geturl()==url,"unexpected stock art redirect")
        raw=f.read(SIZE+1)
    need(len(raw)==SIZE and hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==BLOB and
         raw[:8]==b"\x89PNG\r\n\x1a\n" and raw[12:16]==b"IHDR","wrong exact stock Mom asset")
    w,h,depth,mode=struct.unpack(">IIBB",raw[16:26])
    need(w>0 and h>0 and w%4==h%4==0 and depth==8 and mode in (3,6),"unsupported stock Mom sprite")
    return dict(path=f"Graphics/Characters/{MOM}.png",git_blob=BLOB,sha256=sha(raw),shape=[w,h])


def clean(raw):
    m=deepcopy(raw)
    m.attrs["@events"]={}
    m.attrs["@encounter_list"]=[]
    return m


def page_exit(x):
    p=event_page(warp=(2000,5,9),touch=True)
    move=p.attrs["@list"][0]
    move.attrs["@indent"]=1
    denied=command(355,f"{HANDLER}.home_denied({x})".encode())
    denied.attrs["@indent"]=1
    p.attrs["@list"]=[
        command(111,12,f"{HANDLER}.home_exit_allowed?({x})".encode()),
        move,command(411),denied,command(412),command(0)
    ]
    return p


def audited_route(maps,tiles):
    need(PEOPLE[0]==(8,4,8,"Mae",MOM,"BlueHoennPilot.mother"),"established Hoenn mom binding drift")
    raw=maps[8].attrs["@events"][1].attrs
    need([raw["@x"],raw["@y"]]==[10,11] and tuple(HOME_EXIT_X)==(10,11) and HOME_EXIT_Y==11,
         "Hoenn author house source exit changed")
    layout=physical_layout(maps,tiles)
    edges,_,_=scope_edges(maps,tiles)
    stands={(8,26,4),(8,4,9)}
    objects={(8,26,3),(8,4,8)}
    exits={(8,x,11) for x in HOME_EXIT_X}
    reachable(START,stands|{(8,10,5),(8,28,4)},tiles,maps,edges,objects)
    need(not reachable(START,set(),tiles,maps,edges,objects|exits,exhaust=True).intersection(
        {(7,5,9),(101,10,18),(101,11,18)}),"closed home door has a physical bypass")
    return layout,text(raw["@name"])


def event_shape(m):
    return {
        i: dict(name=text(e.attrs["@name"]),at=[e.attrs["@x"],e.attrs["@y"]],
                trigger=(p:=e.attrs["@pages"][0].attrs)["@trigger"],through=p["@through"],
                graphic=text(p["@graphic"].attrs["@character_name"]),
                ops=[(c.attrs["@code"],c.attrs["@indent"],[text(v) if isinstance(v,(bytes,bytearray)) else v
                      for v in c.attrs["@parameters"]]) for c in p["@list"]])
        for i,e in m.attrs["@events"].items()
    }


def compose(maps,tiles):
    layout,source_exit=audited_route(maps,tiles)
    outside,inside,route=map(clean,(maps[7],maps[8],maps[101]))
    protected=[deepcopy(m.attrs) for m in (outside,inside)]
    append_event(outside,"HN_HouseFromLittleroot",5,8,event_page(warp=(2004,10,10),touch=True))
    append_event(inside,"HN_StairDown",28,3,event_page(warp=(2004,10,5),touch=True))
    append_event(inside,"HN_StairUp",10,4,event_page(warp=(2004,28,4),touch=True))
    for x in HOME_EXIT_X:
        append_event(inside,f"HN_HomeExit_{x}",x,11,page_exit(x))
    append_event(inside,"HN_Clock",26,3,event_page(script=f"{HANDLER}.home_clock"))
    append_event(inside,"HN_Mae",4,8,event_page(script=f"{HANDLER}.home_mother",sprite=MOM))
    written=[serialize(m,EVENT_CLASSES) for m in (outside,inside)]
    shapes=[]
    for raw,base in zip(written,protected):
        compiled=loads(raw)
        need(all(compiled.attrs[k]==base[k] for k in base if k!="@events"),"a protected terrain field changed")
        shapes.append(event_shape(compiled))
    a,b=shapes
    need(set(a)=={1} and set(b)=={1,2,3,4,5,6},"unaudited extra house/town events")
    need(a[1]==dict(name="HN_HouseFromLittleroot",at=[5,8],trigger=1,through=True,graphic="",
                    ops=[(201,0,[0,2004,10,10,2,0]),(0,0,[])]),"wrong authentic entrance")
    for i,xy,dest in ((1,[28,3],[10,5]),(2,[10,4],[28,4])):
        p=b[i]
        need(p["at"]==xy and p["trigger"]==1 and p["through"] and p["graphic"]=="" and
             p["ops"]==[(201,0,[0,2004,*dest,2,0]),(0,0,[])],"wrong exact staircase transfer")
    for i,x in enumerate(HOME_EXIT_X,3):
        p=b[i]
        need(p["at"]==[x,11] and p["trigger"]==1 and p["through"] and p["graphic"]=="" and
             p["ops"]==[(111,0,[12,f"{HANDLER}.home_exit_allowed?({x})"]),(201,1,[0,2000,5,9,2,0]),
                        (411,0,[]),(355,1,[f"{HANDLER}.home_denied({x})"]),(412,0,[]),(0,0,[])],
             "a house threshold bypasses the clock/Mom predicate")
    for i,xy,asset,callback in ((5,[26,3],"","home_clock"),(6,[4,8],MOM,"home_mother")):
        p=b[i]
        need(p["at"]==xy and p["trigger"]==0 and not p["through"] and p["graphic"]==asset and
             p["ops"]==[(355,0,[f"{HANDLER}.{callback}"]),(0,0,[])],"unexpected house interaction")
    candidate_route=serialize(route,EVENT_CLASSES)
    route=create_route(maps,{"Data/Map2001.rxdata":candidate_route}.__getitem__,layout)
    return dict(marker=MARKER,source_exit_name=source_exit,exact_mom=mom_art(),
        map_sha256=dict(zip(("2000","2004","2001"),map(sha,(*written,route)))),
        owned_event_counts={"2000":len(a),"2004":len(b),"2001":5},layout=layout,
        installed=False,native=False,legitimate_runtime_receipt=False,saves_used=0)


if __name__=="__main__":
    maps,tiles,_=authored_scope()
    print(json.dumps(compose(maps,tiles),ensure_ascii=False))
