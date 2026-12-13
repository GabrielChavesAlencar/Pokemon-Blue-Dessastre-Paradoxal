"""Install only Iki's Tauros rock and the Totem Sticker behind it."""
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

ROCK=(9,9)
STAND=(10,9)
STICKER=(8,9)
KUKUI=(19,13)
ROCK_ID,STICKER_ID=9,10
SPRITE="Object_RockSmash"
ROCK_CALL=b"BlueAlolaV01TaurosCharge.rock_hint"
STICKER_CALL=b"BlueAlolaV01TaurosCharge.take_iki_sticker"

def mount(blob,outside):
    m=loads(blob)
    previous=dict(m.attrs["@events"])
    geometry=layout(m)
    floor=dry(m,outside)
    need(geometry[:2]==(40,38) and set(previous)==set(range(1,9)) and
         ROCK in floor and STAND in floor and STICKER not in floor,
         "Iki's western façade or story actors do not match")
    occupied={(e.attrs["@x"],e.attrs["@y"]) for e in previous.values()}
    leg=path(KUKUI,STAND,floor-occupied-{ROCK})
    rock=ev(ROCK_ID,"Alola V01: Rocha de Tauros em Iki",ROCK,[command(355,ROCK_CALL),command(0)],SPRITE,repeats=False)
    sticker=ev(STICKER_ID,"Alola V01: Adesivo oeste de Iki",STICKER,[command(355,STICKER_CALL),command(0)],repeats=False)
    sticker.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
    add_new(m,{ROCK_ID:rock,STICKER_ID:sticker})
    result=serialize(m,extra_classes=CLASSES)
    need(loads(result)==m and layout(m)==geometry and
         all(m.attrs["@events"][k]==v for k,v in previous.items()),"Tauros changed other Iki events or approved art")
    return result,leg
