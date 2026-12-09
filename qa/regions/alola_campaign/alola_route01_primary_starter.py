"""Persist the existing starter event role on the approved primary Route 1A."""
from collections import deque
from struct import unpack_from
from alola_route01_primary import WIDTH, HEIGHT, compose, require
from alola_route01_primary_home import CLASSES, ROUTE, ROUTE_WALK, obj
from server.ruby_marshal import loads
from stage import serialize

SITE, OFFER, EVENT_ID = (14, 11), (14, 10), 3
ACTOR = b"Alola QA - inicial na Rota 1"
DIRECTIONS = {(0,1):2, (-1,0):4, (1,0):6, (0,-1):8}


def path(start, end, floor):
    require(start in floor and end in floor, f"route point not passable: {start} -> {end}")
    prev, todo = {start:None}, deque([start])
    while todo and end not in prev:
        x,y = todo.popleft()
        for dx,dy in DIRECTIONS:
            q=(x+dx,y+dy)
            if q in floor and q not in prev:
                prev[q]=(x,y)
                todo.append(q)
    require(end in prev, "starter approach is disconnected")
    seq=[end]
    while seq[-1]!=start:
        seq.append(prev[seq[-1]])
    pts=seq[::-1]
    return [(DIRECTIONS[b[0]-a[0],b[1]-a[1]],*b) for a,b in zip(pts,pts[1:])]


def route_floor(palette):
    layers=compose()
    passages,priors,terrains=(palette.attrs[k].data for k in
                              ("@passages","@priorities","@terrain_tags"))
    def dry(x,y):
        for p in layers:
            t=p[x+y*WIDTH]
            if not t:
                continue
            passage,pri,terrain=(unpack_from("<H",tbl,20+2*t)[0] for tbl in
                                 (passages,priors,terrains))
            if passage&15 or pri>=3 or terrain in (5,6,7,8,9):
                return False
        return True
    return {(x,y) for x in range(1,WIDTH-1) for y in range(1,HEIGHT-1) if dry(x,y)}


def starter_event():
    condition=obj("Event::Page::Condition", switch1_valid=False,switch2_valid=False,
                  variable_valid=False,self_switch_valid=False,switch1_id=1,switch2_id=1,
                  variable_id=1,variable_value=0,self_switch_ch=b"A")
    graphic=obj("Event::Page::Graphic",tile_id=0,character_name=b"Object ball",
                character_hue=0,direction=2,pattern=0,opacity=255,blend_type=0)
    move=obj("MoveRoute",repeat=True,skippable=False,list=[obj("MoveCommand",code=0,parameters=[])])
    page=obj("Event::Page",condition=condition,graphic=graphic,move_type=0,
             move_speed=3,move_frequency=3,move_route=move,walk_anime=True,step_anime=False,
             direction_fix=True,through=False,always_on_top=False,trigger=0,
             list=[obj("EventCommand",code=355,indent=0,parameters=[b"AlolaStarterEvent.run_primary"]),
                   obj("EventCommand",code=0,indent=0,parameters=[])])
    return obj("Event",id=EVENT_ID,name=ACTOR,x=OFFER[0],y=OFFER[1],pages=[page])


def wire_starter(route_blob):
    m=loads(route_blob)
    events=m.attrs["@events"]
    require((m.attrs["@width"],m.attrs["@height"])==(WIDTH,HEIGHT) and
            list(events)==[1], "expected only the migrated home door; never overwrite")
    door=events[1].attrs
    require((door["@x"],door["@y"])==(42,36), "wrong door")
    events[EVENT_ID]=starter_event()
    return serialize(m,extra_classes=CLASSES)
