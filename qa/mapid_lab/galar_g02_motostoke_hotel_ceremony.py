"""Materialize a detached Motostoke hotel-and-ceremony story batch."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import galar_g02_south_land_seam_audit as dry
import galar_g02_sonia_native_pages as pages
import galar_budew_native_blueprint as hotel
import galar_g02_ceremony_room_pages as ceremony
import galar_g02_six_map_bundle as seams
from galar_g03_first_mine_materialize import dry_visual_actor

OPAQUE_QA={"city":7002,"lobby":7101,"budew":7102,"arena":7103}
EDGES=(("visit_lobby","city",7350,"lobby","leave_lobby"),
       ("leave_lobby","lobby",7351,"city","visit_lobby"),
       ("visit_budew","city",7352,"budew","leave_budew"),
       ("leave_budew","budew",7353,"city","visit_budew"))
OPP={2:8,4:6,6:4,8:2}
def sha(b):return sha256(b).hexdigest()
def ck(v,msg):
    if not v:raise ValueError(msg)

def stage(south,first,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.environ.get("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==tmp and not p.is_symlink()
       for p in (south,first,out)) and not out.exists(),"fresh hosted source candidate required")
    land=json.loads((south/"receipt.json").read_bytes())
    v=json.loads((first/"receipt.json").read_bytes())
    physical=first/"rooms"
    rooms=json.loads((physical/"receipt.json").read_bytes())["rooms"]
    raw={
       "city":(first/"Map7002.candidate.rxdata").read_bytes(),
       "lobby":(first/"lobby.candidate.rxdata").read_bytes(),
       "budew":(physical/"budew.rxdata").read_bytes(),
       "arena":(physical/"arena.rxdata").read_bytes()}
    ck([sha(raw[x]) for x in ("city","lobby","budew","arena")]==[v["city"]["candidate"],v["lobby"]["candidate"],
       rooms["budew"]["compiled_sha256"],rooms["arena"]["compiled_sha256"]] and not v["armed"],
       "old city or exact approved interior was replaced")
    ck(v["lobby"]["id"] is None and all(rooms[r]["map_id"] is None for r in ("lobby","budew","arena")),
       "scratch plans cannot allocate persistent IDs")
    reg=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    ck(not set(OPAQUE_QA.values())&{r["id"] for r in reg.values() if r["id"]!=OPAQUE_QA["city"]},
       "provisional room descriptor already claimed")
    m=dry.Plane(south/"city","city","city-candidate.rxdata",7002,land["maps"]["city"]["body"])
    def plane(k):
        return dry.Plane(physical,k,k+".rxdata",None,rooms[k]["compiled_sha256"])
    lobby=plane("lobby");inn=plane("budew")
    host={
      "visit_lobby":m.seat((64,13),(64,12)),
      "visit_budew":m.seat(hotel.CITY_HOTEL_APPROACH,hotel.CITY_HOTEL_CAP),
      "leave_lobby":lobby.seat(tuple(rooms["lobby"]["arrival_candidate"]),tuple(rooms["lobby"]["closed_cap"])),
      "leave_budew":inn.seat(hotel.HOTEL_DOOR_APPROACH,hotel.HOTEL_DOOR_CAP)}
    ck(all(host.values()),"one authored Motostoke exterior/room contact is not safe")
    upper=m.distances((55,16),[tuple(host[k]["action"]) for k in ("visit_lobby","visit_budew")])
    ck(all(tuple(host[k]["stand"]) in upper for k in ("visit_lobby","visit_budew")),"upper walk is obstructed")
    roles={k:dry.GO.loads((physical/(k+"-role.rxdata")).read_bytes())[1] for k in ("lobby","budew","arena")}
    authored=ceremony.pages_for(pages,ck,seams.check_cell,dry_visual_actor,
      {"motostoke_lobby":raw["lobby"],"motostoke_arena":raw["arena"]},
      {"motostoke_lobby":roles["lobby"],"motostoke_arena":roles["arena"]})
    events={"city":{},"lobby":authored["motostoke_lobby"],"arena":authored["motostoke_arena"],
      "budew":hotel.story_events(pages,ck,dry_visual_actor,raw["budew"],roles["budew"])}
    seats={}
    for key,role,id_,dest,back in EDGES:
        at,other=host[key],host[back]
        cond=("defined?(BlueGalarMotostokeEntry) && BlueGalarMotostokeEntry.active && "+
              f"BlueGalarMotostokeEntry.active.authorize!(:{key},self)").encode()
        landing=[OPAQUE_QA[dest],*other["stand"],OPP[other["face"]]]
        name="GALAR_MOTOSTOKE_ENTRY_"+key.upper()
        ck(id_ not in events[role],"duplicate signed door ID")
        events[role][id_]=pages.action(id_,*at["action"],name,
            [pages.cmd(111,0,12,cond),pages.cmd(201,1,0,*landing,0),pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
        seats[key]={"id":id_,"map":OPAQUE_QA[role],"reverse":back,"action":at["action"],
                    "stand":at["stand"],"face":at["face"],"target":landing}
    out.mkdir()
    added_count=Counter()
    report={}
    for key,s in raw.items():
        post=pages.mount_only_pages(s,events[key])
        mapp=dry.GO.loads(post)
        e=mapp.attrs["@events"]
        trigger=[(row.attrs["@x"],row.attrs["@y"]) for row in e.values()]
        ck(len(trigger)==len(set(trigger)),"a first-visit actor and doorway overlap in "+key)
        ck(not any(page.attrs["@trigger"] in (3,4) for eid in events[key] for page in e[eid].attrs["@pages"]),
           "story event would autorun without exact owner/action")
        added_count[key]=len(events[key])
        (out/(key+".candidate.rxdata")).write_bytes(post)
        report[key]=dict(qa_slot=OPAQUE_QA[key],allocated=False,base=sha(s),candidate=sha(post),
                         added=sorted(events[key]),existing=sorted(set(e)-events[key].keys()))
    ck(added_count=={"city":2,"lobby":2,"budew":7,"arena":3} and
       report["city"]["existing"]==[7336,7345,7346,7347,7348] and report["lobby"]["existing"]==[7349],
       "lost a previous lift, east exit or named contact")
    (out/"receipt.json").write_text(json.dumps(dict(cohort=report,city_entry_seats=seats,
      intro_required=True,arc_opens_after_registration=True,hotel_actions=6,ceremony_actions=4,
      route3_early_closed=True,outskirts_early_closed=True,allocated_roles=0,
      native=False,mounted=False,installer=False,has_qa_placeholder_art=True),sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G02_MOTOSTOKE_HOTEL_CEREMONY_STAGE_OK maps=4 entries=4 hotel_actors=6 ceremony=4 native=false armed=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
