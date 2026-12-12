"""Attach the second den to the authored east marker, without changing tiles."""
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_primary_v01_verdant_gallery import DEN
from alola_primary_v01_verdant_first_den import FACE as FIRST_FACE
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

ID=3
FACE=(23,5)
SOUTH=(23,7)
TRIGGER=(23,6)
NAME="Alola V01: Segundo esconderijo de Verdant"
SPRITE="AlolaV01KukuiKanto"

def mount(blob,sheet):
    gallery=loads(blob)
    geometry=layout(gallery)
    prior=dict(gallery.attrs["@events"])
    floor=dry(gallery,sheet)-{FIRST_FACE,(15,28)}
    need(geometry[:2]==(36,29) and set(prior)=={1,2} and not gallery.attrs["@encounter_list"] and
         geometry[2][2][FACE[1]*36+FACE[0]]==549 and {DEN,SOUTH,TRIGGER,FACE}<=floor,
         "second den must use the authored marker and have a dry approach")
    leg=path(DEN,SOUTH,floor-{FACE,TRIGGER})
    actor=ev(ID,NAME,FACE,[command(0)],SPRITE)
    actor.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
    add_new(gallery,{ID:actor})
    out=serialize(gallery,extra_classes=CLASSES)
    check=loads(out)
    need(check==gallery and layout(check)==geometry and all(check.attrs["@events"][k]==e for k,e in prior.items()),
         "second den changed any earlier map or event")
    return out,leg
