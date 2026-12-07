"""Project-authored dry Dance Theater floor, with no live event or output map.

Actual SoulSilver play: watch 02:47–03:40
https://www.youtube.com/watch?v=XhsHB4rMhVM&t=167s
Exact original layout / indexed actor and scene roles are independently
crosschecked from pinned HGSS source. Source coordinates are never copied to
the Blue geometry; the two named descent points are adaptations only.
"""
from collections import deque
from copy import deepcopy
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import struct
import sys
import unittest

from server.ruby_marshal import RubyData, RubyObject, loads

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"scripts/regions"))
from stage import serialize

PIN={
   "083_T27R0501.json":"0b2030a8cad9289157b09513a21ad86289984f47",
   "075_T27.json":"8f6fae4c4491b5611057f866564c010d09cd04b2",
   "scr_seq_0928_T27R0501.s":"01ca53c174039495049d0a84f3c2fb4842a80f96",
   "kanto-interior-receipt.json":"51e7a896079aacb06a794bc63efc6e82f036ddf6",
}
DIRECTIONS=((0,1),(1,0),(0,-1),(-1,0))
DRY={".","=","s"}
TILES={"#":542,"|":416,".":760,"=":760,"s":760}
SOURCE_MAP="MAP_ECRUTEAK_DANCE_THEATER"
MOVING=("rocket_space","miki_space","gentleman_space")
REWARD={
    "mode":"source_sequence_labels_only_not_game_flags","rocket":"action_on_stage",
    "reward":"after_rocket_win_on_either_descent","successful_item_grant":"before_award_flag","install":False
}


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def pinned(cache,name):
    raw=(cache/name).read_bytes()
    require(sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==PIN[name],"pinned original evidence changed")
    return raw


def source_check(theater,town,script):
    warps=theater["warps"]
    require(len(warps)==1 and warps[0]["header"]=="MAP_ECRUTEAK","no unique city return")
    inverse=town["warps"][warps[0]["anchor"]]
    require(inverse["header"]==SOURCE_MAP and inverse["anchor"]==0,"city inverse not exact")
    poses={x["id"].removeprefix("obj_T27R0501_"):x for x in theater["objects"]}
    rocket,miki,man=(poses[k] for k in ("rocketm","dancer_3","gsgentleman"))
    require(rocket["z"]==miki["z"] < man["z"] < warps[0]["z"] and
            rocket["scriptId"]=="_EV_scr_seq_T27R0501_003 + 1",
            "original stage and audience positions not distinct")
    coords={c["scriptId"]:c for c in theater["coords"]}
    selectors=[coords[f"_EV_scr_seq_T27R0501_{n:03d} + 1"] for n in (11,12)]
    l,r=selectors
    require(l["x"]<rocket["x"]<r["x"] and rocket["z"]<l["z"]==r["z"]<man["z"] and all(
        (c["var"],c["val"],c["w"],c["h"])==("VAR_UNK_410C",2,1,1) for c in selectors),
        "both descent routes must be genuine post-victory source triggers")
    require(re.search(r"TrainerBattle TRAINER_TEAM_ROCKET_GRUNT_26.*?CheckBattleWon.*?"
                      r"GoToIfEq _040C.*?_03F2:\s+WaitMovement.*?SetVar VAR_UNK_410C, 2.*?"
                      r"_040C:\s+WhiteOut",script,re.S),"unverified original Rocket victory/defeat state")
    for n in (11,12):
        s=re.search(rf"(?ms)^scr_seq_T27R0501_{n:03d}:\s*(.*?)(?=^scr_seq_T27R0501_|\Z)",script)
        require(s and re.search(r"ApplyMovement obj_T27R0501_gsgentleman.*?"
                  r"GoToIfNoItemSpace ITEM_HM03, 1, _05A9.*?"
                  r"CallStd std_give_item_verbose.*?SetFlag FLAG_GOT_HM03.*?SetVar VAR_UNK_410C, 3",s[1],re.S),
                  "original gentleman delivery must occur before completion on both descents")
    return 2


def palette(raw):
    p=json.loads(raw)
    require(p["classification"]=="recorded_author_table_observation_not_mounted" and
            p["donor_sheet"]=="Interior general" and p["donor_tileset_index"]==3 and not p["installation"] and
            p["slots"]=={"floor":{"id":760,"directions_mask":0,"priority":0},
                         "wall":{"id":542,"directions_mask":15,"priority":0},
                         "trim":{"id":416,"directions_mask":15,"priority":0}},
            "Kanto floor/wall/trim roles failed pin")
    return p["donor_tileset_index"]


