"""Static accessible transition for Elm: adapt the authored home exit, not the agent."""
from __future__ import annotations

from collections import deque

from johto_elm_qa_composition import warp_for
from johto_j19_dry_candidates import DIRECTIONS, _step, _surface
from server.ruby_marshal import loads, text


def trace(surface, origin, goal, blocked):
    if origin in blocked or goal in blocked or not all(x in surface.dry_mask for x in (origin,goal)):
        return None
    parents = {origin: None}
    q = deque([origin])
    while q:
        p = q.popleft()
        if p == goal:
            out=[]
            while p is not None:
                out.append(p)
                p=parents[p]
            return list(reversed(out))
        for d in DIRECTIONS:
            step = _step(surface,p,d)
            if step is not None and step not in parents and step not in blocked:
                parents[step]=p
                q.append(step)
    return None


def prove_spawn(*, authored_home_bytes, old_town_id, projected_town, projected_palette, patched_town):
    home=loads(authored_home_bytes)
    warp,args=warp_for(home,(7,9),old_town_id,(13,34))
    if text(warp.attrs["@name"])!="JH_HOME1F_TO_TOWN" or args[4]!=2:
        raise ValueError("The original authored home exit arrival is not the same")
    # No arbitrary alternative tile and no room ownership. This is precisely
    # the authored arrival outdoors, now used as an ADAPTED cold-start plan.
    origin = tuple(args[2:4])
    door, returned = (5,21), (5,22)
    base, candidate = loads(projected_town),loads(patched_town)
    native_palette = loads(projected_palette)
    surface = _surface(base,native_palette)
    if (base.attrs["@data"] != candidate.attrs["@data"] or
        base.attrs["@tileset_id"] != candidate.attrs["@tileset_id"]):
        raise ValueError("The projected author terrain differs after adding Elm")
    town_door,to = warp_for(candidate,door,1074,(10,11))
    if text(town_door.attrs["@name"])!="JH_TOWN_TO_ELM_LAB" or to[4]!=2:
        raise ValueError("The draft contains a different entrance")
    points={(e.attrs["@x"],e.attrs["@y"]) for e in candidate.attrs["@events"].values()}
    if origin in points or returned in points or door not in points:
        raise ValueError("A start/return square overlaps an existing event")
    reserved={(13,33),(13,35),(13,36)} # authored Home trigger, shared travel arrival and dynamic agent
    enter = trace(surface,origin,door,(points-{door})|reserved)
    back = trace(surface,returned,origin,points|reserved)
    valid=enter is not None and back is not None
    return {"marker":"JOHTO_ELM_AUTHORED_HOME_EXIT_ACCESS" if valid else "JOHTO_ELM_SPAWN_UNPROVEN",
            "source_role":"JH_HOME1F_TO_TOWN authored Blue exit; not an original fresh spawn",
            "proved_adapted_candidate":[1002,*origin,args[4]] if valid else None,
            "original_bedroom_spawn":False,"old_warp_arrival":[1002,*origin,args[4]],
            "excluded_other_positions":sorted(reserved), "ply_to_lab_threshold":len(enter)-1 if enter else None,
            "ply_from_town_return":len(back)-1 if back else None,
            "entry_trace":enter,"return_trace":back,"native_movement":False,
            "in_lab_starter_only":True,"no_story_or_runtime_flags_written":True}
