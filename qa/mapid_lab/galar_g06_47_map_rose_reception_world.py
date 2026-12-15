"""Index only signed Rose Tower reception as Map7037; the tower remains sealed."""
import json,os,re,sys
from hashlib import sha256
from pathlib import Path
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import load_checked
from galar_g05_six_map_wild_corridor_source import distances
IDX="Data/MapInfos.rxdata";TS="Data/Tilesets.rxdata";MID=7037
ART="QA_GalarG06_Facility_rose_reception"
ROOT=Path(__file__).resolve().parents[2]
def ck(v,m):
    if not v:raise ValueError(m)
def sha(b):return sha256(b).hexdigest()
def enc(o):return(json.dumps(o,sort_keys=True,separators=(",",":"))+"\n").encode()

def prepare(cup,late,out):
    """Normalize asserted late output only after independently comparing it to Cup."""
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
        p.resolve().parent==tmp and not p.is_symlink() for p in (cup,late,out)), "isolated trainer composite inputs")
    a=(cup/"receipt.json").read_bytes();b=(late/"receipt.json").read_bytes()
    prior,w=map(json.loads,(a,b))
    ck(prior["maps"]==w["maps"]==46 and prior["cup_story_parties"]==w["prior_cup_parties"]==14 and
       w["base_source"]==sha(a) and w["gym_leader_additions"]==w["dormant_tm_definitions"]==4 and
       w["active_battles"]==w["awarded_items"]==0 and w["blocked_viaduct_maps"]==prior["blocked_viaduct_maps"] and
       not any(x[k] for x in (w,prior) for k in ("native","installer","launch_permitted","active_bindings")),
       "late trainer world absent or wrong parent")
    old={n:load_checked(cup,n,h) for n,h in prior["files"].items()}
    new={n:load_checked(late,n,h) for n,h in w["files"].items()}
    expected={"Data/trainers.dat","Data/trainer_types.dat","Data/items.dat"}
    ck(old.keys()==new.keys() and {n for n in old if old[n]!=new[n]}==expected,"late assembly changed unrelated data")
    out.mkdir()
    for n,v in new.items():
        f=out/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(v)
    (out/"receipt.json").write_bytes(enc({**w,"cup_story_parties":14,"authenticated_late_source":sha(b)}))

