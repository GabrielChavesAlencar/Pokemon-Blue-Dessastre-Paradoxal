"""Find two dry Hulbury threshold contacts without changing an approved tile."""
from hashlib import sha256
import json,os,sys
from pathlib import Path
import galar_postwick_pilot as native
from galar_g03_first_mine_materialize import flags,dry_visual_actor
from galar_g02_south_delta import load_checked

ROLE_KEYS={"stadium":"lobby","restaurant":"captains_table"}
DIRS=((1,0,4,2,4),(-1,0,2,4,6),(0,1,1,8,8),(0,-1,8,1,2))
def sha(x):return sha256(x).hexdigest()
def enc(x):return(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(world,approved_city,rooms,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==tmp and not p.is_symlink()
        for p in (world,approved_city,rooms,out)) and not out.exists(),"new hosted scratch required")
    wb=(world/"receipt.json").read_bytes();w=json.loads(wb)
    city_raw=(approved_city/"receipt.json").read_bytes();c=json.loads(city_raw)
    ir=(rooms/"receipt.json").read_bytes();i=json.loads(ir)
    ck(w["candidate_maps"]==24 and w["typed_route5_installed_in_candidate"] and w["rekeyed_hulbury"] and
       not (w["native"] or w["installer"] or c["native"] or c["town_events"] or i["native"] or i["active_warps"]),
       "changed sealed cohort")
    bad=c["restaurant_front_door_unusable"]
    ck(bad["water_pixels"]>=512,"restaurant obstruction should be declared exactly")
    rd="Data/Map7004.rxdata";tl="Data/Tilesets.rxdata"
    body=load_checked(world,rd,w["files"][rd])
    m=native.loads(body).attrs
    role=native.loads(load_checked(world,tl,w["files"][tl]))[m["@tileset_id"]]
    approved_body=load_checked(approved_city,"Map7004.rxdata",c["map_sha256"])
    am=native.loads(approved_body).attrs
    original=native.loads(load_checked(approved_city,"HulburyRole.rxdata",c["role_sha256"]))[1]
    proof=flags(body,role)
    ck(proof==flags(approved_body,original) and m["@data"]==am["@data"] and
       not m["@encounter_list"] and set(m["@events"])=={7520,7521,7522},"actual signed city collision or cast changed")
    protected={(0,31),(1,31),(55,45),(54,45),tuple(bad["graphic"]),tuple(bad["would_stand"])}
    for info in c["story_contact_candidates"].values():
        protected.update([tuple(info["actor"]),tuple(info["stand"])])
    occupied={(a.attrs["@x"],a.attrs["@y"]) for a in m["@events"].values()}
    def walk(source,blocked):
        reach={source:0};pool=[source]
        for x,y in pool:
            for dx,dy,b,back,_ in DIRS:
                p=(x+dx,y+dy)
                if p in blocked or p in reach or not proof.get(p) or not proof[(x,y)]:
                    continue
                if any(f&b or t==10 for f,t in proof[(x,y)]) or any(f&back or t==10 for f,t in proof[p]):
                    continue
                reach[p]=reach[(x,y)]+1;pool.append(p)
        return reach
    start=(1,31);exit=(54,45)
    ck(walk(start,set()).get(exit)==67,"wrong approved dry city")
    selected={}
    used=set(occupied)
    for key,inside in ROLE_KEYS.items():
        # These are dry Action contact proposals beside official frontage,
        # not a claim that the original image door can be walked through.
        mid=tuple(c["road_frontage_candidates"][key]["on_road"])
        opts=[]
        for (x,y),v in proof.items():
            at=(x,y)
            dist=abs(x-mid[0])+abs(y-mid[1])
            if dist>4 or at in protected|used or not v or any(f==15 or t==10 for f,t in v):continue
            rush=walk(start,used|{at})
            if rush.get(exit)!=67 or any(tuple(f["stand"]) not in rush for f in c["story_contact_candidates"].values()):continue
            for dx,dy,_b,_back,face in DIRS:
                stand=(x+dx,y+dy)
                if stand not in protected|used and stand in rush and dry_visual_actor(body,role,at,stand,face):
                    opts.append((dist,rush[stand],stand,at,face))
        ck(bool(opts),"no dry legal approach for "+key)
        dist,_,stand,at,face=min(opts)
        is_role=i["rooms"][inside]
        cap_in,step_in,face_in=is_role["doors"][0]
        needed="nessa_lighthouse" if key=="stadium" else "water_badge_and_true_oleana_invitation"
        selected[key]={"city_actor":at,"city_stand":stand,"facing":face,"main_road":mid,"distance_from_frontage":dist,
           "interior_role":inside,"ent_cap":cap_in,"ent_stand":step_in,"ent_face":face_in,"requires":needed}
        used.add(at);protected.add(stand)
    final=walk(start,used)
    ck(final.get(exit)==67 and all(tuple(v["city_stand"]) in final for v in selected.values()),"candidate contact blocks the road")
    out.mkdir()
    (out/"receipt.json").write_bytes(enc({"world":sha(wb),"exact_city":sha(body),"city_receipt":sha(city_raw),
       "interior_receipt":sha(ir),"dry_steps":67,"contacts":selected,"wet_original_opened":False,
       "warp_commands":0,"native":False,"installer":False}))
    print("MAPID_GALAR_G03_HULBURY_DRY_FRONTAGE_CANDIDATES_OK thresholds=2 steps=67 wet_original_open=false native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
