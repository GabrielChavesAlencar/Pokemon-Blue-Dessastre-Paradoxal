"""Authored lower/upper statuary islands in the Kanto gym atlas, no Iris or switches."""
import json
from pathlib import Path
import sys

from source_inventory import ROOT,loads,require
from author_sinnoh_playable_j10 import build_rxdata
from un02_route2_passability import native_walkable,tile_path
from un03_kanto_gym_source import GYM_SLOT,source_cases
from un03_striaton_dreamyard_passability import borders

W,H=46,36
EXIT=(8,35)
LANDINGS={
    "entry":((3,25,13,34),(8,33),((8,34),(13,29))),
    "east":((17,25,27,33),(18,29),((17,29),(22,25))),
    "upper":((17,12,27,21),(22,20),((22,21),(27,16))),
    "iris_platform":((31,12,41,21),(32,16),((31,16),(36,14))),
}
GAPS={
    "east":((14,29),(15,29),(16,29)),
    "north":((22,22),(22,23),(22,24)),
    "upper_east":((28,16),(29,16),(30,16)),
}
CONTROLS={(12,29),(22,26),(26,16)}

def probe(archive,*,detached=None):
    maps=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for key,mid in (("opelucid_city",4041),("opelucid_gym",4042),("route_10",4055),("ns_castle",4040)):
        row=maps["unova:bw:"+key]
        require((row["id"],row["owner"],row["state"])==(mid,"unova","reserved"),"Opelucid reservation changed")
    report,palette=source_cases(archive)
    art={k:v["tile"] for k,v in report["tiles"].items()}
    tiles=[None]*GYM_SLOT+[palette]
    coords=[(x,y) for y in range(H) for x in range(W)]
    def floor(x,y):
        return any(a<=x<=c and b<=y<=d for (a,b,c,d),_,_ in LANDINGS.values())
    raw=build_rxdata({"width":W,"height":H,"tileset_id":GYM_SLOT,"layers":[
        [art["water_plate"] if p in CONTROLS else art["floor"] for p in coords],
        [0 if floor(*p) else art["wall"] for p in coords],[0]*(W*H)]},b"")
    world=loads(raw)
    require(not borders(world,tiles) and not world.attrs["@events"] and not world.attrs["@encounter_list"],
            "Opelucid source unexpectedly active")
    require(all(native_walkable(world,tiles,p)==floor(*p) for p in coords),"Kanto stock collision changed")
    require(all(not native_walkable(world,tiles,p) for p in (EXIT,*(t for gap in GAPS.values() for t in gap))),
            "open gap or boundary in neutral draft")
    local={}
    for key,(_,start,anchors) in LANDINGS.items():
        paths=[tile_path(world,tiles,start,p) for p in anchors]
        require(all(n and n==tile_path(world,tiles,p,start) for (p,n) in zip(anchors,paths)),
                "an Opelucid boarding tile has no safe return")
        require(all(k==key or tile_path(world,tiles,start,other) is None for k,(_,other,_) in LANDINGS.items()),
                "a closed bridge can be bypassed on foot")
        local[key]=paths
    if detached is not None:
        detached["opelucid_gym"]=raw
    return {"map_reference":4042,"cells":W*H,"local_roundtrips":local,"authored_not_rom_coordinates":True,
            "candidate_gap_cells":sum(map(len,GAPS.values())),"controls_installed":False,
            "trainer_installed":False,"legend_awarded":False,"engine_tested":False,
            "world_bytes_emitted":0,"campaign_active":False,"castle_active":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN07_OPELUCID_KANTO_STATUARY_LAYOUT_SOURCE_ONLY",
          json.dumps(probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