def stage(world,parent,held,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    public=tmp/"wyndon-rose-lift-public"
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       p.resolve().parent==tmp and not p.is_symlink() for p in (world,parent,held,public,out)),"isolated source scratch only")
    wb=(world/"receipt.json").read_bytes();lb=(held/"receipt.json").read_bytes()
    pb=(public/"receipt.json").read_bytes()
    tb=(parent/"receipt.json").read_bytes()
    w,l,p,t=map(json.loads,(wb,lb,pb,tb))
    ck(w["source"]==sha(tb) and w["new_parties"]==4 and t["gym_leader_additions"]==t["dormant_tm_definitions"]==4 and
       t["files"].keys()==w["files"].keys() and {n for n in t["files"] if t["files"][n]!=w["files"][n]}==
       {"Data/trainers.dat","Data/trainer_types.dat"}, "midgame world does not extend the exact late-gym tables")
    ck(w["maps"]==46 and w["cup_story_parties"]==14 and not(w["launch_permitted"] or w["active_bindings"]) and
       l["lift_platforms"]==1 and l["actual_transfers"]==0 and not p["gates_armed"] and
       not any(x["native"] or x["installer"] for x in (w,l,p)),"invalid integrated sealed predecessor")
    registry=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())
    reg=registry["maps"]["galar:swsh:rose_battle_tower"]
    engine=(ROOT/"scripts/regions/GalarRoseLine.rb").read_text()
    ck((reg["id"],reg["owner"],reg["state"])==(MID,"galar","reserved") and
       "roles[:tower]==7037" in engine and "signed?(:arrive,:tower,r,o)" in engine and
       "signed?(:guard,:tower,r,o)" in engine and "roles.key?(:tower_elevator)" in engine,
       "7037 not authorized for the receiving lobby role or separate lift roles were lost")
    m=l["maps"];r=p["rooms"]["rose_reception"];contact=l["contacts"]["enter_shared_lift"]
    ck(set(m)=={"reception","shared_lift","roof"} and all(v["map_id"] is None for v in m.values()) and
       r["map_id"] is None and r["events"]==r["transfers"]==0 and
       r["caps"]=={"elevator":[[15,7],[15,8],8],"from_plaza":[[15,21],[15,20],2]} and
       m["reception"]["held_event"]==contact["id"]==7673 and contact["role"]=="reception" and
       contact["stand"]==[15,8] and not m["reception"]["old_event_ids"],
       "wrong signed reception, entry or designated held lift contact")
    body=load_checked(held,"reception.candidate.rxdata",m["reception"]["candidate"])
    plain=load_checked(public,"rose_reception.rxdata",m["reception"]["source"])
    role=native.loads(load_checked(public,"rose_reception-role.rxdata",r["files"]["rose_reception-role.rxdata"]))[1]
    atlas=load_checked(public,ART+".png",r["files"][ART+".png"])
    ins=native.loads(body);attrs=ins.attrs;old=native.loads(plain).attrs
    ck(set(attrs["@events"])=={7673} and not old["@events"] and not attrs["@encounter_list"] and
       all(attrs[k]==v for k,v in old.items() if k!="@events") and
       atlas.startswith(b"\x89PNG\r\n\x1a\n") and role.attrs["@tileset_name"]==ART.encode() and
       attrs["@tileset_id"]==role.attrs["@id"]==1, "reception event, atlas or geometry differs from source")
    e=attrs["@events"][7673].attrs;page,=e["@pages"];lst=page.attrs["@list"]
    ck(e["@name"]==b"GALAR_ROSE_TOWER_HELD_ENTER_SHARED_LIFT" and (e["@x"],e["@y"])==(15,7) and
       page.attrs["@trigger"]==0 and [a.attrs["@code"] for a in lst]==[355,0] and
       lst[0].attrs["@parameters"]==[b"BlueGalarRoseTowerHeld.offer(:enter_shared_lift,self) if defined?(BlueGalarRoseTowerHeld)"] and
       (15,8) in distances(body,role,(15,20)), "reception has unsafe transport or disconnected approved floor")
    original={n:load_checked(world,n,h) for n,h in w["files"].items()}
    files=original.copy()
    info=native.loads(files[IDX]);tiles=native.loads(files[TS]);oi=info.copy();ot=tiles[:]
    ck(7010 in info and MID not in info and all(not t or t.attrs["@tileset_name"]!=ART.encode() for t in tiles) and
       all(MID not in (v[0],v[3]) for v in native.loads(files["Data/map_connections.dat"])),
       "already indexed reception or existing continuous connection")
    for name,old_body in files.items():
        if not re.fullmatch(r"Data/Map\d+\.rxdata",name):continue
        for event in native.loads(old_body).attrs["@events"].values():
            for prior_page in event.attrs["@pages"]:
                for c in prior_page.attrs["@list"]:
                    op=c.attrs
                    if op["@code"]==201 and op["@parameters"][0]==0:
                        ck(op["@parameters"][1]!=MID,"an old map already transfers to the new lobby")
    mp="Data/Map7037.rxdata";ap="Graphics/Tilesets/"+ART+".png"
    ck(mp not in files and ap not in files,"overlap with source files")
    role.attrs["@id"]=attrs["@tileset_id"]=len(tiles);tiles.append(role)
    info[MID]=native.obj("RPG::MapInfo",name=b"Rose Tower Reception",parent_id=7010,
       order=max(e.attrs["@order"] for e in info.values())+1,expanded=False,scroll_x=0,scroll_y=0)
    files[mp]=native.serialize(ins,extra_classes=pages.RULES);files[ap]=atlas
    files[IDX]=native.serialize(info);files[TS]=native.serialize(tiles)
    ck(sum(bool(re.fullmatch(r"Data/Map\d+\.rxdata",n)) for n in files)==47 and
       set(files)-set(original)=={mp,ap} and {n for n,v in original.items() if files[n]!=v}=={IDX,TS} and
       {k:v for k,v in native.loads(files[IDX]).items() if k!=MID}==oi and native.loads(files[TS])[:len(ot)]==ot,
       "previous map, trainer, event or route serialization changed")
    out.mkdir()
    for name,raw in files.items():
        dest=out/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
    (out/"receipt.json").write_bytes(enc({"maps":47,"old_maps_preserved":46,"cup_story_parties":14,"rose_reception":MID,
      "reception_contact":7673,"shared_lift_map":None,"roof_map":None,"monorail_open":False,"lobby_guard_mounted":False,
      "native":False,"installer":False,"launch_permitted":False,"active_bindings":False,"actual_transfers":0,
      "source_world":sha(wb),"shared_lift_source":sha(lb),"public_venue_source":sha(pb),
      "late_gym_parties":4,"midgame_parties":4,"late_source":t["authenticated_late_source"],"blocked_viaduct_maps":t["blocked_viaduct_maps"],"old_exterior_unchanged":sha(files["Data/Map7010.rxdata"]),
      "files":{n:sha(x) for n,x in sorted(files.items())}}))
    print("MAPID_GALAR_G06_ROSE_RECEPTION_INDEXED_47_SOURCE_OK maps=47 previous_unchanged=46 reception=7037 held_lift=7673 monorail=false native=false")
if __name__=="__main__":
    action=sys.argv[1];ck(action in ("prep","compose"),"unrecognized Rose command")
    (prepare if action=="prep" else stage)(*map(Path,sys.argv[2:]))
