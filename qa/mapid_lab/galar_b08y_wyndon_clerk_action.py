"""Portable detached shape of the foyer Action; no semantics imported into game.

Decline/repeat behavior is deliberately unknown in the original. A QA-only
input of 'decline' cannot authorize anything or change the draft. No choice
menu, text, event condition flags, readiness, receipt, or transfers exist.
"""
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image

import galar_b08s_wyndon_public_foyer_door as marshal
import galar_b08u_wyndon_desk_contact as contact
import galar_b08v_wyndon_counter_raw as counter
from galar_postwick_pilot import check,loads,obj

D=Path(__file__).with_suffix(".json")
MAP="galar:swsh:wyndon_stadium_public_foyer"
CLERK="galar:swsh:wyndon_semifinals_registration_clerk"
SPRITE="NPC_SWSH_LeagueStaff_Man"
BLOB="196dbe6bf2a2d788f6e7f54ea02b9c8c0ed4da0e"


def assert_doc(d):
    check((d["schema"],d["status"],d["enabled"],d["symbolic_map"],d["symbolic_clerk"])==
         ("blue-galar-wyndon-semifinal-clerk-draft-v1","inert_source_only",False,MAP,CLERK)
         and not d["native_conditions_bound"] and all(d[k] is None for k in ("map_id","event_id","authorization")),
          "runtime IDs, actors, and condition bindings forbidden")
    check(d["source"]=={"primary_capture":"https://www.youtube.com/watch?v=QY43L3REPxY",
          "b08u_head":"43295afc8153b709dde56cba0bfa7154ec853310",
          "b08w_head":"92a1a07ce762b67fed56b49669c1a9543694bae9",
          "sealed_foyer_sha256":contact.FOYER_SHA},"detached B08u/B08w acceptance pins drift")
    check(d["geometry"]=={"player":[30,21],"facing":8,"desk":[30,20],"clerk_reference":[30,19],
          "clerk_direction":2,"private_counter_flags":143,"stock_wall_flags":15}
          and d["graphic"]=={"name":SPRITE,"stock_blob":BLOB,"mounted":False},
          "wrong desk axis, facing or stock graphic")
    check(d["event"]=={"trigger":0,"through":False,"direction_fixed":True,
          "conditions":["same_public_foyer","initial_semifinals","explicit_action_button","north_at_reviewed_stance"],"codes":[0]}
          and set(d["closed"])=={"semifinal_acceptance","advancement","locker","finals","hop","ball_guy","gates","save","battle","win"},
          "only symbolic preconditions and a terminal opcode are allowed")
    check(d["decline"]=={"original_menu_or_behavior":"unproven","qa_decline_policy":"no_candidate_no_effect",
                         "implements_dialogue":False}
          and d["repeat"]=={"original_repeat_behavior":"unproven","qa_repeat_policy":"stateless_preview",
                           "persistent_receipt":None},"unknown original behavior may not be promoted to runtime")


def attach_none(d):
    assert_doc(d)
    # Exact RPG::Event shape, ID nil, never inside a map event table.
    # Condition fields are placeholders set to nil; no authored flag exists.
    condition=obj("RPG::Event::Page::Condition",
                  switch1_valid=False,switch2_valid=False,variable_valid=False,self_switch_valid=False,
                  switch1_id=None,switch2_id=None,variable_id=None,variable_value=None,self_switch_ch=None)
    g=obj("RPG::Event::Page::Graphic",tile_id=0,character_name=SPRITE.encode(),character_hue=0,
          direction=2,pattern=0,opacity=255,blend_type=0)
    route=obj("RPG::MoveRoute",repeat=True,skippable=False,list=[obj("RPG::MoveCommand",code=0,parameters=[])])
    page=obj("RPG::Event::Page",condition=condition,graphic=g,move_type=0,
             move_speed=3,move_frequency=3,move_route=route,walk_anime=False,step_anime=False,
             direction_fix=True,through=False,always_on_top=False,trigger=0,
             list=[marshal.command(0,[])])
    x,y=d["geometry"]["clerk_reference"]
    return obj("RPG::Event",id=None,name=b"BLUE_QA_SYMBOLIC_CLERK_NOT_MOUNTABLE",x=x,y=y,pages=[page])


def guard(raw,d):
    event=loads(raw)
    expected=attach_none(d)
    check(event==expected,"draft event differs; refuse ID, actor binding or nonterminal command")
    a=event.attrs
    p=a["@pages"][0].attrs
    check(a["@id"] is None and p["@trigger"]==0 and p["@direction_fix"] and not p["@through"] and
          len(p["@list"])==1 and p["@list"][0].attrs=={"@code":0,"@indent":0,"@parameters":[]}
          and not any(p["@condition"].attrs.values()),"draft may not contain switches, content or runtime IDs")
    return event


