import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_power_command_admin_windows','qa/kalos_fossil_windows','scripts/regions')]
import power_command_admin_case as c

class PowerCommandAdminProof(unittest.TestCase):
    def test_aliases_exclude_stock_and_compiled_refs(self):
        idx={2:None,5:None}
        self.assertEqual(c.aliases(idx,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.GALLERY:4,c.COMMAND:6})
        with self.assertRaises(ValueError): c.aliases(idx,['Map002.rxdata'],set())

    def test_original_command_port_and_authored_events(self):
        l=c.w.opening_layouts(power_generator_mode=True)
        self.assertEqual(l[c.GALLERY]['links'][c.COMMAND],{'trigger':[17,1],'standing':[17,2],'event':2})
        self.assertEqual(c.gen.GATES[c.GALLERY,c.COMMAND][0],'command')
        self.assertEqual(c.gen.ACTIONS[c.COMMAND][:2],(
            (2701,(9,13),'KALOS_POWER_ADMIN','battle(:admin)'),
            (2702,(15,10),'KALOS_POWER_ALIANA','battle(:aliana)')))
        self.assertEqual(c.gen.TRAINERS[6],('BLUE_KALOS_POWER_ADMIN','Administrador',0,(('HOUNDOOM',36,'male'),)))
