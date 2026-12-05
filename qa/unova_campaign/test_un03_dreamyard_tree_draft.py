import unittest
from generate_sinnoh_original_j10a import at
from un03_striaton_dreamyard_preview import preview
from un03_striaton_dreamyard_passability import map_objects, palette
from un03_dreamyard_tree_draft import TREE_TILE, drafts, geometry, prove

class DreamyardCutDraft(unittest.TestCase):
    def test_real_palette_and_return(self):
        r=prove()
        self.assertFalse(r["closed_bypass"])
        self.assertEqual(r["map_ids_allocated"],0)
        self.assertGreater(r["paths_after_cut_and_to_fennel_exterior"][0],0)

    def test_reject_wrongly_opened_tree(self):
        _,scenes=preview()
        out=drafts(scenes)
        at(out["closed"],1,*TREE_TILE,0)
        png,_sha,tiles=palette()
        with self.assertRaises(ValueError):
            geometry(map_objects(out,png),tiles)

    def test_reject_second_exit(self):
        _,scenes=preview()
        out=drafts(scenes)
        at(out["open"],1,33,12,0)
        png,_sha,tiles=palette()
        with self.assertRaises(ValueError):
            geometry(map_objects(out,png),tiles)
