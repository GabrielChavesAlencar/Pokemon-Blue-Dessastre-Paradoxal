"""A03 source fixture: ordered Inlet Grotto receipts, no live events or save writer."""
from collections import deque
import argparse
import hashlib
import json
from pathlib import Path

import paldea_cabo_poco as cabo
import paldea_inlet_grotto as grotto

SPEC="paldea_inlet_grotto_story_spec.json"
MARKER="MAPID_PALDEA_A03_GROTTO_SOURCE_RECEIPTS_OK"
SCOPE="source_fixture_only"
TAG="blue-paldea-a03-scratch-receipt-v1"
SCHEMA="blue-mapid-paldea-a03-grotto-story-scratch-v1"
GUIDES={"scarlet":"KORAIDON","violet":"MIRAIDON"}
STEPS=(
    ("BEACH_CONTACT",8028,"lower_beach","guide_accepts_sandwich"),
    ("FIRST_ROCK",8029,"before_rock_1","guide_breaks_first_rock"),
    ("HOUNDOUR_DISPERSED",8029,"central_column","guide_repels_houndour"),
    ("SECOND_ROCK",8029,"before_rock_2","guide_breaks_second_rock"),
    ("HOUNDOOM_RESCUE",8029,"upper_chamber","guide_rescues_player_no_victory"),
    ("UPPER_LEDGE_HANDOFF",8029,"high_exit_approach","nemona_upper_ledge_receipt"),
)
ROCKS={
    "FIRST_ROCK":{"name":"first_rock","span":[10,12,15,15]},
    "SECOND_ROCK":{"name":"second_rock","span":[24,24,8,10]},
}
GENESIS="source_fixture_only_no_live_story"


def canonical(data):
    return json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")


def seal(data):
    return hashlib.sha256(canonical(data)).hexdigest()


def check_spec(recipe,doc):
    cabo.need(recipe["schema"]==SCHEMA and recipe["scope"]==SCOPE and
        recipe["version_guides"]==GUIDES and doc["map_id"]==8029,"unreviewed edition or story scope")
    got=tuple(tuple(row[k] for k in ("phase","map_id","role","observed")) for row in recipe["checkpoints"])
    cabo.need(got==STEPS and [r for r in recipe["frozen_story_shapes"]]==
        [{"phase":k,**v} for k,v in ROCKS.items()],"story checkpoints or scope changed")
    walls={r["name"]:r for r in doc["story_walls"]}
    cabo.need(set(walls)=={"first_rock","second_rock"} and
        all(walls[x["name"]]["span"]==x["span"] for x in ROCKS.values()),
        "receipt rock footprint no longer matches terrain")
    cabo.need({r["role"] for r in doc["sealed_exits"]}=={"beach_mouth","upper_return"} and
        all(r["target_key"]=="paldea:sv:poco_path" for r in doc["sealed_exits"]),"exit ownership changed")


def event_row(edition,index,previous):
    cabo.need(edition in GUIDES and type(index) is int and 0<=index<len(STEPS),
              "edition or cue not in rollout plan")
    cue,mid,role,outcome=STEPS[index]
    return {"schema":TAG,"scope":SCOPE,"edition":edition,"guide_id":GUIDES[edition],
        "phase":cue,"map_id":mid,"role":role,"observed":outcome,"previous":previous}


def fixture_trace(edition,count):
    """Make a deterministic source fixture; it can never stand for native evidence."""
    cabo.need(type(count) is int and 0<=count<=len(STEPS),"invalid fixture length")
    proof=[]
    last=GENESIS
    for i in range(count):
        row=event_row(edition,i,last)
        last=seal(row)
        proof.append({**row,"sha256":last})
    return proof


def audit_trace(edition,trace):
    cabo.need(edition in GUIDES and isinstance(trace,list) and len(trace)<=len(STEPS),
              "unsupported edition or oversized receipt sequence")
    previous=GENESIS
    witnessed=[]
    for i,row in enumerate(trace):
        expected=event_row(edition,i,previous)
        previous=seal(expected)
        cabo.need(isinstance(row,dict) and row=={**expected,"sha256":previous},
                  f"invalid or out-of-order source fixture receipt {i+1}")
        witnessed.append(expected["phase"])
    return witnessed


