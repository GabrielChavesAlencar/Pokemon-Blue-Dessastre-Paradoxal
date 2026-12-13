"""Measure the approved Route 3 wooden bridge and its path-connected banks."""
from alola_primary_v01_opening import dry, layout, masks, need
from alola_primary_v01_meadow_path import R3_EDGE,R3_STAND
from alola_primary_v01_route3_hau import ROW
from alola_route01_primary_starter import path
from server.ruby_marshal import loads

LANDING=(30,31)
NORTH=(30,24)
EDGE_STAND=(33,42)
DECK={
 25:(1624,1625,1626),
 26:(1632,1633,1634),
 27:(1632,1633,1634),
 28:(1632,1633,1634),
 29:(1632,1633,1634),
 30:(1640,1641,1642),
}

def stage(blob,sheet):
    m=loads(blob)
    w,h,ls=layout(m)
    need((w,h)==(43,44) and m.attrs["@tileset_id"]==sheet.attrs["@id"] and
         set(m.attrs["@events"])=={1,2,3,4},"Route 3 bridge requires the approved story route")
    for y,row in DECK.items():
        for x,tile in zip(range(29,32),row):
            i=y*w+x
            need(ls[1][i]==tile and not ls[2][i] and masks(sheet,"@terrain_tags",tile)==15 and
                 masks(sheet,"@priorities",tile)==4 and masks(sheet,"@passages",tile)&15==0 and
                 bool(ls[0][i]==48)==(26<=y<=29),"Route 3 wooden deck terrain or art differs")
    floor=dry(m,sheet)-{R3_EDGE,*[row[0] for row in ROW.values()]}
    legs={
      "north":path(R3_STAND,NORTH,floor),
      "north-back":path(NORTH,R3_STAND,floor),
      "south-limit":path(LANDING,EDGE_STAND,floor),
      "south-back":path(EDGE_STAND,LANDING,floor),
    }
    need(all(0<len(p)<90 for p in legs.values()),"Route 3 bank overland approach is not physical")
    return legs
