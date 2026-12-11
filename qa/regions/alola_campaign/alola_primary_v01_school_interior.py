"""Compile the two approved Kanto interior floors as an isolated School building candidate."""
from copy import deepcopy
from hashlib import sha256
import json
from struct import pack

from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need, obj
from alola_primary_v01_outskirts_center import KEY as CENTER_KEY, EVIDENCE as CENTER_EVIDENCE, MAP as CENTER
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from registry import reserve, validate
from server.ruby_marshal import RubyData, loads, text
from stage import serialize

KEY="alola:usum:trainers_school_building"
EVIDENCE="qa:alola:school-interior:approved-art-9ff1b388dd3d7870a96fe30ce67738455e38c780"
SCHOOLYARD=6030
MAP=6095
ART="4782c5fdad7685bf45589aa2ec8d3ebeafba8a4ae61056fbb6ee480a25ed224d"
ATLAS="Interior general"
PNG="4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
LOOK="AlolaV01LillieKanto"
WIDTH,HEIGHT,UPPER=34,30,17
FRONT=(26,13)
FRONT_STAND=(26,14)
SIDE=(8,11)
SIDE_STAND=(8,12)
FRONT_IN=(29,13)
FRONT_OUT=(29,14)
SIDE_IN=(4,10)
SIDE_OUT=(3,10)
UP=(29,6)
UP_STAND=(28,6)
DOWN=(27,6+UPPER)
DOWN_STAND=(26,6+UPPER)
MIA=(18,6)
MIA_STAND=(18,7)
EMILY=(13,6+UPPER)
EMILY_STAND=(13,7+UPPER)

def reserve_school(registry, index, files, center_claim):
    """Names a free ID in the QA candidate without changing the real registry."""
    r=deepcopy(registry)
    validate(r)
    need(KEY not in r["maps"] and CENTER_KEY not in r["maps"] and
         MAP not in index and f"map{MAP}.rxdata" not in files,
         "School building candidate collides with the real installed data")
    need(reserve(r,CENTER_KEY,CENTER_EVIDENCE)==CENTER and r["maps"][CENTER_KEY]==center_claim,
         "the earlier Centre candidate was not registered in this QA snapshot")
    need(reserve(r,KEY,EVIDENCE)==MAP and all(r["maps"][k]==v for k,v in registry["maps"].items()),
         "School reservation altered an existing owner")
    return r["maps"][KEY]

def action(eid,name,xy,mid,to,face,guard=None):
    payload=[command(201,0,mid,*to,face,0,indent=int(guard is not None))]
    if guard is not None:
        payload=[command(111,12,guard),*payload,command(412)]
    p=ev(eid,name,xy,[*payload,command(0)],LOOK)
    p.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
    return p

