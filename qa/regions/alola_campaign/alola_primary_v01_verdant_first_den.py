"""Mount the first den at the authored opening in the proved Verdant gallery."""
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_primary_v01_verdant_gallery import DEN,V_STAND
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

ID=2
FACE=(7,8)
NAME="Alola V01: Primeiro esconderijo de Verdant"
CALL=b"BlueAlolaV01VerdantFirstDen.interact"
SPRITE="AlolaV01KukuiKanto"

def mount(blob,sheet):
    gallery=loads(blob)
    baseline=layout(gallery)
    prior=dict(gallery.attrs["@events"])
    floor=dry(gallery,sheet)
    need(baseline[:2]==(36,29) and set(prior)=={1} and not gallery.attrs["@encounter_list"] and
         baseline[2][2][FACE[1]*36+FACE[0]]==549 and {V_STAND,DEN,FACE}<=floor,
         "first den must be attached to the original authored den marker")
    actor=ev(ID,NAME,FACE,[command(355,CALL),command(0)],SPRITE)
    actor.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
    add_new(gallery,{ID:actor})
    out=serialize(gallery,extra_classes=CLASSES)
    reread=loads(out)
    need(reread==gallery and layout(reread)==baseline and reread.attrs["@events"][1]==prior[1],
         "first den changed approved geometry or the locked exit")
    return out,path(V_STAND,DEN,floor-{FACE})
