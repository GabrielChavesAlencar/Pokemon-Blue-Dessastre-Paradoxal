"""Source-backed Azalea/Ilex gates and native ordered interactions, not the chase puzzle."""
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
from qa.unified_campaign import johto_native_overlay as o
from qa.unified_campaign import johto_route32_south_audit as g
from server.ruby_marshal import RubyData, RubyObject, loads, text

REQUIRE=o.REQUIRE
ILEX=89
TOWN,FOREST=(82,89)
SHA_TERRAIN=["aec01f11ef5342d932acd071b6625a051f5b8ad55efe1e66734aac15b99f264f",
             "9c9ae005a777f3cbc4b74dbc0e468814ef046c83b87b2eb89ea8a589e7f57167"]
GOLDENROD="scripts/regions/JohtoGoldenrod.rb"
GOLDENROD_BLOB="8c858f85a3d065da480f6f5f3c8b8eba4ac78e45"
GOLDENROD_TARGET="Data/blue-johto-ilex-goldenrod.rb"
READY="Data/blue-johto-ilex-cut-ready.txt"
READY_VALUE="BLUE_JOHTO_ILEX_CUT_V1_READY"
INSIDE="Graphics/Tilesets/Inside.png"
WOOD_SOURCE="Graphics/Characters/trainer_HIKER.png"
BIRD_SOURCE="Graphics/Characters/Followers/FARFETCHD.png"
BIRD_CHAR="JH_QA_FARFETCHD"
BIRD_TARGET=f"Graphics/Characters/{BIRD_CHAR}.png"
ITEMS="Data/items.dat"
STOCK={
    INSIDE:"a100dfb30a821539cb4d9b7c78aa7ff96044c327",
    WOOD_SOURCE:"0921b706cf929c42dee09506d895f556f50fcb4b",
    BIRD_SOURCE:"6cd16282acd677bebad3a9a3ebc965a7d43654c4",
    ITEMS:"a95f40c9ae7e7b6616d2b2de181946a4f46fa42c",
}
HGSS_URL="https://github.com/pret/pokeheartgold/blob/1bb969ba758933a0bc319bbf4017ea0a2ffda588/files/fielddata/eventdata/zone_event/"
HGSS={"071_T23.json":"1edeaa19bc31b8565512211b654f846ae6b6eef3",
      "097_T23R0101.json":"11fe58df3082f0d60c34e4a99fa4f01da98efff4",
      "114_D36R0101.json":"80aa59176d81d6dd11dd90d0511356c51b368ec9"}
HOME=(24,20)
A_DOOR,A_LAND=(18,22),(19,22)
F_DOOR,F_LAND=(25,70),(24,70)
G_EAST,G_EAST_LAND=(10,7),(9,7)
G_WEST,G_WEST_LAND=(1,7),(2,7)
WOOD,WOOD_STANCE=(25,71),(24,71)
FAR0,FAR0_STANCE=(27,59),(26,59)
FAR1,FAR1_STANCE=(44,61),(44,62)
CONDITION="BlueJohtoGoldenrod.intro_complete? == true"
ENTER="BlueJohtoGoldenrod.ilex_entrance"
WOOD_SCRIPT="BlueJohtoGoldenrod.woodcutter; BlueJohtoGoldenrod.cut_reward"


def source_contract(game,root,git,revision):
    for rel,want in STOCK.items():
        REQUIRE(git(game,"rev-parse",f"{revision}:{rel}")==want and
                git(game,"hash-object","--no-filters",rel)==want,"Fonte nativa fora da revisão: "+rel)
    for rel in (INSIDE,WOOD_SOURCE,BIRD_SOURCE):
        REQUIRE(o.read(game,rel,limit=900_000).startswith(b"\x89PNG\r\n\x1a\n"),"Arte nativa não é PNG: "+rel)
    item=loads(o.read(game,ITEMS,limit=2_000_000)).get("HM01")
    REQUIRE(isinstance(item,RubyObject) and text(item.attrs["@move"])=="CUT" and
            item.attrs["@field_use"]==4,"HM01 nativa não é a HM de Cut.")
    REQUIRE(git(root,"rev-parse",f"HEAD:{GOLDENROD}")==GOLDENROD_BLOB,"História original de Ilex diverge.")
    raw=subprocess.run(["git","cat-file","blob",GOLDENROD_BLOB],cwd=root,stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE,check=True,timeout=10).stdout
    REQUIRE(len(raw)<24_000 and b"def self.cut_reward" in raw,"Script não é fonte de Ilex revisada.")
    return raw


def path_plan(ids):
    _,a,f,gate=ids
    return [(a,1,A_DOOR,gate,G_EAST_LAND,4),(gate,1,G_WEST,f,F_LAND,4),
            (f,1,F_DOOR,gate,G_WEST_LAND,6),(gate,2,G_EAST,a,A_LAND,6)]


