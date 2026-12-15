"""Compose two source-only Wild Area portals using the verified painted approach."""
from hashlib import sha256
from pathlib import Path
import json,os,sys
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import DIR_MASK,check_cell

def enc(o):
    return (json.dumps(o,sort_keys=True,separators=(",",":"))+"\n").encode()
def sha(b):
    return sha256(b).hexdigest()
def ck(v,msg):
    if not v:
        raise ValueError(msg)

def require_inward(raw,role,point,direction):
    m=native.loads(raw).attrs
    w,h=m["@width"],m["@height"]
    _,vals=native.table_values(m["@data"])
    _,flags=native.table_values(role.attrs["@passages"])
    x,y=point
    dx,dy={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}[direction]
    def bits(a,b):
        ck(0<=a<w and 0<=b<h,"escape outside approved map")
        return [flags[t]&15 for z in range(3) if (t:=vals[z*w*h+b*w+a])]
    here,there=bits(x,y),bits(x+dx,y+dy)
    ck(here and there and all(not v&DIR_MASK[direction] for v in here) and
       all(not v&DIR_MASK[10-direction] for v in there),"arrival must have a reciprocal inland step")
    ck(not any((e.attrs["@x"],e.attrs["@y"]) in ((x,y),(x+dx,y+dy))
               for e in m["@events"].values()),"inland path occupied")

def stage(hills,mirror,north,stony,survey,out):
    rt=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and
       all(p.resolve().parent==rt and not p.is_symlink()
           for p in (hills,mirror,north,stony,survey,out)),"fresh runner scratch only")
    receipts=[(d/"receipt.json").read_bytes() for d in (hills,mirror,north,stony,survey)]
    hd,md,np,sp,sv=map(json.loads,receipts)
    ck(not any(r["native"] for r in (hd,md,np,sp,sv)) and hd["map"]==7055 and
       md["map"]==7052 and md["north"]==[[16,0],[16,1],8] and
       hd["southwest_sealed"] and not np["armed"] and not sp["guard_mounted"] and
       not sv["gates_armed"] and sv["new_transfers"]==0,"wrong sealed source cohort")
    paint={tuple(r["xy"]):(r["paved_pixels"],r["flags"]) for r in sv["hills_southeast_cells"]}
    ck(len(paint)==49 and paint[(52,21)]==(448,[12]) and paint[(52,22)]==(608,[7]) and
       paint[(53,22)]==(296,[15,15]) and paint[(53,21)]==(88,[15,15]) and
       paint[(52,23)]==(0,[15,15]),"verified east painted threshold changed")
    bodies={
        7055:load_checked(north,"Map7055.candidate.rxdata",np["maps"]["7055"]),
        7052:load_checked(stony,"Map7052.candidate.rxdata",sp["maps"]["7052"])
    }
    roles={
        7055:native.loads(load_checked(hills,"role.rxdata",hd["role_sha256"]))[1],
        7052:native.loads(load_checked(mirror,"role.rxdata",md["role_sha256"]))[1]
    }
    ck(sv["source_maps"]=={str(k):sha(v) for k,v in bodies.items()},"survey provenance changed")
    rows={
        "hills_to_mirror":{"map":7055,"event":7572,"cap":[53,22],"stand":[52,22],"face":6,"arrival":[7052,16,1,2]},
        "mirror_to_hills":{"map":7052,"event":7573,"cap":[16,0],"stand":[16,1],"face":8,"arrival":[7055,52,22,8]}
    }
    expected={7055:{7557},7052:{7571}}
    holds={7055:((28,2),(28,3),8),7052:((13,45),(13,44),2)}
    out.mkdir()
    hashes={}
    for key,row in rows.items():
        mid,eid=row["map"],row["event"]
        cap,stand=tuple(row["cap"]),tuple(row["stand"])
        peer,x,y,d=row["arrival"]
        other=next(r for r in rows.values() if r["map"]==peer)
        ck([x,y]==other["stand"],"not a reciprocal landing")
        require_inward(bodies[peer],roles[peer],(x,y),d)
        before=native.loads(bodies[mid]).attrs
        ck(set(before["@events"])==expected[mid] and not before["@encounter_list"],
           "source story or habitats changed")
        check_cell(bodies[mid],roles[mid],cap,stand,row["face"])
        check_cell(bodies[mid],roles[mid],*holds[mid])
        ck(not any((e.attrs["@x"],e.attrs["@y"]) in (cap,stand) for e in before["@events"].values()),
           "door stance occupied")
        guard=f"defined?(BlueGalarWildHillsGate) && BlueGalarWildHillsGate.authorize!(:{key},self)".encode("ascii")
        event=pages.action(eid,*cap,"GALAR_WILD_HILLS_"+key.upper(),[
            pages.cmd(111,0,12,guard),pages.cmd(201,1,0,*row["arrival"],0),
            pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
        raw=pages.mount_only_pages(bodies[mid],{eid:event})
        after=native.loads(raw).attrs
        ck(after["@events"]=={**before["@events"],eid:event} and
           all(after[k]==v for k,v in before.items() if k!="@events"),
           "prior pages or collision altered")
        hashes[str(mid)]=sha(raw)
        (out/f"Map{mid}.candidate.rxdata").write_bytes(raw)
    seal=sha(b"".join(receipts)+enc(rows)+enc(hashes))
    (out/"receipt.json").write_bytes(enc({
        "seal":seal,"maps":hashes,"rows":rows,"guard_mounted":False,"native":False,
        "installer":False,"old_page_receipts_need_final_rekey":True,
        "old_pages_preserved":{"7055":[7557],"7052":[7571]}}))
    print("MAPID_GALAR_G05_MIRROR_HILLS_PAIR_SOURCE_OK paired=2 prior_pages_preserved=true gates_armed=false native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
