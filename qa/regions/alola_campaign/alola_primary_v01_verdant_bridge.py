"""Prepare a native bridge survey without adding or modifying map data."""
from alola_primary_v01_opening import dry,layout,masks,need
from alola_primary_v01_verdant_first_den import FACE as FIRST
from alola_primary_v01_verdant_second_den import FACE as SECOND,TRIGGER
from alola_route01_primary_starter import path
from server.ruby_marshal import loads

WEST=(5,15)
EAST=(20,15)
DECK=394

def walk(blob,sheet):
    gallery=loads(blob)
    w,h,layers=layout(gallery)
    floor=dry(gallery,sheet)-{FIRST,SECOND,(15,28)}
    need((w,h)==(36,29) and set(gallery.attrs["@events"])=={1,2,3} and
         {WEST,EAST,TRIGGER}<=floor and all(layers[0][15*w+x]==DECK for x in range(6,20)) and
         [masks(sheet,k,DECK) for k in ("@passages","@priorities","@terrain_tags")]==[0,4,15],
         "Verdant bridge no longer matches the already approved deck and banks")
    return path(TRIGGER,EAST,floor)
