"""Prepare eight signed held Wyndon contacts without assigning new MapIDs."""
from hashlib import sha256
from pathlib import Path
import json,os,sys
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
import galar_g06_wyndon_station_stage as station
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell
from galar_g05_axewell_riverbank_pair import plane

ROWS={
 "lower_to_upper_hotel":("wyndon_lower",7660,(17,0),(17,1),8,"upper_to_lower_hotel",2),
 "upper_to_lower_hotel":("wyndon_upper",7661,(17,29),(17,28),2,"lower_to_upper_hotel",8),
 "lower_to_upper_stadium":("wyndon_lower",7662,(51,0),(51,1),8,"upper_to_lower_stadium",2),
 "upper_to_lower_stadium":("wyndon_upper",7663,(51,29),(51,28),2,"lower_to_upper_stadium",8),
 "side_to_concourse":("wyndon_lower",7664,(26,27),(27,27),4,"concourse_to_side",2),
 "concourse_to_side":("concourse",7665,(14,18),(14,17),2,"side_to_concourse",2),
 "concourse_to_monorail":("concourse",7666,(14,4),(14,5),8,"monorail_to_concourse",2),
 "monorail_to_concourse":("monorail",7667,(10,13),(10,12),2,"concourse_to_monorail",8)
}
def sha(v):return sha256(v).hexdigest()
def enc(v):return (json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def inward(raw,role,stand,want):
    x,y=stand
    # Test the signed landing by walking one actual tile. Another verified
    # direction is acceptable when the facing-away from a door hits a wall.
    for d in dict.fromkeys([want,2,4,6,8]):
        dx,dy,o,b={2:(0,1,1,8),4:(-1,0,2,4),6:(1,0,4,2),8:(0,-1,8,1)}[d]
        here=plane(raw,role,stand)
        there=plane(raw,role,(x+dx,y+dy))
        if here and there and all(not p[0]&o and p[2]!=10 for p in here) and all(not t[0]&b and t[2]!=10 for t in there):
            return d,(x+dx,y+dy)
    raise ValueError("no exact reciprocal inland step")
def stage(faces,inside,seed,pin,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==tmp and not p.is_symlink()
       for p in (seed,out)) and not out.exists() and pin.resolve().parent.parent==tmp,
       "only authenticated hosted scratch")
    old=tmp/"wyndon-held-portal-preimage"
    station.stage(faces,inside,seed,pin,old)
    sr=json.loads((old/"receipt.json").read_bytes())
    cr=json.loads((old/"street/receipt.json").read_bytes())
    ck(not sr["drawn_front_door_open"] and not sr["r10_cap_moved"] and sr["ordinary_train_untouched"] and
       not sr["rose_line_open"] and not sr["native"] and not cr["native"] and cr["reserved_main_id"]==7010 and
       not any(r["live_map_id"] is not None for r in sr["station_roles"].values()) and
       sr["entry_side_cap_global"]==[26,57] and sr["entry_side_stand_global"]==[27,57],
       "can't stage the archived station's disabled routes")
    roles={};bodies={}
    for k in ("wyndon_lower","wyndon_upper","concourse","monorail"):
        is_city=k.startswith("wyndon_")
        path=old/"street" if is_city else old
        sig=cr["roles"][k]["candidate"] if is_city else sr["station_roles"][k]["map_sha256"]
        bodies[k]=load_checked(path,k+".rxdata",sig)
        if k=="wyndon_lower":
            ck(sig==sr["street_lower_body_sha256"],"city station preimage mismatch")
        roles[k]=native.loads((path/(k+"-role.rxdata")).read_bytes())[1]
    out.mkdir()
    coords={}
    for name,(role,eid,cap,stand,face,reverse,desired) in ROWS.items():
        other=ROWS[reverse]
        ck(other[5]==name and other[0]!=role and role in bodies and other[0] in bodies,
           "misoriented local role pair")
        check_cell(bodies[role],roles[role],cap,stand,face)
        start=bodies[other[0]];pair_role=roles[other[0]]
        direction,step=inward(start,pair_role,other[3],desired)
        coords[name]={"source_role":role,"event":eid,"cap":cap,"stand":stand,"face":face,"reverse":reverse,
          "target_role":other[0],"target_stand":other[3],"land_facing":direction,"inland_step":step}
    results={}
    for role,base in bodies.items():
        before=native.loads(base).attrs
        ik=next((v for v in coords.values() if v["source_role"]==role),None)
        ck(ik and not before["@events"] and not before["@encounter_list"],"unexpected existing room content")
        reserved={c["cap"] for c in coords.values() if c["source_role"]==role}
        stances={c["stand"] for c in coords.values() if c["source_role"]==role}
        ck(not reserved&stances and all(c["inland_step"] not in reserved for c in coords.values() if c["target_role"]==role),
           "clipped arrival or bundled portal cap")
        events={}
        for key,c in coords.items():
            if c["source_role"]!=role:continue
            id=c["event"]
            # Build only local event source. No command 201 or numeric map IDs
            # enter the product before reserved runtime ownership is verified.
            cmd=f"BlueGalarWyndonHeldTransit.offer(:{key},self) if defined?(BlueGalarWyndonHeldTransit)".encode("ascii")
            events[id]=pages.action(id,*c["cap"],"GALAR_WYNDON_HELD_"+key.upper(),[pages.cmd(355,0,cmd),pages.cmd(0,0)])
        raw=pages.mount_only_pages(base,events)
        aft=native.loads(raw).attrs
        ck(aft["@events"]==events and all(v==aft[f] for f,v in before.items() if f!="@events"),
           "local action source changed visual or physical planes")
        (out/(role+".candidate.rxdata")).write_bytes(raw)
        results[role]={"before":sha(base),"after":sha(raw),"candidate_events":sorted(events),"live_map_id":None}
    unarmed={"maps":results,"contacts":coords,"paired_objects":4,"portal_candidates":8,
      "actual_transfers":0,"r10_cap_moved":False,"ordinary_train_changed":False,
      "rose_line_open":False,"station_front_open":False,"native":False,"installer":False}
    unarmed["cohort"]=sha(enc(unarmed))
    (out/"receipt.json").write_bytes(enc(unarmed))
    print("MAPID_GALAR_G06_WYNDON_HELD_PORTALS_SOURCE_OK role_maps=4 pairs=4 candidate_actions=8 active_transfers=0 native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
