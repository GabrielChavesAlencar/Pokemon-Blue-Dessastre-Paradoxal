"""Materialize Action stances on the exact sealed Hulbury interior boards.

No role is assigned a game MapID, no transfer or water-control state is armed.
"""
import json,os,sys
from pathlib import Path
from hashlib import sha256
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g03_first_mine_materialize import flags,dry_visual_actor

ROOMS={
 "lobby":((1,"welcome",(8,7)),(2,"sign_in",(18,7))),
 "mission":tuple((100+i,key,at) for i,(key,at) in enumerate([
    ("red_1",(20,29)),("yellow_1",(27,25)),("red_2",(25,22)),("yellow_2",(19,21)),
    ("red_3",(12,22)),("blue_1",(11,12)),("blue_2",(16,11))],1)),
 "arena":((1,"nessa",(20,12)),),
 "captains_table":((1,"sonia_lunch",(12,9)),),
}
DIRS=((0,1,1,8,8),(0,-1,8,1,2),(-1,0,2,4,6),(1,0,4,2,4))
def sha(v):return sha256(v).hexdigest()
def enc(v):return (json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def ck(ok,m):
    if not ok:raise ValueError(m)
def read(folder,f,h):
    p=folder/f
    ck(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(folder.resolve()),"missing approved role "+f)
    a=p.read_bytes()
    ck(sha(a)==h,"changed "+f)
    return a
def stage(rooms,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       p.resolve().parent==tmp and not p.is_symlink() for p in (rooms,out)),"fresh hosted candidate only")
    raw=(rooms/"receipt.json").read_bytes();r=json.loads(raw)
    ck(set(r["rooms"])==set(ROOMS) and r["active_warps"]==0 and not any(
       r[k] for k in ("native","installer","roles_reserved","circuit_live","captains_table_reward_live")) and
       len(r["stadium_interior_actions"])==4,"wrong sealed architecture")
    expected_valves=[(x[1],x[2]) for x in ROOMS["mission"]]
    ck([(key,(int(x),int(y))) for key,_color,x,y in r["valves"]]==expected_valves,"valve keys changed")
    out.mkdir()
    result={}
    for role,contracts in ROOMS.items():
        proof=r["rooms"][role]
        body=read(rooms,role+".rxdata",proof["map_sha256"])
        role_bytes=read(rooms,role+"-tileset.rxdata",proof["role_sha256"])
        tiles=native.loads(role_bytes)[1]
        a=native.loads(body)
        ck(not a.attrs["@events"] and not a.attrs["@encounter_list"] and proof["map_id"] is None and proof["seal"],
           "room is already mounted")
        passmap=flags(body,tiles)
        doors={tuple(x) for cap,stand,_ in proof["doors"] for x in (cap,stand)}
        actors={at for _,_,at in contracts}
        ck(len(actors)==len(contracts) and not (actors&doors),"contacts overlap")
        start=tuple(proof["doors"][0][1])
        seen={start:0};pending=[start]
        for x,y in pending:
            for dx,dy,m,back,_ in DIRS:
                p=(x+dx,y+dy)
                if p in seen or not passmap.get(p) or any(f&m for f,_ in passmap[(x,y)]) or any(f&back for f,_ in passmap[p]):
                    continue
                seen[p]=seen[x,y]+1;pending.append(p)
        action={};out_rows={}
        for eid,key,(x,y) in contracts:
            ck([x,y] in proof["landmarks"] and (x,y) in seen,"invalid authored actor "+key)
            access=[]
            for dx,dy,_f,_b,face in DIRS:
                stand=(x+dx,y+dy)
                if stand in seen and stand not in doors|actors and dry_visual_actor(body,tiles,(x,y),stand,face):
                    access.append((seen[stand],stand,face))
            ck(bool(access),"no legal interrogation stance "+key)
            _,stand,face=min(access)
            name=f"GALAR_HULBURY_{role.upper()}_{key.upper()}"
            stmt=("BlueGalarHulburyInteriorActions.interact!("+
                 f":{role}, :{key}, self) if defined?(BlueGalarHulburyInteriorActions)").encode()
            event=pages.action(eid,x,y,name,[pages.cmd(355,0,stmt),pages.cmd(0,0)])
            if role=="mission":
                # These are switches already painted onto floor squares.
                # Do not make the new event a physical wall or a fake water valve.
                event.attrs["@pages"][0].attrs["@through"]=True
            action[eid]=event
            out_rows[key]={"event":eid,"name":name,"tile":[x,y],"stand":stand,"face":face}
        final=pages.mount_only_pages(body,action)
        got=native.loads(final)
        ck(got.attrs["@events"]==action,"wrong simulated event page")
        got.attrs["@events"]={}
        ck(got==a,"layout, passage, art or stock encounter data was edited")
        (out/(role+".candidate.rxdata")).write_bytes(final)
        result[role]={"before":sha(body),"after":sha(final),"role":sha(role_bytes),"atlas":proof["atlas_sha256"],
          "actors":out_rows,"map_id":None}
    (out/"receipt.json").write_bytes(enc({"source":sha(raw),"rooms":result,"controls":7,"lunch_contacts":1,
      "armed":False,"game_map_ids":0,"doors_opened":0,"native":False,"installer":False}))
    print("MAPID_GALAR_G03_HULBURY_INTERIOR_ACTIONS_STAGED rooms=4 actors=11 valves=7 lunch=1 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
