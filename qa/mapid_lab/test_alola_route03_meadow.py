import unittest

from alola_route03_meadow import CAVE, MEADOW, ROUTE, compose, seed, verify


class Route03Meadow(unittest.TestCase):
    def test_exact_three_map_roundtrip(self):
        old=seed()
        new=compose(old)
        self.assertEqual(set(new),{ROUTE,MEADOW,CAVE})
        self.assertEqual(new[CAVE],old[CAVE])
        self.assertEqual(verify(old,new),{"maps":[6012,6036,6037],"additional_actions":2,
            "old_seaward_actions_unchanged":2,"outside_exits_opened":0,"native":False,"installed":False})

    def test_rejects_replaced_cave_or_missing_map(self):
        old=seed()
        for x in ({**old,CAVE:old[ROUTE]},{ROUTE:old[ROUTE],MEADOW:old[MEADOW]}):
            with self.assertRaisesRegex(ValueError,"exact isolated"):
                compose(x)

    def test_no_repeat_or_loss_of_new_actions(self):
        old=seed()
        after=compose(old)
        with self.assertRaisesRegex(ValueError,"exact isolated"):
            compose(after)
        with self.assertRaisesRegex(ValueError,"baseline or extra"):
            verify(old,{**after,MEADOW:old[MEADOW]})


if __name__=="__main__":
    unittest.main()
