"""Audit exact fixed transfers in the synthesized Windows railway candidate."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_rail_native_pack as rail
from galar_g02_rail_cohort import raw
from galar_g02_signed_rail_city import packed

RAIL_PEERS=set(rail.RAIL_IDS.values())-{7001}
MAP_REL=re.compile(r"Data/Map([0-9]+)\.rxdata")

def sha(body):return sha256(body).hexdigest()

def stage(opening,cohort,out):
    runner=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.environ.get("GITHUB_ACTIONS")=="true" and out.parent.resolve()==runner and
      not out.exists() and not out.is_symlink(),"new hosted world audit only")
    root=opening/"windows-layout"
    initial_bytes=raw(opening/"opening_manifest_candidate.json")
    initial=json.loads(initial_bytes)
    previous=json.loads(raw(opening/"receipt.json"))
    receipt_bytes=raw(cohort/"receipt.json")
    staged=json.loads(receipt_bytes)
    lab.need(sha(initial_bytes)==previous["manifest_candidate_sha256"] and not previous["native"] and
      staged["schema"]=="mapid-galar-g02-rail-combined-scratch-v1" and
      not (staged["activation_permitted"] or staged["mounted"] or staged["installer"] or staged["cold_start_native"]) and
      staged["wild_hall_qa_only"]==7099 and staged["wild_hall_production_id"] is None,
      "wrong isolated world manifests")
    paths=staged["files"]
    for name,pin in sorted(paths.items()):
        lab.need(not name.startswith("/") and all(x not in ("",".","..") for x in name.split("/")) and
          sha(raw(cohort/name))==pin,"overlay byte seal failed")
    basefiles=initial["files"]
    lab.need(set(paths)&set(basefiles)=={"Data/Map7001.rxdata","Data/MapInfos.rxdata","Data/Tilesets.rxdata"},
      "rail candidate may replace only the city and its two catalog entries")
    hashes={**basefiles,**paths}
    def bound(name):
        b=raw((cohort if name in paths else root)/name)
        lab.need(sha(b)==hashes[name],"map or catalog bytes drifted")
        return b
    idx=lab.gon.loads(bound("Data/MapInfos.rxdata"))
    lab.need(RAIL_PEERS<=set(idx),"rail maps missing in the signed index")
    connections=lab.gon.loads(bound("Data/map_connections.dat"))
    lab.need(all(not (RAIL_PEERS&{row[0],row[3]}) for row in connections),
      "rail maps use Action, not unguarded cardinal map connections")
    expected={}
    for k,(src,dst,event,xy,stand,facing,reverse) in rail.RAIL_CONTACTS.items():
        back=rail.RAIL_CONTACTS[reverse]
        target=[0,rail.RAIL_IDS[dst],*back[4],rail.OPP[back[5]],0]
        expected[(rail.RAIL_IDS[src],event)]=(k,xy,target)
    seen=set()
    inspected=0
    commands=0
    variables=0
    for name in sorted(hashes):
        found=MAP_REL.fullmatch(name)
        if not found:continue
        mid=int(found[1])
        data=lab.gon.loads(bound(name))
        inspected+=1
        lab.need(data.name=="RPG::Map" and mid in idx,"staged map missing indexed identity")
        for eid,actor in data.attrs["@events"].items():
            pages=actor.attrs["@pages"]
            want=expected.get((mid,eid))
            if want:
                key,xy,target=want
                lab.need(len(pages)==1 and
                  actor.attrs["@name"]==("GALAR_FIRST_RAIL_"+key.upper()).encode() and
                  tuple(actor.attrs[q] for q in ("@x","@y"))==xy,
                  "signed rail Action seat drifted")
                seq=pages[0].attrs["@list"]
                lab.need([cmd.attrs["@code"] for cmd in seq]==[111,201,0,412,0] and
                  seq[1].attrs["@parameters"]==target and seq[1].attrs["@indent"]==1 and
                  b"authorize!" in seq[0].attrs["@parameters"][1],"missing rail guard or wrong destination")
                seen.add((mid,eid))
            for page in pages:
                for cmd in page.attrs["@list"]:
                    if cmd.attrs["@code"]!=201:continue
                    p=cmd.attrs["@parameters"]
                    lab.need(len(p)>=2,"malformed candidate transfer command")
                    commands+=1
                    if p[0]!=0:
                        variables+=1
                        continue
                    lab.need(p[1] not in RAIL_PEERS or (want and p==want[2]),"unsanctioned transfer into railway")
    lab.need(seen==set(expected) and inspected==12,"missing part of the nine-map opening or its three railway peers")
    result={"schema":"mapid-galar-g02-final-scratch-world-audit-v1","opening_sha256":sha(initial_bytes),
      "rail_cohort_receipt_sha256":sha(receipt_bytes),"rail_journey_digest":staged["journey_digest"],
      "reviewed_maps":inspected,"guarded_rail_transfers":len(seen),"checked_transfer_commands":commands,
      "variable_transfer_commands":variables,"dynamic_script_transfers_claimed":False,
      "stock_inventory_audit_still_required":True,"native":False,"installer":False,"mounted":False}
    out.write_bytes(packed(result)+b"\n")
    print("MAPID_GALAR_G02_FINAL_SCRATCH_WORLD_AUDIT_OK maps=12 guarded_rail=6 native=false mounted=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
