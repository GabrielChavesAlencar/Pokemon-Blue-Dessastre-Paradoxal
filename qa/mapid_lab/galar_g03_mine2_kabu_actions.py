"""Author Mine 2 requests and Kabu's three fixed mission encounters."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import galar_g02_south_land_seam_audit as dry
import galar_g02_sonia_native_pages as pages
import galar_g04_mine2_kabu_sealed_stage as layout

MINE={
 "bede":(7370,(20,12),"BlueGalarMineBedeQA"),
 "francis":(7371,(30,18),"BlueGalarMineWorkerQA"),
 "yvonne":(7372,(24,24),"BlueGalarMineWorkerWomanQA"),
 "yell":(7373,(19,28),"BlueGalarMineYellQA"),
 "kabu":(7374,(28,44),"BlueGalarMineKabuQA"),
 "vincent":(7375,(34,36),"BlueGalarMineRailQA")
}
GYM={
 "litwick":(7360,(16,9),"BlueGalarMissionLitwickQA","LITWICK",25),
 "vulpix":(7361,(10,20),"BlueGalarMissionVulpixQA","VULPIX",24),
 "sizzlipede":(7362,(22,20),"BlueGalarMissionSizzlipedeQA","SIZZLIPEDE",25)
}
EDGES={"entry":(7363,(16,27),(16,26),2),"finish":(7364,(16,0),(16,1),8)}
def sha(b):return sha256(b).hexdigest()
def ck(v,msg):
    if not v:raise ValueError(msg)
def seats(plane,entries,origin,exitxy,blocked_caps):
    # The landmarks themselves are approved. Choose the adjacent Action
    # pose from the actual compiled collision, never move the actors off-site.
    interiors={v[1] for v in entries.values()}
    path=plane.distances(origin,tuple(interiors|set(blocked_caps)))
    ck(exitxy in path,"actors obstruct the walk through the approved floor")
    rows={}
    for name,row in entries.items():
        x,y=row[1]
        options=[]
        for face,dx,dy,_a,_b in dry.DIR:
            p=(x-dx,y-dy)
            if p in path and p not in (origin,exitxy) and plane.seat(p,(x,y)):
                options.append((path[p],int(face!=8),p,face))
        ck(bool(options),"no dry stand for "+name)
        _,_,p,face=min(options)
        rows[name]={"id":row[0],"action":row[1],"stand":p,"face":face,"sprite_role":row[2]}
    return rows,path[exitxy]

def build(board,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.environ.get("GITHUB_ACTIONS")=="true" and board.resolve().parent==out.parent.resolve()==tmp and not out.exists(),
       "use hosted compile-only output")
    prior=(board/"receipt.json").read_bytes()
    proof=json.loads(prior)
    ck(not any(proof[x] for x in ("native","installer","normal_encounters","mission_encounters")),"expected sealed native roles")
    rr=proof["roles"]
    out.mkdir()
    batch={}
    for key,entities in (("mine2",MINE),("kabu_mission",GYM)):
        row=rr[key]
        ck(row["reserved_map_id"]==(7027 if key=="mine2" else None),"MapID ownership changed")
        body=(board/(key+".rxdata")).read_bytes()
        rs=(board/(key+"-role.rxdata")).read_bytes()
        ck([sha(body),sha(rs)]==[row["candidate"],row["role_sha256"]],"changed room input")
        p=dry.Plane(board,key,key+".rxdata",row["reserved_map_id"],row["candidate"])
        eligible={tuple(x[0]) for x in row["landmarks"]}
        ck(eligible=={v[1] for v in entities.values()},"source landmarks no longer exact")
        caps=row["sealed_door_approaches"]
        a,b=(tuple(t[1]) for t in caps)
        contacts,through=seats(p,entities,a,b,[tuple(t[0]) for t in caps])
        events={}
        for name,data in contacts.items():
            if key=="mine2":
                call=("defined?(BlueGalarMine2SceneBridge) && BlueGalarMine2SceneBridge.active && "+
                      f"BlueGalarMine2SceneBridge.active.talk!(:{name},self)")
                desc="GALAR_MINE2_STORY_"
            else:
                data["species"],data["level"]=entities[name][3:5]
                call=("defined?(BlueGalarKabuMissionHost) && BlueGalarKabuMissionHost.active && "+
                      f"BlueGalarKabuMissionHost.active.encounter!(:{name},self)")
                desc="GALAR_KABU_MISSION_"
            events[data["id"]]=pages.action(data["id"],*data["action"],desc+name.upper(),
                                    [pages.cmd(355,0,call.encode()),pages.cmd(0,0)],data["sprite_role"])
        if key=="kabu_mission":
            for name,(id_,cap,stand,face) in EDGES.items():
                ck(p.seat(stand,cap) and cap in [tuple(t[0]) for t in caps],"wrong approved transfer threshold")
                # No transfer command. Wires only a native proof request in a
                # later host; no unconditional exit or access to Kabu.
                cmd={"entry":"enter!","finish":"finish!"}[name]
                call=("defined?(BlueGalarKabuMissionHost) && BlueGalarKabuMissionHost.active && "+
                      f"BlueGalarKabuMissionHost.active.{cmd}(self)").encode()
                events[id_]=pages.action(id_,*cap,"GALAR_KABU_MISSION_"+name.upper(),
                    [pages.cmd(355,0,call),pages.cmd(0,0)])
        product=pages.mount_only_pages(body,events)
        m=dry.GO.loads(product).attrs
        ck(m["@events"]==events and not m["@encounter_list"] and
           all([k.attrs["@code"] for k in e.attrs["@pages"][0].attrs["@list"]]==[355,0] for e in events.values()),
           "ordinary encounters, portal or invalid native page added")
        (out/(key+".candidate.rxdata")).write_bytes(product)
        batch[key]={"id":row["reserved_map_id"],"before":sha(body),"after":sha(product),"role":sha(rs),
                    "contacts":contacts,"dry_steps_with_actors":through,"added":sorted(events),
                    "sprite_assets_final":False,"normal_encounter_table":False}
    (out/"receipt.json").write_text(json.dumps(dict(board_proof=sha(prior),roles=batch,missions_mounted=False,
      activated_battles=False,installer=False,native=False),sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G03_MINE2_KABU_ROLE_ACTIONS_OK mine_contacts=6 mission_targets=3 no_normal_grass=true native=false")
if __name__=="__main__":build(*map(Path,sys.argv[1:]))
