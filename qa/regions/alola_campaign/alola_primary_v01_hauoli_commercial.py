"""Hau'oli commercial story events without changing approved geometry."""
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

K,F="AlolaV01KukuiKanto","AlolaV01LillieKanto"
START=(50,15)
ROWS={
  5:("Lillie na boutique",(40,12),(40,13),F),
  6:("Ilima nos totens",(17,12),(17,13),K),
  7:("Primeiro adesivo totêmico",(18,12),(18,13),K),
  8:("Hau na loja de Malasadas",(29,22),(29,23),K),
}

def mount_commercial(city_blob,outside):
    city=loads(city_blob)
    before=dict(city.attrs["@events"])
    original=layout(city)
    reserved={(e.attrs["@x"],e.attrs["@y"]) for e in before.values()}
    locations={p for _,p,_,_ in ROWS.values()}
    floor=dry(city,outside)-reserved-locations
    need(original[:2]==(86,51) and set(before)=={1,2,3,4} and len(locations)==4 and
         not reserved&locations and {START,*[a for _,_,a,_ in ROWS.values()]}<=floor,
         "Hauoli vendors conflict with the approved scene")
    legs={"photo-boutique":path(START,ROWS[5][2],floor),
          "boutique-center":path(ROWS[5][2],ROWS[6][2],floor),
          "center-sticker":path(ROWS[6][2],ROWS[7][2],floor),
          "sticker-malasada":path(ROWS[7][2],ROWS[8][2],floor)}
    events={}
    for k,(name,pos,_,look) in ROWS.items():
        e=ev(k,"Alola V01: "+name,pos,[command(355,b"BlueAlolaV01HauoliCommercial.interact"),command(0)],look,repeats=k!=7)
        if k==7:
            e.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
        events[k]=e
    add_new(city,events)
    out=serialize(city,extra_classes=CLASSES)
    reload=loads(out)
    need(reload==city and layout(reload)==original and all(reload.attrs["@events"][i]==v for i,v in before.items()),
         "Hauoli commercial story overwrote existing doors or approved art")
    return out,legs
