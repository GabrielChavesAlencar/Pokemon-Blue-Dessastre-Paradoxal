"""A04o: compose the verified internal Paldea road and second Nemona event in memory.
No write/staging/activation entry point. Mesagoza remains blocked.
"""
from collections import deque
from copy import deepcopy
import hashlib

import paldea_a04_reciprocal_scratch as roads
import paldea_a04k_nemona_detached as scene
import paldea_nemona_fight_native as battle
import paldea_a04i_nemona_provenance as provenance
import paldea_cabo_poco as cabo

MARKER="MAPID_PALDEA_A04O_NEMONA_FROM_LOS_PLATOS_COMPOSED_ONLY"
A04D=(47322028897,"c299e183","MAPID_PALDEA_A04_NATIVE_SIX_TOUCH_ROUNDTRIP_OK")
A04N=(47375784274,15861903874,"ef3b03340919e825e2d697f5af972699368c950b",
      "MAPID_PALDEA_A04N_NEMONA_NATIVE_REAL_WIN_LOSS_TERA_GATE_CLOSED_OK")
EXACT_WITNESS=[
    ("fuecoco_win",1,2,"PAWMI_ELECTRIC",270),
    ("quaxly_loss",2,2,"PAWMI_ELECTRIC",-40),
    ("sprigatito_win",1,2,"PAWMI_ELECTRIC",270),
]
AREA_ID=8012
TOWN_ID=8001
AREA="Data/Map8012.rxdata"
TOWN="Data/Map8001.rxdata"
TOWN_CENTER=(27,11)
ACTOR_SPAWN=(28,5)
ACTOR_END=(28,3)
TOUCH_AT=(28,2)
BEFORE_TOUCH=(28,1)
MESAGOZA_CAP=(28,0)
NORTH_ROLE="north_road"
ROUTE_SEGMENTS=(16,34,33,16)
SOURCE_HASHES={
    "Data/Map8001.rxdata":"e23864e81675e06d5d9fe2e7f84363366c8865081b1612471ba0a91f5eb4e377",
    "Data/Map8012.rxdata":"ca4b1a2c2f41c3e7e661d378f2976f1737b2c9b9b0f90a72d73143652d63bdf9",
}
AREA_LOCAL_IDS={1:101,2:102,3:103}   # Events, not regional MapIDs.

def accept_prior_battle_proof(proof):
    cases=proof.get("native_battles",[])
    cabo.need(proof.get("marker")==A04N[3] and proof.get("compiled_maps_preserved")==385
        and proof.get("save_files_written")==proof.get("portals_activated")==0
        and proof.get("campaign_advanced") is False and proof.get("permanent_rewards_awarded") is False
        and proof.get("same_exact_native_actor") is True and proof.get("official_rules_pins")==battle.roster_native.ARCHIVE_LOCK
        and [(c.get("case"),c.get("native_decision"),c.get("commands"),c.get("tera"),c.get("volatile_journey_payout"))
             for c in cases]==EXACT_WITNESS
        and all(c.get("wallet_restored") is True and c.get("second_touch_replayed") is False and
                c.get("gate_closed_before_and_after") is True for c in cases),
        "no exact A04n proof for this rehearsal")
    cabo.need(proof.get("verified_sprite_hashes")==
        {c["role"]:c["sha256"] for c in provenance.LOCKED["assets"]},"A04n used different assets")

def least_steps(raw,passage,start,goal,skip):
    _,shape,tiles=roads.engine.unpack_map(raw)
    start,goal=tuple(start),tuple(goal)
    cabo.need(start not in skip and goal not in skip,"path seed or end is reserved")
    seen={start:[]}
    queue=deque([start])
    while queue:
        pos=queue.popleft()
        if pos==goal:
            return seen[pos]
        x,y=pos
        for d,(dx,dy,*_) in roads.engine.MASK.items():
            dist=x+dx,y+dy
            if dist not in seen and dist not in skip and roads.engine.can_step(tiles,shape,passage,pos,d):
                seen[dist]=seen[pos]+[[d,*dist]]
                queue.append(dist)
    raise ValueError(f"no physically reachable rehearsal path from {start} to {goal}")

