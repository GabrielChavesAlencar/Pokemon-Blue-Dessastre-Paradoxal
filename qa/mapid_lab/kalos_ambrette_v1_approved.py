"""Verify Ambrette's approved draft and two source profiles without opening the game."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
GEOM="06092d2603b42e4d299bb96bd20982f81b6a2f66e7cfd3ef8013bf255ff89df2"
APPROVED="5b37352ae0192fb73ec7669456eef6f397556281f89b76c4714b048d5fccd879"
CELLS="a3ea7f91ec2e79e9d65146f8f3dc4b394bc5566538f3da73bb322fa4abf47bf4"
LINKS={"AQUARIO":("AQUARIO_AMBRETTE",5016,[[9,7],[9,8]],[[10,14],[10,13]]),
       "LAB":("LAB_FOSSEIS",5070,[[18,7],[18,8]],[[8,12],[8,11]]),
       "R08_ALTA":("R08_ALTA",5114,[[26,0],[26,1]],[[11,18],[11,17]]),
       "R09":("R09",5116,[[34,14],[33,14]],[[0,20],[1,20]])}

def need(ok,why):
    if not ok:raise ValueError(why)

def distance(root,dry):
    need(root in dry,"blocked origin")
    q=deque([root]); d={root:0}
    while q:
        x,y=q.popleft()
        for k in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if k in dry and k not in d:
                d[k]=d[x,y]+1;q.append(k)
    return d

def verify(p):
    need((p["map"],p["draft"],p["dims"])==(5011,True,[86,80]),"wrong draft")
    slots=p["contacts"]
    need(set(slots)==set(LINKS),"wrong portal inventory")
    for k,(_,mid,our,peer) in LINKS.items():
        need((slots[k]["target"],slots[k]["native"],slots[k].get("peer",slots[k].get("peer_source")))==
             (mid,our,peer),"base or later port drift")
    need(slots["R08_ALTA"]["peer_approved"]==[[49,81],[49,80]] and
         slots["R09"]["peer_approved"]==[[0,20],[1,20]],"approved neighbor contract drift")
    dry={tuple(q) for q in p["baseline"]}
    need(len(p["baseline"])==len(dry)==625 and all(0<=x<86 and 0<=y<80 for x,y in dry),"floor geometry differs")
    need({(x,y) for x,y in dry if x in (0,85) or y in (0,79)}=={(66,0)},"beach or R09 opened")
    need(not dry&{(14,45),(30,70),(31,61),(57,73),(80,60),(13,19)},"cliff or coastal bypass")
    base=distance((66,1),dry)
    need(base.keys()==dry and [base.get(p) for p in ((40,14),(63,33),(49,52),(84,35))]==[45,63,68,84],"access paths differ")
    q=tuple(p["r09_profile_adds"])
    need(q==(85,35) and q not in dry and q in distance((66,1),dry|{q}),"later R09 approach no longer separable")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong pinned source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_ambrette as a
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,a)),"wrong modules")
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    need(reg["source"]==PIN and rows[5011]["symbol"]=="AMBRETTE" and rows[5011]["geometry_sha256"]==GEOM and
         rows[5115]["symbol"]=="R08_BAIXA","catalog ownership changed")
    base=b.opening_layouts(ambrette=True);later=b.opening_layouts(glittering=True)
    view=base["AMBRETTE"]; future=later["AMBRETTE"]
    need(len(view["local_tile_slots"])==23 and all(len(row)==35 for row in view["local_tile_slots"]),"wrong native extent")
    need(set(view["links"])=={"AQUARIO_AMBRETTE","LAB_FOSSEIS","R08_ALTA"} and
         set(future["links"])==set(view["links"])|{"R09"},"unexpected profile gateway")
    def shape(r):return [r["trigger"],r["standing"]]
    for k,(symbol,mid,own,other) in LINKS.items():
        layout=later if k=="R09" else base
        need(rows[mid]["symbol"]==symbol and shape(layout["AMBRETTE"]["links"][symbol])==own and
             shape(layout[symbol]["links"]["AMBRETTE"])==other,"source gateway drift")
    need(shape(base["AQUARIO_AMBRETTE"]["links"]["R08_BAIXA"])==[[10,0],[10,1]] and
         shape(base["R08_BAIXA"]["links"]["AQUARIO_AMBRETTE"])==[[12,24],[12,23]],"aquarium coastal chain changed")
    need(a.NPCS["AMBRETTE"]==((701,(18,13),"KALOS_AMBRETTE_GUIDE","town_guide"),),"guide changed")

if __name__=="__main__":
    data=Path(__file__).with_name("ambrette-v1-geometry.json").read_bytes()
    need(sha256(data).hexdigest()==CELLS,"unapproved geometry")
    verify(json.loads(data))
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_AMBRETTE_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5011,preview_sha256=APPROVED,reachable=625,paths=[45,63,68,84],
            r09_sealed=True,coast_requires_aquarium=True,altered_events=0,native=False,published=False),sort_keys=True))
