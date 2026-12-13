"""Stage only the post-clear Recon scene in the approved Verdant gallery."""
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_primary_v01_verdant_chamber import DOOR, FRONT, GALLERY
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

WALK=(20,6)
EXIT=(15,27)
STEPS={(19,5),(21,5),WALK}
ACTORS={8:((19,7),"AlolaV01KukuiKanto"),9:((21,7),"AlolaV01LillieKanto")}

def mount(blob,sheet):
    room=loads(blob)
    art=layout(room)
    prior=dict(room.attrs["@events"])
    floor=dry(room,sheet)
    need(art[:2]==(36,29) and set(prior)==set(range(1,8)) and not room.attrs["@encounter_list"] and
         {DOOR,FRONT,EXIT,*STEPS,*[pt for pt,_ in ACTORS.values()]}<=floor and
         all((e.attrs["@x"],e.attrs["@y"]) not in STEPS for e in prior.values()),
         "post-trial Recon needs the exact cleared gallery and a walk from the chamber")
    # In a map with the proved overpass, a 2D shortest path may cross levels.
    blocked={(e.attrs["@x"],e.attrs["@y"]) for e in prior.values()}
    scene=path(FRONT,WALK,floor-blocked)
    # Avoid the bridge's false north/south floor edges when routing to the exit.
    bridge={(x,15) for x in range(6,20)}
    traversable=floor-blocked-bridge
    leg=path(WALK,EXIT,traversable)
    ret=path(EXIT,FRONT,traversable)
    legs={"scene":scene,"to-exit":leg,"from-exit":ret}
    marks={i:ev(i,f"Alola V01: Recon de Verdant {i-7}",pt,[command(0)],sprite,
                through=True,repeats=False) for i,(pt,sprite) in ACTORS.items()}
    add_new(room,marks)
    out=serialize(room,extra_classes=CLASSES)
    check=loads(out)
    need(check==room and layout(check)==art and all(check.attrs["@events"][k]==v for k,v in prior.items()) and
         set(check.attrs["@events"])==set(range(1,10)),
         "post-trial Recon altered an earlier event or the approved geometry")
    return out,legs
