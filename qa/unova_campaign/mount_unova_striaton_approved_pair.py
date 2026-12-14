"""Compose the approved Striaton plaza and nine-panel gym in one disposable overlay."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from shutil import copytree
import struct

from mount_unova_independent_geometry import build, ROOT, need, loads, serialize, transfers, route
from mount_unova_striaton_gym_panels_static import attach
from mount_unova_r01_v5 import GAME_CLASSES
from build_johto_events import event_page
from mount_unova_route2_approved_static import apply_event
from mount_unova_accumula_raster_static import stage_script
from compile_sinnoh_playable_j04 import passable_point

CITY,GYM=4066,4067
CITY_DOOR,CITY_LAND=(54,10),(54,11)
GYM_DOOR,GYM_LAND=(8,31),(8,30)

def open_tile(m, point):
    x,y=point
    a=m.attrs
    n=a["@width"]*a["@height"]
    idx=y*a["@width"]+x
    data=a["@data"]
    current=bytearray(data.data)
    need(struct.unpack_from("<H",current,20+idx*2)==(384,) and 0<=idx<n,
         "Door not blocked in detached base")
    struct.pack_into("<H",current,20+idx*2,385)
    data.data=bytes(current)

def mask(m,tiles):
    points=set()
    for y in range(m.attrs["@height"]):
        for x in range(m.attrs["@width"]):
            try:
                if passable_point(m,tiles,x,y):
                    points.add((x,y))
            except ValueError as e:
                if str(e)!="SINNOH_J04_BLOCKED:EVENT_TILE_BLOCKED":
                    raise
    return points

def unique_raster(work,mid):
    code=(work/"raster.rb").read_text()
    for name in ("unova_qa_chunks","unova_qa_move_chunks","unova_qa_release_chunks"):
        need(name in code,"Unknown raster renderer helper")
        code=code.replace(name,name+str(mid))
    return code

def compose(stock,work,archive):
    a,b=work/"city",work/"gym"
    build("striaton",stock,a,archive)
    attach(stock,b,archive)
    a_data,b_data=(w/"overlay/Data" for w in (a,b))
    c_map=loads((a_data/"Map4066.rxdata").read_bytes())
    g_map=loads((b_data/"Map4067.rxdata").read_bytes())
    tiles,g_tiles=(loads((x/"Tilesets.rxdata").read_bytes()) for x in (a_data,b_data))
    infos,g_infos=(loads((x/"MapInfos.rxdata").read_bytes()) for x in (a_data,b_data))
    stock_tiles=loads((stock/"Data/Tilesets.rxdata").read_bytes())
    stock_infos=loads((stock/"Data/MapInfos.rxdata").read_bytes())
    need(tiles[:-1]==g_tiles[:-1]==stock_tiles and CITY in infos and GYM not in infos
         and CITY not in g_infos and GYM in g_infos and 4040 not in infos,"Overlay inputs unexpectedly overlap")
    need(tiles[-1].attrs["@tileset_name"] != g_tiles[-1].attrs["@tileset_name"],"Graphics namespace collision")
    g_tiles[-1].attrs["@id"]=len(tiles)
    g_map.attrs["@tileset_id"]=len(tiles)
    tiles.append(g_tiles[-1])
    g_infos[GYM].attrs["@order"]=infos[CITY].attrs["@order"]+1
    infos[GYM]=g_infos[GYM]
    need({k:v for k,v in infos.items() if k not in (CITY,GYM)}==stock_infos,
         "Unrelated maps in shared index changed")

    geo=json.loads((ROOT/"qa/mapid_lab/unova-striaton-v1-geometry.json").read_bytes())
    face=geo["geometry"]["building_facades"]["gym_cafe"]
    doorx=face["native_pos"][0]+face["stock_offset"][0]
    doory=face["native_pos"][1]+face["stock_offset"][1]
    need(doorx//32==CITY_DOOR[0] and doory//32+1==CITY_DOOR[1],"City door no longer aligns with gym facade")
    gym_geo=json.loads((ROOT/"qa/mapid_lab/unova-striaton-gym-v1-geometry.json").read_bytes())
    x1,y1,x2,y2=gym_geo["geometry_px_top_left"]["single_south_entrance_mat"]
    px,py=(GYM_DOOR[0]+.5)*32,(GYM_DOOR[1]+.5)*32
    need(x1<=px<=x2 and y1<=py<=y2,"Gym threshold off entrance mat")

    c_prev,g_prev=mask(c_map,tiles),mask(g_map,tiles)
    for m,door,peer,land,eid,facing in (
        (c_map,CITY_DOOR,GYM,GYM_LAND,1,8),(g_map,GYM_DOOR,CITY,CITY_LAND,10,2)):
        open_tile(m,door)
        page=event_page(warp=(peer,*land),touch=True)
        page.attrs["@list"][0].attrs["@parameters"][4]=facing
        apply_event(m,eid,door,page,"Striaton QA two-way internal door")
    cm,gm=mask(c_map,tiles),mask(g_map,tiles)
    need(cm==c_prev|{CITY_DOOR} and gm==g_prev|{GYM_DOOR} and
         {CITY_LAND,CITY_DOOR}<=route(cm,(47,12)) and
         GYM_DOOR in route(gm,GYM_LAND) and (9,6) not in route(gm,GYM_LAND),
         "Doorway opened another cell or bypassed the puzzle")
    need({(x,y) for x,y in cm if x in (0,76) or y in (0,27)}==set() and
         {(x,y) for x,y in gm if x in (0,17) or y in (0,31)}=={GYM_DOOR},"Unexpected external connection")
    for obj,expect in ((c_map,[0,GYM,*GYM_LAND,8]),(g_map,[0,CITY,*CITY_LAND,2])):
        actual=[p[:5] for _,p in transfers(obj)]
        need(actual==[expect],"Unexpected or duplicate transfer")
    need(set(c_map.attrs["@events"])=={1} and set(g_map.attrs["@events"])==set(range(1,11)),
         "Unexpected change to puzzle events")
    out=work/"overlay"
    data=out/"Data"
    data.mkdir(parents=True)
    copytree(a/"overlay/Graphics",out/"Graphics")
    copytree(b/"overlay/Graphics",out/"Graphics",dirs_exist_ok=True)
    for n,o,klass in (("Map4066.rxdata",c_map,GAME_CLASSES),("Map4067.rxdata",g_map,GAME_CLASSES),
                      ("Tilesets.rxdata",tiles,None),("MapInfos.rxdata",infos,None)):
        raw=serialize(o,klass) if klass else serialize(o)
        need(loads(raw)==o,"Pair serialization differs: "+n)
        (data/n).write_bytes(raw)
    code=unique_raster(a,CITY)+"\n"+unique_raster(b,GYM)+"\n"+(b/"panels.rb").read_text()
    (work/"pair.rb").write_text(code)
    stage_script(stock/"Data/Scripts.rxdata",data/"Scripts.rxdata",code.encode())
    report={"mapids":[CITY,GYM],"encoded_transfers":2,"open_city_boundary_cells":0,
        "gym_panels":9,"engine_test":False,"campaign_published":False,
        "raster_sha256":sha256(code.encode()).hexdigest()}
    (work/"pair-receipt.json").write_text(json.dumps(report,indent=2)+"\n")
    print("UNOVA_APPROVED_STRIATON_CITY_GYM_PAIR_STATIC_OK",json.dumps(report))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("stock","work","archive"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    compose(a.stock,a.work,a.archive)
