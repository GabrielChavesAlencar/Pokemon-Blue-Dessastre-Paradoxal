"""Read-only custody audit. Reconstruct pinned starting maps in memory; do not mount events."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from unova_route2_bw1_source import (
    AUTHOR, BRANCH, PROVEN, PROOF_RUN, ROOT, baseline, checked_module, exact_route, need,
)
from unova_bw1_xtransceiver_registry import blob
from server.ruby_marshal import loads
from scripts.regions.stage import serialize
from build_johto_events import EVENT_CLASSES, command, event_page, ruby
from author_sinnoh_playable_j10 import build_rxdata
import unova_original_opening as opening
from unova_windows_route2_native import CITY_SHA
from unova_windows_route2_proposal import GATE

OPENING_BLOB = "46e03c5cc48998d2c7c1e683eee064038c70ab9d"
WINDOWS_GIFT_SHA = "a82be4ca90d051d9b3e905f0239ff1c0e4b8b9e16feb38bb470cfe35f465c9d4"
HISTORY = "UNOVA_U07_"
SPECIES = ("SNIVY", "TEPIG", "OSHAWOTT")
CHAIN = tuple(HISTORY + s for s in ("STARTER_GIFT","BIANCA_FIRST_BATTLE","CHEREN_FIRST_BATTLE","MOM_XTRANSCEIVER"))
N_DONE = HISTORY + "N_FIRST_BATTLE"
PLASMA = HISTORY + "PLASMA_SPEECH"
CHOSEN = "UNOVA_BW1_CHOSEN_STARTER"

HANDLERS = {
    "bianca": ("un02_bianca_first_battle.rb", "ea7f010611079769cf78a546533201ac7ad9627c", "BlueUnovaFirstBianca"),
    "cheren": ("un02_cheren_first_battle.rb", "a750e3dd1890d472447e5f1279e6827cd502fd14", "BlueUnovaFirstCheren"),
    "mom": ("un02_mom_xtransceiver.rb", "c0d47f317b397f64b5ffd8f708290590e76f9b0a", "BlueUnovaMomXtransceiver"),
    "n": ("un02_n_first_battle.rb", "e116c9403e0fb1b6f20511cf4680e22eae61b405", "BlueUnovaFirstN"),
}
FACES = {2:(0,1), 4:(-1,0), 6:(1,0), 8:(0,-1)}


def sha(raw):
    return sha256(raw).hexdigest()


def pack(world):
    return serialize(world, EVENT_CLASSES)


def coords(evt):
    return (evt.attrs["@x"], evt.attrs["@y"])


def put(world, eid, at, title, page):
    events = world.attrs["@events"]
    need(eid == max(events, default=0) + 1 and at not in [coords(e) for e in events.values()],
         "candidate would displace an existing authored event")
    events[eid] = ruby("RPG::Event", id=eid, x=at[0], y=at[1], name=title, pages=[page])


def effect(world, eid):
    return world.attrs["@events"][eid].attrs["@pages"][0].attrs["@list"]


def shape(page, script):
    expected = {"@switch1_valid", "@switch2_valid", "@variable_valid", "@self_switch_valid"}
    condition = page.attrs["@condition"].attrs
    need({k for k in condition if k.endswith("_valid")} == expected and
         all(condition[k] is False for k in expected), "unexpected RMXP page switch or variable")
    need(page.attrs["@trigger"] == 0 and page.attrs["@through"] is False and
         page.attrs["@graphic"].attrs["@direction"] == 2 and
         [op.attrs["@code"] for op in page.attrs["@list"]] == [355, 0] and
         page.attrs["@list"][0].attrs["@parameters"] == [script.encode()],
         "not one physically facing Action event with the sole script")
    return {"activation": "ACTION", "page_switches": 0, "actor_faces": 2, "player_faces": 8}


def aims(approach, actor, direction):
    dx, dy = FACES.get(direction, (0, 0))
    return (approach[0] + dx, approach[1] + dy) == actor


def condition_yet(role, state):
    """Declarative cross-check only. Booleans in this fixture aren't native custody witnesses."""
    if type(state) is not dict or (role != "n" and state.get(CHOSEN) not in SPECIES):
        return False
    chain = {"bianca": (CHAIN[:1], CHAIN[1]), "cheren": (CHAIN[:2], CHAIN[2]),
             "mom": (CHAIN[:3], CHAIN[3]), "n": ((PLASMA,), N_DONE)}
    keys, completed = chain[role]
    return completed not in state and all(state.get(k) is True for k in keys)


