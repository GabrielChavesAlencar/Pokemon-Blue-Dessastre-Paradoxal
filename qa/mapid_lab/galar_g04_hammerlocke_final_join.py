"""Compose the exact sealed north, Road 6/7, and Vault map bodies without mounting them."""
import json, os, sys
from hashlib import sha256
from pathlib import Path
from galar_postwick_pilot import loads
ROOT=Path(__file__).resolve().parents[2]
def sha(raw): return sha256(raw).hexdigest()
def enc(obj): return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(value,msg):
    if not value: raise ValueError(msg)
def read(root,name,pin=None):
    p=root/name
    ck(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<5000000,f"bad {name}")
    raw=p.read_bytes()
    ck(pin is None or sha(raw)==pin,f"wrong {name} digest")
    return raw
def stage(north,road,vault,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
         p.resolve().parent==tmp and not p.is_symlink() for p in (north,road,vault,out)),"isolated stage required")
    nr,rr,vr=[read(p,"receipt.json") for p in (north,road,vault)]
    n,r,v=map(json.loads,(nr,rr,vr))
    ck(not any(x["native"] for x in (n,r,v)) and not n["armed"] and not r["armed"] and not v["mounted"]
       and n["prior_vault_and_roads_retained"] and n["city_receipt_rekey_required"] and r["guarded_doors"]==4,
       "wrong stage status")
    ck(set(n["maps"])=={"7005","7055"} and set(r["map_hashes"])=={"7005","7016","7017"} and
       v["stable_exterior_id_required"]==7005 and v["reserve_vault_id"]==7034,"unexpected map ownership")
    old=read(road,"Map7005.candidate.rxdata",r["map_hashes"]["7005"]["after"])
    new=read(north,"Map7005.candidate.rxdata",n["maps"]["7005"])
    previous=loads(old).attrs; live=loads(new).attrs; a=previous["@events"]; b=live["@events"]
    ck(set(b)==set(a)|{7558} and 7558 not in a and all(b[k]==val for k,val in a.items()) and
       {7540,7541,7550,7552}<=set(a) and all(live[k]==val for k,val in previous.items() if k!="@events"),
       "north portal would alter an existing city event, tile, or property")
    lands=read(road,"land-receipt.json")
    land=json.loads(lands)["bands"]["1"]
    bodies={7005:new,7055:read(north,"Map7055.candidate.rxdata",n["maps"]["7055"]),
      7016:read(road,"Map7016.candidate.rxdata",r["map_hashes"]["7016"]["after"]),
      7017:read(road,"Map7017.candidate.rxdata",r["map_hashes"]["7017"]["after"]),
      7034:read(vault,"Vault.candidate.rxdata",v["vault_after"])}
    ck(sha(bodies[7016])==land["candidate_sha256"] and {7542,7543}<=set(loads(bodies[7034]).attrs["@events"]),
       "lost signed Route 6 terrain or Vault events")
    pins={str(mid):sha(raw) for mid,raw in bodies.items()}
    def road_signature(q):
        lines=[",".join(map(str,[k,p["map"],p["id"],*p["cap"],*p["stand"],p["face"],*p["target"],q[str(p["map"])]]))
               for k,p in sorted(r["positions"].items())]
        return sha(("galar:g04:hammerlocke-roads:v1\n"+"\n".join(lines)).encode())
    old_rb=read(road,"GalarHammerlockeRoadGate.rb",r["source_sha256"])
    old_pin=road_signature({k:p["after"] for k,p in r["map_hashes"].items()})
    ck(old_rb.count(f'  PINS={{"{r["cohort"]}"=>"{old_pin}"}}.freeze'.encode())==1,"invalid original road script")
    cohort=sha(nr+rr+vr+enc(pins))
    def seal(name,digest):
        code=(ROOT/"scripts/regions"/name).read_bytes()
        mark=b"  PINS={}.freeze"
        ck(code.count(mark)==1,f"source gained premature authority: {name}")
        return code.replace(mark,f'  PINS={{"{cohort}"=>"{digest}"}}.freeze'.encode(),1)
    road_rb=seal("GalarHammerlockeRoadGate.rb",road_signature(pins))
    vault_lines=[]
    for k in ("enter","leave","raihan"):
        p=v[k]
        vault_lines.append(",".join(map(str,[k,7034 if k=="leave" else 7005,p["id"],*p["xy"],*p["stand"],p["face"],*p.get("destination",[])])))
    vault_rb=seal("GalarVaultEntrance.rb",sha("\n".join(["galar:hammerlocke:vault:v1",pins["7005"],pins["7034"],*vault_lines]).encode()))
    north_rb=read(north,"GalarNorthCityGate.rb",n["script"])
    role=read(road,"Route6-combined-1-role.rxdata",land["role_sha256"])
    atlas=read(road,"Route6-combined-1-atlas.png",land["atlas_sha256"])
    out.mkdir()
    for mid,raw in bodies.items(): (out/f"Map{mid}.candidate.rxdata").write_bytes(raw)
    for name,raw in {"GalarHammerlockeRoadGate.rb":road_rb,"GalarVaultEntrance.rb":vault_rb,
       "GalarNorthCityGate.rb":north_rb,"land-receipt.json":lands,"Route6-combined-1-role.rxdata":role,
       "Route6-combined-1-atlas.png":atlas,"vault-receipt.json":enc({**v,"city_after":pins["7005"]})}.items():
        (out/name).write_bytes(raw)
    proofs={k:{**p,"after":pins[k]} for k,p in r["map_hashes"].items()}
    (out/"receipt.json").write_bytes(enc({**r,"cohort":cohort,"map_hashes":proofs,"source_sha256":sha(road_rb),
        "vault_source_sha256":sha(vault_rb),"north_source_sha256":sha(north_rb),"final_maps":pins,
        "final_cross_receipts":{"vault":sha(vr),"roads":sha(rr),"north":sha(nr),"land_unchanged":sha(lands)},
        "both_authority_pins_rebuilt":True,"native":False,"armed":False,"installer":False}))
    print("MAPID_GALAR_G04_HAMMERLOCKE_FIVE_MAP_JOIN_OK maps=5 road_vault_rekeyed=true habitat_preserved=true native=false")
if __name__=="__main__": stage(*map(Path,sys.argv[1:]))
