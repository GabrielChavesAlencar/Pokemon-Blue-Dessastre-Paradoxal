"""Enforce exact map projection before any QA-only Unova agent adapter."""
import json
from source_inventory import require
from un01_integrated_agent_shape import OPENING, TRIAL, NEVER, trial_delta

def verify_candidate(baseline, candidate, *, original_doors, candidate_doors, nb_name, nc_name):
    """Compare decoded maps/index entries only; this never edits shared Ruby or map files."""
    expected=trial_delta(set(baseline))
    require(set(candidate)==expected and not (NEVER & candidate.keys()),
            "candidate must add only the two proposed Unova IDs")
    require(all(candidate[n]==entry for n,entry in baseline.items()),
            "candidate rewrites a preexisting MapInfo entry")
    require(nb_name and nb_name==nc_name,"Nuvema identity changed")
    def row(d):
        return (d["source"],d["event"],tuple(d["threshold"]),d["destination"],tuple(d["arrival"]))
    old={row(d) for d in original_doors}
    new={row(d) for d in candidate_doors}
    ids={(x[0],x[1]) for x in new}
    require(len(old)==len(original_doors)==12 and old<=new and
            len(new)==len(candidate_doors)==len(ids)==16,
            "legacy door changed or duplicated")
    added=new-old
    require({(x[0],x[3]) for x in added}=={(4002,4078),(4078,4002),(4005,4047),(4047,4005)},
            "unexpected new door endpoint")
    require(all(x[2]!=y[4] for x in added for y in added if x[0]==y[3] and x[3]==y[0]),
            "new door spawns directly on its reciprocal trigger")
    return {"pilot_maps":sorted(OPENING),"stable_map_info_entries":len(baseline),
            "candidate_maps":len(candidate),"legacy_doors_unchanged":len(old),
            "new_door_directions":len(added),"unova_qa_only":True,"native_tested":False,
            "can_install":False}
