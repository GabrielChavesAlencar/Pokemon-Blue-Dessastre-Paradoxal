"""Add only Ilima's reward actor to the approved Verdant Totem chamber."""
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_primary_v01_verdant_chamber import ARRIVAL, PEDESTAL
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

ID=3
FACE=(12,8)
STAND=(12,9)
NAME="Alola V01: Ilima na camara do Totem"
SPRITE="AlolaV01KukuiKanto"
CALL=b"BlueAlolaV01VerdantReward.interact"

def mount(blob,sheet):
    room=loads(blob)
    art=layout(room)
    prior=dict(room.attrs["@events"])
    floor=dry(room,sheet)
    need(art[:2]==(22,19) and set(prior)=={1,2} and not room.attrs["@encounter_list"] and
         {ARRIVAL,PEDESTAL,STAND,FACE}<=floor and PEDESTAL[0]+1==STAND[0],
         "Verdant reward must preserve the proved stairs, pedestal and map")
    blocked={(e.attrs["@x"],e.attrs["@y"]) for e in prior.values()}|{FACE}
    legs={"ilima":path(PEDESTAL,STAND,floor-blocked),"pedestal":path(STAND,PEDESTAL,floor-blocked)}
    add_new(room,{ID:ev(ID,NAME,FACE,[command(355,CALL),command(0)],SPRITE)})
    out=serialize(room,extra_classes=CLASSES)
    test=loads(out)
    need(test==room and layout(test)==art and all(test.attrs["@events"][k]==v for k,v in prior.items()),
         "Ilima's reward changed a proved event or the approved tiles")
    return out,legs
