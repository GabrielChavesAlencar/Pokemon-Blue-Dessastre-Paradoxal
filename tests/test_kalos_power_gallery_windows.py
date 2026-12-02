import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_power_gallery_windows','qa/kalos_fossil_windows','scripts/regions')]
import power_gallery_case as c

class PowerGalleryProof(unittest.TestCase):
    def test_aliases_exclude_index_physical_files_and_reserved_ids(self):
        idx={2:None,5:None}
        got=c.aliases(idx,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9})
        self.assertEqual(got,{c.HALL:4,c.GALLERY:6})
        with self.assertRaises(ValueError): c.aliases(idx,['Map002.rxdata'],set())

    def test_original_gallery_door_trainer_and_scope(self):
        l=c.w.opening_layouts(power_generator_mode=True)
        self.assertEqual(l[c.HALL]['links'][c.GALLERY],{'trigger':[21,3],'standing':[21,4],'event':2})
        self.assertEqual(c.gen.GATES[c.HALL,c.GALLERY][0],'generator')
        self.assertEqual(c.gen.ACTIONS[c.GALLERY][0],(2701,(8,18),'KALOS_POWER_GENERATOR_1','battle(:one)'))
        self.assertEqual(c.gen.TRAINERS[0],('BLUE_KALOS_POWER_GEN_M','Recruta',1,(('MIGHTYENA',34,'male'),)))
        self.assertNotIn('USINA_COMANDO',c.SCOPE)
