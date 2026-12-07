"""Physical contact evidence for the public Wyndon counter, not a Cup witness.
The exact packed Decades v21.1 code is only parsed, never evaluated.
"""
from copy import deepcopy
from hashlib import sha1
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import unittest
import zlib

from PIL import Image
import galar_b08f_wyndon_stadium_reception as lobby
import galar_b08s_wyndon_public_foyer_door as door
from galar_postwick_pilot import check, loads
import galar_b07a_spikemuth_dry_alley as render
from galar_b05a_route06_terraces import walk

Q=Path(__file__).resolve().parent
FOYER_SHA="337a1f2052a3c4fc9d73de397a8af9dfa0660f77dcc89555f68b800d48c990a0"
A=(30,21)
DESK=(30,20)
ROLE="wyndon_semifinal_registration_clerk"
STOCK="GALARIAN_SWSH_LEAGUESTAFF_MAN"
STOCKS={
  "trainer_types_CTPBS.txt":"efe1085d4e5d8195bac3f3b8be1eb90ad41563ba",
  "trainers.txt":"6a4ef92b4477c0980276710bfb02b3316c77fc9b",
  "trainers_story_mode.txt":"c571b61202e53b47e792fbec5800a31eabfe3854",
  "trainers_battle_mode.txt":"f074b22ca885b26fbdb96485be1b7623264876fd",
}


def pinned(p,tag):
    raw=p.read_bytes()
    check(sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==tag,"wrong pinned source "+p.name)
    return raw


def method(text,name):
    found=re.search(rb"(?m)^([ \t]*)def "+re.escape(name)+rb"\([^\r\n]*\)\r?\n(.*?)(?=^\1end\b|\Z)",
                    text,re.S|re.M)
    return found[2] if found else None


def engine(cache):
    arc=pinned(cache/"Scripts.rxdata","0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35")
    sections=[zlib.decompress(pack) for _,name,pack in loads(arc) if pack]
    look=[method(x,b"check_event_trigger_there") for x in sections if b"class Game_Player" in x]
    counter=[method(x,b"counter?") for x in sections if b"class Game_Map" in x]
    look=[x for x in look if x]
    counter=[x for x in counter if x]
    check(len(look)==len(counter)==1,"exact base method not uniquely present")
    front=look[0]
    x=front.find(b".counter?")
    check(x>0 and b"at_coordinate?" in front[:x] and b"at_coordinate?" in front[x:] and
          b"event.start" in front[x:] and b"triggers.include?(event.trigger)" in front[x:],
          "ordinary Action front / optional second tile algorithm differs")
    check(re.search(rb"(?m)^\s*passage\s*=\s*@passages\[tile_id\]",counter[0]) and
          re.search(rb"\bpassage\s*&\s*(?:0x80|128)\s*==\s*(?:0x80|128)\b",counter[0]),
          "packed counter bit differs")
    return {"front_and_counter_hop_confirmed_in_source":True,"raw_counter_bit":128}


def assets(cache):
    sprite=pinned(cache/"staff.png","196dbe6bf2a2d788f6e7f54ea02b9c8c0ed4da0e")
    with Image.open(BytesIO(sprite)) as png:
        check(png.format=="PNG" and png.mode=="RGBA" and png.size==(256,256),"incorrect staff sprite")
        alpha=png.getchannel("A")
        states=[alpha.crop((x,y,x+64,y+64)).getbbox() for y in range(0,256,64) for x in range(0,256,64)]
        check(len(states)==16 and all(states),"incomplete stock staff four-by-four sheet")
    pbs={p:pinned(cache/p,tag).decode("utf-8-sig") for p,tag in STOCKS.items()}
    ix=lambda s: re.findall(r"(?m)^\[([^]\r\n]+)\]",s)
    check(ix(pbs["trainer_types_CTPBS.txt"]).count(STOCK)==1 and not any(
          h.split(",")[0]==STOCK for k,v in pbs.items() if k.startswith("trainers")
          for h in ix(v)),"clerk must be a contact, never inferred as a stock trainer battle")
    return 16


def candidate_request(*,round_kind,trigger,facing,position,contact):
    # No event or state receipt is emitted: classification only. The source
    # standing axis is ours, not Switch coordinates or a registered NPC ID.
    return (round_kind,trigger,facing,position,contact)==("semifinals","action_button",8,A,ROLE)