def build_interior(yard_blob, approved, reservation, inside, png, outdoor):
    need(reservation["id"]==MAP and reservation["owner"]=="alola" and
         reservation["state"]=="reserved" and reservation["evidence"]==EVIDENCE,
         "School building has no exclusive temporary reservation")
    raw=approved.replace(b"\r\n",b"\n")
    need(sha256(raw).hexdigest()==ART and sha256(png).hexdigest()==PNG and
         text(inside.attrs["@tileset_name"]).endswith(ATLAS), "Wrong approved interior source")
    j=json.loads(raw)
    need(j["map_id"]==SCHOOLYARD and j["edition_base"]=="Ultra Sun / Ultra Moon" and j["revision"]=="v01" and
         not j["functional_transfers"] and not j["runtime_validated"] and len(j["sectors"])==2,
         "Unexpected school drawing type")
    max_index=(len(inside.attrs["@passages"].data)-20)//2
    room_layers=[[409]*(WIDTH*HEIGHT),[0]*(WIDTH*HEIGHT),[0]*(WIDTH*HEIGHT)]
    for sector,size,offset in zip(j["sectors"],((34,15),(31,13)),(0,UPPER),strict=True):
        w,h=size
        need(tuple(sector["size"])==size and sector["atlas"]==ATLAS and sector["tile_px"]==32 and
             sector["atlas_sha256"]==PNG and len(sector["layers"])==3 and
             all(len(l)==w*h and all(type(i) is int and (i==0 or 384<=i<max_index) for i in l)
                 for l in sector["layers"]), "Wrong approved floor geometry")
        for i in range(3):
            for y in range(h):
                lo=(y+offset)*WIDTH
                room_layers[i][lo:lo+w]=sector["layers"][i][y*w:y*w+w]
    flat=[i for l in room_layers for i in l]
    table=RubyData("Table",pack("<5I",3,WIDTH,HEIGHT,3,len(flat))+pack(f"<{len(flat)}H",*flat))
    audio=obj("AudioFile",name=b"",volume=100,pitch=100)
    room=obj("Map",width=WIDTH,height=HEIGHT,tileset_id=inside.attrs["@id"],
             autoplay_bgm=False,bgm=audio,autoplay_bgs=False,bgs=audio,encounter_list=[],
             encounter_step=30,data=table,events={})
    dry_room=dry(room,inside)
    need(not any(y in (15,16) for x,y in dry_room),"school floors have a walkable bypass")
    open_room=dry_room-{FRONT_OUT,SIDE_OUT,UP,DOWN,MIA,EMILY}
    lower=connected(SIDE_IN,open_room)
    upper=connected(DOWN_STAND,open_room)
    need(not lower&upper and all(y<15 for x,y in lower) and all(y>=UPPER for x,y in upper) and
         {FRONT_IN,UP_STAND,MIA_STAND}<=lower and EMILY_STAND in upper,
         "school stairs and rooms are not separately reachable")
    yard=loads(yard_blob)
    yw,yh,old=layout(yard)
    prior=dict(yard.attrs["@events"])
    old_xy={(e.attrs["@x"],e.attrs["@y"]) for e in prior.values()}
    floor=dry(yard,outdoor)-old_xy-{FRONT,SIDE}
    need((yw,yh)==(36,29) and not ({FRONT,SIDE}&old_xy) and {FRONT_STAND,SIDE_STAND}<=(floor),
         "the approved yard thresholds have changed")
    add_new(yard,{
        2:action(2,"Alola V01: acesso lateral da escola",SIDE,MAP,SIDE_IN,6,b"BlueAlolaV01School.welcomed?"),
        3:action(3,"Alola V01: porta principal da escola",FRONT,MAP,FRONT_IN,8,b"BlueAlolaV01School.announced?"),
    })
    add_new(room,{
        1:action(1,"Alola V01: saída lateral",SIDE_OUT,SCHOOLYARD,SIDE_STAND,2),
        2:action(2,"Alola V01: saída principal",FRONT_OUT,SCHOOLYARD,FRONT_STAND,2,b"BlueAlolaV01School.announced?"),
        3:action(3,"Alola V01: subir escadas",UP,MAP,DOWN_STAND,4,b"BlueAlolaV01School.announced?"),
        4:action(4,"Alola V01: descer escadas",DOWN,MAP,UP_STAND,4),
    })
    bs1,bs2=(serialize(m,extra_classes=CLASSES) for m in (yard,room))
    y,r=loads(bs1),loads(bs2)
    need(y==yard and r==room and layout(y)==(yw,yh,old) and
         layout(r)==(WIDTH,HEIGHT,[tuple(l) for l in room_layers]) and
         all(prior[i]==e for i,e in y.attrs["@events"].items() if i in prior),
         "School staging overwrote the approved exterior or prior events")
    return bs1,bs2,{"side_to_mia":path(SIDE_IN,MIA_STAND,open_room),
                   "mia_to_stairs":path(MIA_STAND,UP_STAND,open_room),
                   "stairs_to_emily":path(DOWN_STAND,EMILY_STAND,open_room),
                   "stairs_to_front":path(UP_STAND,FRONT_IN,open_room)}
