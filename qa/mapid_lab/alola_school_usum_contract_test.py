from copy import deepcopy
from itertools import combinations
import unittest

from alola_school_usum_contract import COUNTER, EARLY, REQUIRED, preview, read_plan, validate_plan


class SchoolSource(unittest.TestCase):
    def setUp(self):
        self.p=read_plan()
    def test_no_off_order_joseph_or_emily(self):
        for n in range(3):
            for seq in combinations(sorted(EARLY),n):
                for wins in (frozenset(seq),frozenset(seq)|{"joseph"}):
                    self.assertEqual({"joseph":False,"emily":None},preview(self.p,True,"ROWLET",wins))
        self.assertEqual({"joseph":True,"emily":None},preview(self.p,True,"ROWLET",EARLY))

    def test_all_three_emily_counters(self):
        for given,counter in COUNTER.items():
            self.assertEqual({"joseph":False,"emily":(counter,10)},preview(self.p,True,given,REQUIRED))

    def test_no_visitors_unknown_starter_or_foreign_win(self):
        for owner,identity,wins in ((False,"ROWLET",REQUIRED),(True,None,REQUIRED),
                                    (True,"PIKACHU",REQUIRED),(True,"ROWLET",REQUIRED|{"hau"})):
            self.assertEqual({"joseph":False,"emily":None},preview(self.p,owner,identity,wins))

    def test_wrong_edition_doors_grimer_and_runtime_are_rejected(self):
        for change,msg in (({"edition":"SM"},"outside-only"),({"interior_id":6030},"outside-only"),
                           ({"integration":True},"outside-only"),({"rewards_enabled":True},"outside-only"),
                           ({"door_roles":{"front":"initial_classroom_path","side":"after_all_four_to_2f"}},
                            "are distinct")):
            with self.assertRaisesRegex(ValueError,msg):
                validate_plan({**self.p,**change})
        q=deepcopy(self.p)
        q["students"]["joey"]["form"]=0
        with self.assertRaisesRegex(ValueError,"wrong USUM roster"):
            validate_plan(q)


if __name__=="__main__":
    unittest.main()
