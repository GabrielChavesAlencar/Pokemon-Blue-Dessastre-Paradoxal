"""Detached Parfum Garden geometry and original event ownership. No raster or game writes."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
PIN="20205a1ef79766b783b72add9989741ad46c3888"
SHOW="c4032a1b29fa22d2a4d5e7a5a43bd5880c5bcc567b0bbbf0a8a8bc521ab02608"
CELLS="fe7db5523bc374e94572593b6994c74767dc576d05b9e8a9ff2c5cedb8525e92"
GEOM="933b3a49ccefd5ffb96845b82f57ac215c9763cc878310b7897ef93352f023d0"
ACTORS=((401,(17,26),"KALOS_PARFUM_BUTLER","butler"),
        (402,(7,14),"KALOS_SHAUNA_WEST","shauna(:west)"),
        (403,(23,14),"KALOS_SHAUNA_EAST","shauna(:east)"),
        (404,(10,9),"KALOS_TRACKS_WEST","tracks(:west)"),
        (405,(20,9),"KALOS_TRACKS_EAST","tracks(:east)"))
DRAFT={(44,98):11,(14,65):66,(66,65):66,(21,57):67,(59,57):67}

def need(ok,why):
    if not ok:raise ValueError(why)

def neighbors(x,y):
    return ((x+1,y),(x-1,y),(x,y+1),(x,y-1))

def walk(start,allowed):
    need(start in allowed,"blocked south origin")
    q=deque([start]);d={start:0}
    while q:
        p=q.popleft()
        for n in neighbors(*p):
            if n in allowed and n not in d:
                d[n]=d[p]+1;q.append(n)
    return d

def box(a,b,c,d):
    return {(x,y) for x in range(a,c+1) for y in range(b,d+1)}

def verify(p):
    need(p["private_draft"] is True and p["map"]==5106 and p["dims"]==[81,108],"wrong map")
    port=p["port"]
    need((port["native_event"],port["here"],port["target"],port["peer_source"],port["peer_approved_R06_V1"],port["draft"])==
         (1,[[15,28],[15,27]],5111,[[9,0],[9,1]],[[38,0],[38,1]],[[40,107],[40,106]]),"R06 port drift")
    need(port["garden_exit_guard"] is None and port["separate_inbound_R07_to_R06_guard"]=="BlueKalosCamphrier.r06_open?","guard scope drift")
    dry={tuple(q) for q in p["dry"]}
    need(len(p["dry"])==len(dry)==2297 and all(0<=x<81 and 0<=y<108 for x,y in dry),"floor inventory differs")
    need({(x,y) for x,y in dry if x in (0,80) or y in (0,107)}=={(40,107)},"second edge opened")
    r=walk((40,106),dry)
    need(r.keys()==dry and {(40,8),(40,32)}<=dry and not ({(40,7),(40,65)}&dry),"courtyard paths differ")
    bridge=box(38,8,42,33)
    need(not (dry&(box(12,8,68,33)-bridge)) and (40,12) not in walk((40,106),dry-bridge),"water bypass")
    need(all(min(r[v] for v in neighbors(*pos) if v in r)==d for pos,d in DRAFT.items()),"actor approach changed")
    need([len(r.keys()&box(x,y,x+25,y+25)) for x,y in ((10,39),(45,39),(10,70),(45,70))]==
         [342,296,151,254],"parterre geometry changed")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong pinned source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_camphrier as west
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (west,b)),"wrong source import")
    cat=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={m["id"]:m for m in cat["maps"]}
    need(cat["source"]==PIN and rows[5106]["symbol"]=="PARFUM_JARDIM" and
         rows[5106]["geometry_sha256"]==GEOM and rows[5111]["symbol"]=="R06","catalog ownership drift")
    layout=b.opening_layouts(camphrier=True)
    area=layout["PARFUM_JARDIM"];peer=layout["R06"]["links"]["PARFUM_JARDIM"]
    need(set(area["links"])=={"R06"} and len(area["local_tile_slots"])==29 and
         all(len(row)==31 for row in area["local_tile_slots"]),"source extra exit or bad dimensions")
    port=area["links"]["R06"]
    need(port["trigger"]==[15,28] and port["standing"]==[15,27] and
         peer["trigger"]==[9,0] and peer["standing"]==[9,1],"source R06 passage drift")
    need(tuple(west.NPCS["PARFUM_JARDIM"])==ACTORS and
         west.GATES.get(("R07_LESTE","R06"))==("r06","shabboneau_briefed") and
         ("PARFUM_JARDIM","R06") not in west.GATES,"event or guard changed")

if __name__=="__main__":
    data=Path(__file__).with_name("parfum-v1-geometry.json").read_bytes()
    need(sha256(data).hexdigest()==CELLS,"unapproved geometry")
    verify(json.loads(data))
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_PARFUM_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5106,preview_sha256=SHOW,reachable=2297,actor_contacts=5,parterres=4,
            only_exit_to=5111,bridge_cut=True,furfrou_activated=False,altered_events=0,native=False,published=False),sort_keys=True))
