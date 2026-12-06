"""Author six sequential Castelia gym barriers with verified Kanto gym graphics."""
import json
from pathlib import Path
import sys

from source_inventory import loads, require
from author_sinnoh_playable_j10 import build_rxdata
from un02_route2_passability import native_walkable,tile_path
from un03_striaton_dreamyard_passability import borders
from un03_kanto_gym_source import GYM_SLOT, source_cases
from un04_nacrene_castelia_preflight import prove as registry

W,H=30,48
ENTRY=(15,46)
EXIT=(15,47)
LEADER=(15,4)
ROWS=(40,34,28,22,16,10)
GATES=[(15,y) for y in ROWS]
PLATES=[((8,y+2),(22,y+2)) for y in ROWS]

def probe(archive,*,detached=None):
    require(registry()["reserved_read_only"]["gym3"]==4011,"wrong Castelia gym reference")
    report,source=source_cases(archive)
    tile={k:v["tile"] for k,v in report["tiles"].items()}
    tables=[None]*GYM_SLOT+[source]
    facts={}
    states={}
    previous=None
    for solved in range(7):
        cells=[(x,y) for y in range(H) for x in range(W)]
        plate_index={point:i for i,pair in enumerate(PLATES) for point in pair}
        def allowed(x,y):
            if (x,y)==EXIT:
                return True
            if x in (0,W-1) or y in (0,H-1):
                return False
            return y not in ROWS or (x==15 and ROWS.index(y)<solved)
        floor=[tile["floor"] if pt not in plate_index else
               tile["fire_plate" if plate_index[pt]<solved else "grass_plate"] for pt in cells]
        rail=[0 if allowed(*pt) else tile["curtain" if pt in GATES else "wall"] for pt in cells]
        raw=build_rxdata({"width":W,"height":H,"tileset_id":GYM_SLOT,"layers":[floor,rail,[0]*len(cells)]},b"")
        world=loads(raw)
        require(not world.attrs["@events"] and not world.attrs["@encounter_list"] and borders(world,tables)=={EXIT},
                "unverified gym interior became active")
        require(all(native_walkable(world,tables,p)==allowed(*p) for p in cells),"Kanto gym passability differs")
        changes=[] if previous is None else [p for p in cells
                  if native_walkable(previous,tables,p)!=native_walkable(world,tables,p)]
        require((not solved and not changes) or changes==[GATES[solved-1]],"nonlocal gate change")
        per_plate={}
        for i,pair in enumerate(PLATES):
            steps=[tile_path(world,tables,ENTRY,p) for p in pair]
            require(all(a==tile_path(world,tables,p,ENTRY) for a,p in zip(steps,pair)),
                    "player trapped by a switch")
            require(all((n is not None)==(i<=solved) for n in steps),
                    "switch pair reachable too early or not reachable")
            per_plate[str(i+1)]=steps
        leader=tile_path(world,tables,ENTRY,LEADER)
        require((leader is not None)==(solved==6) and leader==tile_path(world,tables,LEADER,ENTRY),
                "Burgh coordinate not gated by all six stages")
        facts[str(solved)]={"changes":changes,"plate_pairs":per_plate,"burgh_marker":leader}
        states[solved]=raw
        previous=world
    if detached is not None:
        detached.update(states=states,wall=tile["wall"],gate=tile["curtain"])
    return {"dimensions":[W,H],"cells_checked":W*H*7,"gates":GATES,"states":facts,
            "new_ids":0,"events":0,"map_mounts":0,"native_tested":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN04_CASTELIA_KANTO_SIX_GATE_LAYOUT_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
