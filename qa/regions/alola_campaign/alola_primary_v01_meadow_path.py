"""Approved USUM meadow and cave terrain, with owned, paired story entrances."""
from hashlib import sha256
from struct import pack
import json
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need, obj
from alola_primary_v01_route2_seam import portal
from alola_primary_v01_verdant_gallery import eligible
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import RubyData, loads
from stage import serialize

R3, MEADOW, CAVE = 6012, 6036, 6037
M_HASH = "97262588da3aec979be9000fde654a98f3f421d815d67f5cab5af8e15c49f3b0"
C_HASH = "27727d8065399cedff366a3243c1e2c68dc7a822196a38323010daf0e7634ca3"
OUTSIDE = "269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
CAVES = "0e62c5731b40a9be632cf43a8d5bd28618008d9a4787204380a2fc6c27924e90"
R3_EDGE,R3_STAND = (21,17),(21,18)
M_EDGE,M_STAND = (47,10),(46,10)
BURROW,BURROW_STAND = (8,29),(8,30)
BURROW_VISUAL_APPROACH = (9,30)
DOOR_TILE = 1182
C_EDGE,C_STAND = (1,8),(2,8)
LILLIE,LILLIE_STAND = (43,9),(43,10)
ROPE,ROPE_STAND = (5,9),(5,8)
NEBBY,NEBBY_STAND = (26,20),(25,20)
COAST = (29,20)

def unpack_approved(raw,digest):
    raw=raw.replace(b"\r\n",b"\n")
    need(sha256(raw).hexdigest()==digest,"approved Meadow/Cave art changed")
    return json.loads(raw)

def compile_map(shape,sheet):
    w,h=shape["size"]
    layers=shape["layers"]
    cap=(len(sheet.attrs["@passages"].data)-20)//2
    need(len(layers)==3 and all(len(a)==w*h and all(type(t) is int and (t in (0,48) or 384<=t<cap)
         for t in a) for a in layers),"invalid approved Meadow/Cave tile matrix")
    ts=[t for a in layers for t in a]
    table=RubyData("Table",pack("<5I",3,w,h,3,len(ts))+pack(f"<{len(ts)}H",*ts))
    audio=obj("AudioFile",name=b"",volume=100,pitch=100)
    return obj("Map",width=w,height=h,tileset_id=sheet.attrs["@id"],autoplay_bgm=False,
               bgm=audio,autoplay_bgs=False,bgs=audio,encounter_list=[],encounter_step=30,data=table,events={})

def assets(mraw,craw):
    m=unpack_approved(mraw,M_HASH)
    c=unpack_approved(craw,C_HASH)
    need(m["map_id"]==MEADOW and m["size"]==[48,36] and m["tile_px"]==32 and
         m["tileset_sha256"]==OUTSIDE and not m["functional_transfers"] and
         {a["target_map_id"]:tuple(a["tile"]) for a in m["visual_anchors"] if a["target_map_id"] is not None}
         =={R3:M_EDGE,CAVE:BURROW_VISUAL_APPROACH} and
         m["layers"][1][BURROW[1]*48+BURROW[0]]==DOOR_TILE,"unexpected approved Meadow anchors")
    need(c["map_id"]==CAVE and not c["functional_transfers"] and len(c["sectors"])==1,
         "unexpected approved Seaward sectors")
    cave=c["sectors"][0]
    need(cave["size"]==[34,27] and cave["tile_px"]==32 and cave["atlas_sha256"]==CAVES and
         [tuple(a["tile"]) for a in cave["anchors"]]==[C_STAND,(11,8),NEBBY,COAST],
         "unexpected approved Seaward anchors")
    return m,cave

def owners(reg,index,files):
    names={f.casefold() for f in files}
    rows=reg["maps"]
    for mid,label in ((MEADOW,"melemele_meadow"),(CAVE,"seaward_cave")):
        key="alola:usum:"+label
        need([k for k,v in rows.items() if v["id"]==mid]==[key] and rows[key]["owner"]=="alola" and
             rows[key]["state"]=="reserved" and mid not in index and f"map{mid}.rxdata" not in names,
             "a new corridor map conflicts with the central registry or fixture")

def mount(route_blob,mraw,craw,reg,outside,caves,index,files):
    owners(reg,index,files)
    need(eligible(caves),"Seaward requires the verified FRLG Caves collision tables")
    m_spec,c_spec=assets(mraw,craw)
    meadow,cave=compile_map(m_spec,outside),compile_map(c_spec,caves)
    r3=loads(route_blob)
    prior=dict(r3.attrs["@events"])
    need(layout(r3)[:2]==(43,44) and set(prior)=={1} and
         r3.attrs["@tileset_id"]==outside.attrs["@id"] and
         layout(r3)[2][1][R3_EDGE[1]*43+R3_EDGE[0]]==DOOR_TILE,
         "Route 3 west seam or drawn Meadow doorway moved")
    add_new(r3,{2:portal(2,"Alola V01: Rota 3 para Prado",R3_EDGE,MEADOW,M_STAND,4,
                        "BlueAlolaV01MeadowPath.into_meadow?")})
    add_new(meadow,{
      1:portal(1,"Alola V01: Prado para Rota 3",M_EDGE,R3,R3_STAND,2,"BlueAlolaV01MeadowPath.into_route?"),
      2:ev(2,"Alola V01: Lillie no Prado",LILLIE,[command(355,b"BlueAlolaV01MeadowPath.ask_lillie"),command(0)],"AlolaV01LillieKanto"),
      3:portal(3,"Alola V01: Prado para Seaward Cave",BURROW,CAVE,C_STAND,6,"BlueAlolaV01MeadowPath.into_cave?"),
    })
    add_new(cave,{
      1:portal(1,"Alola V01: Seaward para Prado",C_EDGE,MEADOW,BURROW_STAND,2,"BlueAlolaV01MeadowPath.out_cave?"),
      2:ev(2,"Alola V01: Corda de Fuga de Seaward",ROPE,[
          command(111,12,b"pbItemBall(:ESCAPEROPE)"),command(123,b"A",0,indent=1),command(412),command(0)
      ],"AlolaV01ItemBallKanto",repeats=False),
    })
    fr=dry(r3,outside)
    fm=dry(meadow,outside)-{LILLIE,BURROW}
    fc=dry(cave,caves)-{ROPE,C_EDGE,NEBBY}
    legs={
      "route3":path((1,13),R3_STAND,fr-{R3_EDGE}),
      "skip-lillie":path(M_STAND,BURROW_STAND,fm),
      "to-lillie":path(BURROW_STAND,LILLIE_STAND,fm),
      "burrow":path(LILLIE_STAND,BURROW_STAND,fm),
      "back-meadow":path(BURROW_STAND,M_STAND,fm),
      "rope":path(C_STAND,ROPE_STAND,fc),
      "nebby":path(ROPE_STAND,NEBBY_STAND,fc),
      "back-cave":path(NEBBY_STAND,C_STAND,fc),
    }
    need(all(0<len(p)<120 for p in legs.values()),"unexpected corridor walking distance")
    maps={mid:serialize(m,extra_classes=CLASSES) for mid,m in ((R3,r3),(MEADOW,meadow),(CAVE,cave))}
    need(loads(maps[R3])==r3 and loads(maps[MEADOW])==meadow and loads(maps[CAVE])==cave and
         r3.attrs["@events"][1]==prior[1] and layout(r3)==layout(loads(route_blob)),
         "corridor unexpectedly changed earlier geometry or events")
    return maps,legs
