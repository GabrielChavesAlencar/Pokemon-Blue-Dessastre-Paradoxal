"""Compile only exact paired dry Actions from the approved southern land report."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import galar_g02_south_land_seam_audit as south
import galar_g02_sonia_native_pages as stock

FILES={
 "meetup":("meetup","meetup-candidate.rxdata","meetup-role.rxdata"),
 "rolling":("wild","rolling.rxdata","rolling-role.rxdata"),
 "east":("wild","east.rxdata","east-role.rxdata"),
 "city":("city","city-candidate.rxdata","city-role.rxdata"),
}
IDS={"meetup":7038,"rolling":7039,"east":7042,"city":7002}
# Local event IDs, not MapIDs. Abort on any existing event or common-event use.
ACTIONS=(
 ("meetup_to_rolling","meetup","out","rolling","start",7331,"rolling_to_meetup"),
 ("rolling_to_meetup","rolling","start","meetup","out",7332,"meetup_to_rolling"),
 ("rolling_to_east","rolling","end","east","start",7333,"east_to_rolling"),
 ("east_to_rolling","east","start","rolling","end",7334,"rolling_to_east"),
 ("east_to_motostoke","east","end","city","in",7335,"motostoke_to_east"),
 ("motostoke_to_east","city","in","east","end",7336,"east_to_motostoke"))
OPP={2:8,4:6,6:4,8:2}

def digest(b):return sha256(b).hexdigest()
def ck(b,msg):
    if not b:raise ValueError(msg)
def build(src,out):
    t=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.environ.get("GITHUB_ACTIONS")=="true" and src.resolve().parent==out.parent.resolve()==t and
      not out.exists() and not out.is_symlink(),"only hosted scratch outputs")
    report=(src/"receipt.json").read_bytes()
    r=json.loads(report)
    ck(not any(r[n] for n in ("mounted","installer","native","lift_bypass","active_warps")) and
       set(r["maps"])==set(IDS) and
       all(r["maps"][k]["id"]==v for k,v in IDS.items()),"wrong staged land proof")
    out.mkdir()
    if r["entire_land_corridor_reviewed"] is not True:
        (out/"receipt.json").write_text(json.dumps({"armed":False,"prepared":0,"reason":"unresolved_dry_land",
          "geometry":digest(report)},sort_keys=True)+"\n",encoding="utf-8")
        print("MAPID_GALAR_G02_SOUTH_LAND_ACTIONS_HELD prepared=0 unverified_leg=true")
        return
    raw={}; new={k:{} for k in FILES}; seats={}
    for k,(d,path,role) in FILES.items():
        folder=src/d
        raw[k]=(folder/path).read_bytes()
        mode=(folder/role).read_bytes()
        ck([digest(raw[k]),digest(mode)]==[r["maps"][k]["body"],r["maps"][k]["role"]],
           "map or passage role was replaced")
    for key,srcmap,srcseat,dstmap,dstseat,eid,reverse in ACTIONS:
        here=r["contacts"][srcmap][srcseat]; arrive=r["contacts"][dstmap][dstseat]
        ck(len(here["stand"])==len(here["action"])==len(arrive["stand"])==2 and
          here["stand"]!=here["action"] and arrive["stand"]!=arrive["action"],"transfer cannot land on any trigger")
        seq=[0,IDS[dstmap],*arrive["stand"],OPP[arrive["face"]],0]
        condition=("defined?(BlueGalarSouthTrail) && BlueGalarSouthTrail.active && "
                   f"BlueGalarSouthTrail.active.authorize!(:{key},self)").encode()
        name="GALAR_SOUTH_LAND_"+key.upper()
        event=stock.action(eid,*here["action"],name,[
          stock.cmd(111,0,12,condition),stock.cmd(201,1,*seq),
          stock.cmd(0,1),stock.cmd(412,0),stock.cmd(0,0)])
        ck(eid not in new[srcmap],"duplicate dry action")
        new[srcmap][eid]=event
        seats[key]=dict(map=IDS[srcmap],id=eid,reverse=reverse,
                        stand=here["stand"],action=here["action"],face=here["face"],destination=seq[1:5])
    product={}
    for source in raw:
        faces=sorted(seats[k]["action"] for k in seats if seats[k]["map"]==IDS[source])
        stops=sorted(seats[k]["stand"] for k in seats if seats[k]["map"]==IDS[source])
        ck(len(faces)==len(set(map(tuple,faces))) and not set(map(tuple,faces))&set(map(tuple,stops)),
          "reciprocal path positions intersect a trigger")
        # Re-audit preserved collision and preserve the canonical unmodified
        # upstream body as a preimage; the physical signed gate lives separately.
        compiled=stock.mount_only_pages(raw[source],new[source])
        (out/("Map%d.candidate.rxdata"%IDS[source])).write_bytes(compiled)
        product[source]={"id":IDS[source],"base":digest(raw[source]),"candidate":digest(compiled),
                         "events":sorted(new[source])}
    (out/"receipt.json").write_text(json.dumps(dict(armed=False,prepared=len(seats),geometry=digest(report),
      maps=product,actions=seats,requires_runtime_gate=True,shared_cohort_changed=False,installer=False,
      rail_7099_unchanged=True,save_writes=0),sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G02_SOUTH_LAND_ACTIONS_STAGED maps=4 reciprocal=6 armed=false native=false")

if __name__=="__main__":build(*map(Path,sys.argv[1:]))
