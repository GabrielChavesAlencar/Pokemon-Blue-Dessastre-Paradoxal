"""Detached Hop field-graphic QA; no runtime script, actors or saves."""
import json
from pathlib import Path
import sys

from galar_b03_field_aliases import SLOT, ROOTS, verify_png
from galar_postwick_pilot import HERE, check, safe_file

MARKER="MAPID_GALAR_B03_HOP_KANTO_WALK_FALLBACK_QA_OK"
PLAN=json.loads("{\"schema\":\"blue-galar-b03-hop-kanto-field-qa-v1\",\"actor\":\"Hop\",\"fallback_only\":true,\"graphic\":\"trainer_YOUNGSTER\",\"size\":[128,192],\"frame\":[32,48],\"file_bytes\":3188,\"sha256\":\"85fc5a7fa596cd8237026eb0fcfc6fedff92a9cdb3bdc4218422c19b358475d9\",\"baseline_rev\":\"ff6091b23603b3298ad72a7584b02a51e1d01c0e\",\"modes\":[{\"map\":7002,\"stage\":\"hop_west_victory\"},{\"map\":7003,\"stage\":\"hop_turffield_welcome\"}],\"production\":false,\"events\":0}")


def read_plan():
    return json.loads((HERE/"galar_b03_hop_field_alias.json").read_bytes())


def probe(root,plan,*,actor,map_context,stage,slot):
    check(plan==PLAN and plan["fallback_only"] is True and plan["production"] is False and plan["events"]==0,
          "temporary Hop provenance or scope differs")
    check(all(plan["actor"] in ROOTS[m["stage"]].witness and m["map"]==ROOTS[m["stage"]].map_context
              for m in plan["modes"]),"Hop actor context was reassigned")
    if actor!=plan["actor"] or slot!=SLOT or {"map":map_context,"stage":stage} not in plan["modes"]:
        return None
    pin=plan["graphic"]
    data=safe_file(Path(root),f"Graphics/Characters/{pin}.png",4096)
    verify_png(data,plan)
    return pin


def receipt(root,plan):
    landed=[probe(root,plan,actor=plan["actor"],map_context=m["map"],stage=m["stage"],slot=SLOT)
            for m in plan["modes"]]
    check(landed==[plan["graphic"]]*2,"temporary Hop file not authenticated in every declared context")
    return {"marker":MARKER,"actor_label":"Hop","qa_graphic":plan["graphic"],"placeholder":True,
            "contexts":plan["modes"],"asset_files_redistributed":0,"game_events_activated":0,
            "battle_graphics_bound":0,"story_unlocked":False,"production":False,"native":False}


if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("Usage: galar_b03_hop_field_alias.py <read-only existing field sprite fixture>")
    print(json.dumps(receipt(Path(sys.argv[1]),read_plan()),indent=2))
