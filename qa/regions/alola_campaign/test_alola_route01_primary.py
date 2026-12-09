import unittest
from alola_route01_primary import WIDTH, HEIGHT, MAP_ID, JOINT, SPECS, TREE, D, compose, read_panel


class Route01Primary(unittest.TestCase):
    def test_panels_identical_to_the_review(self):
        result = compose()
        for spec in SPECS:
            _, _, h, ox, oy, _ = spec
            for original, composed in zip(read_panel(spec), result):
                for y in range(h):
                    k = (oy+y)*WIDTH+ox
                    self.assertEqual(composed[k:k+64], original[y*64:y*64+64])

    def test_one_owner_and_no_new_border_opening(self):
        self.assertEqual(MAP_ID, 6010)
        ground, overlay, _ = compose()
        for y in range(HEIGHT):
            for x in range(WIDTH):
                if x in (0, WIDTH-1) or y in (0, HEIGHT-1):
                    self.assertEqual(overlay[x+y*WIDTH], TREE)
        for y in (27, 28):
            self.assertEqual([x for x in range(WIDTH) if overlay[x+y*WIDTH] != TREE], [48])
        for x, y in JOINT:
            self.assertEqual(ground[x+y*WIDTH], D)


if __name__ == "__main__":
    unittest.main()
