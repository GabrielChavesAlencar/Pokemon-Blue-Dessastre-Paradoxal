"""Assemble the approved Wellspring 1F on the historical closed-route QA base only."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from subprocess import check_output

from mount_nuvema_interiors_static import create_layers, route as reachable
from mount_unova_r01_v5 import ROOT, GAME_CLASSES, need, table, transfers
from build_johto_events import event_page, ruby
from compile_sinnoh_playable_j04 import passable_point
from server.ruby_marshal import loads
from stage import serialize
from un03_kanto_corridor_draft import OUTSIDE_SHA, source_cases
from un03_kanto_palette_inventory import PREFIX
from un04_route3_kanto_source import ROUTE_N_RESERVED, data_patch, proof
from unova_r02_v2_visual_preflight import inside
from un04_wellspring_kanto_layout import prove as legacy_cave

CAVE, R3 = 4076, 4048
CAVE_KEY, R3_KEY = "unova:bw:wellspring_cave", "unova:bw:route_03"
ART="interiors-initial-27/wellspring-1f-v1/Unova-Wellspring-1F-V1-mapa-32px.png"
PIN="eda87d5e62cd25e3eb46d29fdf6c70cf78addd1caccc9299e33c684728517414"
DONOR="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
DOOR, ARRIVAL, ROUTE_LANDING = (30,6),(29,6),(12,1)

def cave_mask(g):
    p=g["traced_points_source_xy"]
    need(g["id"]==CAVE and g["key"]==CAVE_KEY and g["art"]["grid"]==[33,28] and
         g["art"]["raw_sha256"]==PIN,"Approved geometry identity changed")
    water, south, rocks=set(), set(), set()
    dry=set()
    for y in range(28):
        for x in range(33):
            c=(x,y)
            at=(16*x+8,16*y+8)
            if inside(*at,p["water"]): water.add(c)
            if inside(*at,p["b1f_landing_visible_but_not_activated"]): south.add(c)
            if any(inside(*at,z) for z in p["central_cliff_rocks"]+[p["upper_middle_rim"]]): rocks.add(c)
            if inside(*at,p["cave_floor_silhouette"]): dry.add(c)
    allowed=dry-water-south-rocks
    need({DOOR,ARRIVAL}<=allowed,"Wellspring doorway no longer lands on floor")
    opened=reachable(allowed,ARRIVAL)
    # Route 3 entry is the only transition in this QA slice. No bridge,
    # no Surf/B1F rescue logic, and no alternate exit to the south shelf.
    need({DOOR,(27,6),(22,6),(24,11)}<=opened,"Dry approach is disconnected")
    need((27,21) in allowed and (27,21) not in opened and not opened&(water|south),
         "A dry shortcut to the southwest stair or water was introduced")
    need(all(0<x<32 and 0<y<27 for x,y in opened),"Unexpected outer boundary opening")
    return opened,water,south

def add_warp(world, threshold, dest, landing, direction):
    need(not world.attrs["@events"],"Refusing to replace any story or access event")
    p=event_page(warp=(dest,*landing),touch=True)
    p.attrs["@list"][0].attrs["@parameters"][4]=direction
    world.attrs["@events"][1]=ruby("RPG::Event",id=1,x=threshold[0],y=threshold[1],
                                  name=b"Unova QA reciprocal door",pages=[p])

def build(stock, work, archive, frlg):
    checked=check_output(["git","-C",str(stock),"rev-parse","HEAD"],text=True).strip()
    need(checked==DONOR and stock.resolve()!=work.resolve(),"Wrong stock revision or out path")
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for key,i in ((CAVE_KEY,CAVE),(R3_KEY,R3)):
        row=reg[key]
        need(row["id"]==i and row["owner"]=="unova" and row["state"]=="reserved","MapID ownership drift")
    geo=json.loads((ROOT/"qa/mapid_lab/unova-wellspring-1f-v1-geometry.json").read_bytes())
    opened,water,south=cave_mask(geo)
    raw=(archive/ART).read_bytes()
    need(sha256(raw).hexdigest()==PIN,"Wrong approved Wellspring art")
    layer,flags,cave_png=create_layers(raw,opened,33,28)
    proof_cases={}
    proof(frlg,detached_output=proof_cases)
    old_r3=loads(proof_cases["route3"])
    r3=deepcopy(old_r3)
    evidence,out_pal=source_cases(frlg)
    # Historical seam used to prove the pair in isolation. Never exports
    # this old Route 3 when grafting the new cave onto the campaign.
    data_patch(r3,ROUTE_N_RESERVED,evidence["tiles"]["path"]["tile"],0,width=40,height=30)
    out_png=check_output(["7z","x","-so",str(frlg),PREFIX+"Graphics/Tilesets/Outside.png"],timeout=30)
    need(sha256(out_png).hexdigest()==OUTSIDE_SHA,"Unexpected Route 3 QA art")
    infos=loads((stock/"Data/MapInfos.rxdata").read_bytes())
    tiles=loads((stock/"Data/Tilesets.rxdata").read_bytes())
    before_infos,before_tiles=deepcopy(infos),deepcopy(tiles)
    need(len(infos)==207 and not ({R3,CAVE,4040}&infos.keys()) and
         not any((stock/f"Data/Map{i}.rxdata").exists() for i in (R3,CAVE)),
         "Stock map ownership collided")
    legacy_cave(frlg,detached=proof_cases)
    cave=loads(proof_cases["wellspring"])
    cave.attrs.update({"@width":33,"@height":28,"@data":table((33,28,3),layer+[0]*(2*33*28))})
    need(not cave.attrs["@events"] and not cave.attrs["@encounter_list"],
         "The source corridor is not the historical empty QA copy")
    for world,template,name in ((r3,out_pal,"UnovaRoute3HistoricalQA"),
                                 (cave,out_pal,"UnovaWellspringApproved4076")):
        pal=deepcopy(template)
        slot=len(tiles)
        pal.attrs.update({"@id":slot,"@name":name.encode(),"@tileset_name":name.encode(),
            "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
        if world is cave:
            pal.attrs.update({"@passages":table((len(flags),1,1),flags),
                 "@priorities":table((len(flags),1,1),[0]*len(flags)),
                 "@terrain_tags":table((len(flags),1,1),[0]*len(flags))})
        tiles.append(pal)
        world.attrs["@tileset_id"]=slot
    add_warp(r3,ROUTE_N_RESERVED,CAVE,ARRIVAL,4)
    add_warp(cave,DOOR,R3,ROUTE_LANDING,2)
    delta={}
    for i,m in ((R3,r3),(CAVE,cave)):
        raw_map=serialize(m,GAME_CLASSES)
        need(loads(raw_map)==m,"Native map round trip changed")
        infos[i]=ruby("RPG::MapInfo",name=f"[Unova QA] {i}".encode(),parent_id=0,
                      order=max(v.attrs["@order"] for v in infos.values())+1,
                      expanded=False,scroll_x=0,scroll_y=0)
        delta[f"Data/Map{i}.rxdata"]=raw_map
    need(transfers(r3)[0][1][:5]==[0,CAVE,*ARRIVAL,4] and
         transfers(cave)[0][1][:5]==[0,R3,*ROUTE_LANDING,2],"Reciprocal seam changed")
    for m,points in ((r3,(ROUTE_N_RESERVED,ROUTE_LANDING)),(cave,(DOOR,ARRIVAL))):
        need(all(passable_point(m,tiles,*p) for p in points),"Blocked serialized landing")
    need(all(infos[id]==v for id,v in before_infos.items()) and tiles[:len(before_tiles)]==before_tiles,
         "Pre-existing index or tilesets changed")
    delta.update({"Data/MapInfos.rxdata":serialize(infos),"Data/Tilesets.rxdata":serialize(tiles),
        "Graphics/Tilesets/UnovaRoute3HistoricalQA.png":out_png,
        "Graphics/Tilesets/UnovaWellspringApproved4076.png":cave_png})
    work.mkdir(exist_ok=False)
    for name,data in delta.items():
        dest=work/"isolated-overlay"/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
    receipt={"approved_map":CAVE,"unchanged_historical_neighbor":R3,
             "dry_cells":len(opened),"sealed_water_cells":len(water),"sealed_stair_cells":len(south),
             "checked_directions":2,"campaign_branch_data_not_changed":True,
             "campaign_events_in_this_fixture":False,"native_engine":False,"new_mapid_reservation":False}
    (work/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("UNOVA_APPROVED_WELLSPRING_DRY_QA_STATIC_OK",json.dumps(receipt))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("stock","work","archive","frlg"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    build(a.stock,a.work,a.archive,a.frlg)
