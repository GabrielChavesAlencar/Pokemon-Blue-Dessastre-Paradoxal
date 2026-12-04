"""Early fail-closed checks; exact official palette coverage is opt-in."""
import os
from pathlib import Path
import unittest

import paldea_terrain_static_compose as checked


class TerrainCompose(unittest.TestCase):
    def test_candidate_inventory(self):
        self.assertEqual({spec[0] for spec in checked.LAYOUTS},{8000,8028,8029})

    def test_occupied_map_info_rejected_before_palette_read(self):
        holder=checked.cabo.RubyObject("RPG::MapInfo",{"@name":b"Existing map"})
        packed=checked.cabo.serialize({8028:holder})
        def one_only(name):
            self.assertEqual(name,checked.INDEX)
            return packed
        with self.assertRaisesRegex(ValueError,"already contains"):
            checked.verify(one_only,"source",{},{},{})

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"official FRLG extraction not provided")
    def test_three_map_exact_palette_isolation(self):
        base=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve(strict=True)
        l={name:checked.cabo.json_read(checked.cabo.HERE/name) for _,name,_ in checked.LAYOUTS}
        r=checked.cabo.json_read(checked.cabo.HERE/"extended_registry.json")
        c=checked.cabo.json_read(checked.cabo.HERE/"paldea_lab_candidate.json")
        receipt=checked.verify(lambda name:checked.cabo.read(base,name),"source",l,r,c)
        self.assertEqual(receipt["preserved_entries"],221)
        self.assertEqual(receipt["detached_candidate_entries"],224)
        self.assertEqual(receipt["index_sha256"],
                         "9c412d9580cd453165c5f79d2eb6899512d1c054c679c08d1dfc24edb86cdf95")
        self.assertFalse(receipt["activates_transfers"])
        self.assertFalse(receipt["native_gameplay_tested"])


if __name__=="__main__":
    unittest.main()
