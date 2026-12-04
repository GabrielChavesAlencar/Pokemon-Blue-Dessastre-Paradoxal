"""Compose only the exact Hoenn house and porch in memory. No installation or save IO."""
from copy import deepcopy
import hashlib
import json
import struct
from urllib.request import urlopen

from hoenn_lab_inventory import PREFIX, REV
from hoenn_physical_birch_source import authored_scope, create_route, need, physical_layout, sha
from pilot_hoenn import EVENT_CLASSES, HOME_EXIT_X, HOME_EXIT_Y, PEOPLE, START, append_event, command, event_page, open_tile, reachable, serialize, table_values
from server.ruby_marshal import loads, text

MOM="NPC_RSE_Mom"
BLOB="e0b2f83cdcd3c95a2160275adece65b8bfebafae"
SIZE=3075
HANDLER="BlueMapIDHoennBirchPhysical"
MARKER="MAPID_HOENN_PHYSICAL_HOME_SOURCE_COMPOSITION_ONLY"


def mom_art(source_events):
    actors=[]
    for e in source_events.values():
        at=[e.attrs["@x"],e.attrs["@y"]]
        labels=[text(page.attrs["@graphic"].attrs["@character_name"]) for page in e.attrs["@pages"]]
        if at==[4,8] or any("mom" in value.lower() or "mother" in value.lower() for value in labels):
            actors.append(dict(at=at,labels=labels,name=text(e.attrs["@name"])))
    aligned=[a for a in actors if a["at"]==[4,8] and a["name"]=="Male Mom" and a["labels"]==[MOM]*4]
    if len(aligned)!=1:
        return dict(verified=False,reason="donor Map008 lacks the exact Mom binding at (4,8)",source_events=actors)
    url=PREFIX+f"Graphics/Characters/{MOM}.png"
    with urlopen(url,timeout=20) as f:
        need(f.geturl()==url,"unexpected donor art redirect")
        raw=f.read(SIZE+1)
    need(len(raw)==SIZE and hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==BLOB and
         raw[:8]==b"\x89PNG\r\n\x1a\n" and raw[12:16]==b"IHDR","wrong exact donor Mom asset")
    w,h,depth,mode=struct.unpack(">IIBB",raw[16:26])
    need(w>0 and h>0 and w%4==h%4==0 and depth==8 and mode in (3,6),"unsupported donor Mom sprite")
    return dict(verified=True,source_events=actors,author_revision=REV,
                path=f"Graphics/Characters/{MOM}.png",git_blob=BLOB,sha256=sha(raw),shape=[w,h])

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
    need(PEOPLE[0]==(8,4,8,"Mae","NPC_GSC_Mom","BlueHoennPilot.mother"),
         "legacy callback/position drift; legacy GSC artwork not reused")
    raw=maps[8].attrs["@events"][1].attrs
    need([raw["@x"],raw["@y"]]==[10,11] and tuple(HOME_EXIT_X)==(10,11) and HOME_EXIT_Y==11,
         "Hoenn author house source exit changed")
    layout=physical_layout(maps,tiles)
    # A doorway edge must depart from its actual trigger tile, not from the
    # adjacent landing/standing coordinate. The earlier audit only validated
    # those landings and would falsely bypass a removed door when reused here.
    edges={}
    def connect(a,b):
        edges.setdefault(a,[]).append(b)
    connect((7,5,8),(8,10,10))
    connect((8,28,3),(8,10,5))
    connect((8,10,4),(8,28,4))
    for x in (10,11):
        connect((7,x,0),(101,x,19))
        connect((101,x,19),(7,x,0))
    triggers=sorted(edges)
    need(all(open_tile(maps[p[0]],tiles[p[0]],*p[1:]) for p in triggers),"other physical opening trigger obstructed")
    for x in HOME_EXIT_X:
        need(not open_tile(maps[8],tiles[8],x,11) and open_tile(maps[8],tiles[8],x,10),
             "source threshold is not exactly solid beside a safe approach pose")
    dims,cells=table_values(maps[8].attrs["@data"].data,3)
    _,passes=table_values(tiles[8].attrs["@passages"].data)
    _,priorities=table_values(tiles[8].attrs["@priorities"].data)
    w,h,layers=dims
    layout["house_exit_source_layers"]={}
    for x in HOME_EXIT_X:
        ids=[cells[x+w*(11+h*k)] for k in reversed(range(layers))]
        layout["house_exit_source_layers"][x]=[[tile,passes[tile]&15,priorities[tile]] for tile in ids]
    layout["house_exit_attempts"]=[dict(solid_trigger=[2004,x,11],stand=[2004,x,10,2],destination=[2000,5,9])
                                   for x in HOME_EXIT_X]
    layout["open_graph_assumes_owned_player_touch_not_native"]=True
    stands={(8,26,4),(8,4,9)}
    objects={(8,26,3),(8,4,8)}
    exits={(8,x,11) for x in HOME_EXIT_X}
    need(not reachable(START,set(),tiles,maps,edges,objects|exits,exhaust=True).intersection(
        {(7,5,9),(101,10,18),(101,11,18)}),"closed home door has a physical bypass")
    # Only simulate the event after the clock/Mom facts; do not make its wall tile walkable.
    for x in HOME_EXIT_X:
        connect((8,x,10),(7,5,9))
    reachable(START,stands|{(8,10,5),(8,28,4),(7,5,9),(101,10,18),(101,11,18)},tiles,maps,edges,objects|exits)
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


