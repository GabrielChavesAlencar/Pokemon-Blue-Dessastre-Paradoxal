"""Reviewed event-only continuation of the disposable Windows QA overlay."""
from collections import deque

from qa.unified_campaign.johto_author_r29_gate import Ground, require
from server.ruby_marshal import loads

ROUTE, VIOLET = "JOHTO_ROUTE_31", "JOHTO_VIOLET_CITY"
BORDER_ROUTE, BORDER_VIOLET, TOWER_OUTSIDE = (0,32), (69,38), (37,16)
SOUTH_WAYPOINT = (44,59)
# Order is east-to-west toward Violet, then the reverse. Each transition is
# local to a single exterior map, at the author's visible built structure.
ORDER = (
    (ROUTE, (35,35), (33,36), 4, "JH_R31_STAIRS_WEST"),
    (ROUTE, (11,32), (5,32), 4, "JH_R31_GATE_WEST"),
    (VIOLET, (63,38), (57,38), 4, "JH_VIOLET_GATE_WEST"),
    (VIOLET, (58,38), (64,38), 6, "JH_VIOLET_GATE_EAST"),
    (ROUTE, (6,32), (12,32), 6, "JH_R31_GATE_EAST"),
    (ROUTE, (34,36), (36,35), 6, "JH_R31_STAIRS_EAST"),
)
MOVEMENT = ((0,1,1),(-1,0,2),(1,0,4),(0,-1,8))


def tile_stack(g, point):
    x,y=point
    index=y*g.width+x
    return tuple(g.cells[index+g.width*g.height*z] for z in (2,1,0)
                 if g.cells[index+g.width*g.height*z])


def allows(g, point, bit):
    x,y=point
    if not (0<=x<g.width and 0<=y<g.height):
        return False
    layers=tile_stack(g,point)
    # Strict dry ground subset. As in the pinned Game_Map#playerPassable?,
    # only the first valid priority-zero layer defines the effective surface.
    if next((g.terrain[i] for i in layers if g.terrain[i]),0) not in (0,2):
        return False
    for i in layers:
        if g.flags[i]&bit or g.flags[i]&15==15:
            return False
        if g.priorities[i]==0:
            return True
    return False


def distance(g, start, end, blocked=()):
    if not allows(g,start,0) or not allows(g,end,0):
        return None
    todo=deque([(start,0)]); used={start}
    while todo:
        (x,y),n=todo.popleft()
        if (x,y)==end:
            return n
        for dx,dy,bit in MOVEMENT:
            p=(x+dx,y+dy)
            if p in used or (p in blocked and p!=end):
                continue
            if allows(g,(x,y),bit) and allows(g,p,8//bit):
                used.add(p)
                todo.append((p,n+1))
    return None


def audit(worlds, tiles):
    r,v=(Ground(worlds[name],tiles) for name in (ROUTE,VIOLET))
    require(r.shape==(73,63) and v.shape==(70,49),
            "Geometria de Rota 31/Violet não corresponde à revisão.")
    # Check the actual staircase overlay, the paired facades and the
    # exterior doorstep. These are not invented warp positions.
    for g,p,ids in ((r,(35,35),(775,440)),(r,(34,36),(775,440)),
                    (r,(11,32),(1982,96)),(r,(6,32),(1977,96)),
                    (v,(63,38),(1982,96)),(v,(58,38),(1977,96)),
                    (v,TOWER_OUTSIDE,(1740,96))):
        require(tile_stack(g,p)==ids,"Tile de escada/posto/torre mudou.")
    require([(r.cells[(31+i)*r.width],v.cells[(37+i)*v.width+69]) for i in range(3)] ==
            [(116,116),(96,96),(124,124)],"A assinatura de três tiles da borda mudou.")
    require(distance(r,SOUTH_WAYPOINT,BORDER_ROUTE) is None and
            distance(v,BORDER_VIOLET,TOWER_OUTSIDE) is None,
            "O circuito original mudou; reavalie a necessidade de gates locais.")
    route_stops={(35,35),(11,32),(6,32),(34,36)}
    city_stops={(63,38),(58,38)}
    legs = ((r,SOUTH_WAYPOINT,(35,35),route_stops),
            (r,(33,36),(11,32),route_stops),(r,(5,32),BORDER_ROUTE,route_stops),
            (v,BORDER_VIOLET,(63,38),city_stops),(v,(57,38),TOWER_OUTSIDE,city_stops),
            (v,TOWER_OUTSIDE,(58,38),city_stops),(v,(64,38),BORDER_VIOLET,city_stops),
            (r,BORDER_ROUTE,(6,32),route_stops),(r,(12,32),(34,36),route_stops),
            (r,(36,35),SOUTH_WAYPOINT,route_stops))
    steps=[distance(g,a,b,denied) for g,a,b,denied in legs]
    require(all(type(n) is int and n>0 for n in steps),
            "Trecho seco bloqueado na ida/volta desta prévia.")
    return steps


def prepare(payload, runtime, event_tools):
    allowed, page, _, ruby, freeze, _ = event_tools
    ids={name:runtime[name] for name in (ROUTE,VIOLET)}
    require(len(set(ids.values()))==2,"O corredor não pode reutilizar MapID.")
    fn={k:f"Data/Map{mid:03d}.rxdata" for k,mid in ids.items()}
    maps={k:loads(payload[p]) for k,p in fn.items()}
    tiles=loads(payload["Data/Tilesets.rxdata"])
    steps=audit(maps,tiles)
    require(not any(target in {x[1] for x in ORDER if x[0]==key}
                    for key,_,target,_,_ in ORDER),"A chegada não pode acionar outro gatilho.")
    doors=[]
    for key,threshold,arrive,face,name in ORDER:
        world=maps[key]
        events=world.attrs["@events"]
        number=len(events)+1
        mid=ids[key]
        p=page(warp=(mid,*arrive),touch=True)
        p.attrs["@list"][0].attrs["@parameters"][4]=face
        events[number]=ruby("RPG::Event",id=number,name=name.encode("ascii"),
                            x=threshold[0],y=threshold[1],pages=[p])
        doors.append({"source":mid,"event":number,"threshold":list(threshold),
                      "destination":mid,"arrival":list(arrive)})
    for key in (ROUTE,VIOLET):
        world=maps[key]
        raw=freeze(world,allowed)
        decoded=loads(raw)
        require(decoded==world,"O Marshal alterou a geometria ou a sequência de eventos.")
        payload[fn[key]]=raw
    return ({"doors":doors,"route_border":[ids[ROUTE],*BORDER_ROUTE],
             "violet_border":[ids[VIOLET],*BORDER_VIOLET],
             "tower":[ids[VIOLET],*TOWER_OUTSIDE],"static_steps":steps},
            f"{ids[VIOLET]},East,6,{ids[ROUTE]},West,0")
