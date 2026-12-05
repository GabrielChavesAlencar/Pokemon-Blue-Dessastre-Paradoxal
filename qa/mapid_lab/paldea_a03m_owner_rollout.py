"""Offline admission audit; it cannot authorize a title request or return a runtime fallback."""
from hashlib import sha256
import re

import paldea_a03l_player_home_native_stage as house
import paldea_a03k_player_home_approaches as approach

cabo=house.cabo
MARKER="MAPID_PALDEA_A03M_NATIVE_HOME_FALLBACK_CANDIDATE_OWNER_CLOSED_OK"
REGION="PALDEA"
CANDIDATE=(8027,26,24,8)   # actual exterior -> downstairs arrival in A03l, not seeded (9,6)
POSE_SOURCE_EVENT=404
CENTER=(8001,27,11,8)
# GitHub artifact digests bind these to the exact hosted run uploads, not
# to installed rxdata hashes or an assertion of present regional ownership.
PINS={
 "home_roundtrip":{
   "run":47508015820,"job":145636628357,"head":"54faae5b17b91263f06c96401c2318107769497d",
   "branch":"qa/mapid-paldea-a03l-player-home-native-draft",
   "artifact":15927542902,"artifact_digest":"9d3bf9e5720ee8656b9a0dacebf76ffc0cd72028f966d46ab61464a437876353",
   "log_marker":"MAPID_PALDEA_A03L_HOME_NATIVE_ROUNDTRIP_NO_OWNER_OK",
   "counts":{"steps":106,"transfers":4,"cold_refusals":6,"save_writes":0},
   "scope":"home_geometry_and_native_traversal_no_region_start_or_checkpoint",
 },
 "nurse_healing":{
   "run":47383173352,"job":145216411563,"head":"2f844c53ee0e180a316be1db4c6fa7d6caf1cc3c",
   "branch":"qa/mapid-pilot-paldea-cabo-poco",
   "artifact":15865600687,"artifact_digest":"7726f9deafdf7ecb49202b724aa97e60de6ecef6add6a516589ce0b3aa037c9c",
   "log_marker":"MAPID_PALDEA_A04R_NEMONA_RETURN_FREE_NURSE_OK",
   "counts":{"steps":104,"transfers":2,"spent_pp_restored":2,"save_writes":0},
   "scope":"native_service_does_not_record_a_checkpoint",
 },
}
REQUIRED={
 "compiled_region_profile": "owner manifest for actual authored installed maps; no home/QA marker alone",
 "genuine_new_game": "actual title/native Game.start_new prioritizes physical start at bedroom without touching loaded saves",
 "physical_prologue": "mother, stairs, director visit, outdoor starter, first encounters and progression preserve real prerequisites",
 "home_local_fallback": "verify chosen dry landing on same installed build, no checkpoint/door/intro auto-retrigger",
 "nurse_owned_checkpoint": "native registration only after accepted nurse at exact Los Platos map, validated region and pose; refusal leaves it unchanged",
 "stock_blackout_evidence": "Following + Blue guards kept, real field battle defeat verifies correct same-region landing",
}
FORBIDDEN={"current","initial","paldea_owner_verified","region_owner_created","paldea_enabled",
           "safe_fallback_certified","fallback","started","installed","available","runtime_record","writes_save"}


def evidence(rows,home_pos,center_pos):
    cabo.need(type(rows) is dict and rows==PINS,"proof inputs changed or do not match pinned hosted receipts")
    cabo.need(type(home_pos) is tuple and home_pos==CANDIDATE and type(center_pos) is tuple and center_pos==CENTER,
              "wrong or foreign proposed recovery anchor")
    for record in rows.values():
        cabo.need(not FORBIDDEN & record.keys(),"offline proof cannot create an authority or checkpoint record")


