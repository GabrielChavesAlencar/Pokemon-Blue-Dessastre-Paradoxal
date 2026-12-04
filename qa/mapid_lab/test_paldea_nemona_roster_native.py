"""A04m fixture and compiled-proof contract, no engine or stock writes."""
import unittest
import paldea_nemona_roster_native as probe


class RestoredRosterDraft(unittest.TestCase):
    def setUp(self):
        _,self.story,self.gate,_,_,_=probe.detached.local_inputs()

    def test_roundtrip_exact_native_probe_plan(self):
        teams,raw=probe.probe_plan(self.story,self.gate)
        trainer,species,party=probe.cabo.loads(raw)
        self.assertEqual(trainer,b"PALDEAN_SV_NEMONA")
        self.assertEqual([row[0] for row in species],[b"QUAXLY",b"SPRIGATITO",b"FUECOCO",b"PAWMI"])
        self.assertEqual(len(party),3)
        self.assertTrue(all(len(variant)==2 for _,variant in party))
        self.assertEqual(party[2][1][1],[b"PAWMI",9,b"STATIC",[b"THUNDERSHOCK"],b"ELECTRIC"])
        self.assertEqual(teams["QUAXLY"][1]["gender"],"male")
        self.assertIsNone(teams["QUAXLY"][1]["item"])

    def test_receipt_has_four_species_six_party_slots_and_the_real_type(self):
        plan,_=probe.probe_plan(self.story,self.gate)
        rows=probe.expected_rows(plan)
        self.assertEqual(len(rows),11)
        for label,(normal,hidden) in probe.DIMS.items():
            self.assertNotEqual(normal,probe.detached.RAW_DONOR_ABILITIES[label])
            self.assertEqual(normal[0],next(m["ability"] for mons in plan.values() for m in mons if m["species"]==label))
        self.assertEqual(rows[-1],"type|PALDEAN_SV_NEMONA")


if __name__=="__main__":
    unittest.main()