def reachable(start,dry):
    if start not in dry:
        return {}
    out={start:0}
    todo=deque([start])
    while todo:
        x,y=todo.popleft()
        for dx,dy in DIRECTIONS:
            p=x+dx,y+dy
            if p in dry and p not in out:
                out[p]=out[(x,y)]+1
                todo.append(p)
    return out


def detached_map(w,h,rows,palette_slot):
    data=[TILES[c] for line in rows for c in line]+[0]*(w*h*2)
    table=RubyData("Table",struct.pack(f"<5I{len(data)}H",3,w,h,3,len(data),*data))
    m=RubyObject("RPG::Map",{
        "@width":w,"@height":h,"@tileset_id":palette_slot,"@data":table,"@events":{},
        "@encounter_list":[],"@encounter_step":30,"@autoplay_bgm":False,"@autoplay_bgs":False,
        "@bgm":RubyObject("RPG::AudioFile",{"@name":b"","@volume":100,"@pitch":100}),
        "@bgs":RubyObject("RPG::AudioFile",{"@name":b"","@volume":80,"@pitch":100})})
    raw=serialize(m)
    require(loads(raw)==m,"new map failed unbound Marshal roundtrip")
    return raw


def prove(doc,slot):
    require(set(doc)=={"schema","status","mapid","artifacts_published","actors","events","transfers",
                       "effects","source","room","stance","receipt_conditions"} and
            doc["schema"]=="blue-johto-dance-theater-source-floor-v1" and
            doc["status"]=="detached_dry_geometry_not_bound" and doc["mapid"] is None and
            doc["artifacts_published"] is False and all(doc[k]==[] for k in ("actors","events","transfers","effects")) and
            doc["receipt_conditions"]==REWARD,"candidate cannot carry actors, flags, live IDs, effects or warps")
    source=doc["source"]
    require((source["opening_stage_blocker_run"],source["exterior_reference_mapid"],source["exterior_author_source_id"],
             source["source_interior_original_code"],source["kanto_palette"],source["cart_public_code"])==
            (47837670336,1006,84,SOURCE_MAP,"Interior general","T27R0501"),
            "wrong prior Johto interior evidence")
    cat=json.loads((HERE/"johto_lab_candidate.json").read_text())["maps"]
    require(not any("theater" in row["title"].casefold() or "kimono" in row["title"].casefold() for row in cat) and
            [(row["source_id"],row["title"]) for row in cat if row["id"]==1006]==[(84,"Ecruteak City")],
            "current Ecruteak outdoor reservation or absence of theater changed")
    w,h,rows=(doc["room"][k] for k in ("width","height","rows"))
    require((w,h)==(35,26) and len(rows)==h and all(type(r) is str and len(r)==w and set(r)<=TILES.keys() for r in rows),
            "unexpected explicit map grid")
    points={k:tuple(v) for k,v in doc["stance"].items()}
    field={(x,y):v for y,row in enumerate(rows) for x,v in enumerate(row)}
    floor={p for p,r in field.items() if r in DRY}
    cap=points["sealed_entry"]
    entrance=points["return_approach"]
    require(cap==(17,25) and entrance==(17,24) and field[cap]=="#" and
            all(r=="#" for (x,y),r in field.items() if x in (0,w-1) or y in (0,h-1)),
            "entire perimeter and single south threshold must remain sealed")
    require(len(set(points.values()))==len(points) and set(points.values())-{cap}<=floor,
            "each reserved stance must be a distinct dry tile")
    lobby=points["audience_aisle"]; stage=points["stage_center"]
    require(field[lobby]=="." and field[stage]=="=" and stage[1]<lobby[1]<entrance[1] and
            set(reachable(entrance,floor))==floor,"stage, audience and return must share reachable dry ground")
    lanes=(points["left_descent"],points["right_descent"])
    left={p for p,r in field.items() if r=="s" and p[0]<stage[0]}
    right={p for p,r in field.items() if r=="s" and p[0]>stage[0]}
    require(lanes[0] in left and lanes[1] in right and len(left)==len(right)==12 and
            stage not in reachable(entrance,floor-left-right),
            "must use a side stair; no central or third bypass")
    for live,blocked,player_npc in ((left,right,"left_reward_speaker_space"),
                                    (right,left,"right_reward_speaker_space")):
        who=points[player_npc]
        side=0 if player_npc.startswith("left") else 1
        require(who in live and sum(abs(a-b) for a,b in zip(who,lanes[side]))==1,
                "reward approach has to be beside that descent, not on stage")
        around=reachable(stage,floor-blocked-{who})
        require(entrance in around and lanes[side] in around and lanes[1-side] not in around,
                "one stair must independently reach return despite reward stance")
        # The empty reserve for the future reward actor can be reached from the
        # audience without climbing and touching a defensive player trigger.
        require(who in reachable(points["gentleman_space"],floor-{p for p,r in field.items() if r=="="}),
                "gentleman approach blocked or crosses the fighting stage")
    targets=tuple(points[k] for k in MOVING)
    mandatory={points[k] for k in ("rocket_facing_space","miki_facing_space","left_descent",
                                   "right_descent","audience_aisle","stage_center")}
    for role in ("rocket","miki"):
        npc,ply=(points[f"{role}_{s}"] for s in ("space","facing_space"))
        require(field[npc]==field[ply]=="=" and npc==(ply[0],ply[1]-1),
                "on-stage action requires distinct normal facing stances")
    for flags in range(1<<len(targets)):
        blocked={p for i,p in enumerate(targets) if flags & (1<<i)}
        out=reachable(entrance,floor-blocked)
        require(mandatory<=out.keys() and set(out)==floor-blocked,
                "reserved occupancies isolate a route or leave no return")
    raw=detached_map(w,h,rows,slot)
    steps=reachable(entrance,floor)
    return {"marker":"JOHTO_JV25_DANCE_THEATER_DRY_SOURCE_GEOMETRY_OK",
            "size":[w,h],"map_sha256":sha256(raw).hexdigest(),"connected_dry_cells":len(floor),
            "stairs":2,"occupancy_layouts_checked":1<<len(targets),
            "approach_steps":{"audience":steps[lobby],"rocket":steps[points["rocket_facing_space"]],
                              "miki":steps[points["miki_facing_space"]],
                              "left_descent":steps[lanes[0]],"right_descent":steps[lanes[1]]},
            "sealed_thresholds":1,"map_ids_allocated":0,"actors":0,"events":0,"transfers":0,"game_flags_changed":0,
            "native":False,"installed":False,"files_written":0}


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cache=Path(sys.argv[-1])
        cls.doc=json.loads((HERE/"johto_jv25_dance_theater_geometry.json").read_text())
        cls.s=palette(pinned(cache,"kanto-interior-receipt.json"))
        cls.z=json.loads(pinned(cache,"083_T27R0501.json"))
        cls.t=json.loads(pinned(cache,"075_T27.json"))
        cls.seq=pinned(cache,"scr_seq_0928_T27R0501.s").decode()

    def test_hgss_both_descent_flags_after_win_and_single_return(self):
        self.assertEqual(source_check(self.z,self.t,self.seq),2)
        z=deepcopy(self.z)
        z["coords"][1]["val"]=1
        with self.assertRaisesRegex(ValueError,"post-victory"):
            source_check(z,self.t,self.seq)

    def test_dry_floor_pressure(self):
        self.assertEqual(prove(self.doc,self.s)["occupancy_layouts_checked"],8)

    def test_no_actor_install_or_early_reward(self):
        for k,v in (("actors",[{"id":1}]),("mapid",1006),("transfers",[1006]),
                    ("receipt_conditions",{**REWARD,"reward":"before_rocket_win"})):
            with self.assertRaisesRegex(ValueError,"cannot carry"):
                prove({**self.doc,k:v},self.s)

    def test_leaky_perimeter_missing_stair_or_central_bypass_fail(self):
        cases=(
            (((17,25,"."),),"remain sealed"),
            (((9,11,"|"),),"side stair"),
            (((17,11,"."),(17,12,".")),"bypass"),
            (((17,24,"#"),),"distinct dry"),
        )
        for edits,err in cases:
            d=deepcopy(self.doc)
            for x,y,t in edits:
                row=list(d["room"]["rows"][y])
                row[x]=t
                d["room"]["rows"][y]="".join(row)
            with self.subTest(edits=edits),self.assertRaisesRegex(ValueError,err):
                prove(d,self.s)


if __name__=="__main__":
    Contract.setUpClass()
    summary=prove(Contract.doc,Contract.s)
    summary["source_postwin_descent_flags"]=source_check(Contract.z,Contract.t,Contract.seq)
    print(json.dumps(summary,sort_keys=True),flush=True)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Contract))
    raise SystemExit(not result.wasSuccessful())
