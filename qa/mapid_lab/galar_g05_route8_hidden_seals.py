"""Seal original Route 8 hidden pools against exact native scrub/frost cells."""
from hashlib import sha256
import json,os,sys
from pathlib import Path
import galar_postwick_pilot as native
from galar_g02_route2_wild_stage import engine_tags,effective
from galar_g02_south_delta import load_checked
ROOT=Path(__file__).resolve().parents[2]
MP="Data/Map7018.rxdata";TS="Data/Tilesets.rxdata"
HAB="CandidateOnly/g05-route8-six-signed-habitats.json"
ZONES={"scrub":74,"frost":36}
def ck(v,m):
    if not v:raise ValueError(m)
def sha(b):return sha256(b).hexdigest()
def enc(x):return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def stage(world,engine,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and world.resolve().parent==out.resolve().parent==tmp and
       not world.is_symlink() and not out.exists() and not out.is_symlink(),"detached CI validation only")
    wraw=(world/"receipt.json").read_bytes();w=json.loads(wraw)
    ck(w["maps"] in (54,57) and w["route9_tunnel"]["only_candidate_map"]==7030 and w["route9_party_count"]==2 and
       w["route8_signed_grass_cells"]==110 and w["route8_source_habitat_patches"]==6 and
       not any(w[k] for k in ("native","installer","active_bindings","actual_transfers","launch_permitted","route8_encounters_mounted")),
       "exact signed unmounted Route 8 not found")
    f=w["files"];hab_raw=load_checked(world,HAB,f[HAB]);hab=json.loads(hab_raw)
    b=load_checked(world,MP,f[MP]);mp=native.loads(b).attrs
    tsraw=load_checked(world,TS,f[TS]);ts=native.loads(tsraw)
    slots=mp["@tileset_id"];role=ts[slots]
    role_hash=sha(native.serialize(role))
    ck(slots==hab["new_slot"] and sha(b)==hab["map_after"]==w["bound_regions"]["7018"]["map_sha256"] and
       sha(hab_raw)==w["bound_regions"]["7018"]["habitat_receipt"] and not hab["encounters_mounted"] and
       hab["walk_unchanged_steps"]==103 and set(mp["@events"])=={1,2} and not mp["@encounter_list"],
       "original cells or held story actions changed")
    dims,ids=native.table_values(mp["@data"])
    tags=native.table_values(role.attrs["@terrain_tags"])[1]
    mask=native.table_values(role.attrs["@passages"])[1]
    ck(dims==(3,48,73,3),"unexpected physical map dimensions")
    semantics=engine_tags(engine)
    ck(semantics[10]==("TallGrass",False,False),"not an authenticated TallGrass terrain registry")
    marked=set();occupied={(a.attrs["@x"],a.attrs["@y"]) for a in mp["@events"].values()}
    for x in range(48):
        for y in range(73):
            stack=[ids[x+48*(y+73*z)] for z in range(3)]
            if any(t and tags[t]==10 for t in stack):
                ck(effective(stack,tags,semantics)==effective(stack,tags,semantics,active_bridge=True)==10 and
                  all(mask[t]&15!=15 for t in stack if t and tags[t]==10) and (x,y) not in occupied,
                  "route grass overridden by a blocked actor, bridge, or wall")
                marked.add((x,y))
    compiled=native.loads(load_checked(world,"Data/encounters.dat",f["Data/encounters.dat"]))
    ck(isinstance(compiled,dict) and all(v.attrs["@map"]!=7018 for v in compiled.values()),
       "premature globally mounted or cross-zone Route 8 encounter table")
    points={z:set() for z in ZONES}
    for p in hab["habitats"]:
        z=p["biome"];cells={tuple(q) for q in p["safe_cells"]}
        ck(z in ZONES and len(cells)==p["marked_cells"] and not any(cells&v for v in points.values()) and
           cells<=marked and all(0<=x<48 and (0<=y<=10 if z=="frost" else 30<=y<73) for x,y in cells),
           "signed frost/scrub habitat intersects or escaped approved cells")
        points[z]|=cells
    ck({z:len(c) for z,c in points.items()}==ZONES and set().union(*points.values())==marked,
       "not all 110 authentic native TallGrass cells assigned exactly once")
    lines=["galar:route8:hidden-zones:v1",sha(b),role_hash,"48,73"]
    for z,cells in points.items():
        lines+=[z,*[f"{x},{y}" for x,y in sorted(cells)]]
    sealed=sha("\n".join(lines).encode())
    worldhash=sha(wraw)
    header=(ROOT/"scripts/regions/GalarRoute8HiddenSource.rb").read_bytes()
    ck(header.count(b"  PINS={}.freeze")==1 and all(t not in header for t in
       (b"pbEncounter",b"GameData::Encounter.register",b"Random.rand",b"step_chances")),"not safe held-only source")
    rendered=header.replace(b"  PINS={}.freeze",f'  PINS={{"{worldhash}"=>"{sealed}"}}.freeze'.encode(),1)
    out.mkdir()
    (out/"candidate-only-galar-route8-hidden.rb").write_bytes(rendered)
    (out/"receipt.json").write_bytes(enc({"source_world_maps":w["maps"],"map":7018,"body_and_catalog_bytes_unchanged":True,
       "revision":worldhash,"map_pin":sha(b),"role_pin":role_hash,"tileset_catalog_sha256":sha(tsraw),
       "map_coordinate_partitions":{z:sorted(v) for z,v in points.items()},"exact_mask_signature":sealed,
       "route8_habitat_sha256":sha(hab_raw),"stable_dry_steps":103,"original_held_actions":[1,2],
       "approved_zone_identifiers":{"scrub":86,"frost":88},"native":False,"armed":False,"installer":False,
       "visible_curry_and_static_excluded":True,"native_pbs_written":False,"step_chance":None,
       "compound_source_script_sha256":sha(rendered),"source_links":["https://serebii.net/pokearth/galar/route8.shtml",
          "https://bulbapedia.bulbagarden.net/wiki/Galar_Route_8#Pok%C3%A9mon",
          "https://github.com/kwsch/pkNX/blob/master/pkNX.Game/Misc/SWSHInfo.cs"]}))
    print("MAPID_GALAR_G05_ROUTE8_EXACT_SPLIT_STOCK_TERRAIN_SOURCE_OK scrub=74 frost=36 unclassified=0 dry_steps=103 encounter_table_written=false native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