MAP_PATHS=("Data/Map2000.rxdata","Data/Map2004.rxdata","Data/Map2001.rxdata")


def projected_preimage(raw,source,path):
    need(type(raw) is bytes,f"{path} must be immutable projected bytes")
    m=loads(raw)
    fields=("@width","@height","@data")
    need(m.name==source.name=="RPG::Map" and all(m.attrs[k]==source.attrs[k] for k in fields) and
         m.attrs["@events"]=={} and m.attrs["@encounter_list"]==[],f"{path}: not the empty owned Hoenn projection")
    return m


def compose_candidate_maps(maps,tiles,projected,mother):
    layout,source_exit=audited_route(maps,tiles)
    paths=MAP_PATHS
    need(set(projected)==set(paths),"Hoenn composition requires exactly three empty, owned projection inputs")
    outside,inside,route=[projected_preimage(projected[p],maps[i],p) for p,i in zip(paths,(7,8,101))]
    protected=[deepcopy(m.attrs) for m in (outside,inside)]
    append_event(outside,"HN_HouseFromLittleroot",5,8,event_page(warp=(2004,10,10),touch=True))
    append_event(inside,"HN_StairDown",28,3,event_page(warp=(2004,10,5),touch=True))
    append_event(inside,"HN_StairUp",10,4,event_page(warp=(2004,28,4),touch=True))
    for x in HOME_EXIT_X:
        append_event(inside,f"HN_HomeExit_{x}",x,11,page_exit(x))
    append_event(inside,"HN_Clock",26,3,event_page(script=f"{HANDLER}.home_clock"))
    if mother["verified"]:
        append_event(inside,"HN_Mae",4,8,event_page(script=f"{HANDLER}.home_mother",sprite=MOM))
    written=[serialize(m,EVENT_CLASSES) for m in (outside,inside)]
    shapes=[]
    for raw,base in zip(written,protected):
        compiled=loads(raw)
        need(all(compiled.attrs[k]==base[k] for k in base if k!="@events"),"a protected terrain field changed")
        shapes.append(event_shape(compiled))
    a,b=shapes
    need(set(a)=={1} and set(b)==(set(range(1,7)) if mother["verified"] else set(range(1,6))),"unaudited extra house/town events")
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
    actions=[(5,[26,3],"","home_clock")]
    if mother["verified"]:
        actions.append((6,[4,8],MOM,"home_mother"))
    for i,xy,asset,callback in actions:
        p=b[i]
        need(p["at"]==xy and p["trigger"]==0 and not p["through"] and p["graphic"]==asset and
             p["ops"]==[(355,0,[f"{HANDLER}.{callback}"]),(0,0,[])],"unexpected house interaction")
    route=create_route(maps,projected.__getitem__,layout)
    data=dict(zip(paths,(*written,route)))
    events={paths[0]:a,paths[1]:b,paths[2]:event_shape(loads(route))}
    return data,events,dict(marker=MARKER,source_exit_name=source_exit,exact_mom=mother,
        map_sha256=dict(zip(("2000","2004","2001"),map(sha,(*written,route)))),
        owned_event_counts={"2000":len(a),"2004":len(b),"2001":5},layout=layout,
        installed=False,native=False,legitimate_runtime_receipt=False,saves_used=0)


def empty_source_projection_for_test(maps):
    return {p:serialize(clean(maps[i]),EVENT_CLASSES) for p,i in zip(MAP_PATHS,(7,8,101))}


def compose(maps,tiles):
    """Historical read-only audit output; not the stable package entry point."""
    _,_,receipt=compose_candidate_maps(maps,tiles,empty_source_projection_for_test(maps),
                                       mom_art(maps[8].attrs["@events"]))
    return receipt


if __name__=="__main__":
    maps,tiles,_=authored_scope()
    print(json.dumps(compose(maps,tiles),ensure_ascii=False))
