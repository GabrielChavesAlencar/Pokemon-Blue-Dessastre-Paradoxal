"""Detached 28-map Hulbury package with exact dry, closed-until-host doors."""
import json,os,sys
from hashlib import sha256
from pathlib import Path
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import audit_stock,load_checked
from galar_g02_six_map_bundle import check_cell
from galar_g03_first_mine_materialize import dry_visual_actor

CITY=7004
ROOMS={"lobby":"Hulbury Gym","mission":"Hulbury Valves","arena":"Nessa Arena","captains_table":"Captain's Table"}
EDGES=("city_to_lobby","lobby_to_city","city_to_table","table_to_city",
       "lobby_to_mission","mission_to_lobby","mission_to_arena","arena_to_mission")
IDS={key:7660+i for i,key in enumerate(EDGES)}
FLIP={2:8,8:2,4:6,6:4}
def sha(x):return sha256(x).hexdigest()
def enc(x):return(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(world,stock,rooms,actions,ids,threshold,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(p.resolve().parent==tmp and not p.is_symlink()
       for p in (world,rooms,actions,ids,threshold,out)),"need isolated fresh hosted work")
    def raw(x):return (x/"receipt.json").read_bytes()
    wr=raw(world);w=json.loads(wr);ir=raw(rooms);i=json.loads(ir)
    ar=raw(actions);a=json.loads(ar);pr=raw(ids);p=json.loads(pr);dr=raw(threshold);d=json.loads(dr)
    mids=p["proposal"]
    ck(w["candidate_maps"]==24 and w["typed_route5_installed_in_candidate"] and not w["expanded_boot_permitted"] and
       set(i["rooms"])==set(a["rooms"])==set(mids)==set(ROOMS) and p["world"]==d["world"]==sha(wr) and
       d["interior_receipt"]==a["source"]==sha(ir) and set(d["contacts"])=={"stadium","restaurant"} and
       a["game_map_ids"]==a["doors_opened"]==d["warp_commands"]==0 and not (a["armed"] or p["production_reservation"] or d["wet_original_opened"]) and
       not any(x["native"] or x["installer"] for x in (w,i,a,p,d)) and
       len(set(mids.values()))==4 and all(7940<=x<=7959 for x in mids.values()),"invalid detached inputs")
    def load(k):return load_checked(world,k,w["files"][k])
    index=native.loads(load("Data/MapInfos.rxdata"));tiles=native.loads(load("Data/Tilesets.rxdata"))
    taken=set(mids.values())
    ck(not taken.intersection(index) and all(f"Data/Map{x}.rxdata" not in w["files"] for x in taken),"room already has an owner")
    stock_audit=audit_stock(stock,json.loads(load("Runtime/rail-stock-audit.json")),watch=taken)
    ck(stock_audit["southern_ids_absent_in_stock"]==sorted(taken),"original maps conflict")
    city=load(f"Data/Map{CITY}.rxdata")
    ck(sha(city)==d["exact_city"],"signed city and dry approach pair differ")
    city_attrs=native.loads(city).attrs
    ck(set(city_attrs["@events"])=={7520,7521,7522},"earlier city contacts changed")
    bodies={"city":city};roles={"city":tiles[city_attrs["@tileset_id"]]};stock_events={"city":set(city_attrs["@events"])}
    blueprints={}
    for key in ROOMS:
        pair=a["rooms"][key];proof=i["rooms"][key]
        ck(pair["before"]==proof["map_sha256"] and pair["role"]==proof["role_sha256"] and pair["map_id"] is None,
           "wrong prepared interior")
        blob=load_checked(actions,key+".candidate.rxdata",pair["after"])
        body=native.loads(blob)
        signed=native.loads(load_checked(rooms,key+".rxdata",proof["map_sha256"]))
        stock_events[key]=set(body.attrs["@events"])
        ck(stock_events[key]=={row["event"] for row in pair["actors"].values()} and not body.attrs["@encounter_list"],
          "changed interior contact inventory or started wild encounters")
        restore=native.loads(blob);restore.attrs["@events"]={}
        ck(restore==signed,"interactions changed room geometry or movement flags")
        roles[key]=native.loads(load_checked(rooms,key+"-tileset.rxdata",proof["role_sha256"]))[1]
        bodies[key]=blob
        blueprints[key]=pair["actors"]
    rooms_ids={"city":CITY,**mids}
    endpoint={}
    for left,right,x in (("lobby","stadium","lobby"),("table","restaurant","captains_table")):
        c=d["contacts"][right];zz=i["rooms"][x]["doors"][0]
        ck(c["interior_role"]==x and [c["ent_cap"],c["ent_stand"],c["ent_face"]]==zz,"outside contact marked wrong inside board")
        ct=[CITY,*c["city_stand"],FLIP[c["facing"]]]
        inside=[mids[x],*c["ent_stand"],FLIP[c["ent_face"]]]
        endpoint[f"city_to_{left}"]=("city",tuple(c["city_actor"]),tuple(c["city_stand"]),c["facing"],inside)
        endpoint[f"{left}_to_city"]=(x,tuple(c["ent_cap"]),tuple(c["ent_stand"]),c["ent_face"],ct)
    for row in i["stadium_interior_actions"]:
        r=row["source"];here=r["role"];other=row["destination_role"]
        k=f"{here}_to_{other}"
        ck(row["destination_id"] is None and row["active"] is False and row["trigger"]=="action" and
           r["map_sha256"]==i["rooms"][here]["map_sha256"],"unexpected stadium door")
        endpoint[k]=(here,tuple(r["cap"]),tuple(r["stand"]),r["face"],
                     [mids[other],*row["arrival"],row["arrival_face"]])
    ck(set(endpoint)==set(EDGES),"missing reciprocal interior door")
    staged={k:{} for k in bodies};records={}
    for key,(here,cap,stand,face,target) in endpoint.items():
        eid=IDS[key]
        ck(eid not in stock_events[here],"older event occupies proposed gate ID")
        source_attrs=native.loads(bodies[here]).attrs
        occupied={(x.attrs["@x"],x.attrs["@y"]) for x in source_attrs["@events"].values()}
        ck(not ({cap,stand}&occupied),"a door overlaps an existing NPC")
        if here=="city":
            ck(dry_visual_actor(bodies[here],roles[here],cap,stand,face),"frontage would route through water")
        else:
            check_cell(bodies[here],roles[here],cap,stand,face)
        label="GALAR_HULBURY_PORT_"+key.upper()
        code=("defined?(BlueGalarHulburyInteriorTravel) && "+
           f"BlueGalarHulburyInteriorTravel.authorize!(:{key}, self)").encode()
        staged[here][eid]=pages.action(eid,*cap,label,[
          pages.cmd(111,0,12,code),pages.cmd(201,1,0,*target,0),pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
        records[key]={"map":rooms_ids[here],"id":eid,"cap":cap,"stand":stand,"face":face,"target":target,"event_name":label}
    delta={}
    for key in bodies:
        blob=bodies[key]
        body=native.loads(pages.mount_only_pages(blob,staged[key]))
        verify=native.loads(blob)
        restored=dict(body.attrs["@events"])
        ck(all(restored.pop(eid)==actor for eid,actor in staged[key].items()) and restored==verify.attrs["@events"],
           "new portfolio changed an existing page")
        if key!="city":
            td=roles[key]
            name=f"QA_Galar_Hulbury_{key}"
            atlas_name=f"Graphics/Tilesets/{name}.png"
            ck(body.attrs["@tileset_id"]==td.attrs["@id"]==1 and td.attrs["@tileset_name"]==name.encode() and
               atlas_name not in w["files"] and not any(t and t.attrs["@tileset_name"]==name.encode() for t in tiles),
               "tileset name conflicts with installed or existing phase")
            td.attrs["@id"]=body.attrs["@tileset_id"]=len(tiles);tiles.append(td)
            index[mids[key]]=native.obj("RPG::MapInfo",name=ROOMS[key].encode(),parent_id=CITY,
              order=max(x.attrs["@order"] for x in index.values())+1,expanded=False,scroll_x=0,scroll_y=0)
            delta[atlas_name]=load_checked(rooms,name+".png",i["rooms"][key]["atlas_sha256"])
        delta[f"Data/Map{rooms_ids[key]}.rxdata"]=native.serialize(body,extra_classes=pages.RULES)
    delta["Data/Tilesets.rxdata"]=native.serialize(tiles)
    delta["Data/MapInfos.rxdata"]=native.serialize(index)
    all_files=set(w["files"])|set(delta)
    found=set()
    target_rooms=set(mids.values())
    for name in all_files:
        if not(name.startswith("Data/Map") and name.endswith(".rxdata") and name[8:-7].isdigit()):continue
        mid=int(name[8:-7])
        body=native.loads(delta[name] if name in delta else load(name))
        for eid,event in body.attrs["@events"].items():
            for page in event.attrs["@pages"]:
                seq=page.attrs["@list"]
                for command in seq:
                    if command.attrs["@code"]!=201:continue
                    args=command.attrs["@parameters"]
                    if mid not in target_rooms and (args[0]!=0 or args[1] not in target_rooms):continue
                    allowed=[k for k,row in records.items() if (row["map"],row["id"])==(mid,eid)]
                    ck(len(allowed)==1 and allowed[0] not in found and [v.attrs["@code"] for v in seq]==[111,201,0,412,0] and
                       args==[0,*records[allowed[0]]["target"],0] and command.attrs["@indent"]==1,
                       "unguarded or duplicate transfer into new room")
                    found.add(allowed[0])
    ck(found==set(records),"not all guarded doors preserved")
    out.mkdir()
    for name,blob in delta.items():
        dest=out/"delta"/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(blob)
    (out/"receipt.json").write_bytes(enc({"source":sha(wr),"map_count":28,"qa_roles":mids,"records":records,
       "interior_actors":blueprints,"wet_original_opened":False,"armed":False,"reservation_in_production":False,
       "delta":{name:{"before":w["files"].get(name),"after":sha(blob)} for name,blob in delta.items()},
       "native":False,"installer":False}))
    print("MAPID_GALAR_G03_HULBURY_28_MAP_DELTA_OK maps=28 rooms=4 guards=8 wet_original_open=false native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
