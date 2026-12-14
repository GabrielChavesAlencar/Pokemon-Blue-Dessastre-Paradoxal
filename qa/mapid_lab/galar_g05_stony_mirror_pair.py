"""Compose the two separately verified Wild Area shoulders; no gate is armed."""
from hashlib import sha256
from pathlib import Path
import json,os,sys
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell

def enc(o):return (json.dumps(o,sort_keys=True,separators=(",",":"))+"\n").encode()
def sha(b):return sha256(b).hexdigest()
def ck(value,error):
    if not value:raise ValueError(error)
def stage(stony,mirror,out):
    rt=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
        p.resolve().parent==rt and not p.is_symlink() for p in (stony,mirror,out)),"isolated receipt scope only")
    st=(stony/"receipt.json").read_bytes()
    mi=(mirror/"receipt.json").read_bytes()
    a,b=map(json.loads,(st,mi))
    ck(a["map"]==7050 and a["east"]==[[57,9],[56,9],6] and a["connects_to_visual_peer"]==7052 and
       not a["bridge_walkable"] and a["new_transfers"]==0 and not a["native"],"Stony east receipt differs")
    ck(b["map"]==7052 and b["south"]==[[13,45],[13,44],2] and
       b["active_transfers"]==0 and not b["native"] and not b["encounters"],"Mirror south receipt differs")
    descriptors={
        "stony_to_mirror":{"map":7050,"event":7570,"cap":[57,9],"stand":[56,9],"face":6,"landing":[7052,13,44,8]},
        "mirror_to_stony":{"map":7052,"event":7571,"cap":[13,45],"stand":[13,44],"face":2,"landing":[7050,56,9,4]}
    }
    sources={7050:(stony,a),7052:(mirror,b)}
    out.mkdir()
    hashes={}
    for key,row in descriptors.items():
        mid,eid=row["map"],row["event"]
        folder,receipt=sources[mid]
        body=load_checked(folder,f"Map{mid}.rxdata",receipt["map_sha256"])
        role=native.loads(load_checked(folder,"role.rxdata",receipt["role_sha256"]))[1]
        cap,stand=tuple(row["cap"]),tuple(row["stand"])
        check_cell(body,role,cap,stand,row["face"])
        old=native.loads(body).attrs
        ck(not old["@events"] and not old["@encounter_list"],"unexpected story or encounters in sealed dry source")
        peer,px,py,face=row["landing"]
        other=next(d for d in descriptors.values() if d["map"]==peer)
        ck([px,py]==other["stand"] and (face+other["face"])==10,"non-reciprocal contact landing")
        # Payload only. No runtime module or allowlist for this pair is bundled
        # here; installing these candidate pages alone must not open a door.
        branch=f"defined?(BlueGalarWildEastGate) && BlueGalarWildEastGate.authorize!(:{key},self)".encode("ascii")
        event=pages.action(eid,*cap,"GALAR_WILD_EAST_"+key.upper(),[
            pages.cmd(111,0,12,branch),pages.cmd(201,1,0,*row["landing"],0),
            pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
        raw=pages.mount_only_pages(body,{eid:event})
        final=native.loads(raw).attrs
        ck(final["@events"]=={eid:event} and all(final[k]==v for k,v in old.items() if k!="@events"),
           "candidate changes existing physics or other events")
        hashes[str(mid)]=sha(raw)
        (out/f"Map{mid}.candidate.rxdata").write_bytes(raw)
    seal=sha(st+mi+enc(descriptors)+enc(hashes))
    (out/"receipt.json").write_bytes(enc({"seal":seal,"maps":hashes,"rows":descriptors,
        "stony_high_bridge_kept_closed":True,"guard_mounted":False,"native":False,"installer":False}))
    print("MAPID_GALAR_G05_STONY_MIRROR_PAIR_SOURCE_OK paired=2 gates_armed=false native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
