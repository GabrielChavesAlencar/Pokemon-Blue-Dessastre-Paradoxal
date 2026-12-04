"""Geometry-only contract for Poco Path > Farol > Area One > Los Platos."""
from collections import deque
from dataclasses import dataclass
from hashlib import sha256
import json

import paldea_area_one as region
import paldea_lighthouse as lighthouse
import paldea_los_platos as town
import paldea_poco_path as poco
import paldea_cabo_poco as kanto

MARKER="MAPID_PALDEA_A03F_LIGHTHOUSE_ROAD_DETACHED_GEOMETRY_ONLY"
SOURCES={
    "captured_scene":"https://www.youtube.com/watch?v=xFi5NwtSSwM",
    "geography_crosscheck":"https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Scarlet_and_Violet/Part_2#Road_to_Los_Platos",
    "lookout_sequence":"https://www.gamerguides.com/pokemon-scarlet-and-violet/guide/beginning-walkthrough/walkthrough/inlet-grotto-and-poco-path-lighthouse",
}
MAPS={
    8028:("paldea_poco_path_layout.json",poco.terrain),
    8030:("paldea_lighthouse_layout.json",lighthouse.paint),
    8012:("paldea_area_one_layout.json",region.terrain),
    8001:("paldea_los_platos_layout.json",town.terrain),
}
ROLE={
    "path_north":(8028,"south_province_area_one",(22,1),(22,0)),
    "lighthouse_south":(8030,"poco_path",(8,26),(8,27)),
    "lighthouse_north":(8030,"south_province_area_one",(8,12),(8,11)),
    "province_south":(8012,"poco_path",(28,50),(28,51)),
    "province_town":(8012,"los_platos_south",(28,30),(28,29)),
    "town_south":(8001,"toward_poco_path_via_south_province",(15,28),(15,29)),
}
CAP=1668
GATES={
    "poco_farol_south":("path_north","lighthouse_south"),
    "farol_area_one":("lighthouse_north","province_south"),
}
CONDITIONS={
    # Never let the dry path give an early substitute for the grotto sequence.
    "poco_farol_south":["inlet_grotto_story_completed","authentic_grotto_upper_return",
                       "native_roundtrip_isolated"],
    "farol_area_one":["actual_arven_opening_scene_completed",
                      "native_ladder_up_nemona_lookout_and_return",
                      "native_roundtrip_isolated"],
}
MOVE_IDS={(0,1):2,(-1,0):4,(1,0):6,(0,-1):8}
OPPOSITE={2:8,4:6,6:4,8:2}
PATHS=(
    ("poco_scenic_approach_to_closed_far_end",8028,(30,10),(22,1)),
    ("farol_entry_to_arven_window_pose",8030,(8,26),(19,21)),
    ("arven_window_to_ladder_foot",8030,(19,21),(23,20)),
    ("farol_ladder_area_to_closed_north_road",8030,(23,20),(8,12)),
    ("area_one_south_to_los_platos_south",8012,(28,50),(28,30)),
    ("los_platos_south_to_center_apron",8001,(15,28),(27,11)),
)


@dataclass(frozen=True)
class Grid:
    layers:list
    width:int
    height:int

    def cells(self,xy):
        x,y=xy
        kanto.need(0<=x<self.width and 0<=y<self.height,"terrain coordinate outside its own map")
        offset=x+self.width*y
        return [a[offset] for a in self.layers if a[offset]]


def read_docs():
    return {i:kanto.json_read(kanto.HERE/path) for i,(path,_) in MAPS.items()}


def grids(docs):
    kanto.need(set(docs)==set(MAPS),"unknown map in geography contract")
    return {i:Grid(builder(docs[i]),docs[i]["width"],docs[i]["height"]) for i,(_,builder) in MAPS.items()}


def permits(grid,flags,xy,mask):
    x,y=xy
    return 0<=x<grid.width and 0<=y<grid.height and all(not flags[a]&mask for a in grid.cells(xy))


