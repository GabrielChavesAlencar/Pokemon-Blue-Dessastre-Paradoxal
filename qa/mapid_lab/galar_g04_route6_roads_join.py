"""Join the Route 6 land/cast and the independently signed Hammerlocke door."""
from hashlib import sha256
import json,os,sys
from pathlib import Path
import galar_g02_sonia_native_pages as pages
import galar_postwick_pilot as native
from galar_g03_first_mine_materialize import flags
from galar_g02_six_map_bundle import check_cell

ROOT=Path(__file__).resolve().parents[2]
def sha(a):return sha256(a).hexdigest()
def enc(a):return(json.dumps(a,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def read(folder,name,pin):
    path=folder/name
    ck(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(folder.resolve()),"unexpected staged asset")
    raw=path.read_bytes()
    ck(sha(raw)==pin,"changed exact staged asset "+name)
    return raw
def stage(original,habitat,cast,gate,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(
       p.resolve().parent==root and not p.is_symlink() for p in (original,habitat,cast,gate,out)) and not out.exists(),
       "fresh hosted scratch only")
    cr=(cast/"receipt.json").read_bytes();c=json.loads(cr)
    hr=(habitat/"receipt.json").read_bytes();h=json.loads(hr)
    gr=(gate/"receipt.json").read_bytes();g=json.loads(gr)
    ck(c["schema"]=="mapid-galar-g04-route6-grass-cast-combined-v1" and
       h["schema"]=="mapid-galar-g04-route6-signed-land-habitat-v1" and not c["encounters_mounted"] and
       h["grass_cells"]==c["grass_cells"]==18 and h["dry_steps"]==97 and c["events"]==4 and set(c["bands"])==set(h["bands"])=={"1"} and
       g["guarded_doors"]==4 and set(g["map_hashes"])=={"7005","7016","7017"} and
       not g["armed"] and not g["native"],"mismatched program")
    plain=c["bands"]["1"];origin=json.loads((original/"receipt.json").read_bytes())["rooms"]["06-rota-06-v2"]
    ck(len(origin["bands"])==1 and origin["bands"][0]["native_format_sha256"]==g["map_hashes"]["7016"]["before"],
       "gate board not the plain Route 6 reference")
    band="06-rota-06-v2-band-1"
    bare=read(original,band+".rxdata",g["map_hashes"]["7016"]["before"])
    bare_role=native.loads((original/(band+"-role.rxdata")).read_bytes())[1]
    body=read(cast,"Route6-combined-1.rxdata",plain["candidate_sha256"])
    role_bytes=read(cast,"Route6-combined-1-role.rxdata",plain["role_sha256"])
    atlas=read(cast,"Route6-combined-1-atlas.png",plain["atlas_sha256"])
    role=native.loads(role_bytes)[1]
    ck(plain["role_sha256"]==h["bands"]["1"]["role_sha256"] and plain["atlas_sha256"]==h["bands"]["1"]["atlas_sha256"],
      "habitat textures or passability sign differ")
    before=flags(bare,bare_role);after=flags(body,role)
    final_land={p for p,items in after.items() if any(tag==10 for _,tag in items)}
    ck(final_land=={tuple(p) for p in h["bands"]["1"]["cells"]},"land tags moved or expanded")
    ck(before.keys()==after.keys() and all(bool(before[k])==bool(after[k]) and
       len({p for p,_ in before[k]})<=1 and len({p for p,_ in after[k]})<=1 for k in before),
       "Route 6 role changed dimensions or flags disagree by layer")
    def mask(group):return group[0][0] if group else 15
    for (x,y),states in before.items():
        a,b=mask(states),mask(after[x,y])
        ck(a&b==b,"wild habitat closed an existing road")
        for bit,dx,dy in ((1,0,1),(2,-1,0),(4,1,0),(8,0,-1)):
            if (a^b)&bit:
                ck((x,y) in final_land or (x+dx,y+dy) in final_land,
                   "habitat opened an unrelated Route 6 edge")
    authored=read(gate,"Map7016.candidate.rxdata",g["map_hashes"]["7016"]["after"])
    old=native.loads(bare).attrs;door_map=native.loads(authored).attrs
    d=g["positions"]["route6_east"]
    ck(set(door_map["@events"])=={d["id"]} and d["map"]==7016 and
       all(door_map[k]==v for k,v in old.items() if k!="@events"),"road candidate inserted unrelated pages")
    check_cell(body,role,tuple(d["cap"]),tuple(d["stand"]),d["face"])
    previous=native.loads(body).attrs["@events"]
    stances={tuple(d[x]) for x in ("cap","stand")}
    occupied={(e.attrs["@x"],e.attrs["@y"]) for e in previous.values()}
    ck(d["id"] not in previous,"road door ID shadows a Route 6 actor")
    ck(not (stances&(occupied|final_land)),"road door overlaps a Route 6 actor or signed grass")
    final=pages.mount_only_pages(body,door_map["@events"])
    cast_events=native.loads(final).attrs["@events"]
    ck(set(cast_events)==set(previous)|{d["id"]} and all(v==cast_events[k] for k,v in previous.items()),
       "lost or altered Route 6 actor")
    hashes={k:v["after"] for k,v in g["map_hashes"].items()}
    hashes["7016"]=sha(final)
    witness=[",".join(map(str,[k,v["map"],v["id"],*v["cap"],*v["stand"],v["face"],*v["target"],
       hashes[str(v["map"])]])) for k,v in sorted(g["positions"].items())]
    cohort=sha(gr+hr+cr+enc(hashes))
    digest=sha(("galar:g04:hammerlocke-roads:v1\n"+"\n".join(witness)).encode())
    source=(ROOT/"scripts/regions/GalarHammerlockeRoadGate.rb").read_bytes()
    ck(source.count(b"  PINS={}.freeze")==1,"no pre-existing authority")
    new_src=source.replace(b"  PINS={}.freeze",f'  PINS={{"{cohort}"=>"{digest}"}}.freeze'.encode(),1)
    proofs={k:{**v,"after":hashes[k]} for k,v in g["map_hashes"].items()}
    companions={f"Map{k}.candidate.rxdata":read(gate,f"Map{k}.candidate.rxdata",hashes[k])
                for k in ("7005","7017")}
    out.mkdir()
    for n,x in {**companions,"Map7016.candidate.rxdata":final,"Route6-combined-1-role.rxdata":role_bytes,
       "Route6-combined-1-atlas.png":atlas,"GalarHammerlockeRoadGate.rb":new_src}.items():(out/n).write_bytes(x)
    changed={**c,"bands":{"1":{**plain,"candidate_sha256":sha(final)}},"authored_route6_gate":d["id"],
             "all_event_ids":sorted(cast_events)}
    (out/"land-receipt.json").write_bytes(enc(changed))
    (out/"receipt.json").write_bytes(enc({"source_road":sha(gr),"source_land":sha(hr),"source_combined":sha(cr),
      "cohort":cohort,"positions":g["positions"],"map_hashes":proofs,"source_sha256":sha(new_src),
      "armed":False,"guarded_doors":4,
      "preserved_route6_actors":sorted(previous),"grass":18,"no_unrelated_flags_changed":True,"native":False,"installer":False}))
    print("MAPID_GALAR_G04_ROUTE6_ROAD_HABITAT_JOIN_OK actors=4 grass=18 guarded_return=1 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
