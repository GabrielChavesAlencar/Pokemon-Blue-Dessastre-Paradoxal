import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_power_lobby_windows','qa/kalos_fossil_windows','scripts/regions')]
import power_lobby_case as c

class PowerLobbyProof(unittest.TestCase):
    def test_aliases_exclude_index_physical_files_and_reserved_ids(self):
        idx={2:None,5:None}
        got=c.aliases(idx,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9})
        self.assertEqual(got,{c.SOUTH:4,c.LOBBY:6,c.HALL:11})
        with self.assertRaises(ValueError): c.aliases(idx,['Map002.rxdata'],set())

    def test_authored_lobby_hall_ports_and_scoped_roster(self):
        l=c.w.opening_layouts(power_plant_mode=True)
        self.assertEqual(l[c.LOBBY]['links'][c.HALL]['trigger'],[9,1])
        self.assertEqual(c.power.GATES[c.SOUTH,c.LOBBY][0],'access')
        self.assertEqual(c.power.GATES[c.LOBBY,c.HALL][0],'hall')
        self.assertEqual(c.power.ACTIONS[c.LOBBY][0],(2601,(9,5),'KALOS_POWER_LOBBY_FLARE','battle(:entrance)'))
        self.assertEqual(c.power.TRAINERS[1],('BLUE_KALOS_POWER_FLARE_M','Recruta',1,
            (('SCRAGGY',32,'male'),('CROAGUNK',32,'male'))))
