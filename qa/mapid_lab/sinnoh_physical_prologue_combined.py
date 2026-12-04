"""Compose selected Sinnoh candidate overlays together, in memory only."""
import hashlib
import json
from pathlib import Path
import sys

from sinnoh_physical_prologue_crosswalk import loads,need
from sinnoh_physical_prologue_evidence import load
from sinnoh_lab_authored_stage import serialize
from build_johto_events import EVENT_CLASSES
from sinnoh_physical_prologue_terrain import run
from sinnoh_physical_prologue_home import check_and_report as home
from sinnoh_physical_prologue_scene import bind as verity

HEAD="refs/heads/qa/mapid-sinnoh-physical-prologue-combined"
MARKER="MAPID_SINNOH_PHYSICAL_PROLOGUE_COMBINED_QA_ONLY"
HOME={"SN_NPC_MOTHER","SN_NPC_BARRY_INTRO"}
LAKE={"SN_NPC_ROWAN_BRIEFCASE"}
BALLS={"SN_BALL_TURTWIG","SN_BALL_CHIMCHAR","SN_BALL_PIPLUP"}
ENTRY={"SN_LAKEFRONT_TO_LAKE_1","SN_LAKEFRONT_TO_LAKE_2"}
EXPECTED_MAPS={3000,3001,3002,3003,3005,3009}


def combine_maps(stage,terrain,h_maps,l_maps,*,bedroom_candidate):
    need(tuple(bedroom_candidate)==(3000,9,8),"bedroom geometry candidate changed")
    need(set(h_maps).isdisjoint(l_maps) and set(h_maps)|set(l_maps)==EXPECTED_MAPS,
         "unexpected or shared map during combined composition")
    result={}
    overlay={}
    seen=set()
    count_portals=0
    for mid, raw in sorted((h_maps|l_maps).items()):
        m=loads(raw)
        for eid,e in m.attrs["@events"].items():
            name=e.attrs["@name"].decode("ascii")
            need(name not in seen and e.attrs["@id"]==eid,"duplicate combined event identity")
            seen.add(name)
            page,=e.attrs["@pages"]
            commands=page.attrs["@list"]
            if name in HOME|LAKE|BALLS:
                need(page.attrs["@trigger"]==0 and commands[0].attrs["@code"]==355,"actor is not action")
                original=commands[0].attrs["@parameters"][0]
                if name in HOME:
                    expected=f'BlueMapIDSinnohPrologueHomeDraft.contact("{name}", @event_id)'.encode("ascii")
                elif name in LAKE:
                    expected=b"BlueMapIDSinnohPrologueDraft.rowan_contact(@event_id)"
                else:
                    expected=f'BlueMapIDSinnohPrologueDraft.ball_contact("{name}", @event_id)'.encode("ascii")
                need(original==expected,"standalone action not exact")
                method="ball" if name in BALLS else "actor"
                commands[0].attrs["@parameters"][0]=f'BlueMapIDSinnohPrologueQA.{method}("{name}", @event_id)'.encode("ascii")
            elif name in ENTRY:
                need(page.attrs["@trigger"]==1 and commands[0].attrs["@code"]==111
                     and commands[0].attrs["@parameters"]==[12,b"defined?(BlueMapIDSinnohPrologueDraft) && BlueMapIDSinnohPrologueDraft.lake_entry_allowed?"],
                     "Lake entry is not source-gated touch")
                commands[0].attrs["@parameters"]=[12,b"defined?(BlueMapIDSinnohPrologueQA) && BlueMapIDSinnohPrologueQA.lake_entry_allowed?"]
                count_portals+=1
            else:
                need(commands[0].attrs["@code"]==201 and page.attrs["@trigger"]==1,
                     "unexpected callback in a return/house touch")
                count_portals+=1
        new=serialize(m,EVENT_CLASSES)
        need(loads(new)==m,"combined overlay differs after roundtrip")
        frozen=loads(new)
        frozen.attrs["@events"]={}
        base=stage/f"Data/Map{mid}.rxdata"
        result[mid]=hashlib.sha256(new).hexdigest()
        overlay[f"Data/Map{mid}.rxdata"]=new
        need(serialize(frozen)==base.read_bytes(),"combined event rewrite touched terrain")
    need(len(seen)==16 and count_portals==10 and HOME|LAKE|BALLS|ENTRY<=seen,
         "unexpected combined scene census")
    connections=[row["edge"] for row in terrain["open_seam_candidates"]]
    need(connections==[[3002,"N",2,3004,"S",0],[3009,"E",0,3004,"W",4]],
         "combined needs exact two allowed continuous connections only")
    summary={"marker":MARKER,"scope":"disposable exact scene composition only",
             "maps_touched":sorted(EXPECTED_MAPS),"terrain_unchanged":True,
             "untouched_terrain_link":3004,"overlay_hashes":result,
             "start_candidate":[*bedroom_candidate,2],
             "connections_candidates":connections,"runtime_module":"BlueMapIDSinnohPrologueQA",
             "callback_order":["mother","barry_intro","rowan_briefcase"],
             "action_triggers":6,"touch_triggers":10,"native_events_verified":0,
             "grant_provider":False,"install_approval":False,
             "client_files_written":0, "saves_touched":0}
    return summary,overlay,connections


def build(stage,report_dir,terrain,auth):
    h,h_maps=home(stage,report_dir,terrain,auth,emit=False)
    l,l_maps=verity(stage,report_dir,terrain,auth,emit=False)
    need(json.loads(json.dumps(h))==load(report_dir/"sinnoh-physical-home-only.json"),"house proof drift")
    need(json.loads(json.dumps(l))==load(report_dir/"sinnoh-physical-scene-only.json"),"Verity proof drift")
    summary,overlay,connections=combine_maps(stage,terrain,h_maps,l_maps,bedroom_candidate=h["bedroom_candidate"])
    with (report_dir.parent/"sinnoh-physical-combined-only.json").open("x",encoding="utf8") as f:
        json.dump(summary,f,indent=2,sort_keys=True);f.write("\n")
    print(MARKER,"maps=6 preserved_route201=1 entrance_candidates=2 action=6 touch=10 grants=0 native=0 installed=0")
    return summary,overlay,connections


if __name__=="__main__":
    run(Path(sys.argv[1]),expected_ref=HEAD,after_audit=build)
