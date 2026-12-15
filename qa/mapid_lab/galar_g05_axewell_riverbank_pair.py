"""Compose the held pedestrian pair without dropping original South Land Actions."""
import json,os,sys
from hashlib import sha256
from pathlib import Path
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
import galar_g02_south_land_seam_audit as audit
import galar_g02_south_land_actions as actions
import galar_g05_axewell_pedestrian_source as lake
import galar_g05_north_spine_split_pair as split
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell

ROWS={
 "axewell_to_riverbank":{"map":7042,"id":7576,"cap":[47,0],"stand":[47,1],"face":8,"target":[7048,17,25,8]},
 "riverbank_to_axewell":{"map":7048,"id":7577,"cap":[17,26],"stand":[17,25],"face":2,"target":[7042,47,1,2]},
}
def sha(b):return sha256(b).hexdigest()
def enc(v):return (json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def plane(raw,role,point):
    x,y=point
    m=native.loads(raw).attrs
    w,h=m["@width"],m["@height"]
    _,cells=native.table_values(m["@data"])
    _,flags=native.table_values(role.attrs["@passages"])
    _,priorities=native.table_values(role.attrs["@priorities"])
    _,tags=native.table_values(role.attrs["@terrain_tags"])
    ck(0<=x<w and 0<=y<h,"arrival escaped approved map bounds")
    return [(flags[t],priorities[t],tags[t]) for z in range(3) if (t:=cells[z*w*h+y*w+x])]
def stage(art,seed,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==tmp and seed.resolve().parent==tmp and
       not out.is_symlink() and not out.exists(),"isolated source candidate")
    lake_out=tmp/"g05-east-riverbank-east"
    rive_out=tmp/"g05-east-riverbank-river"
    dry_out=tmp/"g05-east-riverbank-original-dry"
    signed_out=tmp/"g05-east-riverbank-original-pages"
    lake.stage(art,seed,lake_out);split.stage(art,seed,rive_out)
    audit.build(art,seed,dry_out);actions.build(dry_out,signed_out)
    lr,rr,sr=[json.loads((p/"receipt.json").read_bytes()) for p in (lake_out,rive_out,signed_out)]
    ck(lr["map"]==7042 and lr["visual_peer"]==7048 and lr["authored_north"]==[[47,0],[47,1],8] and
       not lr["gates_armed"] and not rr["gates_armed"] and not lr["native"] and not rr["native"] and
       rr["maps"]["7048"]["south"]==[[17,26],[17,25],2] and rr["maps"]["7048"]["blocked_bands"]==[6,18] and
       sr["prepared"]==6 and not sr["armed"] and sr["maps"]["east"]["events"]==[7334,7335],
       "wrong or unsealed source receipt")
    old_base=load_checked(dry_out/"wild","east.rxdata",lr["old_native_body"])
    ck(sha(old_base)==sr["maps"]["east"]["base"],"original East lake receipts disagree")
    original_pages=load_checked(signed_out,"Map7042.candidate.rxdata",sr["maps"]["east"]["candidate"])
    old_map=native.loads(original_pages).attrs
    eold=old_map["@events"]
    ck(set(eold)=={7334,7335},"lost pre-existing land events")
    rows7042=[x for x in sr["actions"].values() if x["map"]==7042]
    ck({x["id"] for x in rows7042}=={7334,7335},"unverified existing action rows")
    extension=load_checked(lake_out,"Map7042.north-draft.rxdata",lr["files"]["Map7042.north-draft.rxdata"])
    river=load_checked(rive_out/"7048","Map7048.candidate.rxdata",rr["maps"]["7048"]["files"]["Map7048.candidate.rxdata"])
    roles={
        7042:native.loads(load_checked(lake_out,"role.rxdata",lr["files"]["role.rxdata"]))[1],
        7048:native.loads(load_checked(rive_out/"7048","role.rxdata",rr["maps"]["7048"]["files"]["role.rxdata"]))[1]
    }
    old_role=native.loads((dry_out/"wild/east-role.rxdata").read_bytes())[1]
    for row in rows7042:
        for coord in (row["stand"],row["action"]):
            ck(plane(old_base,old_role,coord)==plane(extension,roles[7042],coord),
               "pedestrian extension changed earlier southern action stance")
    east=pages.mount_only_pages(extension,eold)
    ck(native.loads(east).attrs["@events"]==eold,"old East actions were not preserved exactly")
    sources={7042:east,7048:river}
    ck(set(native.loads(river).attrs["@events"])=={7574},"old Riverbank north transfer page missing")
    out.mkdir();hashes={}
    for key,row in ROWS.items():
        id,eid=row["map"],row["id"]
        cap,stand,face=(tuple(row["cap"]),tuple(row["stand"]),row["face"])
        check_cell(sources[id],roles[id],cap,stand,face)
        before=native.loads(sources[id]).attrs
        ck(not any((e.attrs["@x"],e.attrs["@y"]) in (cap,stand) for e in before["@events"].values()),
           "contact would overlap an existing event")
        peer=next(r for r in ROWS.values() if r["map"]!=id)
        ck(row["target"]==[peer["map"],*peer["stand"],10-peer["face"]],"bad reciprocal authored position")
        dy=1 if face==8 else -1
        local=plane(sources[id],roles[id],stand)
        inside=plane(sources[id],roles[id],(stand[0],stand[1]+dy))
        out_bit,back_bit=((1,8) if dy==1 else (8,1))
        ck(local and inside and all(not (p[0]&out_bit) and p[2]!=10 for p in local) and
           all(not (q[0]&back_bit) and q[2]!=10 for q in inside),"no dry tile one step inland")
        guard=f"defined?(BlueGalarAxewellRiverbankGate) && BlueGalarAxewellRiverbankGate.authorize!(:{key},self)".encode("ascii")
        evt=pages.action(eid,*cap,"GALAR_EAST_RIVERBANK_"+key.upper(),[
            pages.cmd(111,0,12,guard),pages.cmd(201,1,0,*row["target"],0),
            pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
        raw=pages.mount_only_pages(sources[id],{eid:evt})
        after=native.loads(raw).attrs
        ck(after["@events"]=={**before["@events"],eid:evt} and
           all(v==after[k] for k,v in before.items() if k!="@events"),
           "source compose changed other event or terrain")
        (out/f"Map{id}.candidate.rxdata").write_bytes(raw)
        hashes[str(id)]=sha(raw)
    receipt={"maps":hashes,"rows":ROWS,"prepared":2,"gates_armed":False,"native":False,"installer":False,
        "old_pages_pinned":{"7042":[7334,7335],"7048":[7574]},"requires_final_rekeys":True,
        "upstream_digests":[sha(enc(d)) for d in (lr,rr,sr)]}
    (out/"receipt.json").write_bytes(enc(receipt))
    print("MAPID_GALAR_G05_AXEWELL_RIVERBANK_PAIR_SOURCE_OK paired=2 prior_pages_preserved=true gates_armed=false native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
