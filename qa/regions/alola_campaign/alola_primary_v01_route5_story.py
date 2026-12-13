"""Connect Paniola Ranch, Route 5 and the first Brooklet Hill landing."""
from hashlib import sha256
import json
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

RANCH,R5,HILL=6043,6014,6045
ART={
   R5:([44,40],"route_05","1332071a384d006569e3a32e2af86fb6ef5d9cdffc66154df33220e72574cf13"),
   HILL:([58,48],"brooklet_hill","031cea2e848caf5206fcc670300e6554a4977497dc5aec158f1562104190dce5"),
}
RANCH_EDGE,RANCH_STAND=(47,1),(47,2)
SOUTH,SOUTH_STAND=(28,39),(28,38)
WEST,WEST_STAND=(0,25),(1,25)
EAST,EAST_STAND=(57,8),(56,8)
GLADION,GLADION_STAND=(15,26),(15,27)
HAU,HAU_STAND=(14,26),(14,27)

def source(raw,reg):
    out={}
    all_maps=reg["maps"]
    for mid,(shape,label,digest) in ART.items():
        key="alola:usum:"+label
        need([k for k,v in all_maps.items() if v["id"]==mid]==[key] and all_maps[key]["state"]=="reserved" and
             all_maps[key]["owner"]=="alola","wrong MapID owner for Brooklet corridor")
        buf=raw[mid].replace(b"\r\n",b"\n")
        need(sha256(buf).hexdigest()==digest,"approved Route 5/Brooklet matrix changed")
        data=json.loads(buf)
        need(data["map_id"]==mid and data["size"]==shape and not data["functional_transfers"],
             "unexpected Route 5/Brooklet area shape")
        out[mid]=data
    return out

def mount(ranch_blob,r5_raw,hill_raw,reg,sheet,index,files):
    need(all(mid not in index and f"map{mid}.rxdata" not in {v.casefold() for v in files} for mid in ART),
         "Route 5 or Brooklet already occupied")
    specs=source({R5:r5_raw,HILL:hill_raw},reg)
    ranch=loads(ranch_blob)
    route=compile_map(specs[R5],sheet)
    hill=compile_map(specs[HILL],sheet)
    old=dict(ranch.attrs["@events"]);geom=layout(ranch)
    need(geom[:2]==(56,38) and ranch.attrs["@tileset_id"]==sheet.attrs["@id"] and set(old)=={1,2,3,4,5},
         "North Ranch portal is not at the expected phase")
    floor0=dry(ranch,sheet)-{(19,15),RANCH_EDGE}
    floor1=dry(route,sheet)
    floor2=dry(hill,sheet)
    need({GLADION,HAU}<=floor1 and connected(SOUTH_STAND,floor1-{GLADION,HAU})==
      connected(SOUTH_STAND,floor1)-{GLADION,HAU},"Gladion scene blocks the route")
    floor1-={GLADION,HAU}
    add_new(ranch,{6:portal(6,"Alola V01: Rancho para Rota 5",RANCH_EDGE,R5,SOUTH_STAND,8,
                  "BlueAlolaV01Route5Story.into_route5?")})
    add_new(route,{
      1:portal(1,"Alola V01: Rota 5 para Rancho",SOUTH,RANCH,RANCH_STAND,2,
               "BlueAlolaV01Route5Story.into_ranch?"),
      2:portal(2,"Alola V01: Rota 5 para Brooklet Hill",WEST,HILL,EAST_STAND,4,
               "BlueAlolaV01Route5Story.into_hill?"),
      3:ev(3,"Alola V01: Gladion na Rota 5",GLADION,[command(355,b"BlueAlolaV01Route5Story.meet_gladion"),command(0)],
           "AlolaV01SkullGrunt",repeats=False),
      4:ev(4,"Alola V01: Hau depois de Gladion",HAU,[command(355,b"BlueAlolaV01Route5Story.meet_hau"),command(0)],
           "NPC_USUM_Hau"),
    })
    add_new(hill,{1:portal(1,"Alola V01: Brooklet Hill para Rota 5",EAST,R5,WEST_STAND,6,
               "BlueAlolaV01Route5Story.out_hill?")})
    legs={
      "ranch-north":path((7,14),RANCH_STAND,floor0),
      "before-duel":path(SOUTH_STAND,WEST_STAND,floor1),
      "find-gladion":path(WEST_STAND,GLADION_STAND,floor1),
      "to-hau":path(GLADION_STAND,HAU_STAND,floor1),
      "to-hill":path(HAU_STAND,WEST_STAND,floor1),
      "first-bridge":path(EAST_STAND,(55,8),floor2),
      "brooklet-return":path((55,8),EAST_STAND,floor2),
    }
    out={i:serialize(m,extra_classes=CLASSES) for i,m in ((RANCH,ranch),(R5,route),(HILL,hill))}
    need(all(loads(out[i])==m for i,m in ((RANCH,ranch),(R5,route),(HILL,hill))) and
      layout(ranch)==geom and all(ranch.attrs["@events"][i]==v for i,v in old.items()),
      "Mount changed an earlier Rancho actor or approved geometry")
    return out,legs
