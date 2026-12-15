"""Prepare a single dormant Summit scene contact shared across both Galar endings."""
from hashlib import sha256
from pathlib import Path
import json,os,sys
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_g06_g07_single_summit as summit
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell,DIR_MASK

ENTRY_EVENT=7672
ACTOR=(22,19)
FACE=8
def sha(v):return sha256(v).hexdigest()
def enc(v):return (json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(art,seed,out):
    t=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==t and seed.resolve().parent==t and
       not out.exists() and not out.is_symlink(),"isolated source candidate only")
    older=t/"g07-shared-summit-exact-base"
    summit.stage(art,seed,older)
    p=json.loads((older/"receipt.json").read_bytes())
    ck(p["single_summit"] and p["map_id"] is None and not p["native"] and not p["capture_bound"] and
       p["battle_approach"]==list(summit.SITE) and p["stair_stand"]==list(summit.ARRIVAL) and
       p["stairs_cap"]==list(summit.STAIR_CAP),"single-site provenance changed")
    raw=load_checked(older,"summit.rxdata",p["body_sha256"])
    role=lab.gon.loads((older/"summit-role.rxdata").read_bytes())[1]
    before=lab.gon.loads(raw).attrs
    w,h=before["@width"],before["@height"]
    ck((w,h)==(44,34) and not before["@events"] and not before["@encounter_list"],"active or changed summit source")
    check_cell(raw,role,summit.STAIR_CAP,summit.ARRIVAL,2)
    _,tiles=lab.gon.table_values(before["@data"])
    _,flags=lab.gon.table_values(role.attrs["@passages"])
    _,tags=lab.gon.table_values(role.attrs["@terrain_tags"])
    def entry(x,y):
        return [flags[t]&15 for z in range(3) if (t:=tiles[z*w*h+y*w+x])]
    solid={pt for pt in [(x,y) for x in range(w) for y in range(h)] if entry(*pt)==[15] or
           entry(*pt) and all(f==15 for f in entry(*pt))}
    scene,sx=ACTOR,summit.SITE
    ck((scene[0],scene[1]+1)==sx and entry(*sx) and entry(*scene) and
       all(not (i&DIR_MASK[8]) for i in entry(*sx)) and
       all(not (i&DIR_MASK[2]) for i in entry(*scene)) and
       all(tags[t]!=10 for t in tiles if t),"scene position is not a normal dry contact")
    # Check the same physical staircase-to-anchor when the future actor
    # is standing there and never create a second capture site.
    open_cells={(x,y) for x in range(w) for y in range(h) if (x,y) not in solid and entry(x,y)}
    path=lab.distances(summit.ARRIVAL,open_cells-{scene})
    ck(path.get(sx)==p["steps_stair_to_approach"] and len(path)==len(open_cells)-1,
       "held actor blocks the original platform or approach")
    cmd=b"BlueGalarSharedSummit.offer(:shared_summit,self) if defined?(BlueGalarSharedSummit)"
    event=pages.action(ENTRY_EVENT,*scene,"GALAR_G06_G07_ONE_SHARED_SUMMIT",[pages.cmd(355,0,cmd),pages.cmd(0,0)])
    candidate=pages.mount_only_pages(raw,{ENTRY_EVENT:event})
    nxt=lab.gon.loads(candidate).attrs
    ck(nxt["@events"]=={ENTRY_EVENT:event} and all(v==nxt[k] for k,v in before.items() if k!="@events"),
       "local actor changed summit geometry")
    out.mkdir();(out/"summit-held.candidate.rxdata").write_bytes(candidate)
    site={"approach":summit.SITE,"actor":scene,"face":FACE,"local_event":ENTRY_EVENT,
          "map_body":sha(candidate),"scene_role":"shared_summit","entry_stair":summit.ARRIVAL}
    public={"summit_count":1,"source_map":sha(raw),"exact_base_art":p["approved_art"],
      "site":site,"site_receipt":sha(enc(site)),"map_id":None,
      "bindings":{"finale":["eternatus"],"postgame":["calm_opposite","primary_catch","summit_revisit","complement_catch"]},
      "new_transfers":0,"native":False,"event_bound":False,"installer":False}
    (out/"receipt.json").write_bytes(enc(public))
    print("MAPID_GALAR_G07_SHARED_SUMMIT_ACTION_SOURCE_OK rooms=1 local_actions=1 map_ids_assigned=0 native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
