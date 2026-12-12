"""Bind the dialogue-only Ultra Recon scene to the approved north Route 2 walk."""
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

WEST=(1,19)
APPROACH=(21,11)
TRIGGER=(21,10)
NORTH=(34,3)
BLOCK=(15,16)
ACTORS={23:((20,9),"AlolaV01KukuiKanto"),24:((22,9),"AlolaV01LillieKanto")}
ACTIVE_BAND={(x,10) for x in range(16,39)}

def mount(blob,sheet):
    route=loads(blob)
    geo=layout(route)
    before=dict(route.attrs["@events"])
    need(geo[:2]==(40,36) and set(before)=={1,20,21,22},"Route 2 predecessor not proven")
    floor=dry(route,sheet)-{BLOCK}
    need({WEST,APPROACH,TRIGGER,NORTH,*[pt for pt,_ in ACTORS.values()]}<=floor and
         NORTH not in connected(WEST,floor-ACTIVE_BAND),"Route 2 dry bypass avoids the Squad scene")
    marks={i:ev(i,f"Alola V01: Ultra Recon Squad {i-22}",xy,[command(0)],sprite,
                through=True,repeats=False) for i,(xy,sprite) in ACTORS.items()}
    add_new(route,marks)
    legs={"approach":path(WEST,APPROACH,floor-ACTIVE_BAND),
          "north":path(TRIGGER,NORTH,floor),
          "back":path(NORTH,APPROACH,floor)}
    out=serialize(route,extra_classes=CLASSES)
    final=loads(out)
    need(final==route and layout(final)==geo and
         all(final.attrs["@events"][i]==v for i,v in before.items()) and
         set(final.attrs["@events"])=={1,20,21,22,23,24},"Recon overwrote prior Route 2 content")
    return out,legs
