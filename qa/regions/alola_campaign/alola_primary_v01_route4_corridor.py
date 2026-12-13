"""Bind Heahea, Route 4, Pikachu Valley and Paniola on their approved paths."""
from hashlib import sha256
import json
from struct import pack
from alola_primary_v01_opening import add_new, command, dry, layout, masks, need, ev
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads,RubyData
from stage import serialize

AREAS={
  6013:((44,34),"route_04","42399f51e31a9150387f6bf8247ad904f96d5c6f55c1c9b6bf9e9014adbfabd2"),
  6042:((44,34),"pikachu_valley","3d0af16b6d5c6b67f77f71a18ced1955a4c6e12182ef4005928bb191d8b2e2ee"),
  6003:((44,42),"paniola_town","8b0b1aef55f34778963cd9fabedecadc67c8fd16d52971c4deb43986c5250cfb"),
}
GATE=(26,38)
RAIL=1446
PORTS={
  6002:{9:((48,22),6013,(1,29),6,"Rota 4 a partir de Heahea","into_route4")},
  6013:{
    1:((0,29),6002,(47,22),4,"Rota 4 para Heahea","into_city"),
    2:((7,2),6042,(25,32),8,"Rota 4 para Vale Pikachu","into_valley"),
    3:((36,3),6003,(26,40),8,"Rota 4 para Paniola","into_town"),
  },
  6042:{1:((25,33),6013,(7,3),2,"Vale Pikachu para Rota 4","out_valley")},
  6003:{1:((26,41),6013,(36,4),2,"Paniola para Rota 4","out_town")},
}

def source(raw,reg):
    maps=reg["maps"]
    by_id={}
    for mid,(shape,role,digest) in AREAS.items():
        key="alola:usum:"+role
        need([k for k,v in maps.items() if v["id"]==mid]==[key] and maps[key]["state"]=="reserved"
             and maps[key]["owner"]=="alola","Akala corridor has incorrect MapID owner")
        text=raw[mid].replace(b"\r\n",b"\n")
        need(sha256(text).hexdigest()==digest,"approved Akala matrix changed")
        data=json.loads(text)
        need(data["map_id"]==mid and tuple(data["size"])==shape and not data["functional_transfers"],
             "invalid approved Akala shape")
        by_id[mid]=data
    return by_id

def gate(town,sheet):
    w,h,l=layout(town)
    idx=GATE[0]+GATE[1]*w
    need(l[2][idx]==RAIL and l[1][idx]==0 and l[0][idx]==490 and
         masks(sheet,"@passages",RAIL)&15==15,"Paniola's approved fence moved")
    planes=[list(z) for z in l]
    planes[2][idx]=0
    flat=[v for z in planes for v in z]
    town.attrs["@data"]=RubyData("Table",pack("<5I",3,w,h,3,len(flat))+pack(f"<{len(flat)}H",*flat))
    e=ev(2,"Alola V01: Cancela sul de Paniola",GATE,
        [command(355,b"BlueAlolaV01Route4Corridor.open_gate"),command(0)],repeats=False)
    first=e.attrs["@pages"][0].attrs["@graphic"]
    first.attrs["@tile_id"]=RAIL
    add_new(town,{2:e})
    # The closed gate draws exactly the previous fence tile at the same cell.
    restored=[list(z) for z in layout(town)[2]]
    restored[2][idx]=first.attrs["@tile_id"]
    need(tuple(map(tuple,restored))==tuple(l),"closed gate does not reproduce approved tiles")

def mount(city,raw,reg,sheet,index,files):
    occupied={p.casefold() for p in files}
    need(all(mid not in index and f"map{mid}.rxdata" not in occupied for mid in AREAS),
         "one of the three reserved Akala maps already exists")
    spec=source(raw,reg)
    m={i:compile_map(s,sheet) for i,s in spec.items()}
    m[6002]=loads(city)
    old_events=dict(m[6002].attrs["@events"])
    old_geometry=layout(m[6002])
    need(old_geometry[:2]==(88,40) and 9 not in old_events and
         8 in old_events and m[6002].attrs["@tileset_id"]==sheet.attrs["@id"],
         "Heahea story does not match the Route 4 approach")
    for mid,rows in PORTS.items():
        for eid,(tile,dest,arrival,face,title,call) in rows.items():
            add_new(m[mid],{eid:portal(eid,"Alola V01: "+title,tile,dest,arrival,face,
                           f"BlueAlolaV01Route4Corridor.{call}?")})
    gate(m[6003],sheet)
    legs={}
    for tag,mid,a,z,extra in (
        ("from-hotel",6002,(25,16),(47,22),set()),
        ("to-valley",6013,(1,29),(7,3),set()),
        ("to-town",6013,(7,3),(36,4),set()),
        ("town-gate",6003,(26,40),(26,39),set()),
        ("town-north",6003,(26,37),(27,3),set()),
        ("town-back",6003,(27,3),(26,40),set()),
    ):
        game=m[mid]
        used={(e.attrs["@x"],e.attrs["@y"]) for e in game.attrs["@events"].values()}-({GATE} if mid==6003 else set())
        legs[tag]=path(a,z,dry(game,sheet)-used-extra)
    out={mid:serialize(game,extra_classes=CLASSES) for mid,game in m.items()}
    need(layout(m[6002])==old_geometry and all(m[6002].attrs["@events"][k]==v for k,v in old_events.items())
         and all(loads(out[i])==m[i] for i in out),"Route 4 changed previous events or codec")
    return out,legs
