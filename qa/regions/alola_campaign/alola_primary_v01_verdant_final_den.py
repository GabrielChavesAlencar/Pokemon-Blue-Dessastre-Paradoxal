"""Attach the last den to the approved marker; keep the Totem and return closed."""
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_primary_v01_verdant_skull import BANK
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

ID=6
FACE=(29,21)
STAND=(29,22)
NAME="Alola V01: Ultimo esconderijo de Verdant"
CALL=b"BlueAlolaV01VerdantFinalDen.interact"
SPRITE="AlolaV01KukuiKanto"

def mount(blob,sheet):
    gallery=loads(blob)
    prior=dict(gallery.attrs["@events"])
    geometry=layout(gallery)
    floor=dry(gallery,sheet)
    need(geometry[:2]==(36,29) and set(prior)=={1,2,3,4,5} and not gallery.attrs["@encounter_list"] and
         geometry[2][2][FACE[1]*36+FACE[0]]==549 and {BANK,STAND,FACE}<=floor,
         "final den requires authentic Skull predecessor and approved den art")
    occupied={(e.attrs["@x"],e.attrs["@y"]) for e in prior.values()}
    leg=path(BANK,STAND,floor-occupied-{FACE})
    need(len(leg)>0,"no native path to the final den")
    actor=ev(ID,NAME,FACE,[command(355,CALL),command(0)],SPRITE)
    actor.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
    add_new(gallery,{ID:actor})
    out=serialize(gallery,extra_classes=CLASSES)
    check=loads(out)
    need(check==gallery and layout(check)==geometry and all(check.attrs["@events"][k]==e for k,e in prior.items()),
         "final den mutates earlier stage assets")
    return out,leg
