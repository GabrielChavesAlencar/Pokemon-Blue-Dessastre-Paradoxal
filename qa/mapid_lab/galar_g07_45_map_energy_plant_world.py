"""Bind the exact Galar Energy Plant arena to the detached 44-map source world."""
import json,os,re,sys
from hashlib import sha256
from pathlib import Path
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import load_checked
from galar_g05_six_map_wild_corridor_source import distances
from galar_g06_energy_plant_approach_source import PLATFORM

IDX="Data/MapInfos.rxdata";TS="Data/Tilesets.rxdata";MID=7035
EVENTS={7653,7682,7683}
def ck(b,m):
    if not b:raise ValueError(m)
def sha(b):return sha256(b).hexdigest()
def enc(d):return(json.dumps(d,sort_keys=True,separators=(",",":"))+"\n").encode()
def receipt(p):return json.loads((p/"receipt.json").read_bytes())
def stage(world,postgame,out):
    t=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and
       all(p.resolve().parent==t and not p.is_symlink() for p in (world,postgame,out)),"detached hosted source only")
    earlier=t/"postgame-plant-held-preimage"
    roles=t/"energy-plant-prior-rooms"
    w,post,approach,boards=map(receipt,(world,postgame,earlier,roles))
    ck(w["maps"]==44 and w["active_transfers"]==0 and not (w["active_bindings"] or w["launch_permitted"] or w["native"]) and
       post["role"]=="energy_plant_rose" and post["map_id"] is None and not (post["native"] or post["installer"] or post["authorized_live_transfers"]) and
       approach["roles"]["platform"]["after"]==post["before"] and approach["rose_actor_preserved"]==7653 and
       approach["actual_transfers"]==0 and not approach["summit_transfer_armed"],
       "different prior 44-map proof, battle scene, or unsafe route opened")
    ck(post["actor_policy"]=={"sword":"shielbert_plant","shield":"sordward_plant"} and post["event"]==7683 and
       post["events_preserved"]==[7653,7682] and boards["rooms"][PLATFORM]["mapid"] is None and
       boards["rooms"][PLATFORM]["approved_png_git_blob"]==post["art"],
       "lost the signed original plant or swapped Sword/Shield challenger")
    authority=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]["galar:swsh:energy_plant"]
    ck((authority["id"],authority["owner"],authority["state"])==(MID,"galar","reserved"),"MapID authority changed")
    wfiles={p:load_checked(world,p,h) for p,h in w["files"].items()}
    files=wfiles.copy()
    idx=native.loads(files[IDX]); ts=native.loads(files[TS]); original_index=idx.copy();original_ts=ts[:]
    ck(MID not in idx and f"Data/Map{MID}.rxdata" not in files and
       all(MID not in (p[0],p[3]) for p in native.loads(files["Data/map_connections.dat"])),
       "an existing map or continuous connection already uses the Plant's ID")
    for k,r in files.items():
        if not re.fullmatch(r"Data/Map[0-9]+\.rxdata",k):continue
        for ev in native.loads(r).attrs["@events"].values():
            for pg in ev.attrs["@pages"]:
                for n in pg.attrs["@list"]:
                    x=n.attrs
                    if x["@code"]==201 and x["@parameters"][0]==0:
                        ck(x["@parameters"][1]!=MID,"an outside map has an unguarded existing Plant transfer")
    original=load_checked(earlier,"platform.candidate.rxdata",post["before"])
    source=load_checked(postgame,"plant-postgame.candidate.rxdata",post["output"])
    orig=native.loads(original).attrs
    candidate=native.loads(source);m=candidate.attrs
    ck(set(m["@events"])==EVENTS and all(m["@events"][k]==v for k,v in orig["@events"].items()) and
       all(m[k]==v for k,v in orig.items() if k!="@events") and not m["@encounter_list"],
       "postgame actor cannot replace Rose, approach Action or native battle state")
    for ev in m["@events"].values():
        seq=ev.attrs["@pages"][0].attrs["@list"]
        ck([p.attrs["@code"] for p in seq]==[355,0],"held Plant scene gained an automatic transfer")
    rolebytes=(roles/(PLATFORM+"-role.rxdata")).read_bytes()
    image=(roles/(PLATFORM+"-atlas.png")).read_bytes()
    r=native.loads(rolebytes)[1];name=r.attrs["@tileset_name"].decode()
    ck(name=="QA_GalarG06_"+PLATFORM and r.attrs["@id"]==m["@tileset_id"]==1 and
       not any(x and x.attrs["@tileset_name"]==name.encode() for x in ts) and image.startswith(b"\x89PNG\r\n\x1a\n"),
       "unexpected atlas role or conflicting tile slot")
    walk=distances(source,r,(18,22))
    ck((18,10) in walk and tuple(post["stand"]) in walk,"later actor blocked an original battle or walk lane")
    newslot=len(ts);r.attrs["@id"]=m["@tileset_id"]=newslot;ts.append(r)
    idx[MID]=native.obj("RPG::MapInfo",name=b"Hammerlocke Energy Plant",parent_id=7005,
         order=max(v.attrs["@order"] for v in idx.values())+1,expanded=False,scroll_x=0,scroll_y=0)
    native_path=f"Data/Map{MID}.rxdata"
    atlas_path=f"Graphics/Tilesets/{name}.png"
    ck(atlas_path not in files and 7005 in idx,"overlap or missing exact region parent")
    files[native_path]=native.serialize(candidate,extra_classes=pages.RULES)
    files[atlas_path]=image
    files[IDX]=native.serialize(idx);files[TS]=native.serialize(ts)
    ck({k:v for k,v in native.loads(files[IDX]).items() if k!=MID}==original_index and
       native.loads(files[TS])[:len(original_ts)]==original_ts and
       {k for k,v in wfiles.items() if files[k]!=v}=={IDX,TS} and
       len([k for k in files if re.fullmatch(r"Data/Map[0-9]+\.rxdata",k)])==45,
       "previous candidate map files or stock table rows changed")
    out.mkdir()
    for p,raw in files.items():
        f=out/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(raw)
    (out/"receipt.json").write_bytes(enc({"maps":45,"old_maps_unchanged":44,"id":MID,"event_ids":sorted(EVENTS),
       "late_challenger_by_edition":post["actor_policy"],"approach_unassigned":True,"stadium_return_requires_host":True,
       "summit_not_mounted":True,"native":False,"installer":False,"launch_permitted":False,
       "active_bindings":False,"active_transfers":0,"blocked_viaduct_maps":w["blocked_viaduct_maps"],
       "predecessor_44_sha256":sha((world/"receipt.json").read_bytes()),"plant_source_map":sha(source),
       "files":{p:sha(v) for p,v in sorted(files.items())}}))
    print("MAPID_GALAR_G07_44_PLUS_ENERGY_PLANT_SOURCE_OK maps=45 prior_unchanged=44 reserved_plant=7035 preserved_actions=3 active_transfers=0 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
