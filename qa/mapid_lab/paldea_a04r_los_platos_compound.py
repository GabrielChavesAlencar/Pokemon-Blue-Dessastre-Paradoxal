"""A04r scratch-only composition: A04o travel/Nemona + A04p nurse, no extra route."""
from copy import deepcopy
import hashlib

import paldea_a04p_los_platos_center as heal
import paldea_a04o_nemona_los_platos as route
import paldea_cabo_poco as cabo

MARKER="MAPID_PALDEA_A04R_ROADS_PLUS_NURSE_SOURCE"
NATIVE_MARKER="MAPID_PALDEA_A04R_NEMONA_RETURN_FREE_NURSE_OK"
A04O=(47378489427,15863716765)
A04P=(47381497323,15862533821)
TOWN_ID=8001
ROAD_KEYS={1,2,3}
NURSE_KEYS={201}
HEAL_SPRITE=heal.ASSET["path"]

def accept_proofs(walk,nurse):
    cabo.need(walk.get("marker")==route.battle.ROAD_MARKER and
        walk.get("route")==dict(marker=route.battle.ROAD_MARKER,native_steps=104,physical_touch_transfers=2,
                                 blocked_gate_attempts=2,return_to=[8001,27,11]) and
        walk.get("compiled_maps_preserved")==385 and walk.get("save_files_written")==0 and
        walk.get("campaign_advanced") is False and walk.get("external_portals_activated")==0 and
        walk.get("permanent_rewards_awarded") is False and walk.get("campaign_starter_integrated") is False,
        "wrong prior native Los Platos Nemona roundtrip")
    b=walk.get("native_battles",[])
    cabo.need(len(b)==1 and b[0].get("case")=="fuecoco_win" and b[0].get("native_decision")==1 and
        b[0].get("commands")==2 and b[0].get("tera")=="PAWMI_ELECTRIC" and b[0].get("wallet_restored") is True and
        b[0].get("second_touch_replayed") is False and b[0].get("gate_closed_before_and_after") is True,
        "block any stale Nemona, payout, Tera, or road witness")
    cabo.need(nurse.get("marker")=="MAPID_PALDEA_A04P_NATIVE_FREE_HP_STATUS_PP_OK" and
        nurse.get("maps_protected")==385 and nurse.get("physical_steps")==159 and nurse.get("blocked_road_caps")==3
        and nurse.get("real_declines")==1 and nurse.get("real_accepts")==2 and nurse.get("recovered_party_members")==2
        and nurse.get("healed_hp_status_pp") is True and nurse.get("fainted_member_revived") is True
        and nurse.get("installed_external_links")==nurse.get("saves_written")==0 and
        nurse.get("other_service_activated") is False and nurse.get("altered_wallet_bag_or_respawn") is False
        and nurse.get("source",{}).get("assets_verified")==heal.ASSET,"wrong prior native nurse scope")

def merge_town(roundtrip,standalone,edges):
    old=cabo.loads(roundtrip)
    original=deepcopy(old.attrs)
    doors=old.attrs["@events"]
    addition=cabo.loads(standalone).attrs["@events"]
    cabo.need(set(doors)==ROAD_KEYS and set(addition)==NURSE_KEYS and not (addition.keys()&doors.keys()),
              "existing Los Platos roads or nurse owner collide")
    directions=[e for e in edges if e["source"]==TOWN_ID]
    cabo.need(len(directions)==3 and {e["event_id"] for e in directions}==ROAD_KEYS and
        all(e["destination"]==8012 for e in directions),"unexpected prior road handoff")
    for spec in directions:
        route.roads.verify_event(doors[spec["event_id"]],spec)
    nurse=addition[heal.LOCAL_EVENT]
    heal.verify_nurse(nurse)
    cabo.need(all([nurse.attrs["@x"],nurse.attrs["@y"]]!=spec["cap"] and
                  list(heal.FRONT)!=spec["cap"] for spec in directions),"counter competes with a road trigger")
    old.attrs["@events"]={**doors,heal.LOCAL_EVENT:nurse}
    merged=cabo.serialize(old,heal.EVENT_CLASSES)
    readback=cabo.loads(merged).attrs
    cabo.need({k:v for k,v in readback.items() if k!="@events"}=={k:v for k,v in original.items() if k!="@events"}
        and readback["@events"]=={**original["@events"],heal.LOCAL_EVENT:nurse},"road bytes/terrain/actors changed")
    return merged

def compose(read_file,mode,prior_battle,prior_roads,prior_heal):
    accept_proofs(prior_roads,prior_heal)
    old,walk_plan=route.compose(read_file,mode,prior_battle)
    isolated,heal_plan=heal.compose(read_file,mode,*heal.local_inputs(),read_file(HEAL_SPRITE))
    cabo.need(walk_plan["route"]["town_seed"]==list(heal.FRONT) and
        walk_plan["route"]["closed_cap_attempt"]==[8,28,1] and walk_plan["route"]["warps"]==2,
        "candidate does not end at the authorized counter or preserve the Mesagoza gate")
    edges=route.roads.plan(route.roads.closed.verify(read_file,mode,*route.roads.closed.local_inputs()))
    new={**old,route.TOWN:merge_town(old[route.TOWN],isolated[heal.PATH],edges)}
    cabo.need(set(new)==set(old) and new[route.AREA]==old[route.AREA] and
        new[route.roads.INDEX]==old[route.roads.INDEX],"Area One, MapInfos or protected maps drifted")
    fingerprint=hashlib.sha256(new[route.TOWN]).hexdigest()
    if mode=="source":
        cabo.need(fingerprint=="e02132d2255093573754c861cb1f121f97d8e9b02bcf1a8db38441a298e66d94","exact merged source town bytes drifted")
    return new,dict(**walk_plan,nurse_counter=heal_plan,base_native_runs=[A04O,A04P],
        exact_local_map8001_events=[1,2,3,201],nurse_marker=MARKER,
        town_sha256=fingerprint)
