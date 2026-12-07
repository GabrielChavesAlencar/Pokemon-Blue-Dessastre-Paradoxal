"""A11c finite QA: Kofu's original tutorial evidence requirements without game state."""
from dataclasses import replace
from itertools import permutations
import json
import unittest

import paldea_a11a_cascarrafa_terraces as city
import paldea_a11b_porto_marinada as port
import paldea_a11c_kofu_tutorial as k

CANONICAL=(
    k.Receipt(k.Source.GYM_FIRST_APPROACH,k.Event.WALLET_ERRAND_GIVEN,k.Subject.KOFU_WALLET),
    k.Receipt(k.Source.HUGO_TEST,k.Event.HUGO_RESULT,k.Subject.HUGO_TRIAL,k.Participant.PLAYER),
    k.Receipt(k.Source.MARKET_KOFU,k.Event.WALLET_RETURN_ACKNOWLEDGED,k.Subject.KOFU_WALLET),
    k.Receipt(k.Source.MARKET_KOFU,k.Event.TUTORIAL_ASSIGNED,k.Subject.HOENN_WAKAME),
    k.Receipt(k.Source.MARKET_TUTORIAL,k.Event.TUTORIAL_RESULT,k.Subject.HOENN_WAKAME,k.Participant.PLAYER),
    k.Receipt(k.Source.MARKET_KOFU,k.Event.KOFU_ACCEPTED_WAKAME,k.Subject.HOENN_WAKAME),
    k.Receipt(k.Source.GYM_RECEPTION,k.Event.REPORT_ACCEPTED,k.Subject.RETURN_TO_GYM),
)


def sequence(receipts):
    phase=k.Phase.NOT_STARTED
    for receipt in receipts:
        phase=k.apply(phase,receipt)
    return phase


class Kofu(unittest.TestCase):
    def test_exact_sequence_and_semantics(self):
        self.assertEqual([sequence(CANONICAL[:i]) for i in range(8)],list(k.Phase))
        self.assertTrue(k.gym_handoff_ready(sequence(CANONICAL),k.Source.GYM_RECEPTION))

    def test_every_ordering_only_one_valid(self):
        passed=0
        count=0
        for order in permutations(CANONICAL):
            count+=1
            if sequence(order) is k.Phase.GYM_RECEPTION_REPORTED:
                self.assertEqual(order,CANONICAL)
                passed+=1
        self.assertEqual((count,passed),(5040,1))

    def test_cannot_return_wallet_or_assign_test_without_hugo_win(self):
        p=sequence(CANONICAL[:1])
        self.assertIs(k.apply(p,CANONICAL[2]),p)
        self.assertIs(k.apply(p,CANONICAL[3]),p)
        for bad in (k.Participant.OPPONENT,k.Participant.UNVERIFIED,None):
            self.assertIs(k.apply(p,replace(CANONICAL[1],winner=bad)),p)

    def test_tutorial_winner_and_lot_must_match(self):
        p=sequence(CANONICAL[:4])
        e=CANONICAL[4]
        for source in k.Source:
            if source is not k.Source.MARKET_TUTORIAL:
                self.assertIs(k.apply(p,replace(e,source=source)),p)
        for bad in (replace(e,subject=k.Subject.OTHER_LOT),replace(e,winner=k.Participant.OPPONENT),
                    replace(e,winner=k.Participant.UNVERIFIED),replace(e,winner=None),
                    replace(e,winner="player"),None):
            self.assertIs(k.apply(p,bad),p)
        self.assertIs(k.apply(p,e),k.Phase.TUTORIAL_WIN_VERIFIED)

    def test_winning_is_not_post_tutorial_handoff_or_later_reception(self):
        won=sequence(CANONICAL[:5])
        self.assertIs(k.apply(won,CANONICAL[6]),won)
        self.assertFalse(k.gym_handoff_ready(won,k.Source.GYM_RECEPTION))
        accepted=k.apply(won,CANONICAL[5])
        self.assertIs(accepted,k.Phase.MARKET_TEST_PASSED)
        self.assertFalse(k.gym_handoff_ready(accepted,k.Source.GYM_RECEPTION))
        self.assertIs(k.apply(accepted,replace(CANONICAL[-1],source=k.Source.MARKET_KOFU)),accepted)
        completed=k.apply(accepted,CANONICAL[-1])
        for source in k.Source:
            self.assertEqual(k.gym_handoff_ready(completed,source),source is k.Source.GYM_RECEPTION)

    def test_no_duplicate_advance_or_after_report(self):
        for i,e in enumerate(CANONICAL):
            p=sequence(CANONICAL[:i+1])
            self.assertIs(k.apply(p,e),p)
        p=sequence(CANONICAL)
        for e in CANONICAL:
            self.assertIs(k.apply(p,e),p)

    def test_stage_does_not_expose_transaction_or_ownership(self):
        self.assertEqual(set(k.Receipt.__dataclass_fields__),{"source","event","subject","winner"})
        self.assertNotIn("auction",set(v.name.lower() for v in k.Phase))
        with self.assertRaises(TypeError):
            k.apply("market_test_passed",CANONICAL[-1])

    def test_port_and_city_hold_existing_scopes(self):
        a,b=city.proof(),port.proof()
        self.assertEqual((a["geometry_sha256"],b["geometry_sha256"]),(
            "a72048a0b676c698f12415d0980896c5710d8d5c901ccf729ab2d9fa709abd31",
            "8ce7b906da8c78f71f4b5a79d04f8b916a0f244848a7cf7f54f7e901030520e1"))
        self.assertEqual((a["events"],b["events"],a["transfers"],b["transfers"]),(0,0,0,0))
        self.assertFalse(a["kofu_battle_available"] or b["auction_available"])


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Kofu))
    if not result.wasSuccessful() or result.testsRun!=8:
        raise SystemExit(1)
    print("MAPID_PALDEA_A11C_KOFU_TUTORIAL_SOURCE_OK "+json.dumps({
        "ordered_receipts":7,"sequence_permutations":5040,"accepted_orderings":1,
        "requires_player_win_and_hoenn_wakame":True,"ordinary_market_rejected":True,"reception_separate":True,
        "native_binding":False,"money_or_inventory_mutation":False,"auction_engine":False,
        "battle_available":False,"map_allocations":0},sort_keys=True))
