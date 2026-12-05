import unittest
from un03_striaton_gym_floorplan import ENTRY, GUIDE_TALK, LEADER_TALK, ROOMS, receipt, step_on_plate, walk

class GymPaperPlanTests(unittest.TestCase):
    def test_entry_and_guide_exist_but_no_leader_access(self):
        self.assertGreater(walk(ENTRY, GUIDE_TALK, 0), 0)
        self.assertIsNone(walk(ENTRY, LEADER_TALK, 0))

    def test_first_correct_plate_opens_only_its_curtain(self):
        state=step_on_plate(ROOMS[0].plates[1],0)
        self.assertEqual(state,1)
        self.assertIsNotNone(walk(ENTRY,ROOMS[1].plates[2],state))
        self.assertIsNone(walk(ENTRY,LEADER_TALK,state))

    def test_wrong_first_plate_and_premature_second_cannot_advance(self):
        self.assertEqual(step_on_plate(ROOMS[0].plates[0],0),0)
        self.assertEqual(step_on_plate(ROOMS[1].plates[2],0),0)

    def test_second_type_and_repeated_first(self):
        self.assertEqual(step_on_plate(ROOMS[0].plates[1],1),1)
        self.assertEqual(step_on_plate(ROOMS[1].plates[1],1),1)
        self.assertEqual(step_on_plate(ROOMS[1].plates[2],1),2)

    def test_return_remains_open_and_solved_plates_are_idempotent(self):
        self.assertGreater(walk(ENTRY,LEADER_TALK,2),0)
        self.assertEqual(walk(LEADER_TALK,ENTRY,2),walk(ENTRY,LEADER_TALK,2))
        self.assertEqual(step_on_plate(ROOMS[1].plates[2],2),2)

    def test_plan_does_not_activate_a_map_or_events(self):
        proof=receipt()
        self.assertFalse(proof["map_id_assigned"])
        self.assertFalse(proof["native_tested"])
        self.assertEqual(proof["native_events"],0)
        self.assertEqual(proof["maps_mounted"],0)

if __name__=="__main__":
    unittest.main()
