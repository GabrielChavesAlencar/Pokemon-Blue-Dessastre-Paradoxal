"""Bind Route 5 encounter catalog to unchanged authored tall grass planes."""
import json,os,sys
from pathlib import Path
from hashlib import sha256
import galar_postwick_pilot as native
from galar_g02_route2_wild_stage import engine_tags,effective
from galar_g02_south_delta import load_checked
ROOT=Path(__file__).resolve().parents[2]
MAP=7015
PATH=f"Data/Map{MAP}.rxdata"
def sha(b):return sha256(b).hexdigest()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(world,authored,engine,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
        p.resolve().parent==tmp and not p.is_symlink() for p in (world,authored,out)),"isolated candidate only")
    raw=(world/"receipt.json").read_bytes()
    rec=json.loads(raw);source=json.loads((authored/"receipt.json").read_bytes())
    ck(rec["candidate_maps"]==28 and rec["typed_first_three_and_lunch"] and not rec["expanded_boot_permitted"]
       and all(not r["native"] and not r["installer"] for r in (rec,source))
       and source["map"]==MAP and source["grass_count"]==159,"unexpected source")
    body=load_checked(world,PATH,rec["files"][PATH]);m=native.loads(body).attrs
    prior=native.loads(load_checked(authored,"Map7015.rxdata",source["map_sha256"])).attrs
    ts=native.loads(load_checked(world,"Data/Tilesets.rxdata",rec["files"]["Data/Tilesets.rxdata"]))[m["@tileset_id"]]
    original=native.loads(load_checked(authored,"candidate-role.rxdata",source["role_sha256"]))[1]
    ck(m["@data"]==prior["@data"] and not m["@encounter_list"] and
       ts.attrs["@terrain_tags"]==original.attrs["@terrain_tags"] and
       ts.attrs["@passages"]==original.attrs["@passages"],"Route 5 layers or roles changed")
    (nd,w,h,z),cells=native.table_values(m["@data"])
    terrain=native.table_values(ts.attrs["@terrain_tags"])[1]
    passes=native.table_values(ts.attrs["@passages"])[1]
    tags=engine_tags(engine)
    ck((nd,z)==(3,3),"unexpected map data")
    grass=[]
    forbidden={(e.attrs["@x"],e.attrs["@y"]) for e in m["@events"].values()}
    for x in range(w):
        for y in range(h):
            stack=[cells[x+w*(y+h*i)] for i in range(z)]
            assumed=any(t and terrain[t]==10 for t in stack)
            if not assumed:continue
            ck(effective(stack,terrain,tags)==effective(stack,terrain,tags,active_bridge=True)==10 and
               all((passes[t]&15)!=15 for t in stack if t and terrain[t]==10)
               and (x,y) not in forbidden,"obstructed or bridged grass")
            grass.append([x,y])
    ck(len(grass)==159,"lost an authored habitat cell")
    pin=sha(body);revision=sha(raw)
    mask=sha("\n".join(["galar:route5:wild:v1",pin,f"{w},{h}",*(f"{x},{y}" for x,y in grass)]).encode())
    src=(ROOT/"scripts/regions/GalarRoute5WildSource.rb").read_bytes()
    needle=b"  PINS={}.freeze"
    ck(src.count(needle)==1,"unsealed runtime source expected")
    script=src.replace(needle,f'  PINS={{"{revision}"=>"{mask}"}}.freeze'.encode(),1)
    out.mkdir()
    (out/"GalarRoute5WildSource.rb").write_bytes(script)
    (out/"receipt.json").write_text(json.dumps({"map":MAP,"revision":revision,"map_pin":pin,"width":w,
        "height":h,"grass":grass,"script_sha256":sha(script),"native":False,"armed":False})+"\n")
    print("MAPID_GALAR_G04_ROUTE5_WILD_HABITAT_OK cells=159 methods=2 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