def audit(author):
    sys.path.append(str(author/"qa/unova_campaign"))
    import un02_bianca_first_battle as bianca
    import un02_cheren_first_battle as cheren
    import un02_mom_xtransceiver as mom
    import un02_n_first_battle as n
    import un02_route2_passability as walk
    import un02_route2_draft as road
    import un02_bianca_mount as door
    for m in (bianca, cheren, mom, n, walk, road, door):
        checked_module(author, m)

    stock_sources = ("unova_original_opening.py", author/"scripts/regions/unova_original_opening.py")
    need(blob((ROOT/"scripts/regions"/stock_sources[0]).read_bytes()) ==
         blob(stock_sources[1].read_bytes()) == OPENING_BLOB, "opening source pin differs")
    _, tiles, palette_sig, slot = exact_route(author)
    need(slot == 213, "verified 993 opening palette slot differs")
    raw, manifest = opening.generate()
    need(manifest["tileset_sha256"] == palette_sig and
         all(sha(raw[v["file"]]) == v["sha256"] for v in manifest["maps"].values()),
         "generated preimage or palette drift")
    bases = {p:sha(data) for p,data in raw.items()}
    registry_raw = (ROOT/"qa/mapid_lab/unova_lab_candidate.json").read_bytes()
    candidate = json.loads(registry_raw)
    mids = {r["symbol"]:r["id"] for r in candidate["maps"] if r["source"] == "authored_opening"}
    need([mids[s] for s in (opening.BEDROOM, opening.HOUSE, opening.ACCUMULA)] == [4000,4001,4005] and
         len(baseline(ROOT) | {4078,4047}) == 993, "opening MapID/index scope drift")
    worlds = {}
    doors = []
    for symbol in (opening.BEDROOM, opening.HOUSE, opening.ACCUMULA):
        entry = manifest["maps"][symbol]
        world = loads(raw[entry["file"]])
        need(not world.attrs["@events"], "preimage has undisclosed events")
        world.attrs["@tileset_id"] = slot
        worlds[mids[symbol]] = world
        for eid, item in enumerate(entry["candidate_doors"], 1):
            mid = mids[item["destination"]]
            p = tuple(item["threshold"])
            dst = tuple(item["arrival"])
            warping = event_page(warp=(mid, *dst), touch=True)
            put(world, eid, p, f"Unova QA door {eid}".encode(), warping)
            doors.append((mids[symbol], eid, p, mid, dst))
    bedroom, foyer, city = (worlds[k] for k in (4000,4001,4005))
    need([d for d in doors if d[0] == 4000 or d[0] == 4001] ==
         [(4000,1,(15,3),4001,(4,4)), (4001,1,(3,4),4000,(14,3)), (4001,2,(11,13),4002,(7,9))],
         "known staircase or exit drift")
    rooted = {k:sha(pack(v)) for k,v in worlds.items()}
    base_room = deepcopy(bedroom)
    p = event_page(sprite="Object ball", script="BlueUnovaMapIDPhysicalGift.play")
    p.attrs["@direction_fix"] = True
    put(base_room, 2, (8,5), b"Presente inicial de Nuvema", p)
    need(effect(base_room, 1) == effect(bedroom, 1), "bedroom staircase changed")
    reconstructed_room = sha(pack(base_room))
    room_slots = []
    search = deepcopy(base_room)
    for candidate_slot in range(1, 2049):
        search.attrs["@tileset_id"] = candidate_slot
        if sha(pack(search)) == WINDOWS_GIFT_SHA:
            room_slots.append(candidate_slot)
    need(len(room_slots) <= 1, "ambiguous bedroom native digest")
    copy_city = deepcopy(city)
    apron = loads(build_rxdata({**road.proposed_city_only(),"tileset_id":slot}, raw["BlueOriginalOpening.png"]))
    walk.apply_north_apron(copy_city, apron)
    need(walk.cap_city_delta(city, copy_city) == 14 and door.touch(
        copy_city, road.CITY_THRESHOLD, 4047, road.SOUTH_LANDING, 8) == 3, "north base geometry drift")
    page = copy_city.attrs["@events"][3].attrs["@pages"][0]
    transfer, stop = page.attrs["@list"]
    transfer.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, GATE), transfer, command(412), stop]
    reconstructed_city = sha(pack(copy_city))
    city_slots = []
    search = deepcopy(copy_city)
    for candidate_slot in range(1, 2049):
        search.attrs["@tileset_id"] = candidate_slot
        if sha(pack(search)) == CITY_SHA:
            city_slots.append(candidate_slot)
    need(len(city_slots) <= 1, "ambiguous near-city native digest")

    created = [(4000,3,bianca.ACTOR,bianca.APPROACH,bianca.SPRITE,"bianca",base_room,[(8,6),(14,3)]),
               (4000,4,cheren.ACTOR,cheren.APPROACH,cheren.SPRITE,"cheren",base_room,[(8,6),(14,3)]),
               (4001,3,mom.ACTOR,mom.APPROACH,mom.ART,"mom",foyer,[(4,4),(11,12)]),
               (4005,4,n.ACTOR,n.APPROACH,n.ART,"n",copy_city,[(1,12),(24,9)])]
    plan = {}
    for mid,eid,actor,at,asset,role,world,arrivals in created:
        fn,pin,module = HANDLERS[role]
        source = (author/"qa/unova_campaign"/fn).read_bytes()
        require_heads = (
            f"module {module}".encode(), f"APPROACH = [{at[0]},{at[1]}].freeze".encode(),
            b"$game_player.direction==8")
        need(blob(source) == pin and all(anchor in source for anchor in require_heads),
             "exact actor or directional guard missing: " + role)
        need(actor not in arrivals and at not in arrivals and at not in walk.coordinates(world)
             and actor not in walk.coordinates(world) and all(walk.native_walkable(world,tiles,p) for p in (*arrivals,actor,at)),
             "real actor or Action tile overlaps a live doorway, event or wall: " + role)
        need(aims(at,actor,8) and not any(aims(at,actor,f) for f in (2,4,6)),
             "wrong-facing physical Action was admitted: " + role)
        # Model occupancy of all proposed actors, never insert them in any real or derived map file.
        local = deepcopy(world)
        for other_mid, other_id, other_actor, *rest in created:
            if other_mid == mid:
                local.attrs["@events"][other_id] = ruby("RPG::Event", id=other_id, x=other_actor[0], y=other_actor[1])
        need(set(local.attrs["@events"]) == set(range(1, (5 if mid in (4000,4005) else 4))),
             "projected event slots do not preserve existing IDs")
        distances = [walk.tile_path(local,tiles,p,at) for p in arrivals]
        need(all(type(d) is int and d>0 for d in distances), "unreachable authored Action tile: " + role)
        proposal = event_page(sprite=asset,script=module+".play")
        plan[role] = {"map":mid,"event_slot":eid,"already_in_native_993":role=="n",
                      "actor":actor,"approach":at,"arrival_paths":list(zip(arrivals,distances)),
                      **shape(proposal,module+".play")}

    state = {CHOSEN: "TEPIG", PLASMA: True, **dict.fromkeys(CHAIN, True)}
    for role, keys, done in (("bianca",CHAIN[:1],CHAIN[1]), ("cheren",CHAIN[:2],CHAIN[2]),
                             ("mom",CHAIN[:3],CHAIN[3]), ("n",(PLASMA,),N_DONE)):
        clean = {k:v for k,v in state.items() if k not in {done,N_DONE}}
        need(condition_yet(role, clean), "exact source history fixture refused")
        for k in keys:
            need(not condition_yet(role,{x:v for x,v in clean.items() if x != k}) and
                 all(not condition_yet(role,{**clean,k:fake}) for fake in (1,"true",False,None)),
                 "missing or fake historical flag admitted")
        need(not condition_yet(role,{**clean,done:True}), "duplicate completed custody admitted")
    require_descendant = subprocess.run(["git","--no-replace-objects","-C",str(ROOT),"merge-base","--is-ancestor",PROVEN,"HEAD"],
                                        check=False).returncode == 0
    need(require_descendant and bases == {p:sha(data) for p,data in raw.items()} and
         rooted == {k:sha(pack(v)) for k,v in worlds.items()} and
         registry_raw == (ROOT/"qa/mapid_lab/unova_lab_candidate.json").read_bytes(),
         "pinned base maps or index provenance changed")
    return {"plan":plan,"steps_are_offline_geometry":True,"base_map_hashes":rooted,
            "known_native_bedroom_with_gift_sha":WINDOWS_GIFT_SHA,"known_accumula_before_n_sha":CITY_SHA,
            "offline_bedroom_with_gift_sha":reconstructed_room,"offline_accumula_before_n_sha":reconstructed_city,
            "native_byte_matching_slots":{"bedroom":room_slots,"accumula":city_slots},
            "native_install_anchor_certified": False,
            "preimage_notes":"No native foyer hash receipt. Any empty byte slot list means the exact mounted room/city bytes cannot be authenticated from the fixture.",
            "source_palette_slot":slot,"native_proof_ref":[PROVEN,PROOF_RUN],
            "native_action_events_added":0,"map_or_event_write":False,"index_unchanged_993":True,
            "native_witnesses_created":0,"historical_flag_tests_only":True,
            "remains_unmounted":["Bianca bedroom","Cheren bedroom","Mom Xtransceiver"],
            "scope_note":"The N test formerly supplied Plasma Speech as fixture input, not proof of the whole upstream chain.",
            "release_blockers":["Mount genuine rival decisions and material native item receipt; bind intended event interpreter identity.",
             "Legacy authored Mom helper accepts a pre-existing item; do not install it as receipt proof."]}


if __name__ == "__main__":
    need(os.name=="posix" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")==BRANCH
         and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted", "hosted Linux source custody audit only")
    author = (ROOT/"_unova-author").resolve(strict=True)
    need(author.parent == ROOT and subprocess.check_output(
        ["git","--no-replace-objects","-C",str(author),"rev-parse","HEAD"],text=True).strip() == AUTHOR,
        "unverified authored checkout")
    print("UNOVA_BW1_993_CUSTODY_AND_ACTION_ANCHORS_SOURCE_ONLY", json.dumps(audit(author), sort_keys=True))
