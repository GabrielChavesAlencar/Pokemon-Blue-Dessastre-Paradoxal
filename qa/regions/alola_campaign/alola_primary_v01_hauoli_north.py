"""Bind the second Hala/Tauros scene without altering Hau'oli terrain."""
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

START=(32,23)
NORTH=(11,1)
ROW={
    11:("Lillie na saída norte",(12,8),(12,9),"AlolaV01LillieKanto"),
    12:("Hala na saída norte",(12,4),(13,4),"AlolaV01KukuiKanto"),
    13:("Tauros na saída norte",(11,3),(11,4),"AlolaV01SchoolTauros"),
}

def mount_north(city_blob,outside):
    city=loads(city_blob)
    before=dict(city.attrs["@events"])
    original=layout(city)
    used={(e.attrs["@x"],e.attrs["@y"]) for e in before.values()}
    actors={r[1] for r in ROW.values()}
    base=dry(city,outside)
    floor=base-used-actors
    need(original[:2]==(86,51) and set(before)==set(range(1,11)) and len(actors)==3 and
         not used&actors and {START,NORTH,(10,3),*(r[2] for r in ROW.values())}<=floor and
         (11,3) in base and (11,0) not in base,"north story anchor differs from approved Hauoli")
    lillie,hala,tauros=(ROW[i][2] for i in (11,12,13))
    legs={"ilima-lillie":path(START,lillie,floor),"lillie-hala":path(lillie,hala,floor),
          "hala-tauros":path(hala,tauros,floor),"tauros-lillie":path(tauros,lillie,floor),
          "lillie-tauros":path(lillie,tauros,floor),
          "tauros-north":path(ROW[13][1],NORTH,floor|{ROW[13][1]}),
          "north-lillie":path(NORTH,lillie,floor|{ROW[13][1]})}
    add_new(city,{k:ev(k,"Alola V01: "+name,xy,[command(355,b"BlueAlolaV01HauoliNorth.interact"),command(0)],
                       sprite,repeats=(k!=13))
                  for k,(name,xy,_,sprite) in ROW.items()})
    # The stock engine permits stepping onto this artwork tile in one direction.
    # A local, invisible event with collision keeps the authored portal sealed
    # until the next round explicitly replaces it with a Route2 transfer.
    seal=ev(14,"Alola V01: limite norte selado",(11,0),[command(0)],"AlolaV01LillieKanto")
    seal.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
    add_new(city,{14:seal})
    out=serialize(city,extra_classes=CLASSES)
    check=loads(out)
    need(check==city and layout(check)==original and all(check.attrs["@events"][i]==v for i,v in before.items()),
         "Hauoli north changed approved terrain or earlier city events")
    return out,legs
