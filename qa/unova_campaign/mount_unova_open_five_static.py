"""Build one isolated QA overlay of five approved opening maps, no engine."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from shutil import copy2

from mount_nuvema_interiors_static import mount, CONFIG, REGISTRY, create_layers, cells, route
from mount_unova_r01_v5 import ROOT, GAME_CLASSES, need, table, transfers, geo
from stage_unova_r01_v5_ci import run as route_stage
from compile_sinnoh_playable_j04 import passable_point
from server.ruby_marshal import loads
from stage import serialize

CENTER_ART = "interiors-initial-27/accumula-center-v1/Unova-Centro-de-Accumula-V1-mapa-32px.png"
CENTER_SHA = "62e5f419207febb3701389665eab8c1fceafb44f82bbf0fbd0c4f4b86730f63d"
ROUTE_ART = "routes/r01-v5/Unova-Rota-1-V5-mapa-32px.png"
CENTER = 4006
EXPECTED_MAPS = {4000,4001,4003,4004,4006}

def mount_center(center, city, tiles, archive):
    original=deepcopy(center)
    original_city=deepcopy(city)
    need([center.attrs["@width"],center.attrs["@height"]]==[20,13] and
         set(center.attrs["@events"])=={1,2},"Historical Center dimensions or events differ")
    back,delivery=(center.attrs["@events"][i] for i in (1,2))
    need([back.attrs["@x"],back.attrs["@y"]]==[9,12] and
         [delivery.attrs["@x"],delivery.attrs["@y"]]==[10,4],"Center events moved in original")
    calls=[c.attrs["@parameters"] for p in delivery.attrs["@pages"] for c in p.attrs["@list"] if c.attrs["@code"]==355]
    need(calls==[[b"BlueUnovaOpeningStory.deliver_report"]],"Unexpected Center delivery callback")
    old_links=transfers(center)
    need(len(old_links)==1 and old_links[0][0]==1 and old_links[0][1][:4]==[0,4005,24,9],
         "Center return no longer lands in Accumula")
    incoming,=[p for idx,p in transfers(city) if idx==2 and p[:2]==[0,CENTER]]
    need(incoming[2:4]==[9,11],"Expected previous Accumula landing in Center")
    new_arrival=(9,21); threshold=(9,22); approach=(10,17)
    incoming[2:4]=new_arrival
    back.attrs["@x"],back.attrs["@y"]=threshold
    delivery.attrs["@x"],delivery.attrs["@y"]=10,16
    # Credit/report pilot: reach the counter from the ground floor. Stairs and
    # mezzanine remain visual only; this does not add Center services or links.
    walk=set.union(set(),*(cells(rect) for rect in [(7,17,11,22),(6,17,6,21),
        (1,17,5,18),(12,17,16,17),(1,19,1,21),(5,19,5,21)]))
    anchors={new_arrival,threshold,approach}
    need(anchors<=walk and anchors<=route(walk,new_arrival),"Center doors/counter disconnected")
    raw=(archive/CENTER_ART).read_bytes()
    need(sha256(raw).hexdigest()==CENTER_SHA,"Wrong Center PNG")
    layer,flags,art=create_layers(raw,walk,20,24)
    i=len(tiles); name="UnovaApprovedInterior4006"
    tile=deepcopy(tiles[center.attrs["@tileset_id"]])
    tile.attrs.update({"@id":i,"@name":name.encode(),"@tileset_name":name.encode(),
        "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"",
        "@passages":table((len(flags),1,1),flags),
        "@priorities":table((len(flags),1,1),[0]*len(flags)),
        "@terrain_tags":table((len(flags),1,1),[0]*len(flags))})
    tiles.append(tile)
    center.attrs.update({"@tileset_id":i,"@width":20,"@height":24,
                         "@data":table((20,24,3),layer+[0]*(2*20*24))})
    need(transfers(center)==old_links,"Center outgoing changed")
    undo=deepcopy(city)
    match,=[p for idx,p in transfers(undo) if idx==2 and p[:2]==[0,CENTER]]
    match[2:4]=[9,11]
    need(undo==original_city,"Unexpected Accumula changes")
    ev=deepcopy(center.attrs["@events"])
    ev[1].attrs["@x"],ev[1].attrs["@y"]=9,12
    ev[2].attrs["@x"],ev[2].attrs["@y"]=10,4
    need(ev==original.attrs["@events"],"Unexpected Center event changes")
    return art,{"mapid":CENTER,"size":[20,24],"arrival":new_arrival,"threshold":threshold,
                "ground_floor_counter_approach":approach,"approved_sha256":CENTER_SHA,
                "upper_floor_activated":False,"new_services_activated":False}

def compile_all(stock,work,archive):
    work.mkdir()
    route_stage(stock,work/"route-baseline",archive/ROUTE_ART)
    base=work/"route-baseline"
    pilot=base/"pilot"
    r1=base/"r01-v5"
    out=work/"opening-overlay"
    (out/"Data").mkdir(parents=True)
    (out/"Graphics/Tilesets").mkdir(parents=True)
    tb="Data/Tilesets.rxdata"
    tiles=loads((r1/tb).read_bytes())
    base_tiles=loads((pilot/tb).read_bytes())
    need(tiles[:-1]==base_tiles,"Unexpected base tileset differences")
    common_prefix=deepcopy(tiles)
    ids=range(4000,4007)
    def source(n):
        rel=f"Data/Map{n}.rxdata"
        return (r1/rel) if (r1/rel).exists() else (pilot/rel)
    worlds={n:loads(source(n).read_bytes()) for n in ids}
    registry=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_text())["maps"]
    for n,key in {**REGISTRY,CENTER:"accumula_center",4004:"route_01"}.items():
        row=registry["unova:bw:"+key]
        need(row["owner"]=="unova" and row["id"]==n,"Opening map registry mismatch")
    receipts=[]
    for n in CONFIG:
        new,art,receipt=mount(worlds[n],tiles,n,archive,worlds[4002])
        worlds[n]=loads(new)
        (out/f"Graphics/Tilesets/UnovaApprovedInterior{n}.png").write_bytes(art)
        receipts.append(receipt)
    art,center=mount_center(worlds[CENTER],worlds[4005],tiles,archive)
    (out/"Graphics/Tilesets/UnovaApprovedInterior4006.png").write_bytes(art)
    copy2(r1/"Graphics/Tilesets/UnovaRoute01ApprovedV5.png",out/"Graphics/Tilesets")
    links=[]
    for n,world in worlds.items():
        for eid,p in transfers(world):
            need(p[0]==0 and p[1] in worlds,"Unexpected opening link")
            e=world.attrs["@events"][eid]
            x,y=e.attrs["@x"],e.attrs["@y"]
            need(passable_point(world,tiles,x,y),"Blocked threshold")
            need(passable_point(worlds[p[1]],tiles,*p[2:4]),"Blocked landing")
            links.append([n,eid,x,y,p[1],*p[2:4]])
    need(len(links)==12 and len({(x[0],x[4]) for x in links})==12,"Opening topology differs")
    edges={(x[0],x[4]) for x in links}
    need(all((v,u) in edges for u,v in edges),"Missing reciprocal door")
    need(tiles[:len(common_prefix)]==common_prefix,"Prior tileset entry changed")
    owners=[worlds[n].attrs["@tileset_id"] for n in EXPECTED_MAPS]
    need(len(set(owners))==5 and set(owners)==set(range(len(base_tiles),len(tiles))),"Tileset owner overlaps")
    (out/tb).write_bytes(serialize(tiles))
    for n,world in worlds.items():
        rel=f"Data/Map{n}.rxdata"
        encoded=serialize(world,GAME_CLASSES)
        need(loads(encoded)==world,"Opening map binary did not round-trip")
        (out/rel).write_bytes(encoded)
    need(not (out/"Data/MapInfos.rxdata").exists(),"MapInfos unexpectedly emitted")
    (work/"receipt.json").write_text(json.dumps({"combined_approved_mapids":sorted(EXPECTED_MAPS),
      "mounted_rooms":receipts,"accumula_center":center,"reciprocal_opening_transfers":links,
      "new_tileset_ids":sorted(owners),"engine_tested_by_this_job":False,"campaign_published":False},
      indent=2)+"\n")
    print("UNOVA_FIVE_APPROVED_MAPS_COMBINED_STATIC_OK", sorted(EXPECTED_MAPS), "reciprocal_passages",len(links))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("stock","work","archive"):
        p.add_argument("--"+arg,required=True,type=Path)
    a=p.parse_args()
    compile_all(a.stock.resolve(strict=True),a.work.resolve(),a.archive.resolve(strict=True))
