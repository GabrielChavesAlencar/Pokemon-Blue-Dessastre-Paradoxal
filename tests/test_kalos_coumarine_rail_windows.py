import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_coumarine_rail_windows','qa/kalos_fossil_windows','scripts/regions')]
import coumarine_rail_case as c

class CoumarineRailProof(unittest.TestCase):
    def test_aliases_exclude_index_physical_files_and_reserved_ids(self):
        index={2:None,5:None}
        got=c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9})
        self.assertEqual(list(got.values()),[4,6,11])
        with self.assertRaises(ValueError): c.aliases(index,['Map002.rxdata'],set())

    def test_platform_actions_are_canonical_native_transfers(self):
        layouts=c.w.opening_layouts(coumarine_rail_mode=True,tower_mega_mode=True)
        ids=dict(zip(c.SCOPE,(3,4,6),strict=True))
        for source,target,trigger,expected in ((c.LOWER,c.UPPER,[9,4],[8,5]),(c.UPPER,c.LOWER,[8,4],[9,5])):
            self.assertEqual(layouts[source]['links'][target]['trigger'],trigger)
            direction=c.rail.MONORAIL[source,target]
            page=c.rail.conductor_page({'target':target,'arrival':expected,'arrival_direction':2},ids,c.w.SPRITE,direction)
            cmds=[(cmd.attrs['@code'],cmd.attrs['@indent'],cmd.attrs['@parameters']) for cmd in page.attrs['@list']]
            self.assertEqual(page.attrs['@trigger'],0)
            self.assertEqual(cmds,[(111,0,[12,f'BlueKalosCoumarineRail.board?(:{direction})'.encode('ascii')]),
                (201,1,[0,ids[target],*expected,2,0]),(0,1,[]),(412,0,[]),(0,0,[])])
