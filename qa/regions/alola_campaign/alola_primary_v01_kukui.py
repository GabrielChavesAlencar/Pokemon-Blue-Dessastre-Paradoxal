"""Source-only stage for the pre-festival Route 1 capture tutorial."""
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_primary_v01_zones import grass_cells
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

def wire_kukui(blob, town_blob, sheet):
    m=loads(blob)
    town=loads(town_blob)
    before=dict(m.attrs["@events"])
    original=layout(m)
    need(original[:2]==(68,65) and sorted(before)==[1,2,3,4,101,102] and
         layout(town)[:2]==(40,38) and sorted(town.attrs["@events"])==[1,2,3,4,5,6],
         "wrong Route 1 or Iki revision")
    occupied=lambda o:{(e.attrs["@x"],e.attrs["@y"]) for e in o.attrs["@events"].values()}
    approach,actor,grass=(47,8),(48,8),(49,8)
    field=dry(m,sheet)-occupied(m)
    certified=grass_cells(m,sheet)
    need({approach,actor,grass}<=field and grass in certified and actor not in certified,
         "tutorial scene not beside eastern grass")
    need(len(path((42,37),approach,field-{actor}))==40,"home approach drifted")
    ook=path((17,2),(30,36),dry(town,sheet)-occupied(town))
    route=path((8,4),approach,field-{actor})
    walk=[[d,6000,x,y,0] for d,x,y in ook]+[[2,6010,8,4,2]]+[[d,6010,x,y,0] for d,x,y in route]
    need(len(walk) in range(30,146),"tutorial itinerary is implausible")
    tutor=ev(5,"Alola V01: Kukui e a captura",actor,
             [command(355,b"BlueAlolaV01KukuiTutorial.interact"),command(0)],"AlolaV01KukuiKanto")
    tutor.attrs["@pages"][0].attrs["@graphic"].attrs["@direction"]=4
    add_new(m,{5:tutor})
    raw=serialize(m,extra_classes=CLASSES)
    after=loads(raw)
    need(after==m and layout(after)==original and all(after.attrs["@events"][i]==e for i,e in before.items()),
         "tutorial changed geometry or proven events")
    route_back=path(approach,(8,4),field-{actor})
    town_back=path((30,36),(17,2),dry(town,sheet)-occupied(town))
    back=[[d,6010,x,y,0] for d,x,y in route_back]+[[8,6000,30,36,8]]+[[d,6000,x,y,0] for d,x,y in town_back]
    need(len(back) in range(30,146),"festival return itinerary is implausible")
    return raw,walk,back
