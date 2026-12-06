import unittest
from alola_route02_route03_boundary import check,future_control,TRACE


class Route2Route3Boundary(unittest.TestCase):
    def test_independent_reservations_with_no_events(self):
        x=check()
        self.assertEqual(x["route_ids"],[6011,6012])
        self.assertEqual(x["trial_reference"],6032)
        self.assertFalse(x["runtime_access"])
        self.assertEqual(x["route_actions_installed"],0)

    def test_requires_the_full_order_and_modeled_receipt(self):
        opts=dict(edition="ULTRA_MOON",mode="alola_owned_fixture",trace=TRACE,modeled_receipt=True)
        self.assertEqual(future_control(**opts),"would_allow_fixture")
        for bad in ({"mode":"legacy"},{"mode":"alola_owned_story"},{"edition":"MOON"},
                    {"trace":TRACE[1:]},{"trace":TRACE[:-1]},{"trace":TRACE[::-1]},
                    {"modeled_receipt":False},{"modeled_receipt":1}):
            with self.subTest(bad=bad):
                self.assertEqual(future_control(**(opts|bad)),"closed")


if __name__=="__main__":
    unittest.main()
