"""Stage exact first-visit Route 2 grass lookup, not native spawn frequency."""
from hashlib import sha1,sha256
from pathlib import Path
import json
import os
import re
import sys

import galar_postwick_pilot as native

MAP=7012
ROLE="Runtime/GalarRoute2WildSource.rb"
ROOT=Path(__file__).resolve().parents[2]
PATH=f"Data/Map{MAP}.rxdata"
def sha(b):return sha256(b).hexdigest()
def ck(ok,msg):
    if not ok:raise ValueError(msg)
def engine_tags(root):
    source=root/"Data/Scripts/010_Data/001_Hardcoded data/011_TerrainTag.rb"
    game=root/"Data/Scripts/004_Game classes/004_Game_Map.rb"
    def checked(path,pin):
        b=path.read_bytes()
        ck(sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==pin,"unexpected engine terrain semantics")
        return b.decode("utf-8-sig")
    rb=checked(source,"52ec76c28f718f6fc98a34e5069f28ea3275445c")
    logic=checked(game,"3fda78303080bf7be450d110ecaf9df834bec691")
    method=logic.split("  def terrain_tag(x, y, countBridge = false)",1)[1].split("\n  end",1)[0]
    ck(all(s in method for s in ("[2, 1, 0].each","next if tile_id == 0","terrain.id == :None || terrain.ignore_passability",
       "!countBridge && terrain.bridge && $PokemonGlobal.bridge == 0")),"pinned lookup method differs")
    tags={}
    for src in re.findall(r"GameData::TerrainTag\.register\(\{([^}]+)\}\)",rb):
        n=int(re.search(r":id_number\s*=>\s*(\d+)",src)[1])
        name=re.search(r":id\s*=>\s*:(\w+)",src)[1]
        ck(n not in tags,"duplicate pinned numeric terrain tag")
        tags[n]=(name,bool(re.search(r":ignore_passability\s*=>\s*true",src)),
                 bool(re.search(r":bridge\s*=>\s*true",src)))
    ck(tags[0]==("None",False,False) and tags[10]==("TallGrass",False,False) and
       tags[13]==("Neutral",True,False) and tags[15]==("Bridge",False,True),"wrong pinned special tags")
    return tags

def effective(tiles,terrain,tags,active_bridge=False):
    for tile in reversed(tiles):
        if not tile:continue
        num=terrain[tile]
        # Native try_get falls back to None for unknown values; be stricter in CI.
        ck(num in tags,"compiled role uses an unexpected terrain definition")
        name,ignored,bridge=tags[num]
        if name=="None" or ignored or bridge and not active_bridge:continue
        return num
    return 0

def fixture():
    tags={0:("None",False,False),2:("Grass",False,False),10:("TallGrass",False,False),
          13:("Neutral",True,False),15:("Bridge",False,True)}
    index=[0,10,13,2,15,0]
    ck(effective([1,2,5],index,tags)==10 and effective([1,2,3],index,tags)==2 and
       effective([1,0,4],index,tags)==10 and effective([1,0,4],index,tags,True)==15,
       "engine-layer semantics fixtures failed")

def stage(world,engine,out):
    fixture()
    tags=engine_tags(engine)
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
    grass=[]; raw_grass=[]; bridge_grass=[]
    for x in range(xs):
        for y in range(ys):
            vals=[tiles[x+xs*(y+ys*i)] for i in range(z)]
            if any(q and terrain[q]==10 for q in vals):raw_grass.append((x,y))
            if effective(vals,terrain,tags,active_bridge=True)==10:bridge_grass.append((x,y))
            if effective(vals,terrain,tags)==10:
                ck(all((passes[q]&15)!=15 for q in vals if q and terrain[q]==10),"impassable effective grass")
                grass.append((x,y))
    ck(len(raw_grass)==95 and 0<len(grass)<=95 and set(grass)<=set(raw_grass) and
       set(bridge_grass)<=set(grass) and not set(grass)&{(e.attrs["@x"],e.attrs["@y"]) for e in body["@events"].values()},
       "early grass is not the exact approved role or intersects a story contact")
    pin=sha(blob); scope=sha(raw)
    mask=sha(("\n".join(["galar:route2:wild:v1",pin,f"{xs},{ys}",*(f"{x},{y}" for x,y in sorted(grass))])).encode())
    script=(ROOT/"scripts/regions/GalarRoute2WildSource.rb").read_bytes()
    ck(script.count(b"  PINS={}.freeze")==1 and b'require "' not in script,"unreviewed runtime")
    armed=script.replace(b"  PINS={}.freeze",f'  PINS={{"{scope}"=>"{mask}"}}.freeze'.encode(),1)
    out.mkdir()
    (out/Path(ROLE).name).write_bytes(armed)
    hidden=(ROOT/"scripts/regions/GalarRoute2HiddenEncounters.rb").read_bytes()
    ck(0<len(hidden)<100000 and b"module BlueGalarRoute2HiddenEncounters" in hidden,"unexpected hidden encounter port")
    (out/"GalarRoute2HiddenEncounters.rb").write_bytes(hidden)
    (out/"receipt.json").write_text(json.dumps(dict(map=MAP,map_sha256=pin,revision=scope,grass=grass,
      effective_ground_grass=len(grass),original_any_layer_grass=len(raw_grass),
      grass_shadowed=[xy for xy in raw_grass if xy not in grass],active_bridge_grass=len(bridge_grass),
      size=[xs,ys],scope="z_r0201, z_r0201_ground",conditional_species_share=True,spawn_rate=None,
      slots_last_area_supplied=False,field_methods_active=False,native=False,armed=False,installer=False,
      script_sha256=sha(armed),hidden_loader_sha256=sha(hidden)),sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G02_ROUTE2_EFFECTIVE_GRASS_SCOPE_OK effective=%d raw=95 bridges=%d native=false"%(len(grass),len(bridge_grass)))
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
