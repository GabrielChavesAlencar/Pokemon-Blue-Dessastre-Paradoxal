"""Combine original Route 8 rosters and hidden pools in one detached 60-map catalog."""
from hashlib import sha256
from pathlib import Path
import json,os,re,sys
import galar_postwick_pilot as native
from galar_g02_south_delta import load_checked

MP="Data/Map7018.rxdata";TS="Data/Tilesets.rxdata"
CAT=("Data/trainer_types.dat","Data/trainers.dat")
ADDED={"candidate-only-galar-route8-hidden.rb":"CandidateOnly/g05-route8-hidden-reviewed.rb",
       "resolved-pools.json":"CandidateOnly/g05-route8-original-pools.json"}
def ck(b,msg):
    if not b:raise ValueError(msg)
def sha(b):return sha256(b).hexdigest()
def enc(x):return(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def doc(folder,n="receipt.json"):
    raw=(folder/n).read_bytes()
    ck(0<len(raw)<1_000_000,"invalid source receipt")
    return raw,json.loads(raw)
def stage(older,world,hidden,trainers,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and
       len(set((older,world,hidden,trainers,out)))==5 and
       all(p.resolve().parent==tmp and not p.is_symlink() for p in (older,world,hidden,trainers,out)),
       "detached source composition only")
    rb,base=doc(older);rw,w=doc(world);_,h=doc(hidden);_,rp=doc(hidden,"resolved-pools.json");_,t=doc(trainers)
    gates=("native","installer","active_bindings","actual_transfers","launch_permitted","route8_encounters_mounted")
    ck(all(not any(c[k] for k in gates) for c in (w,base)) and
       w["maps"]==60 and base["maps"]==57 and w["source_prev"]==sha(rb) and w["old_maps_unchanged"]==57 and
       w["route9_bay_outer_unbound"]==[7019,7031,7032] and w["blocked_viaduct_maps"]==[7048,7049,7050],
       "wrong world chain or live gates found")
    for n in set(base["files"])-{"Data/MapInfos.rxdata",TS}:
        ck(w["files"].get(n)==base["files"][n],"new geography replaced a source dependency")
    f=w["files"];prev={n:load_checked(world,n,pin) for n,pin in f.items()};new=prev.copy()
    map8=native.loads(prev[MP]).attrs
    role=native.loads(prev[TS])[map8["@tileset_id"]]
    ck(h["source_world_maps"]==57 and h["revision"]==sha(rb) and
       h["map_pin"]==rp["body_sha256"]==f[MP]==t["base_route8_sha256"] and
       h["role_pin"]==sha(native.serialize(role)) and h["exact_mask_signature"]==rp["habitat_signature"] and
       set(map8["@events"])=={1,2} and not map8["@encounter_list"] and
       h["original_held_actions"]==[1,2] and h["stable_dry_steps"]==103,
       "a Route 8 plane, native grass, actor, or signed hidden partition changed")
    ck(all(h[k] is False for k in ("native","armed","installer","native_pbs_written")) and
       all(rp[k] is False for k in ("native","launch_permitted","encounters_mounted")) and
       h["step_chance"] is rp["step_chance"] is None and rp["signed_coordinate_counts"]=={"scrub":74,"frost":36} and
       rp["registered_galarian_species"]=="DARUMAKA_2" and rp["registered_galarian_form"]==2 and
       set(rp["original_hidden_pools"])=={"sword","shield"},
       "not detached authentic edition-specific hidden encounter tables")
    entries=h["map_coordinate_partitions"]
    for edition,zones in rp["original_hidden_pools"].items():
        ck(set(zones)==set(entries)=={"scrub","frost"} and set(map(len,zones.values()))==({8,5} if edition=="sword" else {8,4}),
           "missing encounter pool or edition contamination")
        ck(all(sum(row[2] for row in pool)==100 for pool in zones.values()),"selection weights are not conditional on encountering")
    ck(t["predecessor"]==sha(rb) and t["world_maps_verified"]==57 and
       len(t["rosters"])==6 and len(t["contacts"])==5 and all(t[k] is False for k in ("native","installer","launch_permitted")) and
       t["physical_placements"]==t["active_battles"]==0 and t["source_overlay_only"] and
       all(v["active"] is False and v["actor"] is None and v["x"] is None and v["y"] is None for v in t["contacts"].values()) and
       t["contacts"]["colleagues"]["mode"]=="2v2" and [a[1] for a in t["contacts"]["colleagues"]["opponents"]]==["Jordan","Alison"],
       "old trainer overlay lost ownership, held coordinates or the original double grouping")
    for n in CAT:
        row=t["catalog"][n]
        ck(row["added"]==6 and row["before"]==f[n]==base["files"][n],"trainer layer must append only exact original rosters")
        new[n]=load_checked(trainers,n,row["after"])
    for name,path in ADDED.items():
        ck(path not in new,"detached approved source already installed")
        if name.endswith(".rb"):
            new[path]=load_checked(hidden,name,h["compound_source_script_sha256"])
        else:
            new[path]=(hidden/name).read_bytes()
    ck({n for n,v in prev.items() if new[n]!=v}==set(CAT) and
       set(new)-set(prev)==set(ADDED.values()) and sum(bool(re.fullmatch(r"Data/Map\d+\.rxdata",n)) for n in prev)==60,
       "direct detached integration must preserve every map, warp, and native encounter catalog exactly")
    out.mkdir()
    for n,b in new.items():
        p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    receipt={**w,"source_prev":sha(rw),"old_maps_unchanged":60,"map_bodies_preserved":60,
       "route8_typed_trainers":6,"route8_battle_groups":5,"route8_double_battle_groups":1,
       "route8_sealed_hidden_pools":3,"route8_original_hidden_cells":110,
       "route8_trainer_placements":0,"route8_active_battles":0,"route8_step_chance":None,
       "route8_unmounted_guard_ready":True,"route8_hidden_content_seal":h["exact_mask_signature"],
       "retail_id_mapping":h["approved_zone_identifiers"],"files":{n:sha(v) for n,v in sorted(new.items())}}
    (out/"receipt.json").write_bytes(enc(receipt))
    print("MAPID_GALAR_G05_ROUTE8_ORIGINAL_CONTENT_IN_60_MAP_SOURCE_OK maps=60 map_bytes_unchanged=60 trainers=6 groups=5 doubles=1 pools=3 grass=110 placements=0 encounters_mounted=false native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
