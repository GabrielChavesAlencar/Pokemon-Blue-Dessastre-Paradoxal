"""No deployed assets, installs, or engine used by the lightweight job."""
import copy
import unittest

from alola_iki_stage import STAIRS, cells, plans, verify_walk


class PilotTest(unittest.TestCase):
    def test_landmark_sequence_and_closed_ports(self):
        doc, donor = plans()
        self.assertEqual(276, donor)
        self.assertEqual(6000, doc["id"])
        layers, blocked = cells(doc)
        self.assertEqual((layers, blocked), cells(doc))
        w,h = doc["size"]
        self.assertEqual(w*h*3, sum(map(len,layers)))
        self.assertTrue(all((x,y) in blocked for x in range(w) for y in (0,h-1)))
        self.assertTrue(all((x,y) in blocked for y in range(h) for x in (0,w-1)))
        for i,row in enumerate(STAIRS):
            y = doc["terrace_y"] + i
            self.assertEqual(list(row),layers[0][y*w+13:y*w+16])
        self.assertEqual(3,len(doc["facades"]))
        verify_walk(doc,{(x,y) for y in range(h) for x in range(w)}-blocked)

    def test_terrace_hole_rejected(self):
        doc, _ = plans()
        _, blocked = cells(doc)
        w,h = doc["size"]
        walkable = {(x,y) for y in range(h) for x in range(w)}-blocked
        walkable.add((12,doc["terrace_y"]))
        with self.assertRaisesRegex(ValueError, "shortcut"):
            verify_walk(doc,walkable)

    def test_outside_path_and_overlaps_rejected(self):
        doc, _ = plans()
        bad = copy.deepcopy(doc)
        bad["plaza_rows"]["1"] = [0, 10]
        with self.assertRaisesRegex(ValueError, "border"):
            cells(bad)
        bad = copy.deepcopy(doc)
        bad["facades"][1]["origin"] = bad["facades"][0]["origin"]
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            cells(bad)


if __name__ == "__main__":
    unittest.main()
