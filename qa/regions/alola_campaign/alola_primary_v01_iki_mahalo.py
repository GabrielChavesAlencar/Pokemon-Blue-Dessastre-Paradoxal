"""Compile the approved Route 1/Iki/Mahalo access seams for QA.

No installer, production campaign, save or engine operations.
Story events are a next stage after the native transit proof.
"""
from alola_primary_v01_opening import add_new, dry, layout, need, obj
from alola_route01_primary_home import CLASSES, transfer_event
from alola_route01_primary_starter import path, route_floor
from alola_primary_v01_iki_mahalo_art import verified_matrix
from server.ruby_marshal import loads
from stage import serialize
from struct import pack
from server.ruby_marshal import RubyData

GUARD = b"BlueAlolaPrimaryV01IkiTransit.allowed?"
# ID, edge, local pad, incoming direction, destination MapID and landing.
PAIR = (
    (6010,4,(8,3),(8,4),8,6000,(30,36),8,"Rota 1 e Iki"),
    (6000,1,(30,37),(30,36),2,6010,(8,4),2,"Rota 1 e Iki"),
    (6000,2,(17,0),(17,1),8,6028,(12,37),8,"Iki e Mahalo"),
    (6028,1,(12,38),(12,37),2,6000,(17,1),2,"Iki e Mahalo"),
    (6028,2,(12,0),(12,1),8,6028,(41,37),8,"setores de Mahalo"),
    (6028,3,(41,38),(41,37),2,6028,(12,1),2,"setores de Mahalo"),
)
VECTORS = {8:(0,-1),2:(0,1)}

def event(idx, at, target, arrival, facing, label):
    e = transfer_event(at, (target,*arrival), facing)
    e.attrs.update({"@id":idx,"@name":("Alola V01: passagem entre "+label).encode("ascii")})
    page = e.attrs["@pages"][0].attrs
    transfer,end=page["@list"]
    transfer.attrs["@indent"]=1
    page["@list"]=[
        obj("EventCommand",code=111,indent=0,parameters=[12,GUARD]),transfer,
        obj("EventCommand",code=412,indent=0,parameters=[]),end
    ]
    return e

def native_empty(matrix, slot):
    w,h=matrix["size"]
    data=[t for layer in matrix["layers"] for t in layer]
    audio=obj("AudioFile",name=b"",volume=100,pitch=100)
    tiledata=RubyData("Table",pack("<5I",3,w,h,3,len(data))+pack(f"<{len(data)}H",*data))
    return obj("Map",width=w,height=h,tileset_id=slot,autoplay_bgm=False,bgm=audio,
               autoplay_bgs=False,bgs=audio,encounter_list=[],encounter_step=30,data=tiledata,events={})


def wire(route_raw,sheet,registry):
    maps=registry["maps"]
    for map_id,role in ((6010,"route_01"),(6000,"iki_town"),(6028,"mahalo_trail"),(6029,"ruins_of_conflict")):
        key="alola:usum:"+role
        rows=[k for k,v in maps.items() if v["id"]==map_id]
        need(rows==[key] and maps[key]["owner"]=="alola" and maps[key]["state"]=="reserved",role+" owner mismatch")
    data={6010:loads(route_raw)}
    attrs=data[6010].attrs
    slot=attrs["@tileset_id"]
    need(slot==sheet.attrs["@id"],"wrong native sheet slot")
    for mid in (6000,6028):
        data[mid]=native_empty(verified_matrix(mid),slot)
    need((attrs["@width"],attrs["@height"])==(68,65)
         and sorted(attrs["@events"])==[1,2,3,101,102],"wrong Route 1 opening revision")
    before=dict(attrs["@events"])
    rfloor=route_floor(sheet)
    floor={6010:rfloor,**{m:dry(data[m],sheet) for m in (6000,6028)}}
    for mid,idx,at,pad,enter,other,landing,face,label in PAIR:
        v=VECTORS[enter]
        need(at==(pad[0]+v[0],pad[1]+v[1]) and pad in floor[mid] and landing in floor[other],
             f"Map{mid} {at}: invalid facing or dry pad")
        add_new(data[mid],{idx:event(idx,at,other,landing,face,label)})
    path((8,4),(8,6),rfloor-{(8,3)})
    path((30,36),(17,1),floor[6000])
    path((12,37),(12,1),floor[6028])
    path((41,37),(41,20),floor[6028])
    need(all(data[6010].attrs["@events"][k]==v for k,v in before.items()),"opening actors changed")
    need(not any(e.attrs["@x"]==41 and e.attrs["@y"]==0 for e in data[6028].attrs["@events"].values()),
         "Ruins unexpectedly opened")
    out={m:serialize(o,extra_classes=CLASSES) for m,o in data.items()}
    for m,o in data.items():
        need(loads(out[m])==o,"seam compilation changed native bytes")
    for mid in (6000,6028):
        need(layout(loads(out[mid]))[2]==[tuple(l) for l in verified_matrix(mid)["layers"]],
             f"Map{mid} visual layers changed")
    walks=[]
    def leg(start, end, mid):
        for direction,x,y in path(start,end,floor[mid]):
            walks.append([direction,mid,x,y,0])
    def crossing(index):
        mid,idx,at,pad,enter,other,landing,face,label=PAIR[index]
        walks.append([enter,other,*landing,face])
    crossing(0)
    leg((30,36),(17,1),6000)
    crossing(2)
    leg((12,37),(12,1),6028)
    crossing(4)
    leg((41,37),(41,1),6028)
    # The Ruins threshold has no event and no mounted destination.
    walks.append([8,6028,41,0,0])
    walks.append([2,6028,41,1,0])
    leg((41,1),(41,37),6028)
    crossing(5)
    leg((12,1),(12,37),6028)
    crossing(3)
    leg((17,1),(30,36),6000)
    crossing(1)
    return out, walks
