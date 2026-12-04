"""Prove detached path and scope without launching Game.exe."""
import re
import unittest

import galar_b01d_terrain as terrain
import galar_b01d_player_home_native as probe
from test_galar_b01d_thresholds import verify, FACES


class HomeRoundTripContract(unittest.TestCase):
    def setUp(self):
        self.rb = (terrain.HERE/"galar_b01d_player_home_native.rb").read_text("utf-8")

    def test_pair_and_absent_weald(self):
        self.assertEqual(verify(terrain.read_doc("galar_b01d_inert_thresholds.json")),2)
        self.assertEqual(set(probe.IDS),{7000,7021})
        self.assertIn('[7001,7011,7012,7022,7023,7024].none?',self.rb)
        self.assertIn('POST_TO_HOME = [0,7021,12,11,8,0]',self.rb)
        self.assertIn('HOME_TO_POST = [0,7000,8,12,2,0]',self.rb)
        self.assertIn('town.data[8,11,1] = 1992',self.rb)
        self.assertEqual(self.rb.count('town.data[8,11,1] = '),1)
        self.assertEqual(self.rb.count('RPG::EventCommand.new(201'),1)
        self.assertEqual(self.rb.count('      event('),2)
        self.assertIn('closed_weald(4)',self.rb)
        self.assertIn('initial_bytes.each { |file,bytes| File.binwrite(file,bytes) }',self.rb)

    def test_walk_without_using_an_unreviewed_exit(self):
        outside = terrain.read_doc("galar_postwick_layout.json")["rows"]
        home = terrain.read_doc("galar_b01d_terrain_layouts.json")["maps"]["home"]["rows"]
        expected = [
            ("POST_TO_DOOR",outside,"P",(12,16),(8,12)),
            ("HOME_TO_FAMILY",home,".123",(12,11),(5,7)),
            ("HOME_TO_BEDROOM",home,".123",(5,7),(29,10)),
            ("HOME_TO_EXIT",home,".123",(29,10),(12,11)),
            ("POST_TO_WEALD",outside,"P",(8,12),(1,18)),
            ("POST_TO_START",outside,"P",(1,18),(12,16)),
        ]
        all_moves = 0
        for name,rows,allowed,(x,y),end in expected:
            line = re.search(rf'^  {name} = "([2468]+)"\.freeze$',self.rb,re.MULTILINE)
            self.assertIsNotNone(line,name)
            for direction in line[1]:
                dx,dy = FACES[int(direction)]
                x,y = x+dx,y+dy
                self.assertTrue(0 <= y < len(rows) and 0 <= x < len(rows[y]),name)
                self.assertIn(rows[y][x],allowed,name)
                all_moves += 1
            self.assertEqual((x,y),end,name)
        self.assertEqual(all_moves,96)
        self.assertLess(all_moves,300)
