"""Bind southern source copies to their final map hashes. No executable runs."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from galar_g02_south_delta import load_checked

SOURCE=("GalarSouthTrail.rb","GalarMeetupGift.rb","GalarNativeActionTransit.rb")
EXPECTED={(7038,7331),(7039,7332),(7039,7333),(7042,7334),(7042,7335),(7002,7336)}
def sha(b):return sha256(b).hexdigest()
def enc(o):return (json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def init(world,acts,meetup,out):
    home=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.environ.get("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==home and not p.is_symlink()
       for p in (world,acts,meetup,out)) and not out.exists(),"fresh hosted scratch only")
    raw=(world/"receipt.json").read_bytes()
    w=json.loads(raw)
    a=json.loads((acts/"receipt.json").read_bytes())
    s=json.loads((meetup/"receipt.json").read_bytes())
    dk="Runtime/signed-south-delta.json"
    d=json.loads(load_checked(world,dk,w["files"][dk]))
    ck(d["source_proofs"]["actions"]==sha((acts/"receipt.json").read_bytes()) and
       d["source_proofs"]["meetup"]==sha((meetup/"receipt.json").read_bytes()),"wrong southern seat receipts")
    ck(w["rekeyed_south"] is True and w["candidate_maps"] in (15,18,22,24) and w["south_source_armed"] is False and
       not any(w[k] for k in ("native","installer","launcher_linked")) and not a["armed"] and
       a["prepared"]==6 and s["event"]==7330,"wrong phase input")
    # The authoritative overlay replaces mount hashes only. Keep every seat,
    # destination and actor identity from the exact approved dry source.
    m={role["id"]:role["map_sha256"] for role in d["roles"].values()}
    if w["candidate_maps"] in (18,22,24):
        rel="Runtime/motostoke-world-delta.json"
        proof=json.loads(load_checked(world,rel,w["files"][rel]))
        row=proof["changed"]["Data/Map7002.rxdata"]
        ck(w.get("rekeyed_motostoke") is True and row["before"]==m[7002],"wrong first city rekey")
        m[7002]=row["after"]
        if w["candidate_maps"] in (22,24):
            ck(w["candidate_maps"]==22 or w.get("rekeyed_hulbury") and w.get("typed_route5_installed_in_candidate")
               and not w.get("expanded_boot_permitted"),"24-map city lacks the scoped extension")
            rel="Runtime/mine-world-delta.json"
            mine=json.loads(load_checked(world,rel,w["mine_world_delta_sha256"]))
            post=mine["delta"]["Data/Map7002.rxdata"]
            ck(w.get("rekeyed_first_mine") is True and post["before"]==m[7002] and
                mine["candidate_maps"]==22 and mine["guarded_actions"]==8,"wrong Mine city rekey")
            m[7002]=post["after"]
        ck(m[7002]==w["files"]["Data/Map7002.rxdata"],"wrong final city binding")
    ck(m=={i:w["files"][f"Data/Map{i}.rxdata"] for i in (7002,7038,7039,7042)} and
       {(r["map"],r["id"]) for r in a["actions"].values()}==EXPECTED,"map/Action identity changed")
    actions={k:{**r,"sha256":m[r["map"]]} for k,r in a["actions"].items()}
    lines=[[k,r["map"],r["id"],r["reverse"],*r["stand"],*r["action"],r["face"],*r["destination"],r["sha256"]]
           for k,r in sorted(actions.items())]
    gv=[s["map"],s["event"],s["actor_name"],s["sprite"],*s["action"],*s["stand"],s["face"],m[7038]]
    ck(gv[:4]==[7038,7330,"GALAR_MEETUP_SONIA_BOX_LINK","trainer_BLUE_GALAR_SONIA_QA"],"different signed NPC")
    join=lambda xs:",".join(map(str,xs))
    t=sha(("galar:south-land:v1\n"+"\n".join(join(x) for x in lines)).encode())
    gift=sha(("galar:meetup-sonia:v1\n"+join(gv)).encode())
    revision=sha(raw)
    out.mkdir()
    pins={}
    for name in SOURCE:
        p="Runtime/"+name
        data=load_checked(world,p,w["files"][p])
        digest={SOURCE[0]:t,SOURCE[1]:gift}.get(name)
        if digest:
            before=b"  PINS={}.freeze"
            ck(data.count(before)==1,"unexpected active southern source")
            data=data.replace(before,f'  PINS={{"{revision}"=>"{digest}"}}.freeze'.encode(),1)
        ck(b'require "' not in data,"embedded runtime dependency leaked")
        (out/name).write_bytes(data)
        pins[name]=sha(data)
    (out/"receipt.json").write_bytes(enc(dict(world_sha256=revision,source_pins=pins,
      rail_seal=json.loads((world/"Runtime/rail-cohort-receipt.json").read_bytes())["journey_digest"],
      gate_seal=t,gift_seal=gift,seats=actions,gift_contact={k:s[k] for k in ("action","stand","face")}|{"sha256":m[7038]},
      armed=False,native=False,installer=False,requires_windows_host=True)))
    print("MAPID_GALAR_G02_SOUTH_ACTIVATION_SOURCES_OK authored_passages=6 owner_gift=1 native=false armed=false")

if __name__=="__main__":init(*map(Path,sys.argv[1:]))
