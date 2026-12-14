"""Mount the approved Route 2 V2 on the isolated seven-map Unova pilot."""
import argparse
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image
from mount_unova_r01_v5 import GAME_CLASSES, ROOT, need, table, transfers
from author_sinnoh_playable_j10 import build_rxdata
from build_johto_events import command, event_page, ruby
from compile_sinnoh_playable_j04 import passable_point
from mount_nuvema_interiors_static import cells, route as reachable
from mount_unova_accumula_raster_static import build as accumula, stage_script
from server.ruby_marshal import loads
from source_inventory import git_blob
from stage import serialize
from un02_bianca_house_draft import PLACEHOLDER_PINS
from un02_bianca_scene import SCENE_ART
from unova_r02_v2_visual_preflight import SOURCE, audit, inside

ART="routes/r02-v2/Unova-Rota-2-V2-mapa-32px.png"
CITY,R2=4005,4047
CITY_EDGE,CITY_LANDING=(0,11),(1,11)
SOUTH,ARRIVAL,SHOES=(24,40),(23,40),(22,40)
BIANCA,BIANCA_APPROACH=(51,3),(51,4)
NORTH_EDGE,NORTH_STOP=(51,0),(51,1)
G,V=(14,15),(14,16)
N,N_APPROACH=(16,15),(16,16)
FLAG_TILE,BLOCK_TILE=385,384
MODULES=("un02_bianca_scene","un02_juniper_lab","un02_town_map","un02_route1_group",
    "un02_capture_demo","un02_capture_reward","un02_accumula_center","un02_plasma_speech","un02_n_first_battle",
    "un02_starter_gift","un02_mom_xtransceiver","un02_route2_passability","un02_route2_shoes",
    "un03_route2_bianca")

def footprint(g):
    p=g["preview"]
    allowed={(x,y) for x in range(64) for y in range(64)
                 if inside(x+.5,y+.5,p["main_road_polygon"])}
    # Ledges are kept solid until directional jumping is tested in the engine.
    # Flat side paths keep the trip possible in both directions.
    for rect in ((17,34,18,38),(17,34,20,34),(17,38,20,38),
                 (43,15,43,23),(41,15,43,15),(41,23,43,23)):
        allowed|=cells(rect)
    for lo,hi,y in p["south_only_visual_ledges"]:
        allowed-={(x,int(y)) for x in range(64) if lo<=x+.5<=hi}
    allowed-={(23,39),(23,41)}
    goal={SOUTH,ARRIVAL,SHOES,BIANCA,BIANCA_APPROACH,NORTH_STOP}
    need(goal<=allowed,"Approved Route 2 anchors disconnected from collision")
    walk=allowed-{BIANCA}
    need(goal-{BIANCA}<=reachable(walk,ARRIVAL) and
         NORTH_STOP not in reachable(walk-{SHOES},ARRIVAL),"Shoes cue bypass or impassable route")
    need(NORTH_EDGE not in allowed and (15,42) not in allowed and
         all(0<x<63 and 0<y<63 for x,y in allowed),"Rota 2 opens north/Strength/outer edge")
    return allowed

def apply_event(m,eid,pt,page,title):
    need(eid not in m.attrs["@events"],"Reserved event ID occupied")
    e=ruby("RPG::Event",id=eid,x=pt[0],y=pt[1],name=title.encode(),pages=[page])
    m.attrs["@events"][eid]=e

def rebind_code(text, old, new):
    need(text.count(old)==1,"Historical callback binding drifted")
    return text.replace(old,new,1)

def scripts():
    loc=Path(__file__).parent
    raw={name:(loc/(name+".rb")).read_text("utf-8") for name in MODULES}
    for name,old,new in (
        ("un02_route2_passability","==[15,0]","==[0,11]"),
        ("un02_route2_shoes","[18, 31].freeze","[22, 40].freeze"),
        ("un03_route2_bianca","[13, 2].freeze","[51, 4].freeze"),
        ("un02_plasma_speech","[18,16].freeze","[14,16].freeze"),
        ("un02_n_first_battle","[20,15].freeze","[16,16].freeze"),
        ("un02_accumula_center","[8,8].freeze","[10,17].freeze")):
        raw[name]=rebind_code(raw[name],old,new)
    accumula_code=(loc/"mount_unova_accumula_raster_static.rb").read_text("utf-8")
    route_code=accumula_code.replace("Accumula","Route2").replace("4005","4047").replace(
        "UnovaApprovedTown4047","UnovaApprovedRoute24047").replace("(0...3)","(0...4)").replace(
        "1152","2048").replace("1088","2048").replace("unova_qa_", "unova_route2_qa_")
    need("MAP = 4047" in route_code and "UnovaApprovedRoute24047" in route_code and
         route_code.count("(0...4)")==2,"Route 2 raster is incorrectly scoped")
    return ("\n".join(raw.values())+"\n"+accumula_code+"\n"+route_code).encode("utf-8")

