import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_power_corridor_windows','qa/kalos_fossil_windows','scripts/regions')]
import power_corridor_case as c

class PowerCorridorProof(unittest.TestCase):
    def test_aliases_exclude_index_physical_files_and_reserved_ids(self):
        idx={2:None,5:None}
        got=c.aliases(idx,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9})
        self.assertEqual(got,{c.LOBBY:4,c.HALL:6})
        with self.assertRaises(ValueError): c.aliases(idx,['Map002.rxdata'],set())

    def test_authored_port_and_original_panel_without_generator(self):
        l=c.w.opening_layouts(power_plant_mode=True)
        self.assertEqual(l[c.LOBBY]['links'][c.HALL]['trigger'],[9,1])
        self.assertEqual(set(l[c.HALL]['links']),{c.LOBBY})
        self.assertEqual(c.power.GATES[c.LOBBY,c.HALL][0],'hall')
        self.assertEqual(c.power.ACTIONS[c.HALL],(
            (2601,(16,9),'KALOS_POWER_CORRIDOR_FLARE','battle(:corridor)'),
            (2602,(20,5),'KALOS_POWER_STATUS_PANEL','crisis_panel')))
        self.assertEqual(c.power.TRAINERS[2],('BLUE_KALOS_POWER_FLARE_F','Recruta',2,
            (('CROAGUNK',31,'female'),('GOLBAT',33,'female'))))
