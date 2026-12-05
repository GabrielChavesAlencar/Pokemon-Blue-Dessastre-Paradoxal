import unittest

from alola_trainers_school_itinerary import PARKED, STEPS, BLOCKS, contract, itinerary


class SchoolRoute(unittest.TestCase):
    def test_round_trip(self):
        d,donor,layers,walls,proof=contract()
        self.assertEqual((STEPS,BLOCKS),(106,3))
        self.assertEqual(proof.splitlines().count(b"B 8"),1)
        self.assertEqual(proof.splitlines().count(b"B 6"),1)
        self.assertEqual(proof.splitlines()[-1],b"B 2")

    def test_reject_teleport_or_lost_barrier(self):
        d,_,layers,walls,_=contract()
        with self.assertRaisesRegex(ValueError,"axial"):
            itinerary(d,layers,walls,[[10,17],*PARKED[1:]])
        with self.assertRaisesRegex(ValueError,"roundtrip"):
            itinerary(d,layers,walls,PARKED[:-1])
        with self.assertRaisesRegex(ValueError,"cap"):
            itinerary(d,layers,walls,[*PARKED[:-1],4])


if __name__=="__main__":
    unittest.main()