def inspect(doc):
    check(doc["schema"]=="blue-galar-wyndon-public-desk-contact-source-v1" and
          doc["status"]=="inert_physical_contact_preflight" and doc["enabled"] is False and
          all(doc[k] is None for k in ("map_id","npc_id","registration_receipt")),
          "inspection is not approval, registration or an actor allocation")
    check(doc["foyer"]=={"sha256":"337a1f2052a3c4fc9d73de397a8af9dfa0660f77dcc89555f68b800d48c990a0","public_door_run":47832400174,"nominations_run":47835755253,"public_arrival":[30,37],"public_action_stance":[30,21],"required_facing":8,"desk_cap":[30,20],"hypothetical_second_cell":[30,19],"second_cell_is_not_actor_binding":True,"side_gate_caps":[[19,7],[41,7]],"ground_map_changes":0},"wrong desk axis or modified public foyer")
    check(doc["original"]=={"primary_capture":"https://www.youtube.com/watch?v=QY43L3REPxY","foyer_capture":"https://www.supersoluce.com/sites/default/files/node/2802345/soluce-pokemon-epee-bouclier-winscor-015.jpg","corroboration":"https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-champion-cup/wyndon-stadium-semifinals","round_scope":"initial_semifinals","action":"manual_staff_desk_contact_before_locker","other_desk_phase":"finals_separate_b08k"},"wrong source or Finals mixed with this contact")
    check(doc["candidate_source_asset"]=={"field":"Graphics/Characters/NPC_SWSH_LeagueStaff_Man.png","git_blob":"196dbe6bf2a2d788f6e7f54ea02b9c8c0ed4da0e","stock_trainer_type":"GALARIAN_SWSH_LEAGUESTAFF_MAN","use_stock_trainer_battle":False,"bind_field_sprite":False},
          "stock staff may not be bound or used as a trainer")
    check(set(doc["still_blocked"])=={"real_foyer_map_and_reception_event_ownership","authorized_asset_scene_binding_and_actor_pose","full_raw_counter_bit_or_separately_audited_local_contact","explicit_round_readiness_and_acceptance_in_owner_runtime"} and
          set(doc["excludes"])=={"automatic_registration_on_arrival","Hop_as_clerk","Ball_Guy_as_clerk","hotel_clerk","east_gate","west_gate","locker_travel","pitch","finals","battles"},
          "must keep internal gates, finals and registration blocked")
    rows=lobby.layout()
    receipt=lobby.indoor.role_observation()
    premise=lobby.compile_reception(rows,receipt,*lobby.prior())
    public=door.proof()
    f,d,digest=render.render(rows,lobby.SIZE,lobby.indoor.ROLE,3)
    old_door=json.loads((Q/"galar_b08t_wyndon_door_id_nomination.json").read_text())
    check(not old_door["enabled"] and old_door["destination_profile"] is None and
          premise["closed"]==4 and not premise["registration_service"] and not premise["locker_room"] and
          public["inside_landing_to_desk_stance_steps"]==16 and premise["map_sha256"]==digest==FOYER_SHA and
          public["active_transfers"]==0 and public["sealed_geometry_sha256"][1]==FOYER_SHA,
          "the original dry foyer and inactive public approach must be exact")
    check(A==lobby.MARK["reception_desk"] and DESK==lobby.CAP["reception_desk"] and
          A[0]==DESK[0] and A[1]-1==DESK[1] and A in d and f[DESK]=="B" and f[30,19]=="T" and
          all(p not in d for p in lobby.CAP.values()) and (30,19) not in d,
          "a player should stand one tile away, not walk on the staff counter")
    path=walk(lobby.MARK["forecourt"],d)
    check(path[A]==16 and lobby.MARK["west_gate"] in path and lobby.MARK["east_gate"] in path and
          DESK not in path and all(p not in path for p in lobby.CAP.values()),"closed cap lost its collision")
    # The available source gives only the low directional mask, not the raw
    # passage entry's counter bit. Do not guess its value or alter shared wall.
    check(lobby.indoor.ROLE["B"]==(542,15,0) and receipt["slots"]["wall"]==
          {"id":542,"directions_mask":15,"priority":0},"different counter/collision provenance")
    return {"marker":"MAPID_GALAR_B08U_PUBLIC_DESK_ACTION_INERT",
            "semifinals_explicit_action_only":True,"front_desk_steps_from_public_arrival":path[A],
            "counter_tile_low_direction_mask":15,"full_raw_counter_bit_verified_for_this_tile":False,
            "raw_counter_or_explicit_scene_contact_still_required":True,"staff_asset_reference_only":True,
            "actor_or_map_ids":0,"lobby_registration_changed":False,"opening_or_gate_changes":0,
            "real_action_event":False,"battle":False,"files_written":0,"native":False}


class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=json.loads((Q/"galar_b08u_wyndon_desk_contact.json").read_text())

    def test_facing_action_contact_and_return_approach_only(self):
        self.assertEqual(inspect(self.d)["front_desk_steps_from_public_arrival"],16)
        self.assertTrue(candidate_request(round_kind="semifinals",trigger="action_button",facing=8,position=A,contact=ROLE))

    def test_no_walk_or_touch_or_wrong_contact(self):
        plan=dict(round_kind="semifinals",trigger="action_button",facing=8,position=A,contact=ROLE)
        for k,v in (("round_kind","finals"),("trigger","arrival"),("trigger","player_touch"),("trigger","autorun"),
                    ("position",(30,37)),("position",(19,8)),("position",(41,8)),("facing",2),("facing",4),
                    ("contact","Hop"),("contact","Ball Guy"),("contact","hotel_clerk"),("contact","gate_guard")):
            self.assertFalse(candidate_request(**{**plan,k:v}))

    def test_no_activation_or_use_as_battle(self):
        for k,v in (("enabled",True),("map_id",7036),("npc_id",1),("registration_receipt","DONE")):
            with self.assertRaisesRegex(ValueError,"not approval"):
                inspect({**self.d,k:v})
        d=deepcopy(self.d)
        d["candidate_source_asset"]["use_stock_trainer_battle"]=True
        with self.assertRaisesRegex(ValueError,"stock staff"):
            inspect(d)


if __name__=="__main__":
    cache=Path(sys.argv[1])
    Cases.setUpClass()
    print(json.dumps({**inspect(Cases.d),**engine(cache),"stock_unbound_staff_walk_cells":assets(cache)},sort_keys=True),flush=True)
    v=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Cases))
    raise SystemExit(not v.wasSuccessful())