def preview(d, *, map_key, phase, contact_key, trigger, position, facing, intent, authored_counter):
    if (map_key,phase,contact_key,trigger,position,facing,intent)!=(MAP,"initial_semifinals",CLERK,
          "action",tuple(d["geometry"]["player"]),8,"inspect"):
        return None
    if authored_counter is not True:
        return None
    geom=d["geometry"]
    q=counter.action(position,facing,{tuple(geom["desk"]):geom["private_counter_flags"]},
                     target=tuple(geom["clerk_reference"]))
    return "preview_of_contact_only" if q=="counter" else None


def sprite(cache):
    b=contact.pinned(cache/"staff.png",BLOB)
    with Image.open(BytesIO(b)) as png:
        check(png.format=="PNG" and png.mode=="RGBA" and png.size==(256,256) and
          all(png.getchannel("A").crop((x,y,x+64,y+64)).getbbox()
              for x in range(0,256,64) for y in range(0,256,64)), "stock field sheet changed")
    return 16


class Verify(unittest.TestCase):
    d=json.loads(D.read_bytes())
    kwargs=dict(map_key=MAP,phase="initial_semifinals",contact_key=CLERK,trigger="action",
                position=(30,21),facing=8,intent="inspect",authored_counter=True)

    def test_exact_action_and_counter(self):
        self.assertEqual(preview(self.d,**self.kwargs),"preview_of_contact_only")
        for k,v in (("facing",2),("facing",4),("position",(30,37)),("position",(31,21)),
                    ("authored_counter",False),("authored_counter",1),("trigger","touch"),("trigger","autorun")):
            with self.subTest(k=k,value=v):
                self.assertIsNone(preview(self.d,**{**self.kwargs,k:v}))

    def test_decline_keeps_hypothetical_unmounted_draft_stateless(self):
        baseline=deepcopy(self.d)
        for _ in range(3):
            self.assertIsNone(preview(self.d,**{**self.kwargs,"intent":"decline"}))
            self.assertIsNone(preview(self.d,**{**self.kwargs,"intent":"enroll"}))
            self.assertEqual(preview(self.d,**self.kwargs),"preview_of_contact_only")
        self.assertEqual(baseline,self.d)
        self.assertEqual(self.d["decline"]["original_menu_or_behavior"],"unproven")
        self.assertIsNone(self.d["repeat"]["persistent_receipt"])

    def test_wrong_scope_refuses_no_finals_or_hop(self):
        for k,v in (("phase","finals"),("phase","semifinal_accepted"),("phase","locker"),
                    ("phase","post_winner"),("map_key","galar:swsh:wyndon_stadium_forecourt"),
                    ("contact_key","Hop"),("contact_key","Ball Guy"),("contact_key","east_gate")):
            with self.subTest(k=k,value=v):
                self.assertIsNone(preview(self.d,**{**self.kwargs,k:v}))

    def test_marshal_has_no_real_event_id_flags_or_script(self):
        guard(marshal.event_bytes(attach_none(self.d)),self.d)
        for k,v in (("@trigger",1),("@through",True),("@list",[marshal.command(201,[])]),
                    ("@list",[marshal.command(101,[b"unproven"])]),("@list",[marshal.command(355,[b"fake"])])):
            candidate=attach_none(self.d)
            candidate.attrs["@pages"][0].attrs[k]=v
            with self.subTest(k=k,value=v),self.assertRaisesRegex(ValueError,"draft event differs"):
                guard(marshal.event_bytes(candidate),self.d)
        candidate=attach_none(self.d)
        candidate.attrs["@id"]=1
        with self.assertRaisesRegex(ValueError,"draft event differs"):
            guard(marshal.event_bytes(candidate),self.d)
        candidate=attach_none(self.d)
        candidate.attrs["@pages"][0].attrs["@condition"].attrs["@switch1_valid"]=True
        with self.assertRaisesRegex(ValueError,"draft event differs"):
            guard(marshal.event_bytes(candidate),self.d)


if __name__=="__main__":
    cache=Path(sys.argv[1])
    d=Verify.d
    geometry=contact.inspect(json.loads((D.parent/"galar_b08u_wyndon_desk_contact.json").read_bytes()))
    check(geometry["front_desk_steps_from_public_arrival"]==16 and not geometry["real_action_event"],
          "original Wyndon still sealed; expect no active event")
    guard(marshal.event_bytes(attach_none(d)),d)
    print(json.dumps({**contact.engine(cache),"stock_unbound_staff_walk_cells":sprite(cache),
         "marker":"MAPID_GALAR_B08Y_INERT_SEMIFINAL_CLERK_MARSHAL_DRAFT",
         "draft_action_shape":1,"authored_flags_or_ids_bound":0,"registration_effects":0,
         "active_events":0,"dialogue_commands":0,"decline_original":"unproven",
         "repeat_original":"unproven","native":False,"files_written":0},sort_keys=True),flush=True)
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Verify))
    raise SystemExit(not r.wasSuccessful())
