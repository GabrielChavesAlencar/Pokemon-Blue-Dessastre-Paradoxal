import json
from pathlib import Path
import unittest
from alola_bridge_mask_draft import PHASES,build,verify

class TestPlankBridgeDraft(unittest.TestCase):
    def setUp(self):
        self.plan=json.loads((Path(__file__).parent/"alola_bridge_mask_draft.json").read_text())
    def test_all_states_are_sealed_with_same_rebuilt_purpose(self):
        a,b,c=(build(self.plan,phase) for phase in PHASES)
        reports=[verify(mask,phase) for mask,phase in zip((a,b,c),PHASES)]
        self.assertEqual([x["components"] for x in reports],[1,2,1])
        self.assertEqual([x["walkable"] for x in reports],[227,212,227])
        self.assertEqual(a,c)
        self.assertEqual(a[11][12:15],"LMR")
        self.assertEqual(b[11][12:15],"WWW")
        self.assertEqual(b[9][12:15],b[13][12:15])
        self.assertEqual(b[9][12:15],"CCC")
    def test_even_existing_neighbor_id_or_connection_is_refused(self):
        for mid in (6028,6029):
            with self.subTest(mid=mid),self.assertRaises(ValueError):
                build({**self.plan,"map_id":mid},"intact")
        with self.assertRaises(ValueError):
            build({**self.plan,"connections":["invented"]},"intact")
        with self.assertRaises(ValueError):
            build({**self.plan,"events":[{"trigger":"invented"}]},"intact")
    def test_no_number_unknown_phase_or_palette_substitution(self):
        with self.assertRaises(ValueError):
            build(self.plan,"unverified_winter")
        with self.assertRaises(ValueError):
            build({**self.plan,"role_tiles":{**self.plan["role_tiles"],"W":1078}},"intact")
    def test_near_bank_cannot_gain_surf_contact_or_outer_route(self):
        base=list(build(self.plan,"intact"))
        new=base.copy()
        new[5]=new[5][:4]+"G"+new[5][5:]
        # One bank opened toward verified-dry stage; ensure a true water
        # neighbor is used rather than a decorative boulder in the outcrop.
        new[6]=new[6][:4]+"W"+new[6][5:]
        with self.assertRaisesRegex(ValueError,"contacts the water"):
            verify(new,"intact")
        new=base.copy()
        new[0]=new[0][:13]+"D"+new[0][14:]
        with self.assertRaisesRegex(ValueError,"open edge"):
            verify(new,"intact")

if __name__=="__main__":
    unittest.main()
