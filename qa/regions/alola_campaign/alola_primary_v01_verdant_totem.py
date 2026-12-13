"""Activate only the Totem pedestal, preserving the proved chamber round trip."""
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_primary_v01_verdant_chamber import ARRIVAL, PEDESTAL
from alola_route01_primary_home import CLASSES
from server.ruby_marshal import loads
from stage import serialize

ID=2
FACE=(11,8)
NAME="Alola V01: Pedestal de Verdant"
CALL=b"BlueAlolaV01VerdantTotem.interact"
SPRITE="AlolaV01KukuiKanto"

def mount(blob,sheet):
    room=loads(blob)
    art=layout(room)
    prior=dict(room.attrs["@events"])
    need(art[:2]==(22,19) and set(prior)=={1} and not room.attrs["@encounter_list"] and
         {ARRIVAL,PEDESTAL,FACE}<=dry(room,sheet) and art[2][2][7*22+11]==436,
         "Totem needs the proved 22x19 chamber and physically reachable pedestal")
    actor=ev(ID,NAME,FACE,[command(355,CALL),command(0)],SPRITE)
    actor.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
    add_new(room,{ID:actor})
    out=serialize(room,extra_classes=CLASSES)
    check=loads(out)
    need(check==room and layout(check)==art and check.attrs["@events"][1]==prior[1],
         "Totem mount altered the terrain or the known return portal")
    return out
