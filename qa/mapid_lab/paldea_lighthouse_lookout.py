"""Detached Paldea A03g ordering/pose contract. Never loads code into a game."""
import argparse
import json

import paldea_lighthouse as farol
import paldea_cabo_poco as kanto

ID=8030
MARKER="MAPID_PALDEA_A03G_LOOKOUT_TRACE_SOURCE_ONLY"
MAP_SHA="d4015b4d166dd985311cdd4f81e710864b1a166de5b326d380bc2ff13103df63"
ASSET_SHA="3652ab23c28b811a206146ed4b4bf0c57a19d0f27b7cd9d928a1db72f623d3b3"
ASSET_GIT="32ec094f4e4e537c5b30d338d6a68fd6da6f95e7"
ASSET_NAME="Graphics/Characters/NPC_SV_Nemona.png"
SOURCES={
    "original_game_capture":"https://www.youtube.com/watch?v=xFi5NwtSSwM",
    "ladder_and_lookout_crosscheck":"https://marriland.com/scarlet-violet/walkthrough/the-academy/inlet-grotto/",
    "return_to_road_crosscheck":"https://www.gamerguides.com/pokemon-scarlet-and-violet/guide/beginning-walkthrough/walkthrough/inlet-grotto-and-poco-path-lighthouse",
}
LOW=(ID,23,20)
HIGH=(ID,16,6)
ARVEN=(ID,19,21)
NEMONA=(ID,15,2)
PLAYER=(ID,15,3)
PREREQUISITE="grotto_high_exit_then_exact_first_arven_outcome"
UP="same_lighthouse_ladder_up"
SCENE="nemona_academy_view_dialogue"
DOWN="same_lighthouse_ladder_down"
STEPS=(PREREQUISITE,UP,SCENE,DOWN)
VERSIONS={"scarlet":"KORAIDON","violet":"MIRAIDON"}
SPEC="paldea_lighthouse_lookout.json"


def expect(edition):
    kanto.need(type(edition) is str and edition in VERSIONS,"wrong edition")
    return (
        # Only a test double for a future real opening owner. Never consume an
        # earlier A04 fight/route receipt or any existing save as proof.
        {"role":PREREQUISITE,"grotto_upper_map":8029,"grotto_return_map":8028,
         "observable":"fresh_arven_opening_resolution_with_version_ball",
         "at":list(ARVEN),"edition":edition,"partner":VERSIONS[edition]},
        {"role":UP,"owner":"farol_ladder_pair","departure":[*LOW,8],"arrived":[*HIGH,8]},
        {"role":SCENE,"actor":"NEMONA","sprite_sha256":ASSET_SHA,
         "actor_start":[*NEMONA,8],"player_interaction":[*PLAYER,8],
         "observable":"academy_lookout_dialogue_completed",
         "topic":"northbound_mesagoza_and_academy_not_treasure_hunt"},
        {"role":DOWN,"owner":"farol_ladder_pair","departure":[*HIGH,2],"arrived":[*LOW,2]},
    )


def verify_inputs(spec,layout,palette,provenance):
    kanto.need(spec=={
        "schema":"blue-mapid-paldea-a03g-lookout-source-only-v1",
        "purpose":"detached_trace_not_runtime_or_activation",
        "map_id":ID,"source":SOURCES,"sequence":list(STEPS),
        "accepts_existing_saves_as_proof":False,"actors_created":0,"active_transfers":0,
    },"unreviewed lookout conditions or activation intended")
    kanto.need(palette["map_sha256"]==MAP_SHA and not palette["native_tested"] and
               palette["pass_table_sha256"]==kanto.TABLE_HASHES["@passages"],
               "bad or changed lighthouse terrain receipt")
    kanto.need(provenance["scope"]=="source_only_do_not_mount_or_redistribute" and
               provenance["repo"]=="HazyCrazy/Pokemon-Decades" and
               provenance["commit"]=="ff6091b23603b3298ad72a7584b02a51e1d01c0e" and
               provenance["type_label"]=="PALDEAN_SV_NEMONA","wrong actor provenance")
    sheet=[v for v in provenance["assets"] if v["role"]=="overworld_4x4"]
    kanto.need(len(sheet)==1 and sheet[0]==dict(role="overworld_4x4",path=ASSET_NAME,
             git_blob=ASSET_GIT,bytes=8221,sha256=ASSET_SHA,width=256,height=256),
             "not the exact Nemona field sheet")
    floor=farol.paint(layout)
    slot=palette["palette_slot"]
    from hashlib import sha256
    kanto.need(sha256(kanto.pack(layout,slot,floor)).hexdigest()==MAP_SHA,"lookout source terrain differs")
    masks={int(k):v for k,v in palette["used_passage_nibbles"].items()}
    def top(p):
        x,y=p
        at=x+y*farol.W
        return next(f[at] for f in reversed(floor) if f[at])
    kanto.need(farol.LOWER["ladder_foot"]==LOW[1:] and farol.UPPER["ladder_top"]==HIGH[1:] and
               farol.UPPER["nemona_north_view"]==NEMONA[1:] and PLAYER[2]==NEMONA[2]+1 and
               PLAYER[1]==NEMONA[1] and all(masks[top(p[1:])]==0 for p in (ARVEN,LOW,HIGH,NEMONA,PLAYER)),
               "ladder/player/actor pose conflicts with geometry")
    kanto.need(all(top(p)==farol.CAP and masks[top(p)]==15 for p in ((8,11),(23,19),(16,7))),
               "lookout gate or road cap missing")


def shadow_trace(observations,edition,spec,layout,palette,provenance):
    """Compare hypothetical observations; not an admission or runtime callback."""
    verify_inputs(spec,layout,palette,provenance)
    template=expect(edition)
    kanto.need(isinstance(observations,tuple) and len(observations)<=len(template),"bad/replayed source trace")
    for actual,anchor in zip(observations,template):
        # Exact schema rejects remote teleport/reposition, different actors,
        # writes, receipt injection and resume state unknown to this fixture.
        kanto.need(type(actual) is dict and json.dumps(actual,sort_keys=True)==json.dumps(anchor,sort_keys=True),
                   "unexpected source observation, owner, phase or pose")
    return {"marker":MARKER,"tested_edition":edition,"matched_observations":len(observations),
            "next_model_observation":STEPS[len(observations)] if len(observations)<len(STEPS) else None,
            "matched_entire_source_model":len(observations)==len(STEPS),
            "native_scene_observed":False,"runtime_north_road_allowed":False,"sprites_written":0,
            "active_events":0,"active_transfers":0,"save_writes":0}


def inputs():
    return (farol.local_inputs()[0],
            kanto.json_read(kanto.HERE/"paldea_lighthouse_palette_receipt.json"),
            kanto.json_read(kanto.HERE/"paldea_a04i_nemona_provenance.json"))


if __name__=="__main__":
    args=argparse.ArgumentParser(description=__doc__)
    args.parse_args()
    spec=kanto.json_read(kanto.HERE/SPEC)
    print(json.dumps([shadow_trace(expect(e),e,spec,*inputs()) for e in VERSIONS],sort_keys=True))
