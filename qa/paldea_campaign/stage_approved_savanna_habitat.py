"""Isolated Blueberry Savanna land encounters; never edit seams or install a build."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct

from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT, loads, serialize, table
from stage_approved_opening_art import child, require
from paldea_open_world_encounters import assemble_map
from stage_approved_blueberry_savanna_walk import ARENA, NORTH, SOUTH, UNARMED_MOUTH

MID = 8082
MAP = "Data/Map8082.rxdata"
TILES = "Data/Tilesets.rxdata"
ART = "Graphics/Tilesets/PaldeaApprovedGeometry8082.png"
SOURCE = "blueberry-savanna-walk-source.json"
PLAN = "Data/blue-paldea-habitat/Savanna8082.json"
RUNTIME = "Data/blue-paldea-habitat/Runtime.rb"
PROOF = "blueberry-savanna-habitat-source.json"
PINS = {
    MAP: "0180d6ff6979336c2ced7d5cdcdc15640a2393e72d835d6dd90168f563e7b083",
    SOURCE: "8bc55ce64f1841a10b7dfe21087e2d19c18d6ef805ba76e2caea55769eb5db91",
    "Data/Map8083.rxdata":"d03fcc847ede53388d3c53e792d7874b948157daecff047857a2c1544d6f5e15",
}
PALETTE = {"sand":30,"grass":11,"dry_plateau":7,"mixed":6}
DAYPARTS = ("morning","day","evening","night")
EDITIONS = ("scarlet","violet")
REFERENCE = "https://bulbapedia.bulbagarden.net/wiki/Savanna_Biome#Savanna_entrance"
# Scarlet and Violet share each chosen row. Land only; integer weights
# reduced by 10 from the original entrance prairie/ordinary rocky-area tables.
# Forms DEERLING/SAWSBUCK default to Spring; no fake alternates, groups,
# biodiversity rewards or fixed Tera Pokémon. Gender-weighted Pyroar is
# withheld: format-1 rows cannot encode its original male/female weights.
PRAIRIE = (
    ("DODUO",30,18),("DODRIO",8,9),("EXEGGCUTE",40,40),("RHYHORN",30,30),
    ("CHANSEY",4,4),("SCYTHER",7,7),("SMEARGLE",3,3),("TRAPINCH",27,27),
    ("VIBRAVA",14,14),("FLYGON",2,2),("DEERLING",25,25),("SAWSBUCK",9,9),
    ("VENONAT",15,15),("LITLEO",0,30),
)
ROCK = (("DEERLING",25,25),("SAWSBUCK",9,9),("LITLEO",0,30))

def pools(spec):
    return {edition:{period:[[row[1 if period in ("morning","day") else 2],row[0],55,67]
                            for row in spec if row[1 if period in ("morning","day") else 2]]
                     for period in DAYPARTS} for edition in EDITIONS}

def decode(value):
    raw=value.data
    dims,w,h,z,n=struct.unpack_from("<5I",raw)
    require((dims,w,h,z)==(1,n,1,1) and len(raw)==20+2*n,"Bad native tile table")
    return list(struct.unpack_from(f"<{n}H",raw,20))

def stage(base,contract,out):
    base=base.resolve(strict=True)
    contract=contract.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use a fresh QA delta")
    pins={k:sha256(child(base,k).read_bytes()).hexdigest() for k in (*PINS,TILES,ART)}
    require(all(pins[k]==v for k,v in PINS.items()),"Savanna walk or sealed Lacey source changed")
    receipt=json.loads(child(base,SOURCE).read_bytes())
    require(receipt["mapid"]==MID and receipt["map_sha256"]==pins[MAP] and
            all(receipt[key] is False for key in ("external_travel","caves_open","crispin_trial_armed",
                                                "campaign_installed","gameplay_tested")),
            "Savanna route lifecycle changed")
    lacey=json.loads(child(base,"blueberry-physical-lacey-duel-source.json").read_bytes())
    require(lacey["elite_duel_launch_armed"] is False and lacey["authentic_battle_media_ready"] is False and
            lacey["map_sha256"]==pins["Data/Map8083.rxdata"],
            "Required existing Lacey media seal is not recorded")
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require([k for k,v in owners.items() if v["id"]==MID]==["paldea:sv:savanna_biome"],
            "Unexpected MapID owner")

    data=receipt["exact_habitat_candidates"]
    require(set(data)==set(PALETTE) and all(len(data[k])==v for k,v in PALETTE.items()),
            "Unexpected reviewed Savanna habitat classification")
    classes={key:set(map(tuple,hits)) for key,hits in data.items()}
    all_cells=set().union(*classes.values())
    reserved=set(map(tuple,receipt["excluded"]))|ARENA|{NORTH[-1],SOUTH[-1]}|UNARMED_MOUTH
    require(len(all_cells)==54 and not all_cells&reserved and len(classes["dry_plateau"])==7,
            "Protected/duplicate Savanna encounter cell")

    raw=child(base,MAP).read_bytes()
    obj,(w,h),_old=read_cells(raw)
    require((w,h)==(63,63) and not obj.attrs["@events"],"Changed Savanna map/event table")
    slot=obj.attrs["@tileset_id"]
    old_tiles=loads(child(base,TILES).read_bytes())
    tiles=deepcopy(old_tiles)
    tile=tiles[slot]
    require(tile.attrs["@id"]==slot and tile.attrs["@tileset_name"]==b"PaldeaApprovedGeometry8082",
            "Changed Savanna tile owner")
    tag=241
    require(all(not t or tag not in decode(t.attrs["@terrain_tags"]) for t in tiles),
            "Shared habitat tag already assigned in this preimage")
    attrs=("@passages","@priorities","@terrain_tags")
    p,q,t=(decode(tile.attrs[k]) for k in attrs)
    require(len(p)==len(q)==len(t)==386,"Unexpected Savanna tile palette")
    p.append(0)
    q.append(0)
    t.append(tag)
    for attr,items in zip(attrs,(p,q,t)):
        tile.attrs[attr]=table(items)
    mask=["".join("W" if (x,y) in all_cells else "." for x in range(w)) for y in range(h)]
    built,picked=assemble_map(raw,map_id=MID,expected_sha256=PINS[MAP],mask=mask,reserved=reserved,
        dry_floor=385,wilderness=386,passages=p,priorities=q,terrain_tags=t,
        land_tag=tag,tileset_png=child(base,ART).read_bytes())
    final_map,shape,new=read_cells(built)
    require(set(picked)==all_cells and shape==(w,h) and
            {k:v for k,v in final_map.attrs.items() if k!="@data"}==
            {k:v for k,v in obj.attrs.items() if k!="@data"} and
            all(new[y*w+x]==_old[y*w+x] for x,y in reserved) and
            [i for i,(a,b) in enumerate(zip(old_tiles,tiles)) if a!=b]==[slot],
            "Savanna changed a protected map field, cell or unrelated tile record")
    out_table=serialize(tiles)
    require(loads(out_table)==tiles,"Tilesets round-trip mismatch")
    prairie=all_cells-classes["dry_plateau"]
    rows=[{"method":"land","step_chance":17,"cells":sorted(coords),"pools":pools(spec)}
          for coords,spec in ((prairie,PRAIRIE),(classes["dry_plateau"],ROCK))]
    plan={"format":1,"maps":[{"map_id":MID,"shape":[w,h],"map_sha256":sha256(built).hexdigest(),
                             "reserved":sorted(reserved),"habitats":rows}]}
    plan_raw=(json.dumps(plan,indent=2)+"\n").encode()
    payload={MAP:built,TILES:out_table,PLAN:plan_raw,
             RUNTIME:child(contract,"paldea_habitat_runtime.rb").read_bytes()}
    proof={"format":1,"status":"qa_delta_only","map_id":MID,"base":pins,"terrain_tag":tag,
           "reference":REFERENCE,"runtime_contract":"paldea-open-world-format-1",
           "habitat_cells":{"dry_prairie":len(prairie),"rocky_plateau":len(classes["dry_plateau"])},
           "reserved":sorted(reserved),"active_species":sorted({row[0] for row in PRAIRIE+ROCK}),
           "exact_roster_complete":False,"fixed_tera_spawns":False,"biodiversity_unlocks":False,
           "wild_water":False,"boot_installed":False,"crispin_trial_armed":False,
           "lacey_duel_armed":False,"external_travel":False,"gameplay_tested":False,
           "files":{key:sha256(value).hexdigest() for key,value in payload.items()}}
    payload[PROOF]=(json.dumps(proof,indent=2)+"\n").encode()
    for rel,blob in payload.items():
        path=out/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(blob)
    print("PALDEA_BB_SAVANNA_WALK_ENCOUNTERS_STATIC_OK",MID,len(picked),len(prairie),
          len(classes["dry_plateau"]),len(proof["active_species"]),"water_plaza_seams_lacey_untouched")

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for flag in ("base","contract","out"): cli.add_argument("--"+flag,type=Path,required=True)
    a=cli.parse_args()
    stage(a.base,a.contract,a.out)
