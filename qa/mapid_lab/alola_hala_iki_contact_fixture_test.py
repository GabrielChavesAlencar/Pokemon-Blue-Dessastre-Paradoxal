import unittest
from alola_hala_iki_contact_fixture import build,inspect_fixture
from server.ruby_marshal import loads


class HalaFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline,cls.fixture,cls.summary=build()

    def test_action_is_a_silent_character_marker_and_south_walk_returns(self):
        self.assertEqual((10,10,1,0,0),tuple(self.summary[k] for k in
             ("dry_approach_steps","dry_return_steps","no_op_event_slots","trigger_nonzero_commands","warps")))
        self.assertEqual((False,False,False),tuple(self.summary[k] for k in
             ("installed","native","saves_touched")))
        inspect_fixture(loads(self.baseline),loads(self.fixture))

    def test_unknown_opcode_or_transferred_destination_rejected(self):
        for code in (201,301,355):
            b,f=loads(self.baseline),loads(self.fixture)
            f.attrs["@events"][1].attrs["@pages"][0].attrs["@list"][0].attrs["@code"]=code
            with self.assertRaisesRegex(ValueError,"event command"):
                inspect_fixture(b,f)

    def test_refuse_contact_on_tablad_or_replacing_existing_actor(self):
        b,f=loads(self.baseline),loads(self.fixture)
        f.attrs["@events"][1].attrs.update({"@x":14,"@y":9})
        with self.assertRaisesRegex(ValueError,"actor"):
            inspect_fixture(b,f)
        f=loads(self.fixture)
        b.attrs["@events"][1]=f.attrs["@events"][1]
        with self.assertRaisesRegex(ValueError,"new empty"):
            inspect_fixture(b,f)


if __name__=="__main__":
    unittest.main()
