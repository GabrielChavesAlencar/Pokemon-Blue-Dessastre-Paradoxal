"""Static verification for a parked native design; no Action/game is emulated."""
import json
from pathlib import Path
import unittest
import galar_b01e_leon_court_contract as court
import galar_b01d_terrain as terrain

HERE = Path(__file__).resolve().parent
MOVE = {"2":(0,1),"4":(-1,0),"6":(1,0),"8":(0,-1)}

class LeonMeetingDesignTest(unittest.TestCase):
    def setUp(self):
        self.plan = terrain.read_doc("galar_b01e_leon_meeting_plan.json")
        self.old = terrain.read_doc("galar_b01e_postwick_cast_source.json")
        self.maps = {
            7000:terrain.read_doc("galar_postwick_layout.json"),
            7011:terrain.read_doc("galar_route01_layout.json"),
            7001:terrain.read_doc("galar_wedgehurst_layout.json"),
        }

    def test_actor_pins_and_deferred_authority(self):
        actor = self.plan["actor"]
        self.assertEqual(actor["source_key"],court.MEETING)
        self.assertEqual(actor["sprite_git_blob"],self.old["speaker_blobs"]["Graphics/Characters/NPC_SWSH_Leon.png"])
        self.assertEqual(self.plan["predecessor"]["run"],47320717800)
        self.assertIs(self.plan["active"],False)
        self.assertIs(self.plan["synthetic_only"],True)
        self.assertEqual((self.plan["warps"],self.plan["events_on_disk"]),(0,0))
        self.assertEqual(actor["at"],[14,12])
        self.assertEqual(actor["approach"],[14,13])
        rb = (HERE/"galar_b01e_leon_meeting_actor.rb").read_text("utf-8")
        self.assertIn(actor["sprite_git_blob"],rb)
        self.assertIn("check_event_trigger_there([0])",rb)
        self.assertIn("RPG::EventCommand.new(108",rb)
        for prohibited in ("RPG::EventCommand.new(201","pbAddPokemon","save_data(","Game.save","$game_switches"):
            self.assertNotIn(prohibited,rb)

    def test_dry_plan_does_not_touch_actor_station_or_deep_gate(self):
        actor = self.plan["actor"]
        self.assertEqual(self.plan["route"],list(court.EXPECTED_VISITS))
        self.assertEqual(self.plan["return_court"],list(court.COURT))
        self.assertEqual(self.plan["seams"],[[7000,"North",25,7011,"South",14],
                                             [7011,"North",17,7001,"South",16]])
        self.assertEqual(self.maps[7001]["rows"][12][14],"P")
        self.assertEqual(self.maps[7001]["rows"][11][11],"T")
        self.assertEqual([d["start"] for d in self.plan["segments"]],
                         [[12,16],[14,24],[16,28],[14,13],[11,12],[17,1],[25,1]])
        self.assertEqual([d["end"] for d in self.plan["segments"]],
                         [[25,1],[17,1],[14,13],[11,12],[16,28],[14,24],[27,19]])
        steps = 12  # Three ordinary steps per seam traversal, four traversals.
        for s in self.plan["segments"]:
            x,y = s["start"]
            rows = self.maps[s["id"]]["rows"]
            for d in s["dirs"]:
                dx,dy = MOVE[d]; x += dx; y += dy
                self.assertTrue(0 <= y < len(rows) and 0 <= x < len(rows[y]))
                self.assertIn(rows[y][x],s["allow"])
                self.assertNotEqual((s["id"],x,y),(actor["id"],*actor["at"]))
                self.assertNotEqual((s["id"],x,y),tuple(self.plan["sealed_station"]))
                steps += 1
            self.assertEqual([x,y],s["end"])
        self.assertEqual(steps,self.plan["steps"])
        self.assertLess(steps,300)
