"""Detached A04k: real RPG command records and expected Nemona fight; no live code."""
from copy import deepcopy
import hashlib
import re

import paldea_a04i_nemona_binding as binding
import paldea_a04h_nemona_scene_source as story
import paldea_a04_reciprocal_scratch as seam
import paldea_cabo_poco as cabo
from build_johto_events import EVENT_CLASSES, command, ruby

MARKER="MAPID_PALDEA_A04K_NEMONA_DETACHED_ROSTER_AND_CHOREOGRAPHY_OK"
MAP_ID=8012
ACTOR=1
TOUCH=2
DECISION={1:"win",2:"loss"}
RAW_DONOR_ABILITIES={"QUAXLY":["MOXIE"],"SPRIGATITO":["PROTEAN"],"FUECOCO":["UNAWARE"],"PAWMI":["IRONFIST"]}
ALLOW_OUTCOME_KEYS={"scope","nonce","observer","map_id","starter","party","native_decision",
 "native_turns","field_visits","battle_starts","blackout","pawmi_sent","tera_used",
 "before_cap_closed","after_cap_closed","save_writes","forced_decision"}


def roster(story_spec,gate_spec):
    source=story.inspect(story_spec,gate_spec)
    output={}
    for starter,first in source["first_opponents"].items():
        output[starter]=[
            {**source["first_common"],**deepcopy(first)},
            deepcopy(source["second"]),
        ]
    return output


def bind_restored(rosters,compiled_lists,profile,known_moves):
    """Proposed data binding only; input must be from official-restored runtime later."""
    cabo.need(profile=="verified_official_rules_restored" and
         isinstance(known_moves,(set,frozenset)) and set(compiled_lists)==set(RAW_DONOR_ABILITIES),
         "raw Decades or missing authenticated official-rules roster")
    out=deepcopy(rosters)
    for team in out.values():
        for member in team:
            species=member["species"]
            ability=member["ability"]
            slots=compiled_lists[species]
            cabo.need(type(slots) is list and slots!=RAW_DONOR_ABILITIES[species] and
                 slots.count(ability)==1 and all(k in known_moves for k in member["moves"]),
                 f"canonical ability or move is missing in compiled {species}")
            member["ability_index"]=slots.index(ability)
    return out


def move_route(*codes):
    return ruby("RPG::MoveRoute",repeat=False,skippable=False,
                list=[ruby("RPG::MoveCommand",code=x,parameters=[]) for x in (*codes,0)])


def page(sprite,direction,trigger,through,ops):
    blank=ruby("RPG::Event::Page::Condition",switch1_valid=False,switch2_valid=False,
         variable_valid=False,self_switch_valid=False,switch1_id=1,switch2_id=1,variable_id=1,variable_value=0,
         self_switch_ch=b"A")
    graphic=ruby("RPG::Event::Page::Graphic",tile_id=0,character_name=sprite.encode("ascii"),
         character_hue=0,direction=direction,pattern=0,opacity=255,blend_type=0)
    return ruby("RPG::Event::Page",condition=blank,graphic=graphic,move_type=0,move_speed=3,
        move_frequency=3,move_route=move_route(),walk_anime=True,step_anime=False,direction_fix=False,
        through=through,always_on_top=False,trigger=trigger,list=[*ops,command(0)])


def build(poses,verified_assets,story_spec,gate_spec):
    visual=binding.inspect(poses,verified_assets,story_spec,gate_spec)
    px,py=poses["player_point"]
    ax,ay=poses["candidate_actor_steps"][0]
    actor=page(visual["overworld_sprite_stem"],8,0,False,[])
    ops=[command(209,ACTOR,move_route(4,4,19)),command(210),command(209,-1,move_route(16)),command(210)]
    touch=page("",8,1,True,ops)
    e={
        ACTOR:ruby("RPG::Event",id=ACTOR,name=b"QA Nemona exact actor",x=ax,y=ay,pages=[actor]),
        TOUCH:ruby("RPG::Event",id=TOUCH,name=b"QA signed gate choreography",x=px,y=py,pages=[touch]),
    }
    fresh=seam.loads(seam.serialize(e,EVENT_CLASSES))
    cabo.need(fresh==e,"RPG Maker event commands did not round-trip")
    validate_events(fresh,poses,visual)
    return fresh


