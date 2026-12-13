"""Mount Hau'oli's approved Photo Club interior on its dedicated QA reservation."""
from hashlib import sha256
import json
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

CITY,CLUB=6001,6098
KEY="alola:usum:hauoli_photo_club"
ART="bf67de0d8a7887b45247cd691d0f68d5548f47e08c8752f206eccb7e0f71cac6"
PALETTE="4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
CITY_EDGE,CITY_STAND=(35,21),(35,22)
CLUB_EDGE,CLUB_STAND=(8,17),(8,16)
CLERK,COUNTER=(8,5),(8,6)
CAMERA,PHOTO=(19,7),(19,8)
HAU,HAU_STAND=(37,22),(37,23)
CITY_ID,HAU_ID=15,16

def source(raw,reg):
    c=raw.replace(b"\r\n",b"\n")
    need(sha256(c).hexdigest()==ART,"the approved Photo Club artwork changed")
    j=json.loads(c)
    r=reg["maps"]
    need([k for k,v in r.items() if v["id"]==CLUB]==[KEY] and r[KEY]["owner"]=="alola" and
         r[KEY]["state"]=="reserved" and str(CLUB) not in reg["quarantine"],"Photo Club reservation changed")
    need(j["number"]==26 and j["map_id"] is None and not j["functional_transfers"] and len(j["sectors"])==1,
         "not the approved Photo Club drawing")
    p=j["sectors"][0]
    need(p["size"]==[25,18] and p["tile_px"]==32 and p["atlas_sha256"]==PALETTE and
         [tuple(a["tile"]) for a in p["anchors"]]==[CLUB_STAND,CLERK,(15,9),CAMERA],
         "the Photo Club visual layout moved")
    return p

def mount(blob,raw,reg,exterior,interior,index,files):
    need(CLUB not in index and f"map{CLUB}.rxdata" not in {f.casefold() for f in files},
         "Photo Club not free in the target fixture")
    art=source(raw,reg)
    city=loads(blob)
    before=dict(city.attrs["@events"])
    g=layout(city)
    need(g[:2]==(86,51) and g[2][1][CITY_EDGE[1]*86+CITY_EDGE[0]]==2197 and
         CITY_ID not in before and HAU_ID not in before and city.attrs["@tileset_id"]==exterior.attrs["@id"] and
         exterior.attrs["@id"]!=interior.attrs["@id"],"Hau'oli door or event owner differs")
    club=compile_map(art,interior)
    city_taken={(e.attrs["@x"],e.attrs["@y"]) for e in before.values()}
    floor=dry(city,exterior)-city_taken-{CITY_EDGE,HAU}
    studio=dry(club,interior)-{CAMERA,CLERK}
    need(CITY_EDGE not in city_taken and HAU not in city_taken and
         CITY_STAND in floor and HAU_STAND in floor,"Photo Club crosses earlier Hau'oli actors")
    add_new(city,{
      CITY_ID:portal(CITY_ID,"Alola V01: Entrada do Photo Club",CITY_EDGE,CLUB,CLUB_STAND,8,
                     "BlueAlolaV01PhotoClub.into_club?"),
      HAU_ID:ev(HAU_ID,"Alola V01: Hau sugere Mantine Surf",HAU,
                [command(355,b"BlueAlolaV01PhotoClub.meet_hau"),command(0)],"NPC_USUM_Hau"),
    })
    add_new(club,{
      1:portal(1,"Alola V01: Saida do Photo Club",CLUB_EDGE,CITY,CITY_STAND,2,
               "BlueAlolaV01PhotoClub.into_city?"),
      2:ev(2,"Alola V01: Recepcao do Photo Club",CLERK,[command(355,b"BlueAlolaV01PhotoClub.reception"),command(0)],"AlolaV01LillieKanto"),
      3:ev(3,"Alola V01: Primeira fotografia",CAMERA,[command(355,b"BlueAlolaV01PhotoClub.photo"),command(0)],"AlolaV01KukuiKanto"),
    })
    paths={
      "reception":path(CLUB_STAND,COUNTER,studio),
      "studio":path(COUNTER,PHOTO,studio),
      "exit":path(PHOTO,CLUB_STAND,studio),
      "hau":path(CITY_STAND,HAU_STAND,floor),
    }
    out={CITY:serialize(city,extra_classes=CLASSES),CLUB:serialize(club,extra_classes=CLASSES)}
    need(loads(out[CITY])==city and loads(out[CLUB])==club and layout(city)==g and
         all(city.attrs["@events"][i]==e for i,e in before.items()),"Photo Club changed older Hau'oli actors or art")
    return out,paths

def approaches(town_blob,route_blob,city_blob,outside):
    paths={}
    for tab,mraw,origin,finish in (
      ("leave-iki",town_blob,(9,9),(30,36)),
      ("toward-hauoli",route_blob,(8,4),(3,54)),
      ("toward-club",city_blob,(84,29),CITY_STAND),
    ):
        m=loads(mraw)
        used={(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}-{origin}
        paths[tab]=path(origin,finish,dry(m,outside)-used)
    return paths