def check_walk(doc,planes,passage,opened):
    w,h=doc["width"],doc["height"]

    def permits(at,bit):
        x,y=at
        return 0<=x<w and 0<=y<h and all(
            not row[x+y*w] or not passage[row[x+y*w]]&bit for row in planes)

    start=tuple(doc["seeds"]["lower"])
    queue=deque([start])
    seen={start}
    while queue:
        a=queue.popleft()
        for dx,dy,out,into in cabo.DIR:
            b=(a[0]+dx,a[1]+dy)
            if b not in seen and permits(a,out) and permits(b,into):
                queue.append(b)
                seen.add(b)
    chambers=[name for name in ("lower","middle","upper") if tuple(doc["seeds"][name]) in seen]
    wanted=["lower"]+["middle","upper"][:len(opened)]
    cabo.need(chambers==wanted,"fixture prematurely opened a chamber or blocked approved progression")
    cabo.need(all(0<x<w-1 and 0<y<h-1 and planes[0][x+y*w]!=grotto.POOL for x,y in seen),
              "fixture allowed escape to the sea or a map border")
    cabo.need(all(not permits(tuple(row["cap"]),15) and tuple(row["cap"]) not in seen
                  for row in doc["sealed_exits"]),"fixture opened a true off-map exit")
    return chambers


def make_version_fixture(edition,trace,recipe,doc,palette_id,passage):
    check_spec(recipe,doc)
    done=audit_trace(edition,trace)
    original=grotto.terrain(doc)
    layers=[v.copy() for v in original]
    opened=[cue for cue in ROCKS if cue in done]
    changed=set()
    w=doc["width"]
    for cue in opened:
        x1,x2,y1,y2=ROCKS[cue]["span"]
        for y in range(y1,y2+1):
            for x in range(x1,x2+1):
                point=x+y*w
                cabo.need(original[1][point] in grotto.ROCK and original[0][point] in grotto.STONE,
                          "receipt tried to remove other terrain")
                layers[1][point]=0
                changed.add(point)
    cabo.need(layers[0]==original[0] and layers[2]==original[2] and
         {i for i,(a,b) in enumerate(zip(layers[1],original[1])) if a!=b}==changed,
         "source fixture changed unrelated terrain")
    reached=check_walk(doc,layers,passage,opened)
    packed=cabo.pack(doc,palette_id,layers)
    attrs=cabo.loads(packed).attrs
    cabo.need(attrs["@events"]=={} and attrs["@encounter_list"]==[],"source fixture gained active events")
    return packed,{
        "marker":MARKER,"scope":SCOPE,"edition":edition,"guide_identity_only":GUIDES[edition],
        "source_receipts":done,"map_id":8029,"walkable_chambers":reached,
        "rock_tiles_removed":len(changed),
        "upper_ledge_eligible_in_model":bool(done and done[-1]=="UPPER_LEDGE_HANDOFF"),
        "room_sha256":hashlib.sha256(packed).hexdigest(),
        "native_gameplay_tested":False,"live_actor_spawned":False,"live_warp_activated":False,
        "battle_won":False,"party_or_reward_changed":False,"save_written":False,
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kanto-root",required=True,type=Path)
    p.add_argument("--edition",required=True,choices=tuple(GUIDES))
    p.add_argument("--fixture-receipts",required=True,type=Path)
    a=p.parse_args()
    root=a.kanto_root.resolve(strict=True)
    grotto.own_slot(cabo.json_read(cabo.HERE/"extended_registry.json"),
                    cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"))
    _,idx,passage,_=cabo.anchor_pallet(lambda rel:cabo.read(root,rel),"source",expected_open_id=8029)
    _, receipt=make_version_fixture(a.edition,cabo.json_read(a.fixture_receipts),
         cabo.json_read(cabo.HERE/SPEC),cabo.json_read(cabo.HERE/"paldea_inlet_grotto_layout.json"),idx,passage)
    print(json.dumps(receipt,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
