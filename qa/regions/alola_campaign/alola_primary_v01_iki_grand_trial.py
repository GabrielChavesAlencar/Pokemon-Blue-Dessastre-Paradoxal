"""Stage Hala's grand-trial actors on the approved Iki platform."""
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

ENTRANCE=(30,36)
ACTORS={
    7:((17,11),(17,12),"Grande Desafio de Hala","AlolaV01HalaKanto",b"BlueAlolaV01IkiGrandTrial.meet_hala"),
    8:((19,12),(19,13),"Kukui apos Hala","AlolaV01IkiKukuiKanto",b"BlueAlolaV01IkiGrandTrial.meet_kukui"),
}

def page(eid,title,at,script,sprite):
    first=ev(eid,title,at,[command(0)],through=True)
    active=ev(eid,title,at,[command(355,script),command(0)],sprite).attrs["@pages"][0]
    active.attrs["@condition"].attrs["@self_switch_valid"]=True
    if eid==7:
        active.attrs["@graphic"].attrs["@character_hue"]=40
    first.attrs["@pages"].append(active)
    return first

def mount(blob,outside):
    m=loads(blob)
    old=loads(blob)
    geom=layout(m)
    event=m.attrs["@events"]
    need(geom[:2]==(40,38) and set(event)==set(range(1,7)) and m.attrs["@tileset_id"]==outside.attrs["@id"],
         "Iki Grand Trial requires the approved prologue town")
    before=old.attrs["@events"]
    drycells=dry(m,outside)
    tiles={r[0] for r in ACTORS.values()}
    near={r[1] for r in ACTORS.values()}
    need(tiles|near<=drycells and all(geom[2][0][y*40+x]==1594 for x,y in tiles|near),
         "the Grand Trial moved off the approved wooden stage")
    safe=drycells-tiles
    need(connected(ENTRANCE,safe)==connected(ENTRANCE,drycells)-tiles,"trial actors cut off Iki")
    for i in range(3,7):
        e=event[i]
        at=e.attrs["@x"],e.attrs["@y"]
        hidden=ev(i,"",at,[command(0)],through=True).attrs["@pages"][0]
        hidden.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"D"})
        e.attrs["@pages"].append(hidden)
    for i,(at,_,role,sprite,script) in ACTORS.items():
        add_new(m,{i:page(i,"Alola V01: "+role,at,script,sprite)})
    wire=serialize(m,extra_classes=CLASSES)
    need(loads(wire)==m and layout(m)==geom and all(event[i]==before[i] for i in (1,2)) and
         all(event[i].attrs["@pages"][:-1]==before[i].attrs["@pages"] for i in range(3,7)),
         "trial modified prior Iki event behavior")
    return wire,{
      "to-hala":path(ENTRANCE,ACTORS[7][1],safe),
      "to-kukui":path(ACTORS[7][1],ACTORS[8][1],safe),
    }
