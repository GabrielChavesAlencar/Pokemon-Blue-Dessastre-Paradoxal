"""Route only the authored Rose/Kabu contact; its ceremony fallback remains callable."""
import json,os,sys
from pathlib import Path
from hashlib import sha256,sha1
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell
REL="Data/Map7103.rxdata"
def sha(v):return sha256(v).hexdigest()
def ck(v,m):
    if not v:raise ValueError(m)
def wrap_kabu_contact(before,tileset):
    """Change only exact existing Rose page; keep opening fallback."""
    obj=native.loads(before)
    check_cell(before,tileset,(19,28),(19,27),2)
    e=obj.attrs["@events"][7342].attrs
    pg=e["@pages"][0].attrs
    seq=pg["@list"]
    old=b"BlueGalarMotostokeArenaGate.talk(:rose,self)"
    ck([e["@x"],e["@y"]]==[20,11] and e["@name"]==b"GALAR_CEREMONY_ROSE" and pg["@trigger"]==0 and
       len(e["@pages"])==1 and [i.attrs["@code"] for i in seq]==[355,0] and seq[0].attrs["@parameters"]==[old],
       "the original Rose Action is not the authorized anchor")
    seq[0].attrs["@parameters"]=[b"defined?(BlueGalarKabuArenaBattle) ? BlueGalarKabuArenaBattle.interact(self) : ("+old+b")"]
    body=native.serialize(obj,extra_classes=pages.RULES)
    oldm=native.loads(before).attrs;newm=native.loads(body).attrs
    ck(all(v==newm[k] for k,v in oldm.items() if k!="@events") and
       set(oldm["@events"])==set(newm["@events"]) and all(
           v==newm["@events"][i] for i,v in oldm["@events"].items() if i!=7342),"other arena actors or tile data changed")
    return body

def stage(world,doors,approved,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(p.resolve().parent==tmp and not p.is_symlink()
        for p in (world,doors,out)),"fresh authored arena only")
    wr=(world/"receipt.json").read_bytes();dr=(doors/"receipt.json").read_bytes()
    w,d=json.loads(wr),json.loads(dr)
    ck(w["candidate_maps"]==30 and d["world"]==sha(wr) and not w["launch_permitted"] and not d["armed"] and
       not d["native"] and w["files"][REL]==d["map_pins"]["7103"],"wrong signed venue")
    meta=(approved/"08-motostoke-arena-v1.json").read_bytes()
    ck(sha1(f"blob {len(meta)}\0".encode()+meta).hexdigest()=="fe3464c80cc6e9abdd663f18dc08ecaccb437525",
       "unapproved arena board")
    g=json.loads(meta)
    ck(g["grid"]==[40,29] and any(row["xy"]==[20,12] and "Kabu" in row["name"] for row in g["landmarks"]),
       "approved stand-in coordinate missing")
    before=load_checked(world,REL,w["files"][REL])
    obj=native.loads(before)
    tiles=native.loads(load_checked(world,"Data/Tilesets.rxdata",w["files"]["Data/Tilesets.rxdata"]))
    body=wrap_kabu_contact(before,tiles[obj.attrs["@tileset_id"]])
    out.mkdir()
    (out/"Map7103.rxdata").write_bytes(body)
    (out/"receipt.json").write_text(json.dumps({"map":7103,"before":sha(before),"after":sha(body),"event":7342,
        "stand":[20,12,8],"requires_rekey_old_arena_pins":True,"alternate_visible_sprite_mounted":False,
        "battle_live":False,"native":False,"installer":False},sort_keys=True)+"\n")
    print("MAPID_GALAR_G04_KABU_ARENA_ACTION_OK shared_contact=7342 ceremony_fallback=true native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
