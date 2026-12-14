"""Detached 24-map corridor, no installer or engine activation."""
from hashlib import sha256
import json,os,sys
from pathlib import Path
import galar_postwick_pilot as native
import galar_g02_full_r02_world as core
import galar_g02_sonia_native_pages as pages
from galar_g02_six_map_bundle import check_cell
from galar_g02_south_delta import load_checked,audit_stock

IDS={7004,7015}
INDEX="Data/MapInfos.rxdata"
TILES="Data/Tilesets.rxdata"
TOWN="Data/Map7003.rxdata"
PLACES={
  (7003,7526):(7015,1,12,6,"BlueGalarTurffieldRoute5Gate.authorize!"),
  (7015,7516):(7003,60,33,4,"BlueGalarTurffieldRoute5Gate.authorize!"),
  (7015,7515):(7004,1,31,6,"BlueGalarHulburyArrival.authorize!"),
  (7004,7520):(7015,82,14,4,"BlueGalarHulburyArrival.return_west!"),
}
def sha(b):return sha256(b).hexdigest()
def enc(r):return (json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(ok,error):
    if not ok:raise ValueError(error)
def raw_receipt(p):return (p/"receipt.json").read_bytes()
def stage(world,stock,west,r5,town,cast,east,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       p.resolve().parent==tmp and not p.is_symlink() for p in (world,west,r5,town,cast,east,out)),"fresh hosted scratch only")
    before=raw_receipt(world);w=json.loads(before)
    ws,rr,hh,cc,ee=map(lambda p:json.loads(raw_receipt(p)),(west,r5,town,cast,east))
    ck(w["candidate_maps"]==22 and w["rekeyed_first_mine"] and not any(w[k] for k in
        ("native","installer","mounted","launcher_linked","first_mine_source_armed")),"wrong 22-map candidate")
    ck(ws["hulbury_east_preserved"] and set(ws["doors"])=={"turffield_to_route5","route5_to_turffield"} and
       [ws["native"],ws["armed"],ws["installer"]]==[False]*3 and
       rr["map"]==7015 and rr["grass_count"]==159 and not rr["ports_mounted"] and hh["map"]==7004 and hh["town_events"]==0 and
       cc["map"]==7004 and cc["west_action_map_sha256"]==ee["hulbury_candidate_sha256"] and
       not(cc["restaurant_open"] or cc["mount_permitted"]) and
       ws["doors"]["route5_to_turffield"]["before"]==ee["route5_candidate_sha256"],
       "stale route/city payload or unsupported restaurant activation")
    files={k:load_checked(world,k,h) for k,h in w["files"].items()}
    tile=native.loads(files[TILES]);index=native.loads(files[INDEX]);old_index=set(index)
    registry=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    ck(not IDS&old_index and all(f"Data/Map{i}.rxdata" not in files for i in IDS) and
       all((registry["galar:swsh:"+key]["owner"],registry["galar:swsh:"+key]["id"],registry["galar:swsh:"+key]["state"])==
           ("galar",mid,"reserved") for key,mid in (("route_05",7015),("hulbury",7004))),"occupied or invalid Galar map ID")
    stock_proof=audit_stock(stock,json.loads(files["Runtime/rail-stock-audit.json"]),watch=IDS)
    ck(stock_proof["southern_ids_absent_in_stock"]==sorted(IDS) and
       not any({c[0],c[3]}&IDS for c in native.loads(files["Data/map_connections.dat"])),"stock or continuous transfer already occupies new maps")
    ck(ws["doors"]["turffield_to_route5"]["before"]==sha(files[TOWN]),"wrong revision of Turffield")
    tm=load_checked(west,"Map7003.candidate.rxdata",ws["doors"]["turffield_to_route5"]["after"])
    orig=native.loads(files[TOWN]);patched=native.loads(tm)
    prev=patched.attrs["@events"].pop(7526,None)
    ck(prev is not None and orig==patched,"lost any original Turffield page or changed its tiles")
    files[TOWN]=tm
    rm=native.loads(load_checked(west,"Map7015.candidate.rxdata",ws["doors"]["route5_to_turffield"]["after"]))
    hm=native.loads(load_checked(cast,"Map7004-story-contact.candidate.rxdata",cc["candidate_map_sha256"]))
    ck(set(rm.attrs["@events"])==set(range(7511,7517)) and set(hm.attrs["@events"])=={7520,7521,7522},
      "expected Route 5 story and Hulbury actors changed")
    r_role=native.loads(load_checked(r5,"candidate-role.rxdata",rr["role_sha256"]))[1]
    h_role=native.loads(load_checked(town,"HulburyRole.rxdata",hh["role_sha256"]))[1]
    gmap=native.loads(files[TOWN])
    check_cell(files[TOWN],tile[gmap.attrs["@tileset_id"]],(61,33),(60,33),6)
    titles={};roles={}
    for mid,body,role,slug,folder,title,parent in [
       (7015,rm,r_role,"QA_Galar04_Route5",r5,"Route 5",7003),
       (7004,hm,h_role,"QA_Galar03_Hulbury",town,"Hulbury",7015)]:
        ck(role.attrs["@id"]==body.attrs["@tileset_id"]==1 and role.attrs["@tileset_name"]==slug.encode() and
          not any(x and x.attrs["@tileset_name"]==slug.encode() for x in tile),"tileset collision")
        atlas=f"Graphics/Tilesets/{slug}.png"
        blob=load_checked(folder,slug+".png",(rr if mid==7015 else hh)["atlas_sha256"])
        ck(atlas not in files and blob[:8]==b"\x89PNG\r\n\x1a\n","wrong candidate atlas")
        tid=len(tile)
        tile.append(role);role.attrs["@id"]=body.attrs["@tileset_id"]=tid
        index[mid]=native.obj("RPG::MapInfo",name=title.encode(),parent_id=parent,
          order=max(x.attrs["@order"] for x in index.values())+1,expanded=False,scroll_x=0,scroll_y=0)
        rel=f"Data/Map{mid}.rxdata"
        files[rel]=native.serialize(body,extra_classes=pages.RULES)
        files[atlas]=blob
        titles[mid]=sha(files[rel]);roles[mid]={"id":tid,"hash":sha(native.serialize([None,role])),"atlas":sha(blob)}
    r5_assets=rr["candidate_files"]
    for rel,pin in r5_assets.items():
        if not rel.startswith("Graphics/"):continue
        blob=load_checked(r5,rel,pin)
        ck(rel not in files or files[rel]==blob,"existing cast would be overwritten: "+rel)
        files.setdefault(rel,blob)
    for label,pin in cc["graphics_scratch"].items():
        rel=f"Graphics/Characters/{label}.png";blob=load_checked(cast,label+".png",pin)
        ck(rel not in files or files[rel]==blob,"city shared sprite differs")
        files.setdefault(rel,blob)
    seen=set()
    for rel in files:
        name=Path(rel).name
        if not(rel.startswith("Data/Map") and rel.endswith(".rxdata") and name[3:-7].isdigit()):continue
        mid=int(name[3:-7]);obj=native.loads(files[rel])
        for eid,e in obj.attrs["@events"].items():
            for page in e.attrs["@pages"]:
                commands=[c.attrs for c in page.attrs["@list"]]
                for c in commands:
                    code=c["@code"];args=c["@parameters"]
                    if code!=201 or (mid not in IDS and (args[0]!=0 or args[1] not in IDS)):continue
                    exp=PLACES.get((mid,eid))
                    ck(exp and (mid,eid) not in seen and args==[0,*exp[:4],0] and
                       [a["@code"] for a in commands]==[111,201,0,412,0] and c["@indent"]==1 and
                       exp[4].encode() in commands[0]["@parameters"][1],"unexpected access to new corridor")
                    seen.add((mid,eid))
    ck(seen==set(PLACES) and set(index)-old_index==IDS,"overlooked transfer or MapInfo")
    files[INDEX]=native.serialize(index);files[TILES]=native.serialize(tile)
    rail=json.loads(files[core.RAIL_RECEIPT]);journey=rail["journey_digest"]
    ck(all(sha(files[f"Data/Map{r['id']}.rxdata"])==r["sha256"] for r in rail["maps"].values()),
        "first rail map changed")
    # Keep this a detached delta so old activators cannot presume validity.
    prior=w["files"]
    delta={k:v for k,v in files.items() if k not in prior or sha(v)!=prior[k]}
    change={INDEX,TILES,TOWN}
    ck(set(delta)&set(prior)==change,"unexpected mutation in the previous 22 maps")
    out.mkdir()
    for rel,blob in delta.items():
        path=out/"delta"/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(blob)
    (out/"receipt.json").write_bytes(enc({"from":sha(before),"maps":24,"new_ids":sorted(IDS),"role_table":roles,
       "new_maps":titles,"guarded":len(seen),"rail_journey_preserved":journey,
       "delta":{k:{"before":prior.get(k),"after":sha(v)} for k,v in sorted(delta.items())},
       "library_layers_inactive":True,"trainer_catalogs_live":False,"new_mount":False,"native":False,"installer":False}))
    print("MAPID_GALAR_G03_HULBURY_24_MAP_DELTA_OK maps=24 new_maps=2 guards=4 rail_unchanged=true native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
