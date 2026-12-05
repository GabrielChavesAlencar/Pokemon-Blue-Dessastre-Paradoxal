"""Ownership models only. Never install or call a native checkpoint method here."""
from copy import deepcopy
import unittest

import paldea_a04ad_checkpoint_owner_contract as a


class PaldeaCheckpointOwnership(unittest.TestCase):
    def setUp(self):
        self.spec=a.read(a.HERE/a.SPEC)
        self.catalog=a.read(a.HERE/"paldea_lab_candidate.json")
        self.engine=a.read(a.ROOT/"site/public/data/regions.json")
        self.policy=(a.ROOT/"scripts/battle_polish/RegionalRespawn.rb").read_text(encoding="utf8")
        self.kanto=a.read(a.HERE/"kanto_remap_candidate.json")
        self.fresh={"engine_current":"PALDEA","verified_installed_owner":True,
                    "initial":"PALDEA","arrival":"fresh","native_initial_start":True}
        self.visitor={"engine_current":"PALDEA","verified_installed_owner":True,
                      "arrival":"travel","previous_engine_owner":"KANTO","native_owner_handoff":True}
        self.nurse={"geometry":deepcopy(a.GEOMETRY),"owner_action":True,"accepted":True,
                    "interpreted_actor":True,"compiled_authentic_center":True,
                    "native_checkpoint_witness":True}
        self.owned={"owner":"PALDEA","point":a.POINT.copy(),
                    "compiled_authentic_center":True,"engine_provenance":True}

    def check(self,scenario,expected):
        snapshot=deepcopy(scenario)
        self.assertEqual(a.classify_hypothetical(scenario),expected)
        self.assertEqual(scenario,snapshot)

    def test_current_policy_room_and_kanto_fallback_are_only_referenced(self):
        a.validate_current_reference(self.spec,self.catalog,self.engine,self.policy,self.kanto)
        cfg=deepcopy(self.spec)
        cfg["real_regional_owner_verified"]=True
        with self.assertRaisesRegex(ValueError,"cannot promote Paldea"):
            a.validate_current_reference(cfg,self.catalog,self.engine,self.policy,self.kanto)

    def test_legacy_supported_kanto_stays_under_native_policy(self):
        for point in ([282,7,8,2],[8001,27,11,8],None):
            self.check({"engine_current":"KANTO","old_native_point":point,"nurse":self.nurse},
                       "legacy_kanto_policy_untouched")

    def test_fake_visit_and_seeded_start_are_not_regional_authority(self):
        self.check({**self.fresh,"verified_installed_owner":False,"nurse":self.nurse},
                   "unverified_paldea_owner")
        self.check({**self.fresh,"native_initial_start":False,"nurse":self.nurse},
                   "unverified_paldea_arrival")
        self.check({**self.visitor,"native_owner_handoff":False,"nurse":self.nurse},
                   "unverified_paldea_arrival")

    def test_only_accepted_exact_nurse_in_actual_owner_context_counts_in_the_model(self):
        for arrival in (self.fresh,self.visitor):
            self.check({**arrival,"nurse":self.nurse},"hypothetical_owned_nurse_receipt")
        for key in ("owner_action","accepted","interpreted_actor","compiled_authentic_center","native_checkpoint_witness"):
            self.check({**self.fresh,"nurse":{**self.nurse,key:False}},"missing_safe_regional_point")
        for key,wrong in (("map_id",8012),("nurse_event_id",3),("counter",[27,11]),("facing",2)):
            decoy={**self.nurse,"geometry":{**self.nurse["geometry"],key:wrong}}
            self.check({**self.visitor,"nurse":decoy},"missing_safe_regional_point")

    def test_retain_owned_records_and_fail_closed_without_a_safe_fallback(self):
        self.check({**self.visitor,"remembered":self.owned},"hypothetical_keep_owned_local_record")
        foreign={**self.owned,"owner":"KANTO","point":[282,7,8,2]}
        self.check({**self.visitor,"remembered":foreign},"missing_safe_regional_point")
        self.check({**self.fresh,"fallback":self.owned},"missing_safe_regional_point")
        self.check({**self.fresh,"fallback":{**self.owned,"compiled_authentic_center":False},
                    "author_reviewed_regional_fallback":True},"missing_safe_regional_point")
        self.check({**self.fresh,"fallback":self.owned,"author_reviewed_regional_fallback":True},
                   "hypothetical_owned_safe_fallback")


if __name__=="__main__":
    unittest.main()