def mount(stock, work, archive):
    approved=archive/ART
    g=json.loads(SOURCE.read_bytes())
    audit(g,approved)
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    e=reg["unova:bw:route_02"]
    need((e["id"],e["owner"],e["state"])==(R2,"unova","reserved"),"Route 2 MapID ownership changed")
    raw_assets={}
    for name in ("NPC_FRLG_Ruin_Maniac","NPC_FRLG_Mr_Fuji","NPC_B1W1_Bianca"):
        namepath=f"Graphics/Characters/{name}.png"
        content=(stock/namepath).read_bytes()
        need(sha256(content).hexdigest()==SCENE_ART[name] if name in SCENE_ART else
             (git_blob(content),len(content))==tuple(PLACEHOLDER_PINS[namepath][:2]),
             "Rota 2 scene sprite source changed")
        raw_assets[namepath]=content
    r2mask=footprint(g)
    accumula(stock,work,archive)
    overlay=work/"opening-overlay"
    data=overlay/"Data"
    infos=loads((work/"route-baseline/pilot/Data/MapInfos.rxdata").read_bytes())
    need(set(range(4000,4007))<=infos.keys() and len(infos)==214,
         "Wrong parent index for the seven-map historical QA pilot")
    tiles=loads((data/"Tilesets.rxdata").read_bytes())
    need(R2 not in infos and not (data/f"Map{R2}.rxdata").exists() and 4040 not in infos,
         "Route 2 or reserved castle unexpectedly mounted")
    pre_infos=deepcopy(infos)
    pre_tiles=deepcopy(tiles)
    city=loads((data/"Map4005.rxdata").read_bytes())
    before_events=deepcopy(city.attrs["@events"])
    need(set(before_events)=={1,2},"Unexpected Accumula events; do not overwrite real campaign")
    city_data=city.attrs["@data"]
    city_tiles=[int.from_bytes(city_data.data[i:i+2],"little") for i in range(20,len(city_data.data),2)]
    width,height=city.attrs["@width"],city.attrs["@height"]
    apron=cells((0,11,10,12))
    for x,y in apron:
        city_tiles[y*width+x]=FLAG_TILE
    city.attrs["@data"]=table((width,height,3),city_tiles)
    for pos in (CITY_EDGE,CITY_LANDING,G,V,N,N_APPROACH,(10,12)):
        need(passable_point(city,tiles,*pos),"Accumula entrance or local story actor blocked")
    base_anchors={(i%width,i//width) for i,v in enumerate(city_tiles[:width*height]) if v==FLAG_TILE}
    need({(23,31),(29,18),V,N_APPROACH}<=reachable(base_anchors-{G,N},CITY_LANDING),
         "New west seam or established pilot doors disconnected")
    inbound=event_page(warp=(R2,*ARRIVAL),touch=True)
    warp,done=inbound.attrs["@list"]
    warp.attrs["@parameters"][4]=4
    warp.attrs["@indent"]=1
    inbound.attrs["@list"]=[command(111,12,b"BlueUnovaRoute2Passage.unlocked?"),
                            warp,command(412),done]
    apply_event(city,3,CITY_EDGE,inbound,"Entrada Rota 2 condicionada a N")
    gh=event_page(sprite="NPC_FRLG_Mr_Fuji",script="BlueUnovaPlasmaSpeech.play")
    gh.attrs["@list"]=[command(0)]
    apply_event(city,4,G,gh,"Ghetsis BW1 QA")
    cue=event_page(script="BlueUnovaPlasmaSpeech.play")
    cue.attrs.update({"@trigger":1,"@through":True})
    apply_event(city,5,V,cue,"Discurso Plasma BW1 QA")
    ne=event_page(sprite="NPC_FRLG_Ruin_Maniac",script="BlueUnovaFirstN.play")
    ne.attrs["@direction_fix"]=True
    apply_event(city,6,N,ne,"N BW1 QA")
    need(all(city.attrs["@events"][k]==v for k,v in before_events.items()),"Previous city events changed")
    slot=len(tiles)
    pal=deepcopy(tiles[city.attrs["@tileset_id"]])
    label=b"UnovaApprovedRoute24047"
    pal.attrs.update({"@id":slot,"@name":label,"@tileset_name":label})
    tiles.append(pal)
    count=64*64
    layer=[FLAG_TILE if (x,y) in r2mask else BLOCK_TILE for y in range(64) for x in range(64)]
    road=loads(build_rxdata({"width":64,"height":64,"tileset_id":slot,
                            "layers":[layer,[0]*count,[0]*count]},b""))
    back=event_page(warp=(CITY,*CITY_LANDING),touch=True)
    back.attrs["@list"][0].attrs["@parameters"][4]=6
    apply_event(road,1,SOUTH,back,"Rota 2 retorno UN02 QA")
    shoe=event_page(script="BlueUnovaRoute2Shoes.play",touch=True)
    apply_event(road,2,SHOES,shoe,"Tenis de Corrida BW1 QA")
    rival=event_page(sprite="NPC_B1W1_Bianca",script="BlueUnovaRoute2Bianca.play")
    rival.attrs["@direction_fix"]=True
    apply_event(road,3,BIANCA,rival,"Bianca Rota 2 BW1 QA")
    need(transfers(road)[0][1][:5]==[0,CITY,*CITY_LANDING,6] and len(transfers(road))==1 and
         [v for k,v in transfers(city) if k==3]==[[0,R2,*ARRIVAL,4,0]],
         "Reciprocal map transfer or direction changed")
    for p in (ARRIVAL,SOUTH,SHOES,BIANCA_APPROACH,NORTH_STOP):
        need(passable_point(road,tiles,*p),"Serialized Route 2 anchor blocked")
    infos[R2]=ruby("RPG::MapInfo",name=b"[Unova QA] Rota 2 V2",parent_id=CITY,
                   order=max(v.attrs["@order"] for v in infos.values())+1,expanded=False,scroll_x=0,scroll_y=0)
    need(all(infos[k]==v for k,v in pre_infos.items()) and tiles[:len(pre_tiles)]==pre_tiles,
         "Unrelated map or tileset records changed")
    for mid,m in ((CITY,city),(R2,road)):
        native=serialize(m,GAME_CLASSES)
        need(loads(native)==m,"Native Route 2 map round trip failed")
        (data/f"Map{mid}.rxdata").write_bytes(native)
    (data/"MapInfos.rxdata").write_bytes(serialize(infos))
    (data/"Tilesets.rxdata").write_bytes(serialize(tiles))
    atlas=overlay/"Graphics/Tilesets/UnovaApprovedRoute24047.png"
    atlas.write_bytes((overlay/"Graphics/Tilesets/UnovaApprovedTown4005.png").read_bytes())
    with Image.open(approved) as f:
        art=f.convert("RGBA")
    need(art.size==(2048,2048),"Route 2 is not the exact approved grid")
    folder=overlay/"Graphics/Pictures/UnovaRoute2QA"
    folder.mkdir()
    rebuilt=Image.new("RGBA",art.size)
    for i in range(16):
        x,y=(i%4)*512,(i//4)*512
        p=folder/f"{i:03d}.png"
        art.crop((x,y,x+512,y+512)).save(p)
        with Image.open(p) as chunk:
            rebuilt.paste(chunk,(x,y))
    need(art.tobytes()==rebuilt.tobytes(),"Route 2 raster changed approved pixels")
    for n,content in raw_assets.items():
        p=overlay/n
        p.parent.mkdir(exist_ok=True,parents=True)
        p.write_bytes(content)
    code=scripts()
    (work/"route2-qa-source.rb").write_bytes(code)
    stage_script(stock/"Data/Scripts.rxdata",data/"Scripts.rxdata",code)
    receipt={"approved_map":R2,"pixel_exact_chunks":16,"walkable_cells":len(r2mask),
             "north_closed":True,"strength_closed":True,"two_way_accumula_static":True,
             "callbacks_unchanged_except_spatial_coordinates":True,
             "n_plasma_and_bianca_shoes_events_serialized":True,"qa_only":True,
             "grass_encounters_in_this_overlay":False,"engine_run":False,"campaign_changed":False}
    (work/"route2-approved-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("UNOVA_APPROVED_ROUTE2_BW1_RASTER_STATIC_OK",json.dumps(receipt))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("stock","work","archive"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    mount(a.stock,a.work,a.archive)
