"""Offline boundary and geometry consistency tests for the A08c source candidate."""
from itertools import product
import json
import unittest
import paldea_a08b_treasure_eatery as hall
import paldea_a08c_medali_secret_order as order

SIGNATURE=("grilled_rice_balls","medium","extra_crispy_fire_blast","lemon")


class SecretOrder(unittest.TestCase):
    def test_exhaustive_choices(self):
        counts={}
        for choices in product(*order.OPTIONS):
            with self.subTest(choices=choices):
                d=order.submit(order.Phase.TEST_OPEN,order.Mode.SECRET_ORDER,choices)
                expected=choices==SIGNATURE
                self.assertEqual(d.result,order.OrderResult.PASSED if expected else order.OrderResult.INCORRECT)
                self.assertEqual(d.phase,order.Phase.TEST_PASSED if expected else order.Phase.TEST_OPEN)
                self.assertEqual(d.layout,"stage" if expected else "dining")
                counts[d.result]=counts.get(d.result,0)+1
        self.assertEqual(counts,{order.OrderResult.PASSED:1,order.OrderResult.INCORRECT:134})

    def test_wrong_can_retry_without_passing(self):
        wrong=order.submit(order.Phase.TEST_OPEN,order.Mode.SECRET_ORDER,(*SIGNATURE[:3],"nothing"))
        self.assertEqual(wrong.result,order.OrderResult.INCORRECT)
        self.assertEqual(order.submit(wrong.phase,order.Mode.SECRET_ORDER,SIGNATURE).result,order.OrderResult.PASSED)

    def test_cancel_partial_incorrectly_typed_and_out_of_order(self):
        for bad in (None, (), SIGNATURE[:3], SIGNATURE + ("lemon",), list(SIGNATURE),
                    (True,*SIGNATURE[1:]), SIGNATURE[::-1], ("junk",*SIGNATURE[1:])):
            with self.subTest(bad=bad):
                d=order.submit(order.Phase.TEST_OPEN,order.Mode.SECRET_ORDER,bad)
                self.assertIs(d.result,order.OrderResult.CANCELLED if bad is None else order.OrderResult.INVALID)
                self.assertEqual((d.phase,d.layout),(order.Phase.TEST_OPEN,"dining"))
        with self.assertRaises(TypeError):
            order.submit(True,order.Mode.SECRET_ORDER,SIGNATURE)
        with self.assertRaises(TypeError):
            order.submit(order.Phase.TEST_OPEN,"medali_gym_secret_order",SIGNATURE)

    def test_before_registration(self):
        d=order.submit(order.Phase.NOT_ENROLLED,order.Mode.SECRET_ORDER,SIGNATURE)
        self.assertEqual((d.phase,d.result,d.layout),(order.Phase.NOT_ENROLLED,order.OrderResult.INACTIVE,"dining"))

    def test_ordinary_tera_and_followup_cannot_submit(self):
        for mode in (order.Mode.DINING,order.Mode.TERA_SERVICE,order.Mode.FOLLOWUP):
            for phase in order.Phase:
                d=order.submit(phase,mode,SIGNATURE)
                self.assertEqual((d.phase,d.result),(phase,order.OrderResult.OUTSIDE_SECRET_ORDER))

    def test_separate_later_counter_interaction_and_no_replay(self):
        d=order.submit(order.Phase.TEST_OPEN,order.Mode.SECRET_ORDER,SIGNATURE)
        self.assertTrue(order.followup_ready(d.phase,order.Mode.FOLLOWUP))
        self.assertFalse(order.followup_ready(d.phase,order.Mode.SECRET_ORDER))
        self.assertFalse(order.followup_ready(order.Phase.TEST_OPEN,order.Mode.FOLLOWUP))
        self.assertFalse(order.followup_ready(order.Phase.NOT_ENROLLED,order.Mode.FOLLOWUP))
        self.assertEqual(order.submit(d.phase,order.Mode.SECRET_ORDER,SIGNATURE).result,order.OrderResult.ALREADY_PASSED)

    def test_clues_map_to_fields_but_are_not_requirements(self):
        self.assertEqual(tuple(x.direction for x in order.CLUES),("adara","santiago","gisela","registration_hint"))
        self.assertEqual(tuple(x.evidence for x in order.CLUES),("unusual_ice_cream_stand_menu_item",
                        "blue_squawkabilly_call","writing_at_grated_door_below_steps","dining_office_worker_seasoning_tip"))
        self.assertEqual(tuple(x.answer for x in order.CLUES),SIGNATURE)
        self.assertEqual(order.submit(order.Phase.TEST_OPEN,order.Mode.SECRET_ORDER,SIGNATURE).phase,order.Phase.TEST_PASSED)

    def test_layout_selection_preserves_source_proofs_and_caps(self):
        d=order.submit(order.Phase.TEST_OPEN,order.Mode.SECRET_ORDER,SIGNATURE)
        p=hall.proof()
        self.assertEqual(d.layout,"stage")
        self.assertEqual(p["staging_public_cells"]-p["dining_public_cells"],32)
        self.assertIsNone(p["map_id"])
        self.assertFalse(p["battle_available"])


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(SecretOrder))
    if not result.wasSuccessful() or result.testsRun!=8:
        raise SystemExit(1)
    print("MAPID_PALDEA_A08C_MEDALI_SECRET_ORDER_OK "+json.dumps({
        "total_valid_combinations":135,"pass":1,"no_progress":134,"clues":4,
        "hall_layouts":2,"runtime_binding":False,"battle_binding":False,"map_id":None},sort_keys=True))
