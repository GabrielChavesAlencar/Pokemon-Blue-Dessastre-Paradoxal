"""Add guests for the two Wela dance comparisons without modifying the arena."""
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_route01_primary_home import CLASSES
from server.ruby_marshal import loads
from stage import serialize

GUESTS={15:("Caminhante David",(51,6),"NPC_USUM_Hiker"),
        16:("Marowak Totem da terceira dança",(51,8),"object_MAROWAK_1")}

def mount(blob,tiles):
    m=loads(blob)
    old=dict(m.attrs["@events"])
    g=layout(m)
    need(g[:2]==(62,62) and set(old)==set(range(1,15)) and
         {v[1] for v in GUESTS.values()}<=dry(m,tiles),
         "Wela expected the approved summit and dancers")
    new={}
    for eid,(name,p,sprite) in GUESTS.items():
        obj=ev(eid,"Alola V01: "+name,p,[command(0)],sprite,through=True)
        obj.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
        new[eid]=obj
    add_new(m,new)
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and g==layout(m) and all(m.attrs["@events"][i]==e for i,e in old.items()),
         "Wela trial guests changed the summit's earlier events")
    return out
