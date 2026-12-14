"""Write three guarded stock commands on already authored stadium doors."""
from hashlib import sha256
from pathlib import Path
import copy,json,os,sys
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_six_map_bundle import check_cell
from galar_g02_south_delta import load_checked
ROOT=Path(__file__).resolve().parents[2]
def sha(b):return sha256(b).hexdigest()
def js(x):return(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(world,room,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       p.resolve().parent==tmp and not p.is_symlink() for p in (world,room,out)),"quarantined candidate only")
    wb=(world/"receipt.json").read_bytes();rb=(room/"receipt.json").read_bytes()
    w,r=json.loads(wb),json.loads(rb);mid=r["map"]
    ck(r["world"]==sha(wb) and 7940<=mid<7960 and r["doors_open"]==0 and not r["mission_active"] and
       not w["native"] and not r["native"] and not w["launch_permitted"],"unexpected active or unknown context")
    lobby,mission,arena=[f"Data/Map{n}.rxdata" for n in (7101,mid,7103)]
    ts="Data/Tilesets.rxdata"
    tiles=native.loads(load_checked(room/"delta",ts,r["delta"][ts]["after"]))
    ck(r["delta"][ts]["before"]==w["files"][ts],"changed lobby tileset preimage")
    base={lobby:load_checked(world,lobby,w["files"][lobby]),
          mission:load_checked(room/"delta",mission,r["map_pin"]),
          arena:load_checked(world,arena,w["files"][arena])}
    poses={lobby:[((12,2),(12,3),8)],mission:[((16,27),(16,26),2),((16,0),(16,1),8)],arena:[((19,28),(19,27),2)]}
    for path,blob in base.items():
        role=tiles[native.loads(blob).attrs["@tileset_id"]]
        for cap,stand,face in poses[path]:check_cell(blob,role,cap,stand,face)
    endpoints={"lobby_to_mission":[7101,mid,16,26,8],
       "mission_to_lobby":[mid,7101,12,3,2],"mission_to_arena":[mid,7103,19,27,8]}
    def pg(m,eid,xy,name):
        e=m.attrs["@events"][eid].attrs
        ck(len(e["@pages"])==1 and e["@name"]==name.encode() and [e["@x"],e["@y"]]==list(xy),"changed original doorway")
        p=e["@pages"][0].attrs
        ck(p["@trigger"]==0,"must be a physical Action")
        return p
    def auth(k,indent):return pages.cmd(111,indent,12,
       f"defined?(BlueGalarKabuDoorTransit) && BlueGalarKabuDoorTransit.authorize!(:{k},self)".encode())
    def trans(k,indent):return pages.cmd(201,indent,0,*endpoints[k][1:],0)
    result={arena:base[arena]}
    obj=native.loads(base[lobby])
    door=pg(obj,7340,(12,2),"GALAR_CEREMONY_LOBBY_ARENA")
    old=door["@list"]
    ck([s.attrs["@code"] for s in old]==[111,201,0,412,0] and old[0].attrs["@parameters"]==
       [12,b"BlueGalarMotostokeArenaGate.authorize(:lobby_arena,self)"] and
       old[1].attrs["@parameters"]==[0,7103,19,27,8,0],"prior guard cannot be overwritten")
    shifted=copy.deepcopy(old[:-1])
    for inst in shifted:inst.attrs["@indent"]+=1
    choose=b"defined?(BlueGalarKabuDoorTransit) && BlueGalarKabuDoorTransit.handles?(:lobby_main)"
    door["@list"]=[pages.cmd(111,0,12,choose),auth("lobby_main",1),trans("lobby_to_mission",2),
       pages.cmd(0,2),pages.cmd(412,1),pages.cmd(0,1),pages.cmd(411,0),*shifted,pages.cmd(0,1),
       pages.cmd(412,0),pages.cmd(0,0)]
    result[lobby]=native.serialize(obj,extra_classes=pages.RULES)
    obj=native.loads(base[mission])
    for name,eid,cap,key,route in (
       ("ENTRY",7363,(16,27),"mission_retreat","mission_to_lobby"),
       ("FINISH",7364,(16,0),"mission_finish","mission_to_arena")):
        page=pg(obj,eid,cap,"GALAR_KABU_MISSION_"+name)
        ck([s.attrs["@code"] for s in page["@list"]]==[355,0],"challenge Action already had active transfer")
        page["@list"]=[auth(key,0),trans(route,1),pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)]
    result[mission]=native.serialize(obj,extra_classes=pages.RULES)
    for path,event_ids in ((lobby,{7340}),(mission,{7363,7364})):
        old=native.loads(base[path]).attrs;new=native.loads(result[path]).attrs
        ck(all(old[k]==v for k,v in new.items() if k!="@events") and
           set(old["@events"])==set(new["@events"]) and all(v==old["@events"][i] for i,v in new["@events"].items() if i not in event_ids),
           "changed unrelated stadium data")
    pins={7101:sha(result[lobby]),7103:sha(result[arena]),mid:sha(result[mission])}
    rows=[",".join(map(str,[k,*v])) for k,v in sorted(endpoints.items())]+[f"{k},{v}" for k,v in sorted(pins.items())]
    pin=sha(("\n".join(["galar:kabu:doors:v1"]+rows)).encode());key=sha(wb+rb+js(pins))
    script=(ROOT/"scripts/regions/GalarKabuDoorTransit.rb").read_bytes()
    token=b"  PINS={}.freeze";ck(script.count(token)==1,"ambient activation forbidden")
    signed=script.replace(token,f'  PINS={{"{key}"=>"{pin}"}}.freeze'.encode(),1)
    # The physical contacts and species stay identical, but the two stock
    # door pages changed the exact mission hash; re-sign the dormant host.
    verify_old=load_checked(room,"GalarKabuMissionHost.rb",r["script"])
    host=(ROOT/"scripts/regions/GalarKabuMissionHost.rb").read_bytes()
    contacts=r["contacts"]
    seats=[",".join(map(str,[k,v["id"],*v["action"],*v["stand"],v["face"],v["species"],v["level"]]))
        for k,v in sorted(contacts.items())]
    old_scope=sha("\n".join(["galar:kabu:mission:v1",str(mid),r["map_pin"],*seats]).encode())
    ck(host.count(token)==1 and verify_old==host.replace(token,f'  PINS={{"{r["revision"]}"=>"{old_scope}"}}.freeze'.encode(),1),
       "unexpected original mission signature")
    hscope=sha("\n".join(["galar:kabu:mission:v1",str(mid),pins[mid],*seats]).encode())
    new_host=host.replace(token,f'  PINS={{"{key}"=>"{hscope}"}}.freeze'.encode(),1)
    out.mkdir()
    for path in (lobby,mission):
        f=out/"delta"/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(result[path])
    (out/"GalarKabuDoorTransit.rb").write_bytes(signed)
    (out/"GalarKabuMissionHost.rb").write_bytes(new_host)
    (out/"receipt.json").write_bytes(js({"world":sha(wb),"source_room":sha(rb),"cohort":key,"map_pins":pins,"routes":endpoints,
      "script":sha(signed),"mission_host":sha(new_host),"contacts":contacts,"native":False,"armed":False,"requires_old_lobby_rekey":True,"mission_consumer_rekey":False}))
    print("MAPID_GALAR_G04_KABU_DOORS_NATIVE_PAGES_SOURCE_OK routes=3 ceremony_fallback=true armed=false native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
