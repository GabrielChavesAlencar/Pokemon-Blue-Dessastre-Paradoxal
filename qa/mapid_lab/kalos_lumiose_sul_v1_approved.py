"""Validate approved Lumiose South geometry in isolation. No donor pixels or writes to game data."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
GEOM="80f0295f421fd7b7d191067a15b7446c47c994b1a4e95b3ab9399698e221a7b7"
APPROVED="01a610785781e8ad2e36a3c3d06028cacad1154aada688ecf1f7929d21e4f2c2"
CELLS="e8244072148f01b810f4e2a258a41c43204ae1d4009e3891b1537676f210c57f"
PORTS={"R04":(5109,[[21,30],[21,29]],[[15,0],[15,1]]),
       "R05":(5110,[[0,18],[1,18]],[[34,15],[33,15]]),
       "LAB":(5071,[[28,16],[28,17]],[[10,16],[10,15]])}
STEPS={("R04","R05"):31,("R04","LAB"):27,("R05","LAB"):50}

def need(ok,why):
    if not ok:raise ValueError(why)

def steps(root,dry):
    need(root in dry,"blocked origin")
    q=deque([root]); d={root:0}
    while q:
        x,y=q.popleft()
        for k in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if k in dry and k not in d:
                d[k]=d[x,y]+1;q.append(k)
    return d

def verify(p):
    need((p["map"],p["dimensions"])==(5099,[43,31]),"wrong map or dimensions")
    ports=p["ports"]
    need(set(ports)==set(PORTS),"extra portal")
    for k in ports:
        need(tuple(ports[k][f] for f in ("target","here","source"))==PORTS[k],"source contract drift")
    need(ports["R05"]["approved_v3"]==[[64,13],[63,13]] and
         ports["R05"]["guard"]=="BlueKalosCamphrier.r05_open?" and
         ports["R04"]["approved_v2"]==ports["R04"]["source"],"overlay/guard drift")
    dry={tuple(q) for q in p["dry"]}
    need(len(p["dry"])==len(dry)==303 and all(0<=x<43 and 0<=y<31 for x,y in dry),"dry inventory drift")
    need({(x,y) for x,y in dry if x in (0,42) or y in (0,30)}=={(21,30),(0,18)},"unexpected boundary")
    t={tuple(row["here"][0]) for row in ports.values()}
    l={k:tuple(row["here"][1]) for k,row in ports.items()}
    need(t<=dry and len(steps(l["R04"],dry))==303,"disconnected blueprint")
    need(not ({(21,7),(12,2),(36,9),(18,12)}&dry),"sealed frontier is walkable")
    for (a,b),d in STEPS.items():
        need(steps(l[a],dry-t).get(l[b])==steps(l[b],dry-t).get(l[a])==d,"path drift")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong pinned source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_camphrier as west
    from kalos_opening_terrain import OUTDOOR
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (b,west)),"untrusted module")
    reg=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    byid={m["id"]:m for m in reg["maps"]}
    need(reg["source"]==PIN and byid[5099]["symbol"]=="LUMIOSE_SUL" and
         byid[5099]["geometry_sha256"]==GEOM,"candidate ownership drift")
    layout=b.opening_layouts(camphrier=True); view=layout["LUMIOSE_SUL"]
    # The full-region catalog geometry is not the incremental Camphrier profile.
    # Verify that this pinned profile changes only the two R05 approach tiles.
    prior=b.opening_layouts(post_viola=True)["LUMIOSE_SUL"]
    old,new=prior["local_tile_slots"],view["local_tile_slots"]
    need(len(old)==len(new)==31 and all(len(x)==43 for x in [*old,*new]),"source extent changed")
    diff={(x,y) for y in range(31) for x in range(43) if old[y][x]!=new[y][x]}
    need(diff=={(0,18),(1,18)} and new[18][:2]==[OUTDOOR["path"]]*2 and
         set(prior["links"])=={"R04","LAB_SYCAMORE"},"more than the R05 apron changed")
    keys={byid[dest]["symbol"] for dest,_,_ in PORTS.values()}
    need(keys==set(view["links"]),"unexpected scope in source")
    def shape(row):
        return [row["trigger"],row["standing"]]
    for dest,here,peer in PORTS.values():
        key=byid[dest]["symbol"]
        need(shape(view["links"][key])==here and shape(layout[key]["links"]["LUMIOSE_SUL"])==peer,"source port drift")
    need(west.GATES.get(("LUMIOSE_SUL","R05"))==("r05","sycamore_partner") and
         ("R05","LUMIOSE_SUL") not in west.GATES,"R05 forward guard drift")
    page=b.event_page(warp=(5110,33,15),touch=True)
    original=page.attrs["@list"][0]
    west.apply_gate(page,west.GATES["LUMIOSE_SUL","R05"][0])
    rows=page.attrs["@list"]
    need([row.attrs["@code"] for row in rows]==[111,201,0,411,355,0,412,0] and
         rows[1] is original and rows[1].attrs["@indent"]==1 and
         rows[0].attrs["@parameters"]==[12,b"BlueKalosCamphrier.r05_open?"] and
         rows[4].attrs["@parameters"]==[b"BlueKalosCamphrier.r05_blocked"],"R05 generated page changed")

if __name__=="__main__":
    raw=Path(__file__).with_name("lumiose-sul-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==CELLS,"wrong approved collision snapshot")
    verify(json.loads(raw))
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_LUMIOSE_SUL_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5099,preview_sha256=APPROVED,paired_triggers=3,connected_cells=303,
            distances_both_directions=[31,27,50],forward_r05_guard=True,city_exits_added=0,drawn_raster_in_ci=False,
            native=False,published=False),sort_keys=True))
