"""Detached evidence and grant contract. No registry, scripts, save or bag writes."""
from dataclasses import dataclass
from pathlib import Path
import json
import unittest

GUIDE="https://www.scribd.com/document/995493068/Prima-2011-Pokemon-Black-White"
MANUAL="https://pkproject.net/juegos/manual/manual-NDS-Pokemon-Blanco-EN.pdf#page=18"
CAPTURE_PREFIX="https://static.guidestrats.com/images/05/21243/"
CAPTURES={
    "05-heading-downstairs-pokemon-bw-screenshot.jpg":"6238a774e2fd0485c7b101a9ee9837e8af4cc9a54246ec1c6255a1e8f27e98d1",
    "06-receiving-xtransceiver-from-mom-pokemon-bw-screenshot.jpg":"3c4604fe5458fe0cf2fc548a976547883b2ae4bd95e7226c00e3b28a1986bb15",
    "07-xtransceiver-in-game-details-pokemon-bw-screenshot.jpg":"e1bf355776e612a48d6558f2fa04e8682908ae70799f0bc824f328e25d97796d",
}
STARTERS=("SNIVY","TEPIG","OSHAWOTT")
CHOSEN="UNOVA_BW1_CHOSEN_STARTER"
CHAIN=("UNOVA_U07_STARTER_GIFT","UNOVA_U07_BIANCA_FIRST_BATTLE","UNOVA_U07_CHEREN_FIRST_BATTLE")
DONE="UNOVA_U07_MOM_XTRANSCEIVER"

@dataclass(frozen=True)
class ItemContract:
    display_name: str = "Xtransceiver"
    category: str = "KEY_ITEM"
    single_unit: bool = True
    consumed_by_use: bool = False
    in_battle: bool = False
    native_id: None = None
    pocket_index: None = None
    icon: None = None
    call_handler: None = None

ITEM=ItemContract()

@dataclass(frozen=True)
class Receipt:
    """Labels only: this object is not proof of native execution."""
    initial: str
    current: str
    # Expected author fixture, not Nintendo map numbering or original facing.
    map_reference: int
    actor: str
    actor_tile: tuple
    approach: tuple
    native_action_verified: bool
    caller_replayed: bool = False

@dataclass(frozen=True)
class GrantIntent:
    item: ItemContract
    units: int
    receipt_on_observed_commit: str

def plan(physical,progress,quantity,capacity,*,registered_exact_item):
    if (physical!=Receipt("UNOVA","UNOVA",4001,"UNOVA_NPC_MOM",(11,7),(11,8),True) or
        physical.native_action_verified is not True or physical.caller_replayed is not False or
        type(progress) is not dict or not all(type(k) is str for k in progress) or
        progress.get(CHOSEN) not in STARTERS or not all(progress.get(key) is True for key in CHAIN) or
        DONE in progress or registered_exact_item is not True or capacity is not True or
        type(quantity) is not int or quantity!=0):
        return None
    return GrantIntent(ITEM,1,DONE)

def confirm(before,after,progress,planning,*,physical,exact_item_already_verified):
    """Validate a native postcondition when one eventually exists. Never apply it."""
    if (type(before) is not dict or type(after) is not dict or
        type(before.get(ITEM.display_name,0)) is not int or
        type(after.get(ITEM.display_name)) is not int or type(planning) is not GrantIntent or
        planning!=plan(physical,progress,before.get(ITEM.display_name,0),True,
                       registered_exact_item=exact_item_already_verified)):
        return False
    # Another item, grant already present, unexpected quantity, failed change or
    # replay must be rejected. A completion flag is never written by this fixture.
    return after=={**before,ITEM.display_name:1}

