import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_route13_bridge_windows','qa/kalos_fossil_windows','scripts/regions')]
import route13_bridge_case as c

class Route13BridgeProof(unittest.TestCase):
    def test_aliases_exclude_index_physical_files_and_reserved_ids(self):
        idx={2:None,5:None}
        got=c.aliases(idx,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9})
        self.assertEqual(got,{c.NORTH:4,c.SOUTH:6,c.LOBBY:11})
        with self.assertRaises(ValueError): c.aliases(idx,['Map002.rxdata'],set())

    def test_authored_bridge_port_rock_and_roster(self):
        layouts=c.w.opening_layouts(power_plant_mode=True)
        self.assertEqual(layouts[c.NORTH]['links'][c.SOUTH],{'trigger':[21,22],'standing':[21,21],'event':2})
        self.assertEqual(c.power.GATES[c.SOUTH,c.LOBBY][0],'access')
        self.assertEqual(c.power.ACTIONS[c.SOUTH][1],(2602,(18,9),'KALOS_POWER_PASS_ROCK','recover_pass'))
        self.assertEqual(c.power.TRAINERS[0],('BLUE_KALOS_POWER_FLARE_M','Recruta',0,
            (('HOUNDOOM',31,'male'),('GOLBAT',33,'male'))))
