import unittest
from dataclasses import replace
from un03_striaton_gym_plate_draft import RoomRun, action, can_challenge, move, prove, route
from un03_striaton_gym_floorplan import ENTRY, GUIDE_TALK, LEADER_TALK, ROOMS

class GymPlateDraft(unittest.TestCase):
    def test_walked_success_and_return(self):
        self.assertEqual(prove()["return_steps"],24)

    def test_reject_teleport_action(self):
        start=RoomRun()
        for delta in ((0,-7),(0,0),(1,-1)):
            with self.assertRaises(ValueError):
                move(start,delta)

    def test_reject_guide_from_door(self):
        start=RoomRun()
        self.assertEqual(action(start,"guide"),start)
        state,steps=route(start,GUIDE_TALK,(ROOMS[0].plates[1],))
        self.assertFalse(state.guide_seen)
        self.assertTrue(action(state,"guide").guide_seen)

    def test_must_return_to_door(self):
        state=replace(RoomRun(),position=LEADER_TALK,solved=2)
        self.assertTrue(can_challenge(state))
        self.assertFalse(action(state,"leave").ended)
        state,_steps=route(state,ENTRY)
        self.assertTrue(action(state,"leave").ended)

    def test_no_puzzle_bypass(self):
        self.assertIsNone(route(RoomRun(),LEADER_TALK,(ROOMS[0].plates[1],)))
