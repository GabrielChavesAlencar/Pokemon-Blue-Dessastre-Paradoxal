"""Verify the A04o in-memory integration without writing or launching a game."""
from copy import deepcopy
import os
from pathlib import Path
from unittest.mock import Mock
import unittest

import paldea_a04o_nemona_los_platos as qa

PROOF=qa.cabo.json_read(qa.cabo.HERE/"paldea_a04n_a04o_verified_receipt.json")


class IntegratedNemonaRoadProof(unittest.TestCase):
    def test_requires_exact_previous_game_engine_evidence(self):
        qa.accept_prior_battle_proof(PROOF)
        for flag in ("campaign_advanced","permanent_rewards_awarded"):
            modified=deepcopy(PROOF)
            modified[flag]=True
            with self.assertRaises(ValueError):
                qa.accept_prior_battle_proof(modified)
        for field,wrong in (("native_decision",3),("tera","PAWMI_NOT_SENT"),
                           ("wallet_restored",False),("second_touch_replayed",True),
                           ("gate_closed_before_and_after",False)):
            modified=deepcopy(PROOF)
            modified["native_battles"][1][field]=wrong
            with self.subTest(field=field), self.assertRaises(ValueError):
                qa.accept_prior_battle_proof(modified)

    def test_combining_two_owners_changes_only_area_local_road_keys(self):
        pose,story,gate,*_=qa.scene.local_inputs()
        source=qa.provenance.LOCKED
        facts=dict(marker=qa.provenance.MARKER,commit=source["commit"],verified_roles=source["assets"],
                   files_written=0,images_redistributed=0,battle_or_overworld_actor_activated=False,license_inferred=False)
        exact=[]
        for role,ae,ac,te,tc,zone in qa.roads.FROZEN:
            exact.append(dict(role=role,state="closed",area_one=dict(id=qa.AREA_ID,zone=zone,approach=list(ae),cap=list(ac)),
                              los_platos=dict(id=qa.TOWN_ID,approach=list(te),cap=list(tc))))
        edges=qa.roads.plan(dict(marker=qa.roads.closed.MARKER,paired_caps=exact,transfers_activated=0,
                                write_files=0,direct_mesagoza_warp=False))
        a={e["event_id"]:qa.roads.event(e) for e in edges if e["source"]==qa.AREA_ID}
        b=qa.scene.build(pose,facts,story,gate)
        ruby=qa.roads.engine.ruby
        maps=lambda events:qa.cabo.serialize(ruby("RPG::Map",events=events,width=58,height=52),
                                            qa.roads.engine.EVENT_CLASSES)
        out,new=qa.merge_area(maps(a),maps(b),edges)
        m=qa.cabo.loads(out).attrs["@events"]
        self.assertEqual(set(m),{1,2,101,102,103})
        self.assertEqual([(e["source"],e["event_id"],e["destination"]) for e in new],
                         [(8012,101,8001),(8001,1,8012),(8012,102,8001),(8001,2,8012),(8012,103,8001),(8001,3,8012)])
        self.assertEqual(m[qa.scene.ACTOR],b[qa.scene.ACTOR])
        self.assertEqual(m[qa.scene.TOUCH],b[qa.scene.TOUCH])
        a[4]=a[3]
        with self.assertRaises(ValueError):
            qa.merge_area(maps(a),maps(b),edges)

    def test_compound_native_receipt_requires_physical_return_and_nonce(self):
        nonce="2"*24
        path=Mock()
        path.read_text.return_value=f"{nonce},{qa.battle.ROAD_MARKER},104,2,2"
        facts=qa.battle.verify_round_trip(path,nonce)
        self.assertEqual(facts["return_to"],[8001,27,11])
        self.assertEqual(facts["blocked_gate_attempts"],2)
        with self.assertRaises(ValueError):
            qa.battle.verify_round_trip(path,"3"*24)
        path.read_text.return_value=f"{nonce},{qa.battle.ROAD_MARKER},0,2,2"
        with self.assertRaises(ValueError):
            qa.battle.verify_round_trip(path,nonce)

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"official Kanto extraction not provided")
    def test_exact_kanto_ground_has_realizable_two_way_detached_route(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"])
        out,facts=qa.compose(lambda rel:qa.cabo.read(root,rel),"source",PROOF)
        path=facts["route"]
        self.assertEqual(set(out),{qa.AREA,qa.TOWN,qa.roads.INDEX})
        self.assertEqual(path["steps"],102)
        self.assertEqual(path["warps"],2)
        self.assertEqual(path["closed_cap_attempt"],[8,28,1])
        self.assertEqual(path["native_scene_touch"],[2,28,2])
        self.assertEqual(path["area_to_town"]["event_id"],103)
        self.assertEqual(path["town_to_area"]["event_id"],3)
        self.assertEqual(facts["files_written"],0)
        self.assertTrue(facts["historical_starter_authority_missing"])
        self.assertFalse(facts["mesagoza_activated"])


if __name__=="__main__":
    unittest.main()