def route(grid,flags,start,goal):
    parents={start:None}
    todo=deque([start])
    while todo:
        x,y=p=todo.popleft()
        if p==goal: break
        for dx,dy,out,into in kanto.DIR:
            q=x+dx,y+dy
            if q not in parents and permits(grid,flags,p,out) and permits(grid,flags,q,into):
                parents[q]=p
                todo.append(q)
    kanto.need(goal in parents,"there is no dry contained footpath between the authored poses")
    out=[]
    while goal is not None:
        out.append(goal)
        goal=parents[goal]
    return list(reversed(out))


def verify(doc,docs,tiles,flags):
    kanto.need(doc["schema"]=="blue-mapid-paldea-a03f-lighthouse-closed-road-v1" and doc["source"]==SOURCES and
               doc["conditions"]==CONDITIONS and doc["gate_pairs"]=={k:list(v) for k,v in GATES.items()}
               and doc["mode"]=="geometry_only_proposed_do_not_install" and doc["active_transfers"]==0 and
               doc["prior_A04_south_pair"]==["province_town","town_south"] and
               set(doc)=={"schema","source","conditions","gate_pairs","mode","active_transfers","prior_A04_south_pair"},
               "no approval for a changed gate, shortcut or installed activation")
    kanto.need(set(tiles)==set(MAPS),"missing exact terrain recorte")
    capset=set()
    pins={}
    for key,(i,r,p,q) in ROLE.items():
        d=docs[i]
        found=[row for row in d["edges"] if row["role"]==r]
        kanto.need(len(found)==1,"source anchor role changed")
        row=found[0]
        declared=row.get("closed_tile",row.get("blocked",row.get("cap")))
        kanto.need(row["approach"]==list(p) and declared==list(q),"source border moved")
        delta=q[0]-p[0],q[1]-p[1]
        kanto.need(delta in MOVE_IDS,"border is not a real neighboring cell")
        grid=tiles[i]
        kanto.need(permits(grid,flags,p,15) and grid.cells(q)[-1]==CAP and flags[CAP]&15==15
                   and not permits(grid,flags,q,15),"cap no longer physically closed")
        kanto.need((i,q) not in capset,"two labels alias one authored cap")
        capset.add((i,q))
        pins[key]={"map_id":i,"approach":p,"cap":q,"toward_cap":MOVE_IDS[delta],
                   "arrival_facing":OPPOSITE[MOVE_IDS[delta]]}
    from_maps={name:(pins[a]["map_id"],pins[b]["map_id"]) for name,(a,b) in GATES.items()}
    kanto.need(from_maps=={"poco_farol_south":(8028,8030),"farol_area_one":(8030,8012)},
               "do not bypass the lighthouse or create a direct link to Grotto, Los Platos or Mesagoza")
    walks={}
    for name,i,a,b in PATHS:
        kanto.need(permits(tiles[i],flags,a,15) and permits(tiles[i],flags,b,15),"approach may not use surf or cliffs")
        go=route(tiles[i],flags,a,b)
        back=route(tiles[i],flags,b,a)
        kanto.need(not any((i,c) in capset for c in go+back),"a dry path goes through an unopened cap")
        if name=="area_one_south_to_los_platos_south":
            banks={tuple(docs[i]["landmarks"][x]) for x in ("south_bank","north_bank")}
            kanto.need(banks<=set(go) and banks<=set(back),"the Area One path skipped a bridge bank")
        walks[name]=dict(map_id=i,from_=a,to=b,steps=len(go)-1,return_steps=len(back)-1)
    return dict(marker=MARKER,immutable_caps=len(capset),points=pins,future_pairs=from_maps,walks=walks,
                active_transfers=0,side_effects=0,written_paths=0,installed=False,native_verified=False)


def exact_palette_proof(read_file, doc, layouts):
    prior,slot,flags,palette=kanto.anchor_pallet(read_file,"source",expected_open_id=lighthouse.ID)
    terrain=grids(layouts)
    proof=verify(doc,layouts,terrain,flags)
    used=sorted({v for g in terrain.values() for layer in g.layers for v in layer if v})
    hashes={i:sha256(kanto.pack(layouts[i],slot,g.layers)).hexdigest() for i,g in terrain.items()}
    return dict(palette=palette,slot=slot,prior_index_count=len(prior),
                passage_table_sha256=kanto.TABLE_HASHES["@passages"],
                used_passage_nibbles={v:flags[v]&15 for v in used},map_sha256=hashes,proof=proof)
