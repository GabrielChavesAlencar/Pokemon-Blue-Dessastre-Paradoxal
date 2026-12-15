"""Compose two signed Route 6 and two shared-arena Stow parties, without installing."""
from hashlib import sha256
import json,os,re,sys
from pathlib import Path
from galar_g02_south_delta import load_checked
import galar_postwick_pilot as native
T={"trainer_types.dat":3,"trainers.dat":4}
def ck(v,m):
    if not v:raise ValueError(m)
def sha(v):return sha256(v).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def action(map_data,key,name,payload):
    a=map_data["@events"][key].attrs
    page,=a["@pages"]; p=page.attrs
    calls=[c.attrs["@parameters"] for c in p["@list"] if c.attrs["@code"]==355]
    ck(a["@name"]==name.encode() and p["@trigger"]==0 and calls==[[payload.encode()]], "changed Action body")
    return [a["@x"],a["@y"]]
def stage(world,compiled,grass,stow,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==tmp and not p.is_symlink()
        for p in (world,compiled,grass,stow,out)) and not out.exists(), "detached scratch inputs only")
    wb=(world/"receipt.json").read_bytes();cb=(compiled/"receipt.json").read_bytes()
    w,c=map(json.loads,(wb,cb))
    ck(c["prior"]==sha(wb) and w["maps"]==46 and w["cup_story_parties"]==c["cup_parties_preserved"]==14 and
       c["first_three_preserved"]==3 and not any(v[k] for v in (w,c) for k in ("native","installer","launch_permitted")) and
       not any(c[k] for k in ("active_battles","active_encounters","active_transfers")), "invalid typed candidate")
    files={p:load_checked(world,p,h) for p,h in w["files"].items()}
    ck(sum(bool(re.fullmatch(r"Data/Map\d+\.rxdata",k)) for k in files)==46,"native maps must remain unchanged")
    land=files["CandidateOnly/g04-route6-catalog-land.json"]
    l=json.loads(land)
    graw=(grass/"receipt.json").read_bytes();g=json.loads(graw)
    r06=files["Data/Map7016.rxdata"]
    ck(l["bands"]["1"]["candidate_sha256"]==sha(r06) and not l["encounters_mounted"] and
       g["schema"]=="mapid-galar-g04-route6-signed-land-habitat-v1" and not g["native"],
       "Route 6 binary changed since the signed grass/cast composition")
    cells=g["bands"]["1"]["cells"]
    ck(len(cells)>0 and len({tuple(v) for v in cells})==len(cells),"authored grass cells absent or duplicate")
    ck(set(c["route6"])=={"yell_one","yell_two"},"wrong signed Route 6 actor scope")
    r06_map=native.loads(r06).attrs
    width,height=r06_map["@width"],r06_map["@height"]
    slot=r06_map["@tileset_id"]
    ck(slot==l["bands"]["1"]["catalog_slot_bound"] and not r06_map["@encounter_list"],"registry slot changed or encounters unexpectedly mounted")
    tags=native.table_values(native.loads(files["Data/Tilesets.rxdata"])[slot].attrs["@terrain_tags"])[1]
    dims,tiles=native.table_values(r06_map["@data"])
    marked={(i%width,(i//width)%height) for i,t in enumerate(tiles) if t and tags[t]==10}
    ck(dims==(3,width,height,3) and marked=={tuple(v) for v in cells} and
       len(marked)==l["bands"]["1"]["grass_cells"],"catalogued native grass does not match exact signed land")
    coordinates={}
    for key,row in c["route6"].items():
        ck(row["map"]==7016 and row["actor"]=={"yell_one":7551,"yell_two":7552}[key],"wrong Route 6 witness")
        coordinates[key]=action(r06_map,row["actor"],"GALAR_R06_"+key.upper(),
            "BlueGalarRoute6Cast.act!(:"+key+",self) if defined?(BlueGalarRoute6Cast)")
    sraw=(stow/"receipt.json").read_bytes();s=json.loads(sraw)
    ck(s["single_arena"] and s["map_id"] is None and not s["mounted"] and not s["native"] and
       s["leader_by_edition"]=={"sword":"BEA","shield":"ALLISTER"} and
       {k:(v["trainer"][1],v["ace"],v["actor"],v["map"]) for k,v in c["stow"].items()}==
       {"sword":("Bea","MACHAMP",7558,None),"shield":("Allister","GENGAR",7558,None)}, "invalid edition-specific arena receipt")
    arena=load_checked(stow,"StowArena.candidate.rxdata",s["map_sha256"])
    ck(action(native.loads(arena).attrs,7558,"GALAR_STOW_EDITION_LEADER",
       "BlueGalarStowArenaCast.interact!(self) if defined?(BlueGalarStowArenaCast)")==[17,10],"wrong Stow seat")
    ck(set(c["catalog"])==T.keys(),"wrong scoped trainer tables")
    for n,count in T.items():
        p="Data/"+n
        row=c["catalog"][n]
        ck(sha(files[p])==row["before"] and row["added"]==count,"typed table base changed")
        files[p]=load_checked(compiled,n,row["after"])
    ck({p for p,x in files.items() if sha(x)!=w["files"][p]}=={"Data/"+k for k in T},"unrelated world content changed")
    out.mkdir()
    for name,body in files.items():
        loc=out/name
        loc.parent.mkdir(parents=True,exist_ok=True);loc.write_bytes(body)
    (out/"receipt.json").write_bytes(enc({"maps":46,"cup_story_parties":14,"first_three_preserved":3,
       "new_parties":4,"source":sha(wb),"trained_source":sha(cb),"route6_actions":coordinates,
       "route6":{"map":7016,"signed_grass_count":len(cells),"land":sha(graw),"combined":sha(land),"rows":c["route6_habitat"]},
       "stow":{"source":sha(sraw),"map":None,"native_arena":sha(arena),"parties":c["stow"]},
       "active_bindings":False,"active_battles":0,"active_encounters":0,"native":False,"installer":False,"launch_permitted":False,
       "files":{p:sha(x) for p,x in sorted(files.items())}}))
    print("MAPID_GALAR_G04_FOUR_OPPONENTS_IN_46_MAP_SOURCE_OK route6_contacts=2 stow_editions=2 maps_unchanged=46 active_encounters=0 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
