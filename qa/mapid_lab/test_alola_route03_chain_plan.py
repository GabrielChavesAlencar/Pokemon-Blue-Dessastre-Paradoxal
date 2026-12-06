import json
import unittest

from alola_route03_native_admission import itinerary
import alola_melemele_meadow as meadow


class ThreeMapChainPlan(unittest.TestCase):
    def test_both_dry_meadow_walks(self):
        seq=json.loads(itinerary())
        plan=meadow.load_plan()
        _,walls,_=meadow.geometry(plan)
        delta={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}
        a,b=(tuple(plan["anchors"][k]) for k in ("route3_approach","seaward_approach"))
        seen=set()
        for pos, dest in ((a,b),(b,a)):
            for idx in range(89):
                if pos==dest:
                    self.assertGreaterEqual(idx,39)
                    break
                key=",".join(map(str,(*pos,*dest)))
                self.assertNotIn(key,seen)
                seen.add(key)
                dx,dy=delta[seq[key]]
                pos=(pos[0]+dx,pos[1]+dy)
                self.assertNotIn(pos,walls)
                self.assertTrue(0<=pos[0]<plan["size"][0] and 0<=pos[1]<plan["size"][1])
            else:
                self.fail("route does not reach the destination")
        self.assertEqual(seen,set(seq))

    def test_determinism(self):
        self.assertEqual(itinerary(),itinerary())
