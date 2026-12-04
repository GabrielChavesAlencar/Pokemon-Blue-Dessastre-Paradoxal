import unittest
import paldea_a04p_los_platos_center as qa

class LosPlatosCenterEventContract(unittest.TestCase):
    def test_there_is_only_the_scoped_action_no_transaction_or_warp_commands(self):
        e=qa.create_nurse()
        qa.verify_nurse(e)
        self.assertEqual(e.attrs["@id"],201)
        kinds=[c.attrs["@code"] for c in e.attrs["@pages"][0].attrs["@list"]]
        self.assertEqual(kinds,[355,0])
        raw=qa.cabo.serialize(qa.ruby("RPG::Map",width=38,height=30,events={},encounter_list=[]),qa.EVENT_CLASSES)
        full=qa.cabo.loads(qa.overlay(raw)).attrs
        self.assertEqual(set(full["@events"]),{201})
        occupied=qa.cabo.serialize(qa.ruby("RPG::Map",width=38,height=30,events={201:e},encounter_list=[]),qa.EVENT_CLASSES)
        with self.assertRaises(ValueError):
            qa.overlay(occupied)
        page=e.attrs["@pages"][0].attrs
        page["@trigger"]=1
        with self.assertRaises(ValueError):
            qa.verify_nurse(e)

    def test_rejects_wrong_sprite_bytes(self):
        with self.assertRaises(ValueError):
            qa.nurse_bytes(b"unapproved PNG")

if __name__=="__main__":
    unittest.main()