def validate_events(events,poses,visual):
    cabo.need(set(events)=={ACTOR,TOUCH},"wrong or extra event")
    opts=((ACTOR,poses["candidate_actor_steps"][0],visual["overworld_sprite_stem"],0,False),
          (TOUCH,poses["player_point"],"",1,True))
    for idx,coordinates,sprite,trigger,perm in opts:
        fields=events[idx].attrs
        cabo.need(fields["@id"]==idx and [fields["@x"],fields["@y"]]==coordinates and len(fields["@pages"])==1,
                  "actor/touch occupies an unapproved tile")
        pageobj=fields["@pages"][0].attrs
        g=pageobj["@graphic"].attrs
        cond=pageobj["@condition"].attrs
        cmds=[(op.attrs["@code"],op.attrs["@parameters"]) for op in pageobj["@list"]]
        cabo.need(g["@character_name"]==sprite.encode("ascii") and g["@tile_id"]==0 and
             pageobj["@trigger"]==trigger and pageobj["@through"]==perm and not pageobj["@direction_fix"] and
             not any(cond[k] for k in ("@switch1_valid","@switch2_valid","@variable_valid","@self_switch_valid")),
             "unexpected sprite, conditional state or tile")
        if idx==ACTOR:
            cabo.need(cmds==[(0,[])],"actor page has unexpected action")
        else:
            cabo.need(cmds==[(209,[ACTOR,move_route(4,4,19)]),(210,[]),(209,[-1,move_route(16)]),(210,[]),(0,[])],
                     "non-choreography command or movement drift")


def compose(read_file,mode,pose,proof,story_spec,gate,area,registry,catalog):
    visual=binding.audit_pose(read_file,mode,pose,proof,story_spec,gate,area,registry,catalog)
    data,_=binding.handoff.closed.area.prepare(read_file,mode,area,registry,catalog)
    raw=data["Data/Map8012.rxdata"]
    original=seam.loads(raw)
    m=deepcopy(original)
    m.attrs["@events"]=build(pose,proof,story_spec,gate)
    out=seam.serialize(m,EVENT_CLASSES)
    readback=seam.loads(out)
    cabo.need(readback.attrs["@events"]==m.attrs["@events"] and
         {k:v for k,v in readback.attrs.items() if k!="@events"}==
         {k:v for k,v in original.attrs.items() if k!="@events"},"event-only probe rewrote terrain or metadata")
    cabo.need(original.attrs["@events"]=={} and visual["new_transfers"]==0,
              "candidate already has scene or links")
    return out,dict(marker=MARKER,model_rosters=roster(story_spec,gate),
        scratch_map_sha256=hashlib.sha256(out).hexdigest(),
        input_map_sha256=hashlib.sha256(raw).hexdigest(),detached_events=2,
        transfer_commands=0,real_battle_calls=0,files_written=0,save_writes=0,active=False)


def check_outcome_shape(receipt,expected_nonce,rosters):
    """Validate a future observer packet schema, never forge or accept a story receipt."""
    cabo.need(isinstance(expected_nonce,str) and re.fullmatch(r"[a-f0-9]{24}",expected_nonce) and
         set(receipt)==ALLOW_OUTCOME_KEYS and receipt["nonce"]==expected_nonce and
         receipt["scope"]=="synthetic_shape_only","future real proof not signed by this validator")
    cabo.need(receipt["observer"]=="native_battle_callback_expected" and receipt["map_id"]==MAP_ID and
        receipt["starter"] in rosters and receipt["party"]==rosters[receipt["starter"]] and
        all(type(receipt[k]) is int and receipt[k]==1 for k in ("field_visits","battle_starts")) and
        type(receipt["native_turns"]) is int and receipt["native_turns"]>0 and
        receipt["blackout"] is False and receipt["before_cap_closed"] is receipt["after_cap_closed"] is True and
        type(receipt["save_writes"]) is int and receipt["save_writes"]==0 and receipt["forced_decision"] is False,
        "wrong roster, unsafe field state or synthetic forced result")
    code=receipt["native_decision"]
    cabo.need(type(code) is int and code in DECISION and type(receipt["pawmi_sent"]) is bool,
              "not an observed win or defeat")
    if receipt["pawmi_sent"]:
        cabo.need(receipt["tera_used"]=={"species":"PAWMI","type":"ELECTRIC","real_activation_expected":True},
                  "unguarded missing Pawmi Tera activation")
    else:
        cabo.need(code==2 and receipt["tera_used"] is None,"only loss before Pawmi may have no Tera activation")
    return dict(outcome=DECISION[code],schema_only=True,gate_receipt=None,can_activate=False)


def local_inputs():
    return binding.local_inputs()
