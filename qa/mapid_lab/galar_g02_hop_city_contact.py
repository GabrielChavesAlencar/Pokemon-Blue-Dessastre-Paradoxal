"""Pick a dry, nonblocking Hop contact on the exact detached Motostoke map."""
import json,sys
from hashlib import sha256
from pathlib import Path
import galar_postwick_pilot as lab
from galar_g02_motostoke_city_layers import UPPER,NAMED,PIN_PNG,need
from galar_g02_r03_hop_page import CAP,ROUTE3_APPROACH,EVENT
from galar_g02_six_map_bundle import check_cell
from galar_g03_first_mine_materialize import dry_visual_actor,flags

DIRS={2:(0,1,1,8),4:(-1,0,2,4),6:(1,0,4,2),8:(0,-1,8,1)}
def reachable(mask,start,blocked=None):
    seen={start}; pending=[start]
    while pending:
        point=pending.pop()
        for dx,dy,bit,opposite in DIRS.values():
            there=point[0]+dx,point[1]+dy
            if there==blocked or there in seen or not mask.get(there):
                continue
            if all(not p&bit for p,_ in mask[point]) and all(not p&opposite for p,_ in mask[there]):
                seen.add(there);pending.append(there)
    return seen

def stage(root,out):
    body=(root/"city-candidate.rxdata").read_bytes()
    role=lab.gon.loads((root/"city-role.rxdata").read_bytes())[1]
    receipt=json.loads((root/"receipt.json").read_bytes())
    pin=sha256(body).hexdigest()
    need(receipt["candidate_map_hash"]==pin and receipt["approved_art_hash"]==PIN_PNG and
         receipt["reserved_map"]==7002 and not lab.gon.loads(body).attrs["@events"],
         "candidate is not the pristine certified city")
    check_cell(body,role,CAP,ROUTE3_APPROACH,4)
    mask=flags(body,role)
    paths=reachable(mask,UPPER)
    essential={UPPER,ROUTE3_APPROACH,NAMED["inn"],NAMED["stadium"],NAMED["outskirts_closed_approach"]}
    need(essential<=paths,"missing approved city frontage")
    options=[]
    for actor in paths-essential:
        x,y=actor
        if not (2<=x<=8 and 11<=y<=16 and y!=13):
            continue
        open_while_present=reachable(mask,UPPER,actor)
        if not essential<=open_while_present:
            continue
        for face,(dx,dy,_,_) in DIRS.items():
            stand=x-dx,y-dy
            if (stand not in open_while_present-essential or not (1<=stand[0]<=8 and 11<=stand[1]<=16)
                or not dry_visual_actor(body,role,actor,stand,face)):
                continue
            options.append((-len(open_while_present),abs(x-1)+abs(y-13),actor,stand,face))
    need(bool(options),"no certified nonblocking side position for Hop; do not change collision")
    negative,_,actor,stand,face=min(options)
    out.write_text(json.dumps({"map":7002,"event":EVENT,"map_sha256":pin,
        "role_sha256":sha256((root/"city-role.rxdata").read_bytes()).hexdigest(),
        "actor":actor,"stand":stand,"face":face,"reachable_before":len(paths),
        "reachable_with_actor":-negative,"route3_exit_sealed":True,
        "native":False,"installed":False,"actor_mounted":False},sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G02_HOP_APPROVED_CITY_CONTACT_OK map=7002 actor=%s stand=%s face=%s sealed=true native=false"%(actor,stand,face))
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
