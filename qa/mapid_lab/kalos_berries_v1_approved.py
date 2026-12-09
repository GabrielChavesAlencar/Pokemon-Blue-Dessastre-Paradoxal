"""Exact field draft geometry, no new agriculture, no donor asset or map writes."""
from base64 import b64decode
from collections import deque
from gzip import decompress
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
SHOW="8ae5ab8b037a1b6be5d6d504fff9d6000c9765c8dd99ba7854de0fbd0fd7245b"
COLLISION="7763a0ccf4a64abd6fc19a306658a20ad22a6a91e3297234131b0681b4e5c5cd"
AUDIT="09b03c9bdee50ba4400494ea2ed578dc1f809a0643d02b5d9cd1679b54b3f541"
GEOM="69cef4190957e7182c14f005b84414202d87b70f6ecf99217b1d0b95b89c06bf"
SOURCE_PLOTS=[(4+2*x,5+2*y) for y in range(6) for x in range(6)]

def need(ok,why):
    if not ok:raise ValueError(why)

def read(n,expected):
    data=decompress(b64decode(Path(__file__).with_name(n).read_bytes(),validate=True))
    need(sha256(data).hexdigest()==expected,"unapproved geometry or audit")
    return json.loads(data)

def neighbors(x,y):
    return ((x+1,y),(x-1,y),(x,y-1),(x,y+1))

def verify(p,a):
    need(p["draft"] is True and p["id"]==5023 and p["dims"]==[140,84],"wrong draft map")
    port=p["port"];need(port==a["only_existing_port_contract"] and
      (port["event"],port["threshold"],port["inside"],port["target"],port["neighbor_event"],port["peer_threshold"],port["peer_inside"])==
      (1,[11,22],[11,21],5113,5,[12,22],[12,21]),"optional source portal drift")
    need(port["draft_threshold"]==[70,83] and port["draft_inside"]==[70,82],"wrong open edge")
    dry={tuple(v) for v in p["dry"]}
    need(len(dry)==len(p["dry"])==6512 and all(0<=x<140 and 0<=y<84 for x,y in dry),"dry count or extent differs")
    need({(x,y) for x,y in dry if x in (0,139) or y in (0,83)}=={(70,83)},"there is a second edge")
    valid=dry-{(70,83)}
    q=deque([(70,82)]); dist={q[0]:0}
    while q:
        origin=q.popleft()
        for nxt in neighbors(*origin):
            if nxt in valid and nxt not in dist:
                dist[nxt]=dist[origin]+1;q.append(nxt)
    need(valid==dist.keys(),"footpaths disconnected")
    care=a["care"]
    need(care["event"]==1200 and care["return_native"]==[10,18] and
         min(dist[i] for i in neighbors(*care["draft"]) if i in dist)==19,"caretaker approach differs")
    plots=a["draft"]["plot_events"]
    need(len(plots)==36 and len({tuple(v["draft_xy"]) for v in plots})==36,"plot inventory")
    exact=[]
    for i,row in enumerate(plots,1201):
        x,y=row["draft_xy"];n=(x,y-1);s=(x,y+1)
        need(row["native_event"]==i and row["native_xy"]==list(SOURCE_PLOTS[i-1201]) and
             (x,y) not in valid and n in dist and s in dist,"missing plot side")
        exact.append(min(dist[j] for j in neighbors(x,y) if j in dist))
    need(max(exact)==93 and exact==[r["walk_steps"] for r in plots],"plot distances differ")
    need(not any(a[k] for k in ("new_map_ids","new_ports","new_interiors","new_agriculture_features","new_scripted_plot_events")),"scope grew")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong pinned source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_river_services as river
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (river,b)),"wrong source import")
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in reg["maps"]}
    need(reg["source"]==PIN and rows[5023]["symbol"]=="CAMPOS_BERRIES" and
         rows[5023]["geometry_sha256"]==GEOM and rows[5113]["symbol"]=="R07_OESTE","catalog ownership drift")
    active=b.opening_layouts(river_services=True)
    baseline=b.opening_layouts(route_seven=True)
    need("CAMPOS_BERRIES" not in baseline and "CAMPOS_BERRIES" not in baseline["R07_OESTE"]["links"],
         "optional service unexpectedly active")
    area=active["CAMPOS_BERRIES"]
    need(set(area["links"])=={"R07_OESTE"} and len(area["local_tile_slots"])==23 and
         all(len(row)==23 for row in area["local_tile_slots"]),"source field dimensions or portal count")
    a=area["links"]["R07_OESTE"];n=active["R07_OESTE"]["links"]["CAMPOS_BERRIES"]
    need(a["trigger"]==[11,22] and a["standing"]==[11,21] and
         n=={"trigger":[12,22],"standing":[12,21],"event":5},"optional profile portal drift")
    expect=[(1200,(10,18),"KALOS_R07_BERRY_CARETAKER","caretaker")]+[
        (1200+i,p,f"KALOS_R07_PLOT_{i:02d}",f"plot({i})") for i,p in enumerate(SOURCE_PLOTS,1)]
    need(tuple(river.PLOTS)==tuple(SOURCE_PLOTS) and tuple(river.NPCS["CAMPOS_BERRIES"])==tuple(expect),
         "source event identity drift")

if __name__=="__main__":
    verify(read("berries-v1-geometry.b64",COLLISION),read("berries-v1-audit.b64",AUDIT))
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_BERRIES_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5023,preview_sha256=SHOW,reachable=6511,total_plot_contacts=36,both_sides=True,max_steps=93,
            mapped_service_optional=True,existing_route=5113,altered_events=0,farming_activated=False,native=False,published=False),sort_keys=True))
