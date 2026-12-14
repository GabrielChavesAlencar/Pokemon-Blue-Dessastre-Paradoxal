"""Make one guarded Route 5 east Action; preserve story, atlas and dry plane."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_g03_hulbury_port_stage as hulbury
import galar_g04_route5_bridge_stage as bridge
from galar_g02_six_map_bundle import check_cell

PORT=7515
SOURCE_CAP=(83,14)
SOURCE_STAND=(82,14)
TARGET_CAP=(0,31)
TARGET_STAND=(1,31)
NAME="GALAR_R05_EAST_HULBURY"
WEST_ID=7520
WEST_NAME="GALAR_HULBURY_WEST_ROUTE5"
WEST_GATE=b"defined?(BlueGalarHulburyArrival) && BlueGalarHulburyArrival.return_west!(self)"
GATE=b"defined?(BlueGalarHulburyArrival) && BlueGalarHulburyArrival.authorize!(self)"

def digest(b):return sha256(b).hexdigest()

def stage(route,destination,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.environ.get("GITHUB_ACTIONS")=="true" and not out.exists() and
      out.parent.resolve()==tmp and not out.resolve().is_relative_to(lab.gon.ROOT),"expected fresh isolated scratch")
    r=json.loads((route/"receipt.json").read_bytes())
    h=json.loads((destination/"receipt.json").read_bytes())
    body=(route/"Map7015.rxdata").read_bytes()
    town=(destination/"Map7004.rxdata").read_bytes()
    town_role=(destination/"HulburyRole.rxdata").read_bytes()
    role=lab.gon.loads((route/"candidate-role.rxdata").read_bytes())[1]
    lab.need(r["map"]==7015 and r["map_sha256"]==digest(body) and r["dry_bridge"]==83 and
      not (r["native"] or r["ports_mounted"] or r["installer"]) and
      h["map"]==7004 and h["map_sha256"]==digest(town) and h["role_sha256"]==digest(town_role) and
      h["dry_steps"]==67 and not (h["native"] or h["installer"] or h["town_events"]),
      "stale route or port revision")
    lab.need(bridge.DOORS[1]==(SOURCE_CAP,SOURCE_STAND,6) and hulbury.DOORS[0]==(TARGET_CAP,TARGET_STAND,4,7015),
      "east-west contacts changed")
    check_cell(body,role,SOURCE_CAP,SOURCE_STAND,6)
    check_cell(town,lab.gon.loads(town_role)[1],TARGET_CAP,TARGET_STAND,4)
    before=lab.gon.loads(body)
    lab.need(sorted(before.attrs["@events"])==[7511,7512,7513,7514],"route event reservation collision")
    target=[0,7004,*TARGET_STAND,6,0]
    action=pages.action(PORT,*SOURCE_CAP,NAME,[
      pages.cmd(111,0,12,GATE),pages.cmd(201,1,*target),pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
    final=pages.mount_only_pages(body,{PORT:action})
    m=lab.gon.loads(final)
    got=m.attrs["@events"].pop(PORT).attrs
    commands=got["@pages"][0].attrs["@list"]
    lab.need(m==before and [p.attrs["@code"] for p in commands]==[111,201,0,412,0] and
      commands[0].attrs["@parameters"]==[12,GATE] and commands[1].attrs["@indent"]==1 and
      commands[1].attrs["@parameters"]==target,
      "candidate changed another event or lost the verified door guard")
    west_codes=[pages.cmd(111,0,12,WEST_GATE),pages.cmd(201,1,0,7015,*SOURCE_STAND,4,0),
                pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)]
    west=pages.action(WEST_ID,*TARGET_CAP,WEST_NAME,west_codes)
    town_with_west=pages.mount_only_pages(town,{WEST_ID:west})
    back=lab.gon.loads(town_with_west)
    west_page=back.attrs["@events"].pop(WEST_ID).attrs["@pages"][0].attrs["@list"]
    lab.need(back==lab.gon.loads(town) and [p.attrs["@code"] for p in west_page]==[111,201,0,412,0] and
      west_page[0].attrs["@parameters"]==[12,WEST_GATE] and
      west_page[1].attrs["@parameters"]==[0,7015,*SOURCE_STAND,4,0] and west_page[1].attrs["@indent"]==1,
      "west Action changed other city data or does not return to the signed Route 5 stand")
    out.mkdir()
    (out/"Map7004-west-action.candidate.rxdata").write_bytes(town_with_west)
    (out/"Map7015-east-action.candidate.rxdata").write_bytes(final)
    receipt={"schema":"mapid-galar-g03-route5-hulbury-east-action-scratch-v1",
      "from":7015,"to":7004,"east_action_event_id_scratch":PORT,"source_cap":SOURCE_CAP,
      "source_stand":SOURCE_STAND,"destination_cap":TARGET_CAP,"destination_stand":TARGET_STAND,
      "route5_source_sha256":digest(body),"route5_candidate_sha256":digest(final),
      "hulbury_sha256":digest(town),"same_owner_runtime_guard_required":True,
      "western_return_compiled":True,"west_action_event_id_scratch":WEST_ID,
      "hulbury_candidate_sha256":digest(town_with_west),"restaurant_open":False,"native":False,"installer":False,"mounted":False}
    (out/"receipt.json").write_text(json.dumps(receipt,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G03_HULBURY_RECIPROCAL_PORT_SCRATCH_OK routes=2 native=false mounted=false")
    print("MAPID_GALAR_G03_EAST_PORT_ACTION_SCRATCH_OK route=7015 target=7004 kept_story=4 active=false native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
