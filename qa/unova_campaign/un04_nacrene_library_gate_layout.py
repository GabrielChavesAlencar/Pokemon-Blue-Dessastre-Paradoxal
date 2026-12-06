"""Prove an authored hidden aisle for Lenora on the existing gym ID, in source only."""
import json
from pathlib import Path
import subprocess
import sys
from hashlib import sha256

from source_inventory import loads, require
from author_sinnoh_playable_j10 import build_rxdata
from generate_sinnoh_original_j10a import SHELF, at, fill, walkable
from un02_route2_passability import native_walkable, tile_path
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA
from un03_striaton_dreamyard_passability import borders
from un04_nacrene_kanto_museum_gym_layout import (G_ARRIVAL,G_H,G_SOUTH,LENORA,ROLES,SLOT,W,
                                                layouts,probe as art_proof)
from un04_nacrene_castelia_preflight import prove as registry

GATE=(15,11)
CONTROLS={
    "carter_win":(15,24),"opening_book":(8,21),"patrat_book":(8,16),"satomi_win":(10,15),
    "locomotive_book":(11,15),"poffin_book":(21,21),"lydia_win":(18,15),"tepig_book":(21,16)
}
def shape(*, opened):
    scene=layouts()["gym_library"]
    # A same-map hidden room avoids allocating a new MapID. Only one break in the shelf is possible.
    fill(scene,1,1,GATE[1],W-2,GATE[1],SHELF)
    if opened:
        at(scene,1,*GATE,0)
    require(all(walkable(scene,*p) for p in CONTROLS.values()),"shelf overlaps a puzzle stance")
    return scene

def check(archive, *, detached=None):
    require(registry()["reserved_read_only"]["gym2"]==4036,"wrong existing gym reservation")
    source=art_proof(archive)
    require(source["events"]==0 and source["mounted_maps"]==0,"source geometry already active")
    tokens={key:source["tiles"][role[0]]["tile"] for key,role in ROLES.items()}
    tokens[0]=0
    raw=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Data/Tilesets.rxdata"],
                                stderr=subprocess.PIPE,timeout=30)
    require(sha256(raw).hexdigest()==TILESET_TABLE_SHA,"wrong Kanto tileset records")
    tiles=loads(raw)
    def draft(opened):
        scene=shape(opened=opened)
        payload=build_rxdata({**scene,"tileset_id":SLOT,"layers":[
          *[[tokens[n] for n in r] for r in scene["layers"][:2]],[0]*(W*G_H)]},b"")
        world=loads(payload)
        require(not world.attrs["@events"] and borders(world,tiles)=={G_SOUTH},"unproved event or warp")
        require(all(native_walkable(world,tiles,(x,y))==walkable(scene,x,y) for x in range(W) for y in range(G_H)),
                "tiles change authored passability")
        return payload,world
    closed_bytes,closed=draft(False)
    open_bytes,opened=draft(True)
    changed=[(x,y) for x in range(W) for y in range(G_H)
             if native_walkable(closed,tiles,(x,y))!=native_walkable(opened,tiles,(x,y))]
    require(changed==[GATE] and tile_path(closed,tiles,G_ARRIVAL,LENORA)is None,"alternate way to Lenora exists")
    length=tile_path(opened,tiles,G_ARRIVAL,LENORA)
    require(length and length==tile_path(opened,tiles,LENORA,G_ARRIVAL),"unsafe exit from hidden library room")
    points=[G_ARRIVAL,*CONTROLS.values(),G_SOUTH]
    require(len(set(points))==len(points) and all(y>GATE[1] for x,y in points),"duplicate stance or hidden-side control")
    measurements=[]
    for a,b in zip(points,points[1:]):
        step=tile_path(closed,tiles,a,b)
        require(step and step==tile_path(closed,tiles,b,a),"stance unreachable before solving")
        measurements.append(step)
    if detached is not None:
        detached.update(closed=closed_bytes,opened=open_bytes,clear_tile=tokens[0],shelf_tile=tokens[SHELF])
    return {"gym_id_reference_only":4036,"puzzle_stances":CONTROLS,"proposed_gate":GATE,
            "cells_in_both_states":W*G_H*2,"one_collision_change":changed,"walk_to_lenora_and_back":[length,length],
            "closed_stance_walks":measurements,"actual_puzzle_events":0,"map_allocations":0,
            "native_tested":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN04_NACRENE_LIBRARY_GATE_LAYOUT_SOURCE_ONLY",
          json.dumps(check(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
