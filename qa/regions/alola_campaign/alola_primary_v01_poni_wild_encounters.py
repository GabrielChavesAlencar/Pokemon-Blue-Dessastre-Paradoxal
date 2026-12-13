"""Poni Wilds encounter data, verified against approved Grass tile 390."""
import json
from alola_primary_v01_opening import connected,dry,layout,masks,need
from alola_route01_primary_starter import path
from server.ruby_marshal import loads

GRASS=(390,0,0)
ROWS=[["GRANBULL",0,20],["PELIPPER",0,30],["GASTRODON",1,10],["FURFROU",0,20],["INKAY",0,20]]

def data(raw):
    j=json.loads(raw)
    need(j["map_id"]==6074 and j["edition"]==["ULTRA_SUN","ULTRA_MOON"] and j["habitat"]=="grass" and
         j["levels"]==[41,44] and j["slots"]==ROWS and sum(x[-1] for x in ROWS)==100,
         "Poni Wilds USUM weighted grass table differs from source")
    return j

def trial(blob,t,raw):
    j=data(raw); m=loads(blob)
    need(layout(m)[:2]==(52,43) and set(m.attrs["@events"])=={1,2} and masks(t,"@terrain_tags",390)==2,
         "Poni encounters require the real path and native grass")
    f=dry(m,t)-{(2,25),(20,35)}
    seen=connected((50,41),f)
    _,_,table=layout(m)
    def chips(p):
        x,y=p; return tuple(layer[y*52+x] for layer in table)
    candidates=[p for p in sorted(seen) if chips(p)==GRASS]
    need(len(candidates)==44,"approved Poni Grass patch count changed")
    to=min(candidates,key=lambda p:len(path((50,41),p,f)))
    to_path=path((50,41),to,f)
    csv="".join(f"{sp},{form},{wt},41,44\n" for sp,form,wt in j["slots"])
    return to,to_path,path(to,(50,41),f),csv
