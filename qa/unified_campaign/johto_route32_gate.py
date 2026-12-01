"""Mount the existing authorized Violet south gate on the disposable Johto QA overlay."""
from copy import deepcopy

from qa.unified_campaign import johto_violet_corridor as geometry
from server.ruby_marshal import loads

ROUTE = "JOHTO_ROUTE_32"
CITY = geometry.VIOLET
GATE, ARRIVAL, TURN, WAYPOINT = (42,44), (7,3), 6, (12,5)
RETURN_TRIGGER, RETURN_LANDING = (6,3), (42,43)
OLD_BORDER = ((28,48),(29,48))
REQUIRE = geometry.require


def bypass_row(pbs,city,route):
    """Exact author row; never replace a similar source edge or mutate the input."""
    old=f"{city},South,0,{route},North,0"
    REQUIRE(pbs.count(old)==1 and sum({int(r.split(",")[i]) for i in (0,3)}=={city,route}
                                    for r in pbs)==1,
            "A borda sem bloqueio Violet–R32 não corresponde à fonte homologada.")
    return [r for r in pbs if r!=old]


def mount(payload,runtime,pbs,tools):
    city,route=runtime[CITY],runtime[ROUTE]
    classes,page,_,ruby,marshal,_=tools
    def key(mid):return f"Data/Map{mid:03d}.rxdata"
    originals={i:loads(payload[key(i)]) for i in (city,route)}
    worlds=deepcopy(originals)
    tiles=loads(payload["Data/Tilesets.rxdata"])
    grounds={}
    for i,w in worlds.items():
        clean=deepcopy(w)
        clean.attrs["@events"]={}
        grounds[i]=geometry.Ground(clean,tiles)
    g,r=grounds[city],grounds[route]
    REQUIRE((g.shape,r.shape)==((70,49),(54,75)) and
            geometry.tile_stack(g,GATE)==(678,124) and
            geometry.tile_stack(r,ARRIVAL)==geometry.tile_stack(r,RETURN_TRIGGER)==(96,),
            "Fachada/trilha genuína não corresponde ao gate Stage visual.")
    REQUIRE(all(geometry.allows(g,p,1) and geometry.allows(r,(p[0],0),8)
                for p in OLD_BORDER),
            "Os dois passos históricos de contorno precisam nova auditoria.")
    trimmed=bypass_row(pbs,city,route)
    steps=[]
    legs=[(city,a,b) for a,b in (((37,17),OLD_BORDER[0]),OLD_BORDER,
            (OLD_BORDER[1],GATE),(GATE,(32,31)),((32,31),GATE),
            (RETURN_LANDING,(58,38)))] + [(route,ARRIVAL,WAYPOINT),(route,WAYPOINT,RETURN_TRIGGER)]
    for i,a,b in legs:
        surface=grounds[i]
        blocked={(e.attrs["@x"],e.attrs["@y"]) for e in originals[i].attrs["@events"].values()}
        blocked.add(GATE if i==city else RETURN_TRIGGER)
        steps.append(geometry.distance(surface,a,b,blocked))
    REQUIRE(all(type(n) is int and n>0 for n in steps),
            "O gate e a faixa QA não podem ser alcançados e devolvidos a pé.")
    event_records=[]
    for src,threshold,dst,arrive in ((city,GATE,route,ARRIVAL),
                                     (route,RETURN_TRIGGER,city,RETURN_LANDING)):
        w=worlds[src]
        existing=w.attrs["@events"]
        REQUIRE(all((e.attrs["@x"],e.attrs["@y"])!=threshold for e in existing.values()),
                "O evento do gate sobrescreveria outro evento.")
        eid=max(existing,default=0)+1
        if src==city:
            call=f"BlueJohtoPilot.violet_south_gate({dst}, {arrive[0]}, {arrive[1]}, {TURN})"
            branch=page(script=call,touch=True)
        else:
            branch=page(warp=(dst,*arrive),touch=True)
        e=ruby("RPG::Event",id=eid,x=threshold[0],y=threshold[1],
               name=(b"JH_VIOLET_ROUTE32" if src==city else b"JH_ROUTE32_VIOLET"),pages=[branch])
        existing[eid]=e
        data=marshal(w,classes)
        REQUIRE(loads(data)==w and {**w.attrs,"@events":{}}=={**originals[src].attrs,"@events":{}},
                "O gate alterou a geometria original ou perdeu um evento.")
        payload[key(src)]=data
        event_records.append({"source":src,"event":eid,"threshold":list(threshold),
                              "destination":dst,"arrival":list(arrive)})
    return {"gate":event_records[0],"return":event_records[1],"waypoint":[route,*WAYPOINT],
            "bypass":[[city,*p] for p in OLD_BORDER],"static_steps":steps},trimmed
