from dataclasses import replace
import json
import unittest

from alola_bridge_rescue_rule import Refused
from alola_welcome_iki_gate import IKI, ThanksAtIki
from alola_welcome_iki_gate_test import TestIkiPostRescue as Fixture
from alola_passport_persistence import DetachedSlot, MENU_ENTRY, PassportProjection, SaveOwner


class PassportTests(unittest.TestCase):
    def setUp(self):
        case=self.case=Fixture()
        case.setUp()
        self.keys=SaveOwner("1"*32,"2"*32,"3"*32,"ULTRA_MOON")
        case.state=ThanksAtIki(case.c,case.player,case.rs,case.actor,case.storage,
                               passport_save_owner=self.keys)
        self.model=PassportProjection(case.storage,case.player,case.c,self.keys)
        self.seed=DetachedSlot(case.storage,case.player,case.c,self.keys,
                               "ALOLA",object(),case.d)

    def issued(self):
        self.case.records()
        return self.model.issue(self.seed,self.case.state,self.case.both)

    def test_new_passport_round_trips_on_same_slot_without_touching_existing_objects(self):
        case=self.case
        self.assertIsNone(self.model.entry(self.seed))
        out=self.issued()
        self.assertIsNone(self.seed.passport)
        self.assertIs(self.seed.trainer_card,out.trainer_card)
        self.assertIs(self.seed.pokedex,out.pokedex)
        self.assertEqual(self.model.entry(out),MENU_ENTRY)
        raw=json.dumps(json.loads(out.passport),separators=(",",":"),sort_keys=True).encode("ascii")
        # Reopen with fresh live references to the same stable save/journey,
        # as serialization doesn't retain in-process object identities.
        storage,player,campaign=object(),object(),object()
        reopened=replace(out,authority=storage,player=player,campaign=campaign,passport=raw)
        loaded=PassportProjection(storage,player,campaign,self.keys)
        self.assertEqual(loaded.entry(reopened),MENU_ENTRY)
        self.assertEqual(raw,out.passport)
        self.assertEqual(json.loads(raw),{"v":1,"site":IKI,"edition":"ULTRA_MOON",
            "case":"kukui_after_owned_iki_return","journey":"3"*32,"save":"1"*32,"trainer":"2"*32})
        with self.assertRaises(Refused): loaded.issue(reopened,case.state,case.both)

    def test_preexisting_trainer_card_or_pokedex_does_not_qualify(self):
        c=self.case
        invalid=(object(),c.state,replace(c.both,passport=self.seed.trainer_card))
        self.assertIsNone(self.model.entry(self.seed))
        for state,record in ((invalid[0],c.both),(invalid[1],c.both),(c.state,invalid[2])):
            with self.assertRaises(Refused): self.model.issue(self.seed,state,record)
        c.welcome()
        # Recognition that a record already exists is not an issuance witness.
        c.state.records(c.mark("KUKUI","pokedex_and_trainer_passport"),c.both,c.both)
        with self.assertRaises(Refused): self.model.issue(self.seed,c.state,c.both)
        self.assertIsNone(self.model.entry(self.seed))

    def test_foreign_region_holder_edition_campaign_and_forged_receipt_do_not_consume(self):
        c=self.case
        c.records()
        for other in (replace(self.seed,region="KANTO"),replace(self.seed,authority=object()),
                replace(self.seed,player=object()),replace(self.seed,campaign=object()),
                replace(self.seed,owner=replace(self.keys,save_key="4"*32)),
                replace(self.seed,owner=replace(self.keys,trainer_key="4"*32)),
                replace(self.seed,owner=replace(self.keys,journey_key="4"*32)),
                replace(self.seed,owner=replace(self.keys,edition="ULTRA_SUN"))):
            with self.assertRaises(Refused): self.model.issue(other,c.state,c.both)
        stolen_owner=replace(self.keys,save_key="4"*32)
        impostor=PassportProjection(c.storage,c.player,c.c,stolen_owner)
        with self.assertRaises(Refused): impostor.issue(replace(self.seed,owner=stolen_owner),c.state,c.both)
        with self.assertRaises(Refused): self.model.issue(self.seed,c.state,replace(c.both))
        self.assertEqual(self.model.entry(self.model.issue(self.seed,c.state,c.both)),MENU_ENTRY)

    def test_duplicate_or_blank_snapshot_replay_refused(self):
        c=self.case
        issued=self.issued()
        for snapshot in (issued,self.seed):
            with self.assertRaises(Refused): self.model.issue(snapshot,c.state,c.both)
        self.assertEqual(self.model.entry(issued),MENU_ENTRY)

    def test_strict_saved_schema_wrong_case_and_cross_save_rejected(self):
        actual=self.issued()
        for raw in (b"{}",actual.passport+b"\n",actual.passport.replace(b'"v":1',b'"v":1,"v":1'),
                actual.passport.replace(b"kukui_after_owned_iki_return",b"trainer_card"),
                actual.passport.replace(b'"v":1',b'"v":2'),
                actual.passport.replace(b'"v":1',b'"v":1,"champion":true')):
            with self.assertRaises(Refused): self.model.entry(replace(actual,passport=raw))
        for edit in ({"save_key":"4"*32},{"trainer_key":"4"*32},{"journey_key":"4"*32},{"edition":"ULTRA_SUN"}):
            owner=replace(self.keys,**edit)
            c=self.case
            alt=PassportProjection(c.storage,c.player,c.c,owner)
            with self.assertRaises(Refused): alt.entry(replace(actual,owner=owner))


if __name__=="__main__":
    unittest.main()
