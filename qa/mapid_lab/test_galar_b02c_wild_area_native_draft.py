import re
import unittest

import galar_b02c_wild_area_corridor as corridor
import galar_b02c_wild_area_native as native
from galar_postwick_pilot import ROOT


class ParkedNative(unittest.TestCase):
    def test_319_cells_and_only_six_reciprocal_seams_in_movelist(self):
        rows=native.moves().decode("ascii").splitlines()
        self.assertEqual(len(rows),318)
        self.assertTrue(all(re.fullmatch(r"[2468],(?:7038|7039|7042|7002),[0-9]{1,2},[0-9]{1,2}",r)
                            for r in rows))
        here=corridor.START
        crossings=[]
        vectors={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}
        for i,row in enumerate(rows):
            d,map_id,x,y=map(int,row.split(","))
            if here[0]!=map_id:
                crossings.append((here,d,(map_id,x,y)))
            else:
                dx,dy=vectors[d]
                self.assertEqual((x,y),(here[1]+dx,here[2]+dy))
            here=(map_id,x,y)
            if i==158:
                self.assertEqual(here,corridor.FINISH)
        self.assertEqual(here,corridor.START)
        self.assertEqual(crossings,[
            ((7038,15,0),8,(7039,25,41)),
            ((7039,39,0),8,(7042,39,37)),
            ((7042,34,0),8,(7002,51,45)),
            ((7002,51,45),2,(7042,34,0)),
            ((7042,39,37),2,(7039,39,0)),
            ((7039,25,41),2,(7038,15,0)),
        ])

    def test_heavy_workflow_stays_outside_active_workflows(self):
        self.assertFalse((ROOT/".github/workflows/mapid-galar-b02c-wild-area-native.yml").exists())
        draft=(ROOT/"docs/galar/qa/B02C_WILD_AREA_WINDOWS_DRAFT.yml").read_text(encoding="utf8")
        self.assertIn("windows-2022",draft)
        self.assertIn("47473267678",draft)
        self.assertIn("4dffc013cf2f5a4b04d4a67d6f67151d7a7d9107",draft)
        self.assertIn("BLUE_GALAR_WILD_NATIVE_AUTHORIZED: '1'",draft)


if __name__=="__main__":
    unittest.main(verbosity=2)
