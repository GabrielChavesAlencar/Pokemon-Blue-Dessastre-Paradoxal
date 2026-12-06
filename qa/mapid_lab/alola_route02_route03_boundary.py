"""Checks for a future Route 2 exit, without opening either map or granting a win."""
import json

import alola_route02 as r2
import alola_route03_north as r3
from alola_verdant_trial_source_contract import read_plan, next_reference, TRACE

ENDS={
    6011:{"approach":[22,1],"boundary":[22,0],"face":8,"other":6012,"arrival_facing":6},
    6012:{"approach":[1,14],"boundary":[0,14],"face":4,"other":6011,"arrival_facing":2},
}
STAGES={"ULTRA_SUN","ULTRA_MOON"}


def check():
    a,b=r2.load_plan(),r3.load_plan()
    _,aw,ar=r2.geometry(a)
    _,bw,br=r3.geometry(b)
    r2.need(a["anchors"]["upper_checkpoint"]==ENDS[6011]["approach"] and
            b["anchors"]["route2_approach"]==ENDS[6012]["approach"], "reviewed endpoints changed")
    for mid, wall, report in ((6011,aw,ar),(6012,bw,br)):
        e=ENDS[mid]
        r2.need(tuple(e["approach"]) not in wall and tuple(e["boundary"]) in wall and
                report["opened_ports"]==0, "unexpected walk or open boundary")
    c=read_plan()
    r2.need(c["reference_id"]==6032 and 6032 not in ENDS and c["active"] is False,
            "Verdant and Route 3 entrances must remain separate")
    return {"route_ids":[6011,6012],"trial_reference":6032,"route_actions_installed":0,
            "fixture_ordered_wins":len(TRACE),"runtime_access":False}


def future_control(*,edition,mode,trace,modeled_receipt):
    """Synthetic policy rehearsal. Cannot create or validate a live receipt."""
    if mode!="alola_owned_fixture" or type(edition) is not str or edition not in STAGES or modeled_receipt is not True:
        return "closed"
    step=next_reference(read_plan(),edition,trace,True)
    return "would_allow_fixture" if step=="normalium_z_source_milestone" else "closed"


if __name__=="__main__":
    print("MAPID_ALOLA_ROUTE02_ROUTE03_BLOCKED_BOUNDARIES_OK",json.dumps(check(),sort_keys=True))