def assert_closed_runtime(regionstart,respawn,site):
    requests=regionstart.split("  def self.request_initial(region)",1)
    cabo.need(len(requests)==2 and
              'return false unless %w[DECADES KANTO JOHTO HOENN SINNOH].include?(region)' in requests[1].split("\n  end",1)[0],
              "region title admission changed")
    cabo.need('when "PALDEA"' not in regionstart and
              'def self.prepare_regional_story(region)' in regionstart and
              '$PokemonGlobal.blue_regions = BlueRegions.new_state(region)' in regionstart and
              'spawn = case region' in regionstart and
              'region = "DECADES" unless region == "DECADES" || spawn' in regionstart,
              "regional owner lifecycle differs from the closed baseline")
    match=re.search(r"^\s*REGIONS\s*=\s*%w\[([^\]]+)\]",respawn,re.M)
    cabo.need(match and set(match.group(1).split())=={"DECADES","KANTO","JOHTO","HOENN","SINNOH"}
              and 'def self.before_blackout!' in respawn and 'BlueRegionalRespawn.before_blackout!' in respawn
              and 'return unless valid?(candidate)' in respawn and 'region_map?(current, native[0])' in respawn,
              "stock regional checkpoint ownership or failure boundary changed")
    cabo.need(site["regions"]["PALDEA"]["status"]=="planned","Paldea catalog must remain closed")


def report(rows,registry,catalog,outer,inside_receipt,outside_receipt,regionstart,respawn,site,
           *,home_pos=CANDIDATE,center_pos=CENTER):
    evidence(rows,home_pos,center_pos)
    assert_closed_runtime(regionstart,respawn,site)
    hp,prio,op=approach.exact_pass(inside_receipt,outside_receipt)
    home_raw,source=house.home.compose(registry,catalog,outer,hp,prio)
    terrain=house.home.geometry()
    audit=approach.audit(outer,terrain,hp,prio,cabo.layout(outer),op)
    port=house.channels()[POSE_SOURCE_EVENT]
    cabo.need(port[0]==8000 and tuple(port[6:10])==home_pos and port[4:6]==[10,11] and
              source["map_sha256"]==approach.PINS[8027]==sha256(home_raw).hexdigest(),
              "proposed local landing is not witnessed by actual house entry")
    mid,x,y,face=home_pos
    cap=house.home.CAPS["front_door"]
    cabo.need(mid==house.home.MAP_ID and (x,y)==house.home.DOWN["entryway"] and (x,y)!=cap and face==8 and
              approach.walk.closed(terrain,house.home.W,house.home.H,hp,cap)
              and approach.walk.leg(terrain,house.home.W,house.home.H,hp,((x,y),(x,y-1)))==[8]
              and audit["steps"]==106 and audit["live_transfers"]==0,
              "home candidate fails dry release or would retrigger its door")
    nurse=[r for r in catalog["maps"] if r["id"]==CENTER[0]]
    cabo.need(len(nurse)==1 and nurse[0]["key"]=="paldea:sv:los_platos"
              and nurse[0]["state"]=="reference_only","unknown or already active nurse destination")
    home_obj=cabo.loads(home_raw).attrs
    cold=cabo.loads(house.overlay(home_raw,mid)).attrs
    cabo.need(not home_obj["@events"] and all((ev.attrs["@x"],ev.attrs["@y"])!=(x,y)
              and ev.attrs["@pages"][0].attrs["@trigger"]==0 for ev in cold["@events"].values()),
              "the fallback candidate conflicts with scratch events")
    return {"marker":MARKER,"region":REGION,"proof_scope":"offline_rollout_boundary",
            "design_home_candidate_only":list(home_pos),"boot_seed_not_a_recovery_pose":[8027,9,6],
            "los_platos_candidate_after_acceptance_only":list(center_pos),"proved_receipts":rows,
            "required_before_activation":list(REQUIRED),"runtime_admitted":False,
            "native_paldea_owner_proved":False,"real_blackout_proved":False,"writes":0}
