"""Strict QA-only selection of two unmodified, already-mounted Kanto walking graphics.

There is no production callsite or actor mutation. Nothing is downloaded or written
by this module. QA runners fetch only the two copies from the exact existing base.
"""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

from galar_b03_story_requirements import STAGES
from galar_postwick_pilot import HERE, check, safe_file

MARKER="MAPID_GALAR_B03_KANTO_WALK_FALLBACK_QA_OK"
PLAN=json.loads("{\"schema\":\"blue-galar-b03-kanto-walk-aliases-qa-v1\",\"slot\":\"field_walk\",\"labels_only\":true,\"composed_into_game\":false,\"mounted_overlay_events\":0,\"frlg_archive_sha256\":\"48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683\",\"baseline_repo\":\"HazyCrazy/Pokemon-Decades\",\"baseline_rev\":\"ff6091b23603b3298ad72a7584b02a51e1d01c0e\",\"rows\":[{\"actor\":\"Bede\",\"stage\":\"bede_mine_victory\",\"map_context\":7026,\"graphic\":\"trainer_PSYCHIC_M\",\"size\":[128,192],\"frame\":[32,48],\"file_bytes\":3332,\"same_frlg_decades\":true,\"sha256\":\"d93b51ae6fca50035b60a6414b67b3b449ce7d4914342f6881fed919d107d83e\",\"placeholder\":true},{\"actor\":\"Milo\",\"stage\":\"milo_wooloo_scene\",\"map_context\":7014,\"graphic\":\"trainer_POKEMONRANGER_M\",\"size\":[128,192],\"frame\":[32,48],\"file_bytes\":3027,\"same_frlg_decades\":true,\"sha256\":\"0f9dfc958bbf79831e252ea93721c469d01f0b691009eb96a920d059d81eeeb5\",\"placeholder\":true}]}")
SLOT="field_walk"
ROOTS={s.name:s for s in STAGES}


def read_plan():
    return json.loads((HERE/"galar_b03_field_aliases.json").read_bytes())


def verify_manifest(manifest):
    check(manifest==PLAN and manifest["composed_into_game"] is False
          and manifest["mounted_overlay_events"]==0,"temporary alias scope or asset pins differ")
    check(len({r["graphic"] for r in manifest["rows"]})==2,"different actors must retain distinct field sprites")
    for row in manifest["rows"]:
        s=ROOTS[row["stage"]]
        check(row["actor"] in s.witness and row["map_context"]==s.map_context
              and row["placeholder"] is True and row["same_frlg_decades"] is True,
              "an existing source actor label or placeholder provenance was altered")


def verify_png(data,row):
    check(len(data)==row["file_bytes"] and sha256(data).hexdigest()==row["sha256"],
          "candidate Kanto animation was replaced or edited")
    check(data[:16]==b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
          and list(struct.unpack_from(">II",data,16))==row["size"]
          and data[24:26]==b"\x08\x06" and [q//4 for q in row["size"]]==row["frame"],
          "not the pinned transparent 4-by-4 RMXP walking sheet")


def qa_field_alias(root,manifest,*,actor,map_context,phase,slot):
    """Return a tested graphic filename stem, not a trainer class, event or runtime binding."""
    verify_manifest(manifest)
    if slot!=SLOT:
        return None
    found=[row for row in manifest["rows"] if (actor,map_context,phase)==
           (row["actor"],row["map_context"],row["stage"])]
    if not found:
        return None
    row=found[0]
    graphics=f'Graphics/Characters/{row["graphic"]}.png'
    data=safe_file(Path(root),graphics,4096)
    verify_png(data,row)
    return row["graphic"]


def witness(root,manifest):
    verified={}
    for row in manifest["rows"]:
        selected=qa_field_alias(root,manifest,actor=row["actor"],map_context=row["map_context"],
                                phase=row["stage"],slot=SLOT)
        verified[row["actor"]]={"graphic":selected,"placeholder":True,"map_context":row["map_context"],
                                "unchanged_existing_asset":True,"frame_size":row["frame"]}
    return {"marker":MARKER,"qa_walk_aliases":verified,"game_events_activated":0,"trainer_types_written":0,
            "asset_files_redistributed":0,"battle_graphics_bound":0,"production":False,"native":False}


if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("Usage: galar_b03_field_aliases.py <readonly fixture containing existing sheets>")
    print(json.dumps(witness(Path(sys.argv[1]),read_plan()),indent=2))