class SourceContractTests(unittest.TestCase):
    def setUp(self):
        self.actor=Receipt("UNOVA","UNOVA",4001,"UNOVA_NPC_MOM",(11,7),(11,8),True)
        self.progress={CHOSEN:"TEPIG",**dict.fromkeys(CHAIN,True),"UNRELATED":True}

    def candidate(self,*,actor=None,progress=None,count=0,room=True,registered=True):
        return plan(self.actor if actor is None else actor,
                    self.progress if progress is None else progress,count,room,
                    registered_exact_item=registered)

    def test_item_identity_not_an_install_definition(self):
        self.assertEqual((ITEM.display_name,ITEM.category),("Xtransceiver","KEY_ITEM"))
        self.assertFalse(ITEM.consumed_by_use)
        self.assertFalse(ITEM.in_battle)
        self.assertTrue(ITEM.single_unit)
        self.assertTrue(all(getattr(ITEM,k) is None for k in ("native_id","pocket_index","icon","call_handler")))

    def test_each_real_starter_branch_requests_one_unit_only(self):
        for starter in STARTERS:
            progress={**self.progress,CHOSEN:starter}
            untouched=dict(progress)
            self.assertEqual(self.candidate(progress=progress),GrantIntent(ITEM,1,DONE))
            self.assertEqual(progress,untouched)

    def test_actor_remote_replay_and_wrong_region_refused(self):
        for bad in (Receipt("UNOVA","UNOVA",4001,"UNOVA_NPC_BIANCA",(11,7),(11,8),True),
                    Receipt("UNOVA","UNOVA",4001,"UNOVA_NPC_MOM",(11,7),(11,8),False),
                    Receipt("UNOVA","UNOVA",4001,"UNOVA_NPC_MOM",(11,7),(11,8),True,True),
                    Receipt("UNOVA","KANTO",4001,"UNOVA_NPC_MOM",(11,7),(11,8),True),
                    Receipt("DECADES","UNOVA",4001,"UNOVA_NPC_MOM",(11,7),(11,8),True),
                    Receipt("UNOVA","UNOVA",4000,"UNOVA_NPC_MOM",(11,7),(11,8),True)):
            with self.subTest(bad=bad):
                self.assertIsNone(self.candidate(actor=bad))

    def test_rival_or_starter_flags_cannot_be_faked(self):
        for key in CHAIN:
            for invalid in (False,1,"true"):
                self.assertIsNone(self.candidate(progress={**self.progress,key:invalid}))
            self.assertIsNone(self.candidate(progress={k:v for k,v in self.progress.items() if k!=key}))
        self.assertIsNone(self.candidate(progress={**self.progress,CHOSEN:"PIKACHU"}))

    def test_bag_full_lacks_item_definition_and_duplicate_fail_closed(self):
        self.assertIsNone(self.candidate(room=False))
        self.assertIsNone(self.candidate(registered=False))
        for count in (1,2,True,-1):
            self.assertIsNone(self.candidate(count=count))
        for prior in (True,False,None):
            self.assertIsNone(self.candidate(progress={**self.progress,DONE:prior}))
        self.assertEqual(self.candidate(room=True),GrantIntent(ITEM,1,DONE))

    def test_confirmation_is_observation_never_writes_or_awards_progress(self):
        before={"OTHER_ITEM":2}
        audit=lambda new:confirm(before,new,self.progress,self.candidate(),physical=self.actor,
                                 exact_item_already_verified=True)
        self.assertTrue(audit({"OTHER_ITEM":2,"Xtransceiver":1}))
        self.assertFalse(audit({"OTHER_ITEM":2}))
        self.assertFalse(audit({"OTHER_ITEM":2,"Xtransceiver":2}))
        self.assertFalse(audit({"OTHER_ITEM":3,"Xtransceiver":1}))
        self.assertFalse(audit({"OTHER_ITEM":2,"Xtransceiver":True}))
        self.assertEqual(before,{"OTHER_ITEM":2})
        self.assertNotIn(DONE,self.progress)
        self.assertFalse(confirm({"Xtransceiver":1},{"Xtransceiver":1},self.progress,self.candidate(),
                                 physical=self.actor,exact_item_already_verified=True))


def receipt(root):
    source=json.loads((root/"data/regions/unova-u07-nuvema-events.json").read_bytes())
    rows={row["key"]:row for row in source["events"]}
    assert all(rows[k]["installed"] is False for k in (*CHAIN,DONE))
    assert rows[DONE]["actor_npc_key"]=="UNOVA_NPC_MOM" and rows[DONE]["requires"]==[CHAIN[-1]]
    assert rows[DONE]["grants_once"]==[{"category":"KEY_ITEM","token":"XTRANSCEIVER","amount":1}]
    assert all(rows[k]["battle_policy"]=="ADVANCE_ON_LOSS" for k in CHAIN[1:])
    return {"verified_source_name":ITEM.display_name,"map_reference":4001,"continuity_not_rom_coordinates":True,
            "guide":[GUIDE,42,59,60],"hardware_manual":MANUAL,
            "capture_hashes":{CAPTURE_PREFIX+k:v for k,v in CAPTURES.items()},
            "visual_reference":"Dark grey wrist communicator with blue screen accents in the 2011 game capture",
            "evidence_scope":"Game B/W1 gift after both rival battles; a repeated-use camera communicator",
            "assumptions":"Bag-capacity and duplicate controls are MapID acceptance requirements, not claims about DS bag internals",
            "native_item_id_bound":False,"icon_copied":False,"runtime_item_or_story_enabled":False,
            "native_grants_executed":0,"action_binding_confirmed":False,"kind":ITEM.category}


if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(SourceContractTests)
    assert unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()
    print("UNOVA_BW1_XTRANSCEIVER_PROVENANCE_AND_INTENT_ONLY",json.dumps(receipt(Path(__file__).resolve().parents[2]),sort_keys=True))
