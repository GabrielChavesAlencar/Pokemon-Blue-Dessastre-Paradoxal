"""Audit uninstantiated actor marks against the already sealed A03 geometry."""
from collections import deque
import argparse
import json
from pathlib import Path

import paldea_cabo_poco as cabo
import paldea_inlet_grotto as grotto
import paldea_inlet_grotto_story as story

SPEC="paldea_inlet_grotto_actor_marks.json"
MARKER="MAPID_PALDEA_A03_ACTOR_MARKS_ONLY_STATIC_OK"
DIM=(36,29)
ACTORS={
    "guide_first_rock":"edition_guide","nemona_high_voice":"NEMONA",
    "houndour_first_reaction_west":"HOUNDOUR","houndour_first_reaction_east":"HOUNDOUR",
    "guide_second_rock":"edition_guide","houndoom_intercept":"HOUNDOOM","guide_rescue":"edition_guide",
    "houndour_tunnel_pack_anchor":"HOUNDOUR","nemona_upper_return":"NEMONA",
}
EXCLUDED={"guide_at_lower_beach","houndoom_left_lookout"}


def audit(placement,doc,passage):
    cabo.need(placement["format"]=="blue-mapid-paldea-a03-actor-coordinates-v1" and
         placement["status"]=="coordinates_only_missing_exact_overworld_assets"
         and placement["edition_guide"]==story.GUIDES,"unreviewed actor placement scope or edition")
    unresolved=placement["unresolved_roles"]
    cabo.need({row["role"] for row in unresolved}==EXCLUDED and len(unresolved)==len(EXCLUDED)
              and all(row["point"] is None and row["blocker"] for row in unresolved),
              "unevidenced terrain placement was fabricated")
    proposals=placement["proposals"]
    cabo.need({r["role"]:r["actor"] for r in proposals}==ACTORS and len(proposals)==len(ACTORS),
              "actor identities changed")
    cabo.need(all(r["sprite"] is None for r in proposals),"unapproved actor sprite supplied")
    terrain=grotto.terrain(doc)
    grotto.verify_static(doc,terrain,passage)
    w,h=doc["width"],doc["height"]
    cabo.need((w,h)==DIM and doc["map_id"]==8029,"not the closed Grotto plan")
    cues={s[0] for s in story.STEPS}|{"BETWEEN_BEACH_AND_FIRST_ROCK"}
    caps={tuple(r["cap"]) for r in doc["sealed_exits"]}|{tuple(r["cap"]) for r in doc["story_walls"]}
    player={k:tuple(v) for k,v in doc["landmarks"].items()}

    def permits(q,mask):
        x,y=q
        return 0<x<w-1 and 0<y<h-1 and all(
            not tile or not passage[tile]&mask for tile in (row[x+y*w] for row in terrain))

    def reach(start,staff):
        cabo.need(start not in staff and permits(start,15),"actor obstructs the QA chamber seed")
        seen={start}
        q=deque([start])
        while q:
            a=q.popleft()
            for dx,dy,out,into in cabo.DIR:
                b=(a[0]+dx,a[1]+dy)
                if b not in seen and b not in staff and permits(a,out) and permits(b,into):
                    seen.add(b)
                    q.append(b)
        return seen

    placements={}
    for row in proposals:
        role,where,cue=row["role"],row["chamber"],row["cue"]
        tile=tuple(row["tile"])
        mark=row["player_mark"]
        seed=tuple(doc["seeds"][where])
        cabo.need(cue in cues and row["faces"] in (2,4,6,8) and mark in doc["zones"][where] and
            tile not in caps and tile not in set(player.values()) and tile in reach(seed,set()),
            f"actor mark is not safely in its own chamber: {role}")
        sample=placements.setdefault((where,cue),set())
        cabo.need(tile not in sample,"two actors propose the same tile in one cue")
        sample.add(tile)
    for (where,cue),staff in placements.items():
        seen=reach(tuple(doc["seeds"][where]),staff)
        cabo.need(all(player[x] in seen for x in doc["zones"][where]),
                  f"proposed actor body blocks a player checkpoint in {where}/{cue}")
    return {
        "marker":MARKER,"map_id":8029,"proposals":len(proposals),"unplaced":len(unresolved),
        "approved_field_sprites":0,"active_events":0,"warps":0,"weather_changes":0,
        "native_gameplay_tested":False,"room_modified":False,
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kanto-root",required=True,type=Path)
    a=p.parse_args()
    root=a.kanto_root.resolve(strict=True)
    grotto.own_slot(cabo.json_read(cabo.HERE/"extended_registry.json"),
                    cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"))
    _,_,mask,_=cabo.anchor_pallet(lambda rel:cabo.read(root,rel),"source",expected_open_id=8029)
    print(json.dumps(audit(cabo.json_read(cabo.HERE/SPEC),
        cabo.json_read(cabo.HERE/"paldea_inlet_grotto_layout.json"),mask),sort_keys=True))


if __name__=="__main__":
    main()
