"""Place Bede's existing Kanto walk alias in a sealed detached mine map.

One visual-only RMXP event is reversible. It cannot start an interaction,
grant a receipt, draw battle art or touch the installed region.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import galar_mine01 as mine
from galar_b03_field_aliases import qa_field_alias, read_plan
from galar_postwick_pilot import check, dry_cells, loads, obj, serialize
from galar_rolling_fields import road_distance

MARKER="MAPID_GALAR_B03_FIRST_MINE_BEDE_PLACEMENT_SOURCE_OK"
BRANCH="refs/heads/qa/mapid-galar-campaign-b03-bede-field-placement"
MAP_ID=7026
EVENT_ID=1  # ephemeral local event on precisely the green empty map; not a global ID.
LABEL="Bede"
CASE="bede_mine_victory"  # references the existing expectation; never records it.
AT=(37,6)
APPROACH=(37,7)
FACE=2
FIELD="trainer_PSYCHIC_M"
CANON="928e2108a2c315d27126041067ea5e8a7e2691bcaac89a5d9eaa75b4d035bfb5"
CLASSES={"RPG::Event","RPG::Event::Page","RPG::Event::Page::Condition","RPG::Event::Page::Graphic",
         "RPG::MoveRoute","RPG::MoveCommand","RPG::EventCommand"}


def fixture():
    d=mine.read("galar_mine01_layout.json")
    roles=mine.read("galar_mine01_source_roles.json")
    cells,by=mine.geometry(d)
    used=set(cells)-{0}
    check(set(map(int,roles["roles"]))==used and roles["receipt"]["map_sha256"]==CANON,
          "not the exact green mine roles and terrain")
    p,pri,tags=([0]*(max(used)+1) for _ in range(3))
    for tile in used:
        p[tile],pri[tile],tags[tile]=roles["roles"][str(tile)]
    mine.verify_roles(cells,by,p,pri,tags)
    check(sha256(mine.serialize(cells,6)).hexdigest()==CANON,"green mine changed")
    return cells,dry_cells(*mine.SIZE,cells,p)


def authored_event(field):
    check(field==FIELD,"unaligned walking representation")
    condition=obj("RPG::Event::Page::Condition",switch1_valid=False,switch2_valid=False,
                  variable_valid=False,self_switch_valid=False,switch1_id=1,switch2_id=1,
                  variable_id=1,variable_value=0,self_switch_ch=b"A")
    graphic=obj("RPG::Event::Page::Graphic",tile_id=0,character_name=field.encode("ascii"),
                character_hue=0,direction=FACE,pattern=0,opacity=255,blend_type=0)
    noop=obj("RPG::EventCommand",parameters=[],indent=0,code=0)
    idle=obj("RPG::MoveRoute",repeat=True,skippable=False,
             list=[obj("RPG::MoveCommand",parameters=[],code=0)])
    page=obj("RPG::Event::Page",condition=condition,graphic=graphic,
             move_type=0,move_speed=3,move_frequency=3,move_route=idle,walk_anime=False,step_anime=False,
             direction_fix=True,through=False,always_on_top=False,trigger=0,list=[noop])
    return obj("RPG::Event",id=EVENT_ID,name=LABEL.encode("ascii"),x=AT[0],y=AT[1],pages=[page])


def verify_overlay(raw,original,field):
    before=loads(original)
    after=loads(raw)
    check(after.name==before.name=="RPG::Map" and after.attrs["@events"]=={EVENT_ID:authored_event(field)},
          "Bede must remain the only inert event in this detached candidate")
    stripped=deepcopy(after)
    stripped.attrs["@events"]={}
    check(stripped==before and serialize(stripped,CLASSES)==original,
          "anything except the inert event differs from the exact sealed map")
    return True


def project(original,art_root,plan):
    check(mine.MID==MAP_ID and tuple(mine.MARKS["north_battle_approach"])==AT,
          "Bede stand is not on the authored first-mine north approach")
    cells,dry=fixture()
    start,north,cliff=(tuple(mine.MARKS[name]) for name in ("route_3","route_4","route_3_cliff"))
    check({AT,APPROACH}<=dry and APPROACH==(AT[0],AT[1]+1) and north[1]<AT[1] and
          not {tuple(a) for a in mine.SEALED.values()} & dry,"face, local stand or seal differs")
    check(road_distance(start,north,dry-{AT})==47 and road_distance(start,cliff,dry-{AT})==41,
          "the static actor blocked the dry main or auxiliary internal path")
    base=loads(original)
    pid=base.attrs["@tileset_id"]
    check(type(pid) is int and 0<pid<=4096 and original==mine.serialize(cells,pid),
          "only the exact event-free 7026 preimage can be staged")
    field=qa_field_alias(art_root,plan,actor=LABEL,map_context=MAP_ID,phase=CASE,slot="field_walk")
    check(field==FIELD,"Kanto walking alias is not the verified Bede field fallback")
    new=deepcopy(base)
    new.attrs["@events"]={EVENT_ID:authored_event(field)}
    raw=serialize(new,CLASSES)
    verify_overlay(raw,original,field)
    return raw,{"marker":MARKER,"map":MAP_ID,"local_event_id":EVENT_ID,"actor_name":LABEL,
                "at":list(AT),"stand":list(APPROACH),"facing":"south","field_graphic":field,
                "placeholder":True,"script_codes":[],"event_commands":[0],"mount":"detached_only",
                "restored_preimage":True,"map_sha256":sha256(raw).hexdigest(),
                "before_sha256":sha256(original).hexdigest(),"doors_opened":0,
                "battle_started":False,"battle_sprite":None,"trainer_types_written":0,
                "story_receipts_written":0,"saves_written":0,"native":False,"integrated":False}


def source_cli(art_root,out):
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    art_root=art_root.resolve(strict=True)
    out=out.resolve()
    check(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REPOSITORY")==
          "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
          and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.getenv("GITHUB_REF")==BRANCH
          and art_root==runner/"galar-bede-kanto-sprite-source"
          and out==runner/"galar-bede-detached-map" and not os.path.lexists(out),
          "detached source export only on the dedicated hosted test")
    cells,_=fixture()
    raw,report=project(mine.serialize(cells,6),art_root,read_plan())
    out.mkdir()
    with (out/"Map7026.rxdata").open("xb") as f:
        f.write(raw)
    with (out/"bede-placement-receipt.json").open("x",encoding="utf8") as f:
        f.write(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("Usage: galar_b03_bede_field_placement.py <test art reference> <detached output>")
    source_cli(*(Path(s) for s in sys.argv[1:]))