def merge_area(roads_map,actor_map,edges):
    world=cabo.loads(roads_map)
    onroad=world.attrs["@events"]
    authored=cabo.loads(actor_map).attrs["@events"]
    cabo.need(set(onroad)==set(AREA_LOCAL_IDS) and set(authored)=={scene.ACTOR,scene.TOUCH},
              "ambiguous authored event ownership")
    original_fields={k:v for k,v in world.attrs.items() if k!="@events"}
    final=deepcopy(authored)
    retained=[]
    for edge in edges:
        candidate=deepcopy(edge)
        if edge["source"]==AREA_ID:
            i=edge["event_id"]
            roads.verify_event(onroad[i],edge)
            eid=AREA_LOCAL_IDS[i]
            obj=deepcopy(onroad[i])
            obj.attrs["@id"]=eid
            cabo.need(eid not in final,"local event key collision")
            final[eid]=obj
            candidate["event_id"]=eid
        retained.append(candidate)
    world.attrs["@events"]=final
    out=cabo.serialize(world,roads.engine.EVENT_CLASSES)
    verified=cabo.loads(out).attrs
    cabo.need({k:v for k,v in verified.items() if k!="@events"}==original_fields and
        set(verified["@events"])=={scene.ACTOR,scene.TOUCH,*AREA_LOCAL_IDS.values()},
        "roads terrain or local event ownership changed")
    cabo.need(all(verified["@events"][i]==authored[i] for i in authored),"A04n actor or battle changed")
    joins=[edge for edge in retained if edge["source"]==AREA_ID]
    cabo.need(len(joins)==3,"incorrect count of Area One transfer entries")
    for edge in joins:
        roads.verify_event(verified["@events"][edge["event_id"]],edge)
    return out,retained

def route(maps,passage,edges):
    north=[e for e in edges if e["role"]==NORTH_ROLE]
    cabo.need(len(north)==2,"the exact paired north road is absent")
    from_town=next(e for e in north if e["source"]==TOWN_ID)
    back=next(e for e in north if e["source"]==AREA_ID)
    town_skip={tuple(e["cap"]) for e in edges if e["source"]==TOWN_ID}
    area_skip={tuple(e["cap"]) for e in edges if e["source"]==AREA_ID}
    town_out=least_steps(maps[TOWN],passage,TOWN_CENTER,from_town["approach"],town_skip)
    pre=least_steps(maps[AREA],passage,from_town["arrival"],BEFORE_TOUCH,
                    area_skip|{TOUCH_AT,ACTOR_SPAWN,MESAGOZA_CAP})
    _,shape,tiles=roads.engine.unpack_map(maps[AREA])
    cabo.need(roads.engine.can_step(tiles,shape,passage,BEFORE_TOUCH,2) and
              not roads.engine.can_step(tiles,shape,passage,BEFORE_TOUCH,8),
              "cannot see faithful touch and still locked Mesagoza cap")
    post=least_steps(maps[AREA],passage,TOUCH_AT,back["approach"],
                     area_skip|{ACTOR_END,MESAGOZA_CAP})
    town_back=least_steps(maps[TOWN],passage,back["arrival"],TOWN_CENTER,town_skip)
    cabo.need(tuple(map(len,(town_out,pre,post,town_back)))==ROUTE_SEGMENTS,
              "bounded approach or return path drifted")
    return dict(town_seed=list(TOWN_CENTER),town_out=town_out,town_to_area=from_town,
        area_before_duel=pre,closed_cap_attempt=[8,*BEFORE_TOUCH],
        native_scene_touch=[2,*TOUCH_AT],area_after_duel=post,area_to_town=back,town_return=town_back,
        steps=sum(map(len,[town_out,pre,post,town_back]))+3,warps=2)

def compose(read_file,mode,prior_battle):
    accept_prior_battle_proof(prior_battle)
    pose,story,gate,area,reg,catalog=scene.local_inputs()
    contract=provenance.LOCKED
    signed_assets=dict(marker=provenance.MARKER,commit=contract["commit"],verified_roles=contract["assets"],
        files_written=0,images_redistributed=0,battle_or_overworld_actor_activated=False,license_inferred=False)
    roads_maps,rproof=roads.prepare(read_file,mode,*roads.closed.local_inputs())
    closed_actor,_=scene.compose(read_file,mode,pose,signed_assets,story,gate,area,reg,catalog)
    isolated_battle=battle.stage_events(closed_actor)
    mounted,edges=merge_area(roads_maps[AREA],isolated_battle,rproof["edges"])
    out={**roads_maps,AREA:mounted}
    cabo.need(out.get(TOWN)==roads_maps[TOWN] and out.get(roads.INDEX)==roads_maps[roads.INDEX],
              "Los Platos map, event local IDs or MapInfos rewritten")
    _,_,passage,_=cabo.anchor_pallet(read_file,mode)
    plan=route(out,passage,edges)
    hashes={n:hashlib.sha256(data).hexdigest() for n,data in sorted(out.items())}
    if mode=="source":
        cabo.need(all(hashes[name]==expected for name,expected in SOURCE_HASHES.items()),
                  "source-mode composed terrain and event bytes drifted")
    return out,dict(marker=MARKER,a04d=A04D,a04n=A04N,route=plan,
        existing_ext_caps=rproof["retained_external_caps"],
        verified_local_event_keys={TOWN_ID:[1,2,3],AREA_ID:[1,2,101,102,103]},
        hashes=hashes,
        historical_starter_authority_missing=True,files_written=0,game_running=False,
        campaign_installed=False,mesagoza_activated=False,services_activated=False)
