"""Join the already authored G03 Action pages to detached, certified RPG maps.

The caller owns verification of the source proof identity and all approved
artwork pinned by the sealed layout compiler. This builder produces bytes and
receipts in memory; it never selects a runtime destination or opens the game.
"""
from hashlib import sha256

from galar_g03_first_mine_pages import MAPS, ACTORS, PAIR, compose

RESERVATIONS={
    "r03":"galar:swsh:route_03",
    "mine":"galar:swsh:galar_mine",
    "r04":"galar:swsh:route_04",
    "turffield":"galar:swsh:turffield",
}

def assemble(*,ctx,pages,probe,actor_probe,raw,roles,archive,actors,
             registry,live_ids,files_for_new_ids,fixed_targets,pbs_targets,staged_actor_subset=False):
    """Return (new_bodies, receipt) without mutating installed maps or tilesets."""
    check=ctx.check
    check(set(raw)==set(roles)==set(archive)==set(MAPS),"missing exact approved G03 role")
    active={int(v) for v in live_ids}
    dormant={MAPS[k] for k in RESERVATIONS}
    check(not (dormant & (active | set(files_for_new_ids) | set(fixed_targets) | set(pbs_targets))),
          "cannot assign G03 candidate over an installed map or inbound reference")
    for role,regkey in RESERVATIONS.items():
        row=registry["maps"].get(regkey)
        check(row and (row["owner"],row["state"],row["id"])==("galar","reserved",MAPS[role]),
              "reserved map owner/ID changed: "+role)
    check(len(set(MAPS.values()))==len(MAPS) and archive["city"]["id"]==7002,
          "G03 source must extend the native city role, not allocate another")
    role_by_eid={spec[1]:spec[0] for spec in PAIR.values()}
    role_by_eid.update({eid:role for role,eid in ACTORS.values()})
    check(len(role_by_eid)==len(PAIR)+len(ACTORS),"authored G03 event IDs must be unique")
    assigned=compose(pages,check,probe,actor_probe,raw,roles,archive,actors,
                     staged_actor_subset=staged_actor_subset)
    bodies={}
    receipts={}
    for role,body in raw.items():
        old=ctx.loads(body).attrs
        new=assigned[role]
        check(not (set(old["@events"]) & set(new)),
              "an authenticated event slot is already occupied: "+role)
        check(role=="city" or not old["@events"],"unexpected new-map event before overlay: "+role)
        check(role=="city" or not old["@encounter_list"],
              "G03 dry-route bake must precede encounter activation: "+role)
        # The trusted page merger may only add these native events. Verify
        # the embedded tables and existing pages retain exact decoded values.
        added=bodies[role]=pages.mount_only_pages(body,new)
        final=ctx.loads(added).attrs
        check(set(final["@events"])==set(old["@events"])|set(new),"bad merged event ownership: "+role)
        check(all(final["@events"][k]==v for k,v in old["@events"].items()),
              "existing event mutated: "+role)
        check({k:v for k,v in final.items() if k!="@events"}==
              {k:v for k,v in old.items() if k!="@events"},"map geometry/catalog changed: "+role)
        receipts[role]={"id":MAPS[role],"original_sha256":sha256(body).hexdigest(),
                        "native_candidate_sha256":sha256(added).hexdigest(),
                        "authored_events":sorted(new),"map_mount_attempted":False}
    return bodies,{"schema":1,"rooms":receipts,"native":False,"installer":False,"encounters_enabled":False}
