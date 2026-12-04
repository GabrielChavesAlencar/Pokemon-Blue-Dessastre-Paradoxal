import unittest

from un03_bw1_donor_inventory import item_hits,provenance,trainer_hits

class BW1SourceCensusTest(unittest.TestCase):
    def test_later_title_does_not_pass(self):
        self.assertEqual(provenance("UNOVAIAN_B2W2_CHILI"),"B2W2_LABEL_NOT_ELIGIBLE")
        self.assertEqual(provenance("NPC_B2W2_Fennel"),"B2W2_LABEL_NOT_ELIGIBLE")

    def test_bw1_label_is_not_exact_event_provenance(self):
        self.assertEqual(provenance("UNOVAIAN_B1W1_CRESS"),"BW1_LABEL_REQUIRES_EVENT_AND_RIGHTS")

    def test_public_item_is_not_pickup_proof(self):
        cut,items=item_hits("[HM01]\nFieldUse = HM\nMove = CUT\n[CGEAR]\nName = C-Gear\n")
        self.assertFalse(cut[0]["proves_bw1_pickup"])
        self.assertEqual(items,["CGEAR"])

    def test_running_shoes_only_in_description_not_item(self):
        self.assertEqual(item_hits("[BIKE]\nDescription = Faster than the Running Shoes\n"),([],[]))

    def test_no_roster_leak(self):
        out=trainer_hits("[UNOVAIAN_B2W2_CRESS,Cress]\nPokemon = PATRAT,7\n")
        self.assertEqual(out,[{"trainer_type":"UNOVAIAN_B2W2_CRESS","classification":"B2W2_LABEL_NOT_ELIGIBLE","section_count":1}])
