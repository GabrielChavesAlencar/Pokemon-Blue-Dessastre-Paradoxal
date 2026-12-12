"""Bind the authored USUM Malasada battles to the approved Hau'oli map."""
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

START=(29,23)
ROWS={
    9:("Recruta da Team Skull",(30,22),(30,23),"AlolaV01SkullGrunt"),
    10:("Capitão Ilima",(32,22),(32,23),"AlolaV01KukuiKanto"),
}

def mount_battles(city_blob,outside):
    city=loads(city_blob)
    before=dict(city.attrs["@events"])
    original=layout(city)
    occupied={(e.attrs["@x"],e.attrs["@y"]) for e in before.values()}
    actors={row[1] for row in ROWS.values()}
    floor=dry(city,outside)-occupied-actors
    need(original[:2]==(86,51) and set(before)==set(range(1,9)) and
         len(actors)==2 and not occupied&actors and {START,*(r[2] for r in ROWS.values())}<=floor,
         "Malasada battles conflict with approved Hauoli")
    g,i=ROWS[9][2],ROWS[10][2]
    legs={"malasada-ilima":path(START,i,floor),"ilima-grunt":path(i,g,floor),"grunt-ilima":path(g,i,floor)}
    add_new(city,{k:ev(k,"Alola V01: "+name,pos,[command(355,b"BlueAlolaV01HauoliBattles.interact"),command(0)],look,repeats=True)
                  for k,(name,pos,_,look) in ROWS.items()})
    out=serialize(city,extra_classes=CLASSES)
    mounted=loads(out)
    need(mounted==city and layout(mounted)==original and
         all(mounted.attrs["@events"][i]==v for i,v in before.items()),
         "Malasada battles changed existing events or geometry")
    return out,legs