def mount(payload,infos,ids,tools,rows):
    REQUIRE(not any(ILEX in (x["from_id"],x["to_id"]) for x in rows),
            "Doador já contém conexão de Ilex; reauditar a proposta.")
    classes,page,_,ruby,marshal,_=tools
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import room_grid,table_values
    finally:
        sys.path.pop(0)
    _,a,f,gate=ids
    def rel(n): return f"Data/Map{n:03d}.rxdata"
    maps={id:loads(payload[rel(id)]) for id in (a,f)}
    before={id:dict(m.attrs) for id,m in maps.items()}
    REQUIRE(gate not in infos and len(set(ids))==4 and all(w["@events"]=={} for w in before.values()) and
            [o.sha(before[id]["@data"].data) for id in (a,f)]==SHA_TERRAIN,
            "Exterior de Azalea/Ilex ou slot descartável divergente.")
    tiles=loads(payload[o.TILES])
    q,v=(g.Ground(maps[id],tiles) for id in (a,f))
    REQUIRE(q.shape==(58,54) and v.shape==(120,86) and
            [g.tile_stack(q,p) for p in (A_DOOR,A_LAND)]==[(1982,96),(120,)] and
            [g.tile_stack(v,p) for p in (F_DOOR,F_LAND,WOOD,WOOD_STANCE,FAR0,FAR0_STANCE,FAR1,FAR1_STANCE)]==
            [(1969,394),(398,),(1977,398),(394,),(398,),(394,),(394,),(398,)] and
            g.walk(q,HOME).get(A_DOOR)==8,"Fachadas, atores ou chão revisado mudou.")
    blocked=(WOOD,FAR0,FAR1)
    traversals=[(F_LAND,WOOD_STANCE),(WOOD_STANCE,FAR1_STANCE),(FAR1_STANCE,FAR0_STANCE),
                (FAR0_STANCE,FAR1_STANCE),(FAR1_STANCE,WOOD_STANCE),(WOOD_STANCE,F_DOOR)]
    REQUIRE([g.walk(v,x,blocked+(() if y==F_DOOR else (F_DOOR,))).get(y)
             for x,y in traversals]==[1,41,21,21,41,2],"Caminhos secos do lenhador e Farfetch'd divergentes.")
    inside=26
    REQUIRE(text(tiles[inside].attrs.get("@tileset_name"))=="Inside","Tileset Inside ausente.")
    _,flags=table_values(tiles[inside].attrs["@passages"].data,dimension=1)
    room=deepcopy(maps[a])
    room.attrs.update({"@width":20,"@height":16,"@tileset_id":inside,"@events":{},"@encounter_list":[],
                       "@autoplay_bgm":False,"@autoplay_bgs":False,
                       "@data":RubyData("Table",room_grid("center",flags,20,16))})
    for sound in ("@bgm","@bgs"):
        if isinstance(room.attrs.get(sound),RubyObject):
            room.attrs[sound].attrs["@name"]=b""
    room_grid_obj=g.Ground(room,tiles)
    REQUIRE(g.walk(room_grid_obj,G_EAST_LAND).get(G_WEST)==8 and
            g.walk(room_grid_obj,G_WEST_LAND).get(G_EAST)==8,"Vestíbulo não tem corredor leste/oeste.")
    maps[gate]=room
    row=deepcopy(infos[a]); row.attrs["@parent_id"]=a; row.attrs["@name"]=b"Ilex Gatehouse Lab"; infos[gate]=row

    def command(n,depth,*args):
        return ruby("RPG::EventCommand",code=n,indent=depth,parameters=list(args))

    for src,e,at,dst,arr,face in path_plan(ids):
        p=page(warp=(dst,*arr),touch=True)
        args=[0,dst,*arr,face,0]
        p.attrs["@list"][0].attrs["@parameters"][:]=args
        if src==gate and e==1:
            p.attrs["@list"]=[command(111,0,12,CONDITION.encode()),command(355,1,ENTER.encode()),
                             command(201,1,*args),command(0,1),command(411,0),command(355,1,ENTER.encode()),
                             command(0,1),command(412,0),command(0,0)]
        maps[src].attrs["@events"][e]=ruby("RPG::Event",id=e,name=f"JH_ILEX_QA_GATE_{src}_{e}".encode(),
                                          x=at[0],y=at[1],pages=[p])
    for e,pt,key,script,sprite in ((2,WOOD,"WOOD",WOOD_SCRIPT,"trainer_HIKER"),
            (3,FAR0,"FAR0","BlueJohtoGoldenrod.farfetchd(0)",BIRD_CHAR),
            (4,FAR1,"FAR1","BlueJohtoGoldenrod.farfetchd(1)",BIRD_CHAR)):
        p=page(script=script,sprite=sprite,touch=False)
        maps[f].attrs["@events"][e]=ruby("RPG::Event",id=e,name=("JH_ILEX_QA_"+key).encode(),
                                        x=pt[0],y=pt[1],pages=[p])
    out={rel(k):marshal(m,classes) for k,m in maps.items()}
    REQUIRE(all(loads(out[rel(k)])==m for k,m in maps.items()) and
            all(maps[k].attrs[key]==value for k in before for key,value in before[k].items() if key!="@events"),
            "Proposta modificou atributos/terreno original fora dos eventos.")
    return out
