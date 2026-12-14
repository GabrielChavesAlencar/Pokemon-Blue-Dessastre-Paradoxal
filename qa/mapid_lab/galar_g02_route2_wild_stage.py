"""Stage exact first-visit Route 2 grass lookup, not native spawn frequency."""
from hashlib import sha256
from pathlib import Path
import json
import os
import sys

import galar_postwick_pilot as native

MAP=7012
ROLE="Runtime/GalarRoute2WildSource.rb"
ROOT=Path(__file__).resolve().parents[2]
PATH=f"Data/Map{MAP}.rxdata"
def sha(b):return sha256(b).hexdigest()
def ck(ok,msg):
    if not ok:raise ValueError(msg)
def stage(world,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.environ.get("GITHUB_ACTIONS")=="true" and world.resolve().parent==out.parent.resolve()==tmp and
       not world.is_symlink() and not out.exists(),"scratch only")
    raw=(world/"receipt.json").read_bytes()
    review=json.loads(raw)
    ck(review.get("rekey_route2_for_scratch") is True and
       not any(review[k] for k in ("native","mounted","installer")),"wrong world candidate")
    def bound(path):
        p=world/path
        ck(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(world.resolve()),"missing role")
        data=p.read_bytes()
        ck(sha(data)==review["files"][path],"map catalog changed")
        return data
    blob=bound(PATH)
    body=native.loads(blob).attrs
    ts=native.loads(bound("Data/Tilesets.rxdata"))[body["@tileset_id"]]
    _,terrain=native.table_values(ts.attrs["@terrain_tags"])
    _,passes=native.table_values(ts.attrs["@passages"])
    (layers,xs,ys,z),tiles=native.table_values(body["@data"])
    ck(layers==3 and z==3 and not body["@encounter_list"] and
       set(body["@events"])=={7252,7253,7290,7292,7293},"expected approved passes and five protected R02 pages")
    grass=[]
    for x in range(xs):
        for y in range(ys):
            vals=[tiles[x+xs*(y+ys*i)] for i in range(z) if tiles[x+xs*(y+ys*i)]]
            if any(terrain[q]==10 for q in vals):
                ck(vals and all((passes[q]&15)!=15 for q in vals),"terrain tag on impassable R02 cell")
                grass.append((x,y))
    ck(len(grass)==95 and not set(grass)&{(e.attrs["@x"],e.attrs["@y"]) for e in body["@events"].values()},
       "early grass is not the exact approved role or intersects a story contact")
    pin=sha(blob); scope=sha(raw)
    mask=sha(("\n".join(["galar:route2:wild:v1",pin,f"{xs},{ys}",*(f"{x},{y}" for x,y in sorted(grass))])).encode())
    script=(ROOT/"scripts/regions/GalarRoute2WildSource.rb").read_bytes()
    ck(script.count(b"  PINS={}.freeze")==1 and b'require "' not in script,"unreviewed runtime")
    armed=script.replace(b"  PINS={}.freeze",f'  PINS={{"{scope}"=>"{mask}"}}.freeze'.encode(),1)
    out.mkdir()
    (out/Path(ROLE).name).write_bytes(armed)
    (out/"receipt.json").write_text(json.dumps(dict(map=MAP,map_sha256=pin,revision=scope,grass=grass,
      size=[xs,ys],scope="z_r0201, z_r0201_ground",conditional_species_share=True,spawn_rate=None,
      slots_last_area_supplied=False,field_methods_active=False,native=False,armed=False,installer=False,
      script_sha256=sha(armed)),sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G02_ROUTE2_FIRST_GRASS_SOURCE_OK grass=95 methods=2 no_water=true native=false armed=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
