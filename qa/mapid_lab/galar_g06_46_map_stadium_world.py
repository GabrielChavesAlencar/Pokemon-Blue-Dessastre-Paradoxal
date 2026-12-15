"""Bind the approved Crown Cup arena at its existing ledger ID in source scratch."""
import json,os,re,sys
from hashlib import sha256
from pathlib import Path
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import load_checked
from galar_g05_six_map_wild_corridor_source import distances
from galar_g06_cup_facilities_held import SLUG,CONTACTS

IDX="Data/MapInfos.rxdata";TS="Data/Tilesets.rxdata";MID=7036
EVENTS={7650,7679}
TOP=Path(__file__).resolve().parents[2]
def ck(x,m):
    if not x:raise ValueError(m)
def sha(x):return sha256(x).hexdigest()
def enc(x):return(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def rec(p):return json.loads((p/"receipt.json").read_bytes())
def stage(world,cup,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       p.resolve().parent==root and not p.is_symlink() for p in (world,cup,out)),"hosted source only")
    stock=root/"wyndon-public-arena-source"
    actor=root/"cup-finale-actors"
    w,c,s,a=map(rec,(world,cup,stock,actor))
    ck(w["maps"]==45 and w["old_maps_unchanged"]==44 and not(w["active_bindings"] or w["active_transfers"] or w["native"]) and
       c["actual_transfers"]==0 and c["city_door_preserved"] and c["progress_unmodified"] and not(c["native"] or c["installer"])
       and c["rooms"]["stadium_lobby"]["live_map_id"] is None and c["rooms"]["stadium_locker"]["live_map_id"] is None,
       "invalid or already mounted predecessor")
    reg=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]["galar:swsh:wyndon_stadium"]
    ledger=(TOP/"scripts/regions/GalarWyndonFinale.rb").read_text()
    ck((reg["id"],reg["owner"],reg["state"])==(MID,"galar","reserved") and re.search(r"MAP=\{[^\n]+stadium:7036,",ledger) and
       a["contacts"]["wyndon_cup"]["scene_keys"]==["semifinal_marnie","semifinal_hop","finals_bede","finals_nessa",
          "finals_variant","finals_raihan","broadcast","champion_leon"],"exact arena campaign authority changed")
    proof=c["rooms"]["stadium_arena"];old=a["contacts"]["wyndon_cup"];slug=SLUG["stadium_arena"]
    ck(proof["live_map_id"] is None and proof["preserved_events"]==[7650] and proof["new_events"]==[7679] and
       old["map_after"]==proof["input"] and s["rooms"][slug]["approved_png_git_blob"]=="bc314b2b17e9915d842214abe16b85786f08e0e8",
       "wrong original sealed arena")
    source=load_checked(cup,"stadium_arena.candidate.rxdata",proof["output"])
    original=load_checked(actor,"wyndon_cup.candidate.rxdata",old["map_after"])
    base=native.loads(original).attrs;body=native.loads(source);d=body.attrs
    ck(set(d["@events"])==EVENTS and d["@events"][7650]==base["@events"][7650] and
       all(v==d[k] for k,v in base.items() if k!="@events") and not d["@encounter_list"],
       "loses original Cup referee, gameplay phase or prior geometry")
    for ev in d["@events"].values():
        page=ev.attrs["@pages"][0].attrs
        ck(page["@trigger"]==0 and [v.attrs["@code"] for v in page["@list"]]==[355,0],
           "arena acquired an automatic event or warp")
    rbytes=(stock/(slug+"-role.rxdata")).read_bytes();sheet=(stock/(slug+"-atlas.png")).read_bytes()
    role=native.loads(rbytes)[1];name=role.attrs["@tileset_name"].decode()
    ck(name=="QA_GalarG06_"+slug and role.attrs["@id"]==d["@tileset_id"]==1 and sheet.startswith(b"\x89PNG\r\n\x1a\n"),
       "untrusted arena tile role")
    seat=CONTACTS["arena_to_locker"][3]
    ck(tuple(old["stand"]) in distances(source,role,seat),"referee unreachable from preserved return action")
    oldfiles={k:load_checked(world,k,h) for k,h in w["files"].items()};f=oldfiles.copy()
    idx=native.loads(f[IDX]);tiles=native.loads(f[TS]);oi=idx.copy();ot=tiles[:]
    ck(MID not in idx and 7010 in idx and all(not t or t.attrs["@tileset_name"]!=name.encode() for t in tiles) and
       all(MID not in (l[0],l[3]) for l in native.loads(f["Data/map_connections.dat"])),"overlap or existing arena connection")
    for rel,raw in f.items():
        if not re.fullmatch(r"Data/Map[0-9]+\.rxdata",rel):continue
        for ev in native.loads(raw).attrs["@events"].values():
            for page in ev.attrs["@pages"]:
                for c in page.attrs["@list"]:
                    p=c.attrs
                    if p["@code"]==201 and p["@parameters"][0]==0:
                        ck(p["@parameters"][1]!=MID,"an older map already transfers directly to the held arena")
    slot=len(tiles);role.attrs["@id"]=d["@tileset_id"]=slot;tiles.append(role)
    idx[MID]=native.obj("RPG::MapInfo",name=b"Wyndon Stadium Arena",parent_id=7010,
      order=max(q.attrs["@order"] for q in idx.values())+1,expanded=False,scroll_x=0,scroll_y=0)
    mp=f"Data/Map{MID}.rxdata";ap="Graphics/Tilesets/"+name+".png"
    ck(mp not in f and ap not in f,"existing map/atlas clash")
    f[mp]=native.serialize(body,extra_classes=pages.RULES);f[ap]=sheet
    f[IDX]=native.serialize(idx);f[TS]=native.serialize(tiles)
    ck(len([k for k in f if re.fullmatch(r"Data/Map[0-9]+\.rxdata",k)])==46 and
       {k for k,v in oldfiles.items() if f[k]!=v}=={IDX,TS} and
       {k:v for k,v in native.loads(f[IDX]).items() if k!=MID}==oi and native.loads(f[TS])[:len(ot)]==ot,
       "earlier map or catalog row changed")
    out.mkdir()
    for k,v in f.items():
        p=out/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
    (out/"receipt.json").write_bytes(enc({"maps":46,"unchanged_old_maps":45,"stadium":MID,"stadium_actions":sorted(EVENTS),
      "lobby_and_locker_unassigned":True,"genuine_cup_round_required":True,"actual_transfers":0,
      "active_bindings":False,"launch_permitted":False,"native":False,"installer":False,
      "blocked_viaduct_maps":w["blocked_viaduct_maps"],"source_arena":sha(source),"bound_arena":sha(f[mp]),
      "files":{k:sha(v) for k,v in sorted(f.items())}}))
    print("MAPID_GALAR_G06_45_PLUS_SIGNED_CUP_ARENA_SOURCE_OK maps=46 previous_unchanged=45 arena=7036 held_actions=2 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
