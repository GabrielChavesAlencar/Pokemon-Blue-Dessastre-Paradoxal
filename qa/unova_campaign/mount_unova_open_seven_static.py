"""Join original town art to the five-map UR03 staging; never touch main or Game.exe."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct

from mount_unova_open_five_static import compile_all
from mount_nuvema_interiors_static import cells, create_layers, route
from mount_unova_r01_v5 import GAME_CLASSES, ROOT, need, table, transfers
from compile_sinnoh_playable_j04 import passable_point
from server.ruby_marshal import loads
from stage import serialize

DATA = "Data/Tilesets.rxdata"
CONFIG = {
  4002: {
    "key":"nuvema_town","original":[30,23],"size":[28,34],
    "art":"exteriors/nuvema-v1/Unova-Nuvema-V1-mapa-32px.png",
    "sha":"7881384415358aaf5ed9c8927322772c849f3a79941c0f38bf30781d0a3016de",
    "open_floor":[(20,0,22,8),(8,7,8,8),(8,8,22,9),(7,8,10,16),
                  (7,16,22,17),(20,8,22,16),(14,14,14,17),
                  (13,17,15,24),(6,25,22,26),(13,24,15,26)],
    "ports":{1:(4001,(7,8),(7,9),(14,14),(14,15)),
             2:(4003,(23,8),(23,9),(8,7),(8,8)),
             3:(4004,(29,16),(28,16),(21,0),(21,1))},
  },
  4005: {
    "key":"accumula_town","original":[32,23],"size":[36,34],
    "art":"exteriors/accumula-v1/Unova-Accumula-V1-mapa-32px.png",
    "sha":"91e53b7ce730d17fdaaa255b07b80d709510abfe91827b7c9a2b08cb6938377f",
    "open_floor":[(21,18,25,30),(22,30,24,32),(20,12,21,18),
                  (18,12,23,20),(21,18,31,21),(28,17,30,18),
                  (10,12,17,12),(10,13,16,20)],
    "ports":{1:(4004,(0,12),(1,12),(23,32),(23,31)),
             2:(4006,(24,8),(24,9),(29,17),(29,18))},
  },
}

def at(event):
    return (event.attrs["@x"],event.attrs["@y"])

def tile_for(world, x, y):
    w=world.attrs["@width"]
    return struct.unpack_from("<H",world.attrs["@data"].data,20+2*(y*w+x))[0]

def mount_town(mid, worlds, tiles, archive, render_layers=create_layers):
    cfg=CONFIG[mid]
    world=worlds[mid]
    events=world.attrs["@events"]
    # The proven UR03 pilot is intentionally not the full campaign build. Abort
    # on any extra event rather than erase, move or seal a story or travel NPC.
    need(set(events)==set(cfg["ports"]),"Town not the original scoped pilot; protect later NPCs and gates")
    need([world.attrs["@width"],world.attrs["@height"]]==cfg["original"],"Original town dims changed")
    old_transfers=deepcopy(transfers(world))
    before=deepcopy(events)
    walk=set.union(set(),*(cells(rect) for rect in cfg["open_floor"]))
    anchors=set()
    changes=[]
    for eid,(neighbor,old_pos,old_landing,new_pos,new_landing) in cfg["ports"].items():
        e=events[eid]
        need(at(e)==old_pos,"Town threshold drift")
        outgoing,=[p for i,p in transfers(world) if i==eid and p[:2]==[0,neighbor]]
        incoming,=[p for _,p in transfers(worlds[neighbor]) if p[:2]==[0,mid]]
        need(tuple(incoming[2:4])==old_landing,"Twin landing drift")
        anchors|={new_pos,new_landing}
        need(abs(new_pos[0]-new_landing[0])+abs(new_pos[1]-new_landing[1])==1,"Landing isn't adjacent")
        e.attrs["@x"],e.attrs["@y"]=new_pos
        incoming[2:4]=new_landing
        changes.append([eid,neighbor,new_pos,new_landing])
    check=deepcopy(events)
    for eid,(_,old_pos,_,_,_) in cfg["ports"].items():
        check[eid].attrs["@x"],check[eid].attrs["@y"]=old_pos
    need(check==before and transfers(world)==old_transfers,"Original town event or guard changed")
    need(anchors<=walk and anchors<=route(walk,min(anchors)),f"Disconnected approved footprint for {mid}; outside mask: {sorted(anchors-walk)}")
    w,h=cfg["size"]
    raw=(archive/cfg["art"]).read_bytes()
    need(sha256(raw).hexdigest()==cfg["sha"],"Town PNG signature differs")
    layer,flags,art=render_layers(raw,walk,w,h)
    new_id=len(tiles); slug=f"UnovaApprovedTown{mid}"
    tile=deepcopy(tiles[world.attrs["@tileset_id"]])
    tile.attrs.update({"@id":new_id,"@name":slug.encode(),"@tileset_name":slug.encode(),
        "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"",
        "@passages":table((len(flags),1,1),flags),
        "@priorities":table((len(flags),1,1),[0]*len(flags)),
        "@terrain_tags":table((len(flags),1,1),[0]*len(flags))})
    tiles.append(tile)
    world.attrs.update({"@tileset_id":new_id,"@width":w,"@height":h,"@data":table((w,h,3),layer+[0]*(2*w*h))})
    return slug,art,{"map":mid,"reconnected":changes,"sha":cfg["sha"],"size":cfg["size"],
              "later_campaign_npcs_and_guards": "not applied: must rebind against their actual campaign base"}

def run(stock, work, archive, towns, renderers=None):
    renderers = renderers or {}
    compile_all(stock,work,archive)
    out=work/"opening-overlay"
    worlds={mid:loads((out/f"Data/Map{mid}.rxdata").read_bytes()) for mid in range(4000,4007)}
    prev=loads((out/DATA).read_bytes())
    tiles=deepcopy(prev)
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    records=[]
    for mid in towns:
        cfg=CONFIG[mid]
        row=reg["unova:bw:"+cfg["key"]]
        need(row["id"]==mid and row["owner"]=="unova","Registry owner changed")
        name,art,proof=mount_town(mid,worlds,tiles,archive,renderers.get(mid,create_layers))
        (out/f"Graphics/Tilesets/{name}.png").write_bytes(art)
        records.append(proof)
    need(tiles[:len(prev)]==prev,"Previous tilesets changed")
    links=[]
    for mid,world in worlds.items():
        for eid,p in transfers(world):
            x,y=at(world.attrs["@events"][eid]);dst=p[1];dx,dy=p[2:4]
            need(p[0]==0 and dst in worlds,"Unexpected outbound link")
            for q,x0,y0 in ((world,x,y),(worlds[dst],dx,dy)):
                need(0<=x0<q.attrs["@width"] and 0<=y0<q.attrs["@height"],"Door outside map")
                need(passable_point(q,tiles,x0,y0),"Blocked landing in combined maps")
            links.append([mid,eid,x,y,dst,dx,dy])
    edges={(q[0],q[4]) for q in links}
    need(len(links)==len(edges)==12 and all((v,u) in edges for u,v in edges),"Reciprocity changed")
    need(not any(q[4] in (4047,4078) for q in links),"New area enabled in pilot")
    for mid,world in worlds.items():
        art=serialize(world,GAME_CLASSES)
        need(loads(art)==world,"Map serialization failed")
        (out/f"Data/Map{mid}.rxdata").write_bytes(art)
    (out/DATA).write_bytes(serialize(tiles))
    mounted_ids=sorted({4000,4001,4003,4004,4006,*towns})
    (work/"seven-receipt.json").write_text(json.dumps({"scope":"UR03 QA only, not combined campaign",
       "mounts":mounted_ids,"towns":records,"links":links,"engine_tested_by_this_job":False,
       "campaign_deployed":False},indent=2)+"\n")
    print("UNOVA_APPROVED_PILOT_TOWNS_STATIC_OK",mounted_ids,"links",len(links))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("stock","work","archive"):
        p.add_argument("--"+arg,required=True,type=Path)
    p.add_argument("--towns", choices=CONFIG, type=int, nargs="+", required=True)
    a=p.parse_args()
    need(len(set(a.towns))==len(a.towns),"Duplicate town")
    run(a.stock.resolve(strict=True),a.work.resolve(),a.archive.resolve(strict=True),a.towns)
