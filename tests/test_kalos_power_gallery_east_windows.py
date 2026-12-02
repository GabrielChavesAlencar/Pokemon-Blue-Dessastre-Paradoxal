import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_power_gallery_east_windows','qa/kalos_fossil_windows','scripts/regions')]
import power_gallery_east_case as c

class PowerGalleryEastProof(unittest.TestCase):
    def test_aliases_exclude_index_files_and_stock_references(self):
        idx={2:None,5:None}
        self.assertEqual(c.aliases(idx,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),{c.HALL:4,c.GALLERY:6})
        with self.assertRaises(ValueError): c.aliases(idx,['Map002.rxdata'],set())

    def test_authored_trainer_two_and_three_without_command(self):
        self.assertEqual(c.SCOPE,(c.HALL,c.GALLERY))
        self.assertEqual(c.gen.ACTIONS[c.GALLERY][1:3],(
            (2702,(20,19),'KALOS_POWER_GENERATOR_2','battle(:two)'),
            (2703,(25,15),'KALOS_POWER_GENERATOR_3','battle(:three)')))
        self.assertEqual(c.gen.TRAINERS[1:3],(
            ('BLUE_KALOS_POWER_GEN_M','Recruta',2,(('SCRAGGY',32,'male'),('GOLBAT',32,'male'))),
            ('BLUE_KALOS_POWER_GEN_M','Recruta',3,(('GOLBAT',32,'male'),('MIGHTYENA',32,'male')))))
