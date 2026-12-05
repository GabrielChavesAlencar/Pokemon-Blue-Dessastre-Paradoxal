import unittest
from un02_android_parity_preflight import proof, fixture

class AndroidParityFixture(unittest.TestCase):
    def test_read_only_parity(self):
        r=proof(*fixture())
        self.assertEqual(r["non_unova_map_rows_preserved"],983)
        self.assertFalse(r["joiplay_executed"])
        self.assertFalse(r["can_install"])

    def test_untracked_extra_map(self):
        old,new,patch,a,b=fixture()
        new["Data/Map4040.rxdata"]=patch["changed"]["Data/Map4040.rxdata"]=new["Data/Map4047.rxdata"]
        with self.assertRaises(ValueError):
            proof(old,new,patch,a,b)

    def test_same_count_hidden_foreign_change(self):
        old,new,patch,a,b=fixture()
        new["Data/Map442.rxdata"]=patch["changed"]["Data/Map442.rxdata"]=new["Data/Map4047.rxdata"]
        with self.assertRaises(ValueError):
            proof(old,new,patch,a,b)

    def test_required_sinnoh_metadata_cannot_be_removed(self):
        old,new,patch,a,b=fixture()
        del new["Data/blue-sinnoh-shared.json"]
        patch["removed"].append("Data/blue-sinnoh-shared.json")
        with self.assertRaises(ValueError):
            proof(old,new,patch,a,b)

    def test_missing_changed_row(self):
        old,new,patch,a,b=fixture()
        del patch["changed"]["Data/Map4047.rxdata"]
        with self.assertRaises(ValueError):
            proof(old,new,patch,a,b)

    def test_immutable_joiplay_profile(self):
        old,new,patch,a,b=fixture()
        del b["mkxp.json"]
        with self.assertRaises(ValueError):
            proof(old,new,patch,a,b)

    def test_personal_save_not_allowed(self):
        old,new,patch,a,b=fixture()
        name="Data/File A.rxdata"
        old[name]=new["Data/Map4047.rxdata"]
        new[name]=patch["changed"][name]=new["Data/Map4078.rxdata"]
        with self.assertRaises(ValueError):
            proof(old,new,patch,a,b)
