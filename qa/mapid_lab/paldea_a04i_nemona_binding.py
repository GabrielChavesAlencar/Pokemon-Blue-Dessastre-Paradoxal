"""Plan an isolated Nemona binding; never produce events or copy sprites."""
import hashlib
from copy import deepcopy

import paldea_a04h_nemona_scene_source as story
import paldea_a04i_nemona_provenance as provenance
import paldea_a04f_gate_services as handoff
import paldea_a04_reciprocal_scratch as tools

SPEC="paldea_a04i_nemona_binding.json"
FROZEN={"schema":"blue-mapid-paldea-a04i-nemona-binding-source-v1","purpose":"detached_pending_native_scene","map":8012,"map_pin":"4193f2da006d8e75637568c2b47090e5fe70c9e2523afe86dd059dc29fcf8fd0","role":"Nemona second battle (not Champion rematch)","player_point":[28,2],"player_facing_after_actor_approach":2,"candidate_actor_steps":[[28,5],[28,4],[28,3]],"actor_facing":8,"gate_approach":[28,1],"closed_gate":[28,0],"player_action_or_touch_condition":None,"story_receipt":None,"mount_scene":False}
MARKER="MAPID_PALDEA_A04I_AUTHORED_NEMONA_POSE_SCRATCH_OK"


def inspect(spec,report,nemona,gate):
    story.inspect(nemona,gate)
    want=dict(marker=provenance.MARKER,commit=provenance.LOCKED["commit"],
         verified_roles=provenance.LOCKED["assets"],files_written=0,images_redistributed=0,
         battle_or_overworld_actor_activated=False,license_inferred=False)
    provenance.need(report==want and spec==FROZEN,"unverified assets, mutable battle scope or occupied actor tile")
    provenance.need(spec["player_point"] not in spec["candidate_actor_steps"] and
         not any(s in spec["candidate_actor_steps"] for s in (spec["gate_approach"],spec["closed_gate"])),
         "authored approach collides with the player or gate")
    return dict(overworld_sprite_stem="NPC_SV_Nemona",portrait_stem="PALDEAN_SV_NEMONA",
         trainer_type_token="PALDEAN_SV_NEMONA",animation_grid=(4,4),frame_px=(64,64),
         scope="authored_pose_candidate_not_live",placeholder=None)


def audit_pose(read_file,mode,spec,report,nemona,gate,area,registry,catalog):
    plan=inspect(spec,report,nemona,gate)
    data,_=handoff.closed.area.prepare(read_file,mode,area,registry,catalog)
    raw=data["Data/Map8012.rxdata"]
    m,shape,cells=tools.engine.unpack_map(raw)
    normalized=deepcopy(m)
    normalized.attrs["@tileset_id"]=1
    provenance.need(hashlib.sha256(tools.serialize(normalized)).hexdigest()==spec["map_pin"] and
         m.attrs["@events"]=={},"gate substrate drifted or already has events")
    _,_,passage,_=handoff.cabo.anchor_pallet(read_file,mode,expected_open_id=8012)
    hero=tuple(spec["player_point"])
    sh=tools.flood(cells,shape,passage,hero)
    provenance.need(tuple(spec["gate_approach"]) in sh and (40,8) in sh and (28,50) not in sh,
         "scene escaped the closed upper sector")
    actors=[tuple(p) for p in spec["candidate_actor_steps"]]
    for a,b in zip(actors,actors[1:]):
        provenance.need(a in sh and b in sh and tools.engine.can_step(cells,shape,passage,a,8)
              and tools.direction(a,b)==8,"authored Nemona walk steps not navigable")
    provenance.need(tools.direction(actors[-1],hero)==spec["actor_facing"] and
         tools.direction(hero,actors[-1])==spec["player_facing_after_actor_approach"] and
         not tools.engine.can_step(cells,shape,passage,spec["gate_approach"],8),
         "unverified actor position, facing, or gate no longer locked")
    return dict(marker=MARKER,provenance=plan,files_written=0,new_events=0,new_transfers=0,
         native_pose_or_battle_tested=False,scene_active=False)


def local_inputs():
    return [handoff.cabo.json_read(handoff.cabo.HERE/n) for n in (SPEC,story.SPEC,handoff.SPEC,
        "paldea_area_one_layout.json","extended_registry.json","paldea_lab_candidate.json")]
