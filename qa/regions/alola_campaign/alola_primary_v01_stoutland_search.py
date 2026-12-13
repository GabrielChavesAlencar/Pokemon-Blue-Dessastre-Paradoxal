"""Ranch hidden pickups; the approved terrain is not changed."""
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_primary_v01_paniola_story import MALLOW,MALLOW_STAND,RANCH_EDGE
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

ROWS={
   3:("REPEL",(18,18),(18,17),2),
   4:("MOOMOOMILK",(20,12),(20,13),8),
   5:("FRESHWATER",(6,14),(7,14),4),
}
DIRECTIONS={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}

def mount(blob,sheet):
    m=loads(blob)
    g=layout(m)
    prior=dict(m.attrs["@events"])
    need(g[:2]==(56,38) and set(prior)=={1,2},"wrong Ranch for the Stoutland scent course")
    floor=dry(m,sheet)-{MALLOW,RANCH_EDGE}
    legs={}
    at=MALLOW_STAND
    for id,(item,tile,stand,face) in ROWS.items():
        dx,dy=DIRECTIONS[face]
        need({tile,stand}<=floor and (stand[0]+dx,stand[1]+dy)==tile,
             "hidden Ranch item must touch its approved approach")
        add_new(m,{id:ev(id,"Alola V01: HiddenItem "+item,tile,
             [command(355,f"BlueAlolaV01StoutlandSearch.truffle({id})".encode("ascii")),command(0)],
             repeats=False)})
        legs[str(id)]=path(at,stand,floor)
        at=stand
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and layout(m)==g and all(m.attrs["@events"][i]==v for i,v in prior.items()),
        "Stoutland changed earlier actors or terrain")
    return out,legs
