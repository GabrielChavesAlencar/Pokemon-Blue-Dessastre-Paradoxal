import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_power_gallery_west_windows','qa/kalos_fossil_windows','scripts/regions')]
import power_gallery_west_case as c

class PowerGalleryWestProof(unittest.TestCase):
    def test_aliases_exclude_stock_and_compiled_refs(self):
        idx={2:None,5:None}
        self.assertEqual(c.aliases(idx,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.HALL:4,c.GALLERY:6,c.COMMAND:11})
        with self.assertRaises(ValueError): c.aliases(idx,['Map002.rxdata'],set())

    def test_original_three_rangers_and_command_gate(self):
        l=c.w.opening_layouts(power_generator_mode=True)
        self.assertEqual(l[c.GALLERY]['links'][c.COMMAND],{'trigger':[17,1],'standing':[17,2],'event':2})
        self.assertEqual(c.gen.GATES[c.GALLERY,c.COMMAND][0],'command')
        self.assertEqual(c.gen.ACTIONS[c.GALLERY][3:6],(
            (2704,(22,8),'KALOS_POWER_GENERATOR_4','battle(:four)'),
            (2705,(7,10),'KALOS_POWER_GENERATOR_5','battle(:five)'),
            (2706,(10,5),'KALOS_POWER_GENERATOR_6','battle(:six)')))
        self.assertEqual(c.gen.TRAINERS[3:6],(
            ('BLUE_KALOS_POWER_GEN_F','Recruta',4,(('SWALOT',34,'female'),)),
            ('BLUE_KALOS_POWER_GEN_F','Recruta',5,(('LIEPARD',31,'female'),('SWALOT',33,'female'))),
            ('BLUE_KALOS_POWER_GEN_F','Recruta',6,(('CROAGUNK',31,'female'),('SCRAGGY',31,'female'),('LIEPARD',31,'female')))))
