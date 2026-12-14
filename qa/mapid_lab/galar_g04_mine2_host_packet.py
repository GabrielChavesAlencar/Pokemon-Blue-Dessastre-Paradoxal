"""Create source-only isolation envelope linking a completed Mine 2 candidate."""
import json,os,sys
from pathlib import Path
from hashlib import sha256
from galar_g02_south_delta import load_checked
ROOT=Path(__file__).resolve().parents[2]
def sha(b):return sha256(b).hexdigest()
def js(b):return(json.dumps(b,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def build(world,corridor,travel,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       p.resolve().parent==tmp and not p.is_symlink() for p in (world,corridor,travel,out)),"source-only in hosted scratch")
    wr,cr,tr=[(p/"receipt.json").read_bytes() for p in (world,corridor,travel)]
    w,c,t=map(json.loads,(wr,cr,tr))
    ck(w["candidate_maps"]==30 and c["map_count"]==30 and w["corridor"]==t["revision"]==sha(cr) and w["base"]==c["base"] and
       all(not p["native"] for p in (w,c,t)) and not w["active_bindings"] and not w["launch_permitted"]
       and not t["armed"] and w["inactive_old_host_pins"]==[7002,7004],"world no longer quarantined")
    protected={str(n):w["files"][f"Data/Map{n}.rxdata"] for n in (7002,7004,7027,7028,7102)}
    ck({k:v for k,v in protected.items() if k!="7102"}==t["map_pins"] and protected["7027"]==w["mine_map_sha256"],
       "map proof no longer matches doors and scenes")
    for mid,pin in protected.items():
        load_checked(world,f"Data/Map{mid}.rxdata",pin)
    actors=c["mine_story_actions"]
    ck(set(actors)=={"bede","francis","yvonne","yell","kabu","vincent"} and len(t["records"])==6,
       "physical event cohort changed")
    scene=w["files"]["CandidateOnly/GalarMine2SceneBridge.rb"]
    scripts={name:(ROOT/"scripts/regions"/name).read_bytes() for name in (
       "GalarMine2Story.rb","GalarMine2BedeOpponent.rb","GalarMine2YellOpponent.rb","GalarMine2HopAlly.rb",
       "GalarMine2Host.rb")}
    scripts["GalarMine2SceneBridge.rb"]=load_checked(world,"CandidateOnly/GalarMine2SceneBridge.rb",scene)
    scripts["GalarMine2Travel.rb"]=load_checked(world,"CandidateOnly/GalarMine2Travel.rb",t["script"])
    packet=js({"scope":"galar-mine2-host-v1","consumer":"isolated","real_saves":False,"installer":False,
       "maps":protected,"actors":actors,"scene_revision":w["mine_role_revision"],
       "travel_revision":t["revision"],"travel_cohort":t["cohort"]})
    out.mkdir()
    (out/"host-packet.json").write_bytes(packet)
    for name,b in scripts.items():
        (out/name).write_bytes(b)
    (out/"receipt.json").write_bytes(js({"world":sha(wr),"source":"neutral-host", "payload":sha(packet),
       "scripts":{name:sha(b) for name,b in scripts.items()},
       "held":[7002,7004],"optional_trainers_live":False,"budew_second_stay_live":False,
       "native":False,"launch_permitted":False,"installer":False}))
    print("MAPID_GALAR_G04_MINE2_HOST_PACKET_SOURCE_OK maps=5 scripts=7 mounts=0 native=false")
if __name__=="__main__":build(*map(Path,sys.argv[1:]))
