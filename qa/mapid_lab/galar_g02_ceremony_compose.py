"""Join the signed opening ceremony room pages to detached Motostoke roles.

No Game.exe playback, stable MapInfos, Kabu, Taxi rides, or save writes.
"""
from hashlib import sha256
from galar_g02_ceremony_room_pages import ROOMS, pages_for

def assemble(*,ctx,pages,probe,actor_probe,raw,roles,pins,occupied,reserved,fixed,pbs):
    check=ctx.check
    arena=ROOMS["motostoke_arena"]
    check(arena not in (set(occupied)|set(reserved)|set(fixed)|set(pbs)),
          "opening arena candidate cannot replace a registered or referenced map")
    check(set(pins)==set(ROOMS)==set(raw)==set(roles),"missing approved or mounted ceremony cohort")
    event_sets={}
    for name,body in raw.items():
        check(sha256(body).hexdigest()==pins[name],"ceremony source digest differs: "+name)
        current=ctx.loads(body).attrs
        check(not current["@encounter_list"],"ceremony candidate cannot host wild encounters")
        event_sets[name]=current["@events"]
    check(not event_sets["motostoke_arena"],"unapproved existing arena event")
    staged=pages_for(pages,check,probe,actor_probe,raw,roles)
    output={}
    hashes={}
    for name,events in staged.items():
        old=event_sets[name]
        check(not (set(old)&set(events)),"ceremony event collides with lobby/registration")
        body=output[name]=pages.mount_only_pages(raw[name],events)
        doc=ctx.loads(body).attrs
        check(set(doc["@events"])==set(old)|set(events),"extra or missing ceremony events")
        check(all(doc["@events"][event]==row for event,row in old.items()),
              "old lobby event changed during ceremony overlay")
        check({k:v for k,v in doc.items() if k!="@events"}==
              {k:v for k,v in ctx.loads(raw[name]).attrs.items() if k!="@events"},
              "ceremony overlay changed the geometry or tile role")
        hashes[name]={"id":ROOMS[name],"pin":pins[name],"candidate_sha256":sha256(body).hexdigest(),
                      "events_added":sorted(events)}
    return output,{"schema":1,"cohort":hashes,"installer":False,"native":False,
                   "taxi_ride":False,"kabu_open":False}
