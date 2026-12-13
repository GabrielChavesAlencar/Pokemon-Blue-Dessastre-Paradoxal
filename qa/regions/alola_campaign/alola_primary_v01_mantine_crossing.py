"""Stage authentic arrivals from Mantine Surf and the first dry path into Akala."""
from hashlib import sha256
import json
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

BIG,HEAHEA,CITY=6035,6041,6002
B_SHA="984ec22d99544ea298ccf56367c3cb37e1d5dae74d570874fc20b1d430f8c0f0"
C_SHA="48caf8ed8eceaa9c0be1a666577978c37f7c0f14ebfbefde7be3319aaa0626d9"
PALETTE="269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
TUTOR,TUTOR_STAND=(24,19),(24,20)
BOARD,BOARD_STAND=(10,17),(11,17)
AKALA,AKALA_STAND=(8,22),(9,22)
SOUTH,SOUTH_STAND=(29,34),(29,33)
CITY_EDGE,CITY_STAND=(15,21),(16,21)

def art(raw,digest,mid,size):
    raw=raw.replace(b"\r\n",b"\n")
    need(sha256(raw).hexdigest()==digest,"approved Heahea terrain bytes changed")
    j=json.loads(raw)
    need(j["map_id"]==mid and j["size"]==size and j["tileset_sha256"]==PALETTE and
         not j["functional_transfers"],"wrong approved Heahea map")
    return j

def source(shore,city,reg):
    b=art(shore,B_SHA,HEAHEA,[42,35])
    c=art(city,C_SHA,CITY,[88,40])
    for mid,role in ((HEAHEA,"heahea_beach"),(CITY,"heahea_city")):
        key="alola:usum:"+role
        maps=reg["maps"]
        need([k for k,v in maps.items() if v["id"]==mid]==[key] and maps[key]["owner"]=="alola" and
             maps[key]["state"]=="reserved","Heahea does not own its reserved MapID")
    need(any(v["target_map_id"]==CITY and tuple(v["tile"])==SOUTH for v in b["visual_anchors"]) and
         any(v["target_map_id"]==HEAHEA and tuple(v["tile"])==CITY_EDGE for v in c["visual_anchors"]),
         "the initial dry Heahea contacts moved")
    return b,c

def mount(blob,beach_raw,city_raw,reg,sheet,index,files):
    b_spec,c_spec=source(beach_raw,city_raw,reg)
    use={f.casefold() for f in files}
    need(all(i not in index and f"map{i}.rxdata" not in use for i in (HEAHEA,CITY)),
         "Heahea target map conflict")
    b=loads(blob)
    h,c=compile_map(b_spec,sheet),compile_map(c_spec,sheet)
    old=dict(b.attrs["@events"])
    geom=layout(b)
    need(geom[:2]==(46,43) and set(old)=={1,4,5} and b.attrs["@tileset_id"]==sheet.attrs["@id"],
         "Big Wave predecessor differs from the approved shore")
    known={(a.attrs["@x"],a.attrs["@y"]) for a in old.values()}
    need((known&{TUTOR,BOARD})==set(),"Mantine ride collides with the previous beach actors")
    fb=dry(b,sheet)-known-{TUTOR,BOARD}
    fh=dry(h,sheet)-{AKALA,(40,25)}
    fc=dry(c,sheet)-{CITY_EDGE}
    need(CITY_STAND in fc and BOARD_STAND in fb and AKALA_STAND in fh and SOUTH_STAND in fh,
         "Heahea landings misplaced on a wet or blocked cell")
    coach=ev(6,"Alola V01: Instrutor Mantine Surf",TUTOR,
             [command(355,b"BlueAlolaV01MantineCrossing.lesson"),command(0)],"AlolaV01KukuiKanto")
    mantine=portal(7,"Alola V01: Mantine de Big Wave",BOARD,HEAHEA,AKALA_STAND,6,
             "BlueAlolaV01MantineCrossing.boards?")
    mantine.attrs["@pages"][0].attrs["@graphic"].attrs.update(
        {"@character_name":b"Followers/MANTINE","@opacity":255})
    add_new(b,{6:coach,7:mantine})
    add_new(h,{
      1:portal(1,"Alola V01: Praia de Heahea para cidade",SOUTH,CITY,CITY_STAND,6,
               "BlueAlolaV01MantineCrossing.into_city?"),
      2:ev(2,"Alola V01: Pyukumuku no acesso leste",(40,25),[command(101,b"Os Pyukumuku bloqueiam a escada leste."),command(0)],
           "Followers/PYUKUMUKU"),
    })
    add_new(c,{1:portal(1,"Alola V01: Cidade de Heahea para praia",CITY_EDGE,HEAHEA,SOUTH_STAND,8,
                        "BlueAlolaV01MantineCrossing.into_beach?")})
    legs={
      "lesson":path((44,40),TUTOR_STAND,fb),
      "shore":path(TUTOR_STAND,BOARD_STAND,fb),
      "to-city":path(AKALA_STAND,SOUTH_STAND,fh),
      "from-city":path(SOUTH_STAND,AKALA_STAND,fh),
    }
    out={k:serialize(v,extra_classes=CLASSES) for k,v in ((BIG,b),(HEAHEA,h),(CITY,c))}
    need(layout(b)==geom and all(b.attrs["@events"][i]==v for i,v in old.items()) and
         all(loads(out[k])==v for k,v in ((BIG,b),(HEAHEA,h),(CITY,c))),"replaced previous Big Wave event or approval")
    return out,legs

def approaches(city_blob,route_blob,sheet):
    rows={}
    for key,mraw,origin,finish in (
      ("hauoli-north",city_blob,(37,23),(11,1)),
      ("toward-big-wave",route_blob,(13,34),(1,19)),
    ):
        m=loads(mraw)
        used={(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}-{origin}
        rows[key]=path(origin,finish,dry(m,sheet)-used)
    return rows
