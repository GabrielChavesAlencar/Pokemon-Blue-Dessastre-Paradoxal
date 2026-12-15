"""Apply the signed pickup layer to a detached 60-map world without awarding an item."""
from hashlib import sha256
import json,os,re,sys
from pathlib import Path
from galar_g02_south_delta import load_checked
ITEM="Data/items.dat"
MANIFEST="CandidateOnly/g05-route8-original-pickups.json"
def ck(v,m):
    if not v:raise ValueError(m)
def sha(x):return sha256(x).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def compose(world,held,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==root and not p.is_symlink() for p in (world,held,out)) and
       len(set((world,held,out)))==3 and not out.exists(),"detached composition only")
    base=(world/"receipt.json").read_bytes();worldmeta=json.loads(base)
    raw=(held/"receipt.json").read_bytes();catalog=json.loads(raw)
    fs=worldmeta["files"]
    ck(worldmeta["maps"]==catalog["verified_world_maps"]==60 and catalog["map"]==7018 and
       fs["Data/Map7018.rxdata"]==catalog["route8_map_sha256"] and worldmeta["route8_typed_trainers"]==6 and
       worldmeta["route8_sealed_hidden_pools"]==3 and catalog["predecessor"]==sha(base) and
       len(catalog["pickups"])==14 and len(catalog["machines"])==2 and
       not any(worldmeta[k] for k in ("native","active_bindings","installer","actual_transfers","launch_permitted","route8_encounters_mounted")) and
       not any(catalog[k] for k in ("native","installer","launch_permitted","physical_placements","awarded_items")),
       "awards, physical placement, or base map changed")
    ck(catalog["catalog"]["before"]==fs[ITEM] and catalog["catalog"]["appended"]==2 and
       MANIFEST not in fs and all(v["position"] is None and v["active"] is False for v in catalog["pickups"].values()),"wrong item delta")
    data={n:load_checked(world,n,h) for n,h in fs.items()}
    ck(sum(bool(re.fullmatch(r"Data/Map\d+\.rxdata",n)) for n in data)==60,"wrong physical catalog size")
    replacing=load_checked(held,ITEM,catalog["catalog"]["after"])
    ck(sha(replacing)!=fs[ITEM],"empty item delta")
    data[ITEM]=replacing;data[MANIFEST]=raw
    out.mkdir()
    for n,d in data.items():
        p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(d)
    (out/"receipt.json").write_bytes(enc({**worldmeta,"source_prev":sha(base),"route8_original_held_pickups":14,
      "route8_new_regional_reusable_tms":2,"route8_item_placements":0,"route8_items_awarded":0,
      "files":{n:sha(b) for n,b in sorted(data.items())}}))
    print("MAPID_GALAR_G05_ROUTE8_HELD_ITEMS_IN_60_MAP_SOURCE_OK maps=60 unchanged=60 typed_trainers=6 pools=3 pickups=14 new_tms=2 awarded=0 native=false")
if __name__=="__main__":compose(*map(Path,sys.argv[1:]))
