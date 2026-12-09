"""Detached Sundial QA: prove access geometry without altering game state."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
SHOW="cecd4cea14aafc9efc503d42868b6862fdb896143c13ac0bd47e7cd47f507443"
COL="3b9f745a4f0705c7019d7f0f6bb62bc9d31335e332c98896bf9545b9e6dab659"
DIAL="ANISTAR_RELOGIO"
CITY="ANISTAR"

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def near(p):
    x,y=p
    return ((x-1,y),(x+1,y),(x,y-1),(x,y+1))

def dist(start,floor):
    need(start in floor,"blocked start")
    q=deque([start])
    d={start:0}
    while q:
        p=q.popleft()
        for k in near(p):
            if k in floor and k not in d:
                d[k]=d[p]+1
                q.append(k)
    return d

def geometry():
    raw=Path(__file__).with_name("relogio-solar-v1-geometry.json").read_bytes()
    need(sha256(raw).hexdigest()==COL,"changed approved geometry")
    doc=json.loads(raw)
    tiles={tuple(pair) for pair in doc["floor"]}
    trigger,stand=(9,70),(9,69)
    need(doc["dims"]==[47,71] and len(tiles)==len(doc["floor"])==879 and trigger in tiles,"wrong shape or contact")
    need({(x,y) for x,y in tiles if not (0<x<46 and 0<y<70)}=={trigger},"extra boundary link")
    need(not ({(37,70),(38,70),(39,70),(22,0),(4,37),(42,41)} & tiles),"extra pier or sea link")
    field=tiles-{trigger}
    d=dist(stand,field)
    for contact,steps in [((23,34),48),((36,37),58),((33,44),48)]:
        need(contact not in tiles,"actor approach goes through the actor")
        adj=min((p for p in near(contact) if p in d),key=d.get)
        need(d[adj]==dist(adj,field).get(stand)==steps,"an original approach changed")
    need((38,68) in d,"paved dead end became inaccessible")

def source(root):
    need(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source")
    sys.path[:0]=[str(root/"qa/kalos_fossil_windows"),str(root/"scripts/regions"),str(root)]
    import kalos_opening_bundle as b
    import kalos_anistar as a
    import kalos_anistar_mega_upgrade as m
    need(all(Path(x.__file__).resolve().is_relative_to(root) for x in (b,a,m)),"wrong module")
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    owners={n["id"]:n["symbol"] for n in catalog["maps"]}
    need(catalog["source"]==PIN and [owners[i] for i in (5015,5012)]==[DIAL,CITY],"wrong ownership")
    for extra in (False,True):
        view=b.opening_layouts(anistar_mode=True,mega_consult_mode=extra)
        here=view[DIAL]
        need(set(here["links"])=={CITY} and len(here["local_tile_slots"])==22 and
             all(len(row)==31 for row in here["local_tile_slots"]),"unexpected Sundial connection or size")
        out,back=here["links"][CITY],view[CITY]["links"][DIAL]
        need([out["trigger"],out["standing"],back["trigger"],back["standing"],back["event"]]==
             [[15,0],[15,1],[17,24],[17,23],3],"native return changed")
    source_py=Path(a.__file__).read_text()
    need(all(x in source_py for x in ('(4001, (15, 8), "ANISTAR_SUNDIAL", "sundial")',
                                     '(4002, (21, 10), "ANISTAR_SUN_STONE", "sun_stone")')),
         "original landmark/item identity changed")
    need(m.AREA==DIAL and m.EVENT_ID==6801 and tuple(m.POSITION)==(18,13),"optional professor identity changed")
    ruby=Path(m.__file__).with_name(m.RUNTIME).read_text()
    need(re.search(r"def self\.verified_native_proof\(progress, rival\)\s+return nil unless rival_context\(progress, rival\)\s+nil\s+end",ruby)
         is not None,"dialogue must not be treated as a verified upgrade")

if __name__=="__main__":
    geometry()
    if sys.argv[1:]!=["--local"]:
        source(Path(sys.argv[1]).resolve(strict=True))
        print("KALOS_RELOGIO_SOLAR_APPROVED_V1_GEOMETRY_QA_OK "+json.dumps(dict(
            map=5015,preview_sha256=SHOW,walkable=879,approach_steps=[48,58,48],sole_return=5012,
            original_contacts=[4001,4002],optional_consult=6801,mega_proof_produced=False,
            events_changed=0,native=False,published=False),sort_keys=True))
