"""Seal only the two authored Route 2 events against the native-green 993-map base."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/"qa/mapid_lab"),str(ROOT/"scripts/regions")]
from server.ruby_marshal import loads
from scripts.regions.stage import serialize
from build_johto_events import EVENT_CLASSES
from author_sinnoh_playable_j10 import build_rxdata
from qa.mapid_lab.unova_windows_trial_scope import ROUTE2_OPTION,baseline,plan_route2
from qa.mapid_lab.unova_windows_route2_proposal import checked_module

AUTHOR="2bc0738373347c90df48e13481d2ef05a7dc2d12"
PROVEN="e3fa70479170882505b0291ce56771c4293085cc"
BRANCH="refs/heads/qa/mapid-unova-route2-bw1-source"
PROOF_RUN=47972245987
PROOF_JOB=147172049984
EXPECTED_ROUTE="76c78c5e9d5d7632f0c97135285864364328a043f665d440305aa5ce48227a67"
ROUTE="Data/Map4047.rxdata"
TILESETS="Data/Tilesets.rxdata"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def exact_route(author):
    import un02_bianca_mount as doors
    import un02_route2_draft as road
    import un03_striaton_dreamyard_passability as palette_source
    for module in (doors,road,palette_source):
        checked_module(author,module)
    png,palette_sha,palettes=palette_source.palette()
    need(palette_sha==digest(png),"authored palette changed")
    pristine=loads(build_rxdata({**road.route_drawing(),"tileset_id":1},png))
    need(doors.touch(pristine,road.SOUTH,4005,road.CITY_LANDING,2)==1,
         "reviewed south return was displaced")
    # The numeric tileset slot depends on the combined stock inventory; recover
    # it only by exact match to the already green native Route 2 source digest.
    # The atlas art, geometry and event bytes stay identical in every trial.
    options=[]
    for slot in range(1,2049):
        pristine.attrs["@tileset_id"]=slot
        raw=serialize(pristine,EVENT_CLASSES)
        if digest(raw)==EXPECTED_ROUTE:
            options.append((slot,raw))
    need(len(options)==1,"the authenticated 4047 preimage did not reconstruct uniquely")
    slot,raw=options[0]
    tile=deepcopy(palettes[palette_source.LOCAL_TILESET_SLOT])
    tile.attrs["@id"]=slot
    table=[None]*slot+[tile]
    return raw,table,palette_sha,slot


def verify_overlay(raw,candidate,tiles,shoe,bianca,walk):
    base=loads(raw)
    after=loads(candidate)
    prior=base.attrs["@events"]
    events=after.attrs["@events"]
    need(len(prior)==1 and set(events)=={1,2,3} and events[1]==prior[1],
         "south return changed or later encounters leaked into Route 2")
    need({k:v for k,v in after.attrs.items() if k!="@events"}==
         {k:v for k,v in base.attrs.items() if k!="@events"} and not after.attrs["@encounter_list"],
         "terrain, palette, metadata or encounters changed")
    specs=((2,shoe.CUE,1,True,b"BlueUnovaRoute2Shoes.play"),
           (3,bianca.ACTOR,0,None,b"BlueUnovaRoute2Bianca.play"))
    for eid,cell,activation,through,script in specs:
        e=events[eid]
        page,=e.attrs["@pages"]
        commands=page.attrs["@list"]
        need((e.attrs["@x"],e.attrs["@y"])==cell and page.attrs["@trigger"]==activation and
             (through is None or page.attrs["@through"] is through) and
             [cmd.attrs["@code"] for cmd in commands]==[355,0] and commands[0].attrs["@parameters"]==[script],
             "an authored local interaction changed trigger, tile or script")
    need(not walk.native_walkable(after,tiles,(12,0)) and
         walk.tile_path(after,tiles,(18,32),(12,1)) is not None and
         walk.tile_path(after,tiles,(18,32),bianca.APPROACH) is not None,
         "closed north or corridor changed")
    jump=events[1].attrs["@pages"][0].attrs["@list"][0].attrs
    need(jump["@code"]==201 and jump["@parameters"]==[0,4005,15,1,2,0],
         "return is not the approved Accumula landing")


def audit(author):
    sys.path.append(str(author/"qa/unova_campaign"))
    import un02_route2_passability as walk
    import un02_route2_shoes_mount as shoe
    import un03_route2_bianca_mount as bianca
    for module in (walk,shoe,bianca):
        checked_module(author,module)
    pinned=baseline(ROOT)
    ids=pinned|{4078,4047}
    need(len(plan_route2(pinned,ids,ids,opt_in=ROUTE2_OPTION).ids)==993 and
         not {4018,4040,4066,4067}&ids,"this proof cannot introduce another map identity")
    raw,tiles,palette_sha,slot=exact_route(author)
    source={ROUTE:raw,TILESETS:serialize(tiles)}
    staged=shoe.stage_route2_shoes(source)
    staged=bianca.stage_route2_bianca(staged)
    need(set(staged)==set(source) and staged[TILESETS]==source[TILESETS] and
         digest(source[ROUTE])==EXPECTED_ROUTE,"a source table or exact baseline changed")
    verify_overlay(raw,staged[ROUTE],tiles,shoe,bianca,walk)
    bad=loads(staged[ROUTE])
    bad.attrs["@events"][1].attrs["@pages"][0].attrs["@list"][0].attrs["@parameters"][1]=4066
    try:
        verify_overlay(raw,serialize(bad,EVENT_CLASSES),tiles,shoe,bianca,walk)
    except ValueError:
        pass
    else:
        raise ValueError("anti-warp control admitted an unapproved Striaton transfer")
    return {"map":4047,"preserved_993_ids":True,"native_baseline_commit":PROVEN,
            "native_baseline_proof":[PROOF_RUN,PROOF_JOB],
            "source_sha256":EXPECTED_ROUTE,"staged_sha256":digest(staged[ROUTE]),
            "palette_sha256":palette_sha,"exact_tileset_slot":slot,"local_events_added":2,
            "north_closed":True,"south_return_preserved":True,"rejected_unknown_warp":True,
            "stage_written":False,"native_new_events_tested":False,"publishable":False}


if __name__=="__main__":
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")==BRANCH and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.name=="posix",
         "Linux hosted source-only proof")
    work=(ROOT/"_unova-author").resolve(strict=True)
    need(work.parent==ROOT and subprocess.check_output(
        ["git","--no-replace-objects","-C",str(work),"rev-parse","HEAD"],text=True).strip()==AUTHOR,
        "authored checkout changed")
    ancestor=subprocess.run(["git","--no-replace-objects","merge-base","--is-ancestor",PROVEN,"HEAD"],check=False)
    need(ancestor.returncode==0,"native-green consolidation provenance absent")
    print("UNOVA_993_ROUTE2_TWO_AUTHORED_EVENTS_SOURCE_ONLY",json.dumps(audit(work),sort_keys=True))
